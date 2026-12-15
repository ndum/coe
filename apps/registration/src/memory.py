"""In-memory stand-ins for the clients of DynamoDB, S3, SQS, SNS, Secrets Manager and Step Functions.

local.py and the tests use them in place of AWS. They understand exactly the requests that
common.py and the state machine of the waiting list send, so an unknown expression raises an error
instead of being guessed. A lock makes every request atomic, a transaction checks all its conditions
before it writes anything, as DynamoDB does. Listeners of the table get every change in the form of
a record of DynamoDB Streams.
"""
import copy
import datetime
import decimal
import hashlib
import io
import json
import re
import secrets
import threading

from botocore.exceptions import ClientError


def client_error(code, operation, message="", **extra):
    response = {"Error": {"Code": code, "Message": message or code}}
    response.update(extra)
    return ClientError(response, operation)


def scalar(value):
    """The Python value of an attribute of DynamoDB, numbers as Decimal"""
    if "S" in value:
        return value["S"]
    if "N" in value:
        return decimal.Decimal(value["N"])
    if "BOOL" in value:
        return value["BOOL"]
    raise ValueError(f"only S, N and BOOL take part in expressions, not {value}")


def split_top(text, separator):
    """Splits at the separator outside of parentheses"""
    parts, depth, start, index = [], 0, 0, 0
    while index < len(text):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
        elif depth == 0 and text.startswith(separator, index):
            parts.append(text[start:index])
            index += len(separator)
            start = index
            continue
        index += 1
    parts.append(text[start:])
    return [part.strip() for part in parts]


class MemoryDynamo:
    """One or more tables with the keys pk and sk. conflicts makes the next transactions fail with
    TransactionConflict, as concurrent transactions on one item do in DynamoDB"""

    def __init__(self):
        self.tables = {}
        self.lock = threading.RLock()
        self.conflicts = 0
        self.calls = []
        # Each listener gets the name of the table and a record as DynamoDB Streams writes it
        self.listeners = []
        self.sequence = 0

    def table(self, name):
        return self.tables.setdefault(name, {})

    @staticmethod
    def key_of(item):
        return item["pk"]["S"], item["sk"]["S"]

    # Expressions

    def condition(self, expression, item, names, values):
        if not expression:
            return True
        return any(all(self.test(term, item, names, values) for term in split_top(alternative, " AND "))
                   for alternative in split_top(expression, " OR "))

    def test(self, term, item, names, values):
        if term.startswith("(") and term.endswith(")"):
            return self.condition(term[1:-1], item, names, values)
        match = re.fullmatch(r"attribute_(not_)?exists\((#\w+)\)", term)
        if match:
            present = item is not None and names[match.group(2)] in item
            return not present if match.group(1) else present
        match = re.fullmatch(r"(#\w+) (=|<>|<|<=|>|>=) (:\w+)", term)
        if not match:
            raise ValueError(f"unknown condition {term!r}")
        if item is None or names[match.group(1)] not in item:
            return False
        left, right = scalar(item[names[match.group(1)]]), scalar(values[match.group(3)])
        return {"=": left == right, "<>": left != right, "<": left < right, "<=": left <= right,
                ">": left > right, ">=": left >= right}[match.group(2)]

    def operand(self, text, item, names, values):
        match = re.fullmatch(r"if_not_exists\((#\w+), (:\w+)\)", text)
        if match:
            name = names[match.group(1)]
            return copy.deepcopy(item[name]) if name in item else copy.deepcopy(values[match.group(2)])
        if text.startswith(":"):
            return copy.deepcopy(values[text])
        if text.startswith("#"):
            return copy.deepcopy(item[names[text]])
        raise ValueError(f"unknown operand {text!r}")

    def update(self, item, expression, names, values):
        if not expression.startswith("SET "):
            raise ValueError(f"only SET is supported, not {expression!r}")
        for clause in split_top(expression[4:], ","):
            target, value = [part.strip() for part in clause.split("=", 1)]
            match = re.fullmatch(r"(if_not_exists\(#\w+, :\w+\)|[#:]\w+) ([+-]) ([#:]\w+)", value)
            if match:
                left = scalar(self.operand(match.group(1), item, names, values))
                right = scalar(self.operand(match.group(3), item, names, values))
                total = left + right if match.group(2) == "+" else left - right
                item[names[target]] = {"N": str(total)}
            else:
                item[names[target]] = self.operand(value, item, names, values)

    def changed(self, table_name, key, before, after):
        """Hands the change of one item to the listeners, as a stream with NEW_IMAGE shows it"""
        if not self.listeners or (before is None and after is None):
            return
        self.sequence += 1
        name = "INSERT" if before is None else "REMOVE" if after is None else "MODIFY"
        record = {"eventID": str(self.sequence), "eventName": name, "eventVersion": "1.1", "eventSource": "aws:dynamodb",
                  "awsRegion": "us-east-1", "eventSourceARN": f"memory:table/{table_name}/stream",
                  "dynamodb": {"Keys": {"pk": {"S": key[0]}, "sk": {"S": key[1]}}, "SequenceNumber": f"{self.sequence:021d}",
                               "SizeBytes": 100, "StreamViewType": "NEW_IMAGE"}}
        if after is not None:
            record["dynamodb"]["NewImage"] = copy.deepcopy(after)
        for listener in self.listeners:
            listener(table_name, record)

    # Requests

    def get_item(self, TableName, Key, ConsistentRead=False, **unused):
        with self.lock:
            item = self.table(TableName).get((Key["pk"]["S"], Key["sk"]["S"]))
            return {"Item": copy.deepcopy(item)} if item is not None else {}

    def put_item(self, TableName, Item, ConditionExpression="", ExpressionAttributeNames=None,
                 ExpressionAttributeValues=None, **unused):
        with self.lock:
            table = self.table(TableName)
            key = self.key_of(Item)
            if not self.condition(ConditionExpression, table.get(key), ExpressionAttributeNames or {},
                                  ExpressionAttributeValues or {}):
                raise client_error("ConditionalCheckFailedException", "PutItem")
            before = table.get(key)
            table[key] = copy.deepcopy(Item)
            self.changed(TableName, key, before, table[key])
            return {}

    def update_item(self, TableName, Key, UpdateExpression, ConditionExpression="", ExpressionAttributeNames=None,
                    ExpressionAttributeValues=None, ReturnValues="NONE", **unused):
        with self.lock:
            table = self.table(TableName)
            key = (Key["pk"]["S"], Key["sk"]["S"])
            names, values = ExpressionAttributeNames or {}, ExpressionAttributeValues or {}
            if not self.condition(ConditionExpression, table.get(key), names, values):
                raise client_error("ConditionalCheckFailedException", "UpdateItem")
            before = table.get(key)
            item = copy.deepcopy(before) or copy.deepcopy(Key)
            self.update(item, UpdateExpression, names, values)
            table[key] = item
            self.changed(TableName, key, before, item)
            return {"Attributes": copy.deepcopy(item)} if ReturnValues == "ALL_NEW" else {}

    def delete_item(self, TableName, Key, ConditionExpression="", ExpressionAttributeNames=None,
                    ExpressionAttributeValues=None, **unused):
        with self.lock:
            table = self.table(TableName)
            key = (Key["pk"]["S"], Key["sk"]["S"])
            if not self.condition(ConditionExpression, table.get(key), ExpressionAttributeNames or {},
                                  ExpressionAttributeValues or {}):
                raise client_error("ConditionalCheckFailedException", "DeleteItem")
            self.changed(TableName, key, table.pop(key, None), None)
            return {}

    def query(self, TableName, KeyConditionExpression, ExpressionAttributeNames, ExpressionAttributeValues,
              ScanIndexForward=True, ConsistentRead=False, FilterExpression="", **unused):
        names, values = ExpressionAttributeNames, ExpressionAttributeValues
        match = re.fullmatch(r"#p = :p(?: AND (?:begins_with\(#s, :s\)|#s BETWEEN :a AND :b))?",
                             KeyConditionExpression)
        if not match:
            raise ValueError(f"unknown key condition {KeyConditionExpression!r}")
        with self.lock:
            self.calls.append(("query", values[":p"]["S"]))
            found = []
            for (pk, sk), item in self.table(TableName).items():
                if pk != values[":p"]["S"]:
                    continue
                if "begins_with" in KeyConditionExpression and not sk.startswith(values[":s"]["S"]):
                    continue
                if "BETWEEN" in KeyConditionExpression and not values[":a"]["S"] <= sk <= values[":b"]["S"]:
                    continue
                # A filter takes items out after the key condition, as in DynamoDB
                if FilterExpression and not self.condition(FilterExpression, item, names, values):
                    continue
                found.append(copy.deepcopy(item))
            assert names["#p"] == "pk" and names.get("#s", "sk") == "sk"
        found.sort(key=lambda item: item["sk"]["S"], reverse=not ScanIndexForward)
        return {"Items": found, "Count": len(found)}

    def batch_get_item(self, RequestItems):
        with self.lock:
            responses = {}
            for name, request in RequestItems.items():
                assert len(request["Keys"]) <= 100, "BatchGetItem reads at most 100 keys"
                table = self.table(name)
                responses[name] = [copy.deepcopy(table[(key["pk"]["S"], key["sk"]["S"])])
                                   for key in request["Keys"] if (key["pk"]["S"], key["sk"]["S"]) in table]
            return {"Responses": responses, "UnprocessedKeys": {}}

    def transact_write_items(self, TransactItems, **unused):
        assert len(TransactItems) <= 100, "a transaction writes at most 100 items"
        with self.lock:
            if self.conflicts > 0:
                self.conflicts -= 1
                reasons = [{"Code": "TransactionConflict"}] + [{"Code": "None"}] * (len(TransactItems) - 1)
                raise client_error("TransactionCanceledException", "TransactWriteItems", CancellationReasons=reasons)
            reasons, plan, failed = [], [], False
            for entry in TransactItems:
                (kind, request), = entry.items()
                table = self.table(request["TableName"])
                key = self.key_of(request["Item"]) if kind == "Put" else (request["Key"]["pk"]["S"], request["Key"]["sk"]["S"])
                ok = self.condition(request.get("ConditionExpression", ""), table.get(key),
                                    request.get("ExpressionAttributeNames", {}),
                                    request.get("ExpressionAttributeValues", {}))
                reasons.append({"Code": "None" if ok else "ConditionalCheckFailed"})
                failed = failed or not ok
                plan.append((kind, request, table, key))
            if failed:
                raise client_error("TransactionCanceledException", "TransactWriteItems", CancellationReasons=reasons)
            for kind, request, table, key in plan:
                before = table.get(key)
                if kind == "Put":
                    table[key] = copy.deepcopy(request["Item"])
                elif kind == "Delete":
                    table.pop(key, None)
                elif kind == "Update":
                    item = copy.deepcopy(before) or copy.deepcopy(request["Key"])
                    self.update(item, request["UpdateExpression"], request.get("ExpressionAttributeNames", {}),
                                request.get("ExpressionAttributeValues", {}))
                    table[key] = item
                elif kind != "ConditionCheck":
                    raise ValueError(f"unknown part of a transaction {kind}")
                if kind != "ConditionCheck":
                    self.changed(request["TableName"], key, before, table.get(key))
            return {}

    def describe_time_to_live(self, TableName):
        return {"TimeToLiveDescription": {"TimeToLiveStatus": "ENABLED", "AttributeName": "expires"}}


class MemoryS3:
    def __init__(self):
        self.objects = {}
        self.lock = threading.Lock()

    def put_object(self, Bucket, Key, Body, ContentType="application/octet-stream", **unused):
        data = Body.encode() if isinstance(Body, str) else bytes(Body)
        with self.lock:
            self.objects[(Bucket, Key)] = {"data": data, "type": ContentType,
                                           "etag": '"' + hashlib.md5(data).hexdigest() + '"',
                                           "modified": datetime.datetime.now(datetime.timezone.utc)}
        return {"ETag": self.objects[(Bucket, Key)]["etag"]}

    def get_object(self, Bucket, Key, **unused):
        with self.lock:
            found = self.objects.get((Bucket, Key))
        if found is None:
            raise client_error("NoSuchKey", "GetObject")
        return {"Body": io.BytesIO(found["data"]), "ContentType": found["type"], "ETag": found["etag"],
                "ContentLength": len(found["data"]), "LastModified": found["modified"]}

    def list_objects_v2(self, Bucket, Prefix="", **unused):
        with self.lock:
            keys = sorted(key for bucket, key in self.objects if bucket == Bucket and key.startswith(Prefix))
            contents = [{"Key": key, "Size": len(self.objects[(Bucket, key)]["data"]),
                         "LastModified": self.objects[(Bucket, key)]["modified"]} for key in keys]
        return {"Contents": contents, "KeyCount": len(contents), "IsTruncated": False}

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        s3 = self

        class Paginator:
            def paginate(self, **request):
                return [s3.list_objects_v2(**request)]
        return Paginator()


class MemorySqs:
    """Keeps the messages, a callback can take them at once, as local.py does with the confirmations"""

    def __init__(self, deliver=None):
        self.messages = []
        self.deliver = deliver
        self.lock = threading.Lock()

    def send_message(self, QueueUrl, MessageBody, **unused):
        with self.lock:
            number = len(self.messages) + 1
            message = {"MessageId": f"memory-{number}", "Body": MessageBody}
            self.messages.append(message)
        if self.deliver:
            self.deliver(message)
        return {"MessageId": message["MessageId"]}

    def get_queue_attributes(self, QueueUrl, AttributeNames):
        return {"Attributes": {"ApproximateNumberOfMessages": "0", "ApproximateNumberOfMessagesNotVisible": "0"}}


class MemorySns:
    def __init__(self):
        self.published = []

    def publish(self, TopicArn, Message, Subject="", **unused):
        self.published.append({"topic": TopicArn, "subject": Subject, "message": Message})
        return {"MessageId": f"memory-{len(self.published)}"}


class MemorySecrets:
    def __init__(self, values):
        self.values = values
        self.reads = 0

    def get_secret_value(self, SecretId):
        self.reads += 1
        if SecretId not in self.values:
            raise client_error("ResourceNotFoundException", "GetSecretValue")
        return {"SecretString": self.values[SecretId]}


class MemoryMachine:
    """Stand-in for the state machine of the waiting list, with the same steps and the same requests
    to the table and the queue as its definition. A freed place goes to the first child that waits.
    The offer leaves through the queue with a task token, the execution waits until the page of the
    family answers with send_task_success or until the deadline has passed, then the place goes to
    the next child. Without a child that waits, the execution gives the place back to the course.

    The execution runs at once in the thread that starts it or answers it. expire() ends the offers
    whose deadline has passed, local.py calls it every second and a test whenever it wants."""

    def __init__(self, dynamo, table, queue, queue_url, seconds):
        self.dynamo, self.table, self.queue, self.queue_url = dynamo, table, queue, queue_url
        self.seconds = seconds
        self.lock = threading.RLock()
        self.executions = {}
        self.pending = {}

    @staticmethod
    def moment():
        return datetime.datetime.now(datetime.timezone.utc)

    @staticmethod
    def stamp(moment):
        return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")

    def start_execution(self, stateMachineArn, name, input, **unused):
        with self.lock:
            known = self.executions.get(name)
            # The same name with the same input while the execution runs answers as the first time
            if known:
                if known["input"] != input or known["status"] != "RUNNING":
                    raise client_error("ExecutionAlreadyExists", "StartExecution")
                return {"executionArn": known["arn"], "startDate": known["start"]}
            known = {"arn": f"arn:memory:states:execution:{name}", "input": input, "status": "RUNNING",
                     "start": self.moment(), "error": None}
            self.executions[name] = known
            self.run(name, self.flow(json.loads(input), known["arn"]), None)
            return {"executionArn": known["arn"], "startDate": known["start"]}

    def run(self, name, flow, answer):
        try:
            token, deadline = flow.send(answer)
            self.pending[token] = (name, flow, deadline)
        except StopIteration:
            self.executions[name]["status"] = "SUCCEEDED"
        except Exception as error:  # the execution fails and keeps the error, as the console shows it
            self.executions[name]["status"] = "FAILED"
            self.executions[name]["error"] = repr(error)

    def send_task_success(self, taskToken, output, **unused):
        with self.lock:
            entry = self.pending.get(taskToken)
            if entry is None:
                raise client_error("TaskDoesNotExist", "SendTaskSuccess")
            name, flow, deadline = self.pending.pop(taskToken)
            if self.moment() >= deadline:
                # The timeout of the state came first, the answer is too late
                self.run(name, flow, {"answer": "expired"})
                raise client_error("TaskTimedOut", "SendTaskSuccess")
            self.run(name, flow, json.loads(output))
            return {}

    def expire(self, moment=None):
        """Ends every offer whose deadline has passed, as the timeout of the state does"""
        moment = moment or self.moment()
        with self.lock:
            due = [token for token, (_, _, deadline) in self.pending.items() if deadline <= moment]
            for token in due:
                name, flow, _ = self.pending.pop(token)
                self.run(name, flow, {"answer": "expired"})
            return len(due)

    def status(self, status):
        with self.lock:
            return sum(1 for execution in self.executions.values() if execution["status"] == status)

    def flow(self, data, execution):
        offer, tries = data["offer"], 0
        counter = {"pk": {"S": f"offer#{offer}"}, "sk": {"S": "count"}}
        while tries < 10:
            # Next child: the entries of the course in the order of their arrival, only those that wait
            items = self.dynamo.query(
                TableName=self.table, KeyConditionExpression="#p = :p AND begins_with(#s, :s)", FilterExpression="#t = :w",
                ExpressionAttributeNames={"#p": "pk", "#s": "sk", "#t": "status"},
                ExpressionAttributeValues={":p": {"S": f"offer#{offer}"}, ":s": {"S": "wait#"}, ":w": {"S": "waiting"}},
                ConsistentRead=True)["Items"]
            if items:
                child = items[0]
                entered = self.moment()
                # Claim: the child no longer waits, it gets the offer of this execution
                try:
                    self.dynamo.transact_write_items(TransactItems=[
                        {"Update": {"TableName": self.table, "Key": {"pk": child["pk"], "sk": child["sk"]},
                                    "UpdateExpression": "SET #s = :o, #x = :x, #a = :a", "ConditionExpression": "#s = :w",
                                    "ExpressionAttributeNames": {"#s": "status", "#x": "execution", "#a": "offered"},
                                    "ExpressionAttributeValues": {":o": {"S": "offered"}, ":w": {"S": "waiting"},
                                                                  ":x": {"S": execution}, ":a": {"S": self.stamp(entered)}}}},
                        {"Update": {"TableName": self.table, "Key": counter, "UpdateExpression": "SET #w = #w - :one",
                                    "ConditionExpression": "#w > :zero", "ExpressionAttributeNames": {"#w": "waiting"},
                                    "ExpressionAttributeValues": {":one": {"N": "1"}, ":zero": {"N": "0"}}}}])
                except ClientError as error:
                    if error.response["Error"]["Code"] != "TransactionCanceledException":
                        raise
                    tries += 1
                    continue
                about = {"offer": offer, "family": child["family"]["S"], "child": child["child"]["S"],
                         "key": child["sk"]["S"], "execution": execution}
                deadline = entered + datetime.timedelta(seconds=self.seconds)
                token = secrets.token_urlsafe(48)
                # Offer: the queue takes the offer with the token, the execution waits for the answer
                self.queue.send_message(QueueUrl=self.queue_url, MessageBody=json.dumps(
                    dict(about, kind="offered", deadline=self.stamp(deadline), token=token)))
                answer = (yield token, deadline)["answer"]
                if answer == "accept":
                    self.queue.send_message(QueueUrl=self.queue_url, MessageBody=json.dumps(dict(about, kind="moved_up")))
                    return
                self.queue.send_message(QueueUrl=self.queue_url, MessageBody=json.dumps(
                    dict(about, kind="expired" if answer == "expired" else "declined")))
                continue
            # Release: nobody waits, the course gets its place back
            try:
                self.dynamo.update_item(
                    TableName=self.table, Key=counter, UpdateExpression="SET #t = #t - :one, #h = #h - :one",
                    ConditionExpression="#w = :zero AND #h > :zero",
                    ExpressionAttributeNames={"#t": "taken", "#h": "held", "#w": "waiting"},
                    ExpressionAttributeValues={":one": {"N": "1"}, ":zero": {"N": "0"}})
                return
            except ClientError as error:
                if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
                    raise
                # A child came onto the list in the meantime, the state machine waits two seconds and looks again
                tries += 1
        raise RuntimeError("Stuck: the counter of the waiting list does not fit its entries, the place stays held")

