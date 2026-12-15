"""Tests of the receipts, run them in apps/receipts with python -m unittest discover -s tests"""
import base64
import datetime
import io
import json
import pathlib
import re
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import receipts  # noqa: E402
import load  # noqa: E402

PLACE = {"instance": "task 0123456789ab", "zone": "us-east-1a", "region": "us-east-1"}
PASSWORD = "geheim-und-lang"
DAY = datetime.date(2026, 11, 30)
# A JPEG of 400 × 300 pixels that holds only its headers, enough for the worker
JPEG = (b"\xff\xd8\xff\xe0" + (16).to_bytes(2, "big") + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
        + b"\xff\xc0" + (17).to_bytes(2, "big") + b"\x08" + (300).to_bytes(2, "big") + (400).to_bytes(2, "big")
        + b"\x03\x01\x22\x00\x02\x11\x01\x03\x11\x01\xff\xd9")


def failed(operation):
    from botocore.exceptions import ClientError
    return ClientError({"Error": {"Code": "ConditionalCheckFailedException", "Message": "The condition failed"}},
                       operation)


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, ContentType):
        self.objects[(Bucket, Key)] = (Body, ContentType)

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)][0])}

    def head_bucket(self, Bucket):
        return {}

    def generate_presigned_url(self, method, ExpiresIn, Params):
        return f"https://{Params['Bucket']}.s3.amazonaws.com/{Params['Key']}?expires={ExpiresIn}"

    def generate_presigned_post(self, Bucket, Key, Fields, Conditions, ExpiresIn):
        self.signed = (Key, Fields, Conditions, ExpiresIn)
        return {"url": f"https://{Bucket}.s3.amazonaws.com/", "fields": {"key": Key, **Fields, "policy": "e30=",
                                                                        "x-amz-signature": "0f"}}


class FakeDynamo:
    """Answers the calls of the table with exactly the expressions that the API writes, in pages of
    two items, so the paging of a query is tested as well"""

    def __init__(self):
        self.items = {}

    @staticmethod
    def key_of(key):
        return key["mandate"]["S"], key["item"]["S"]

    def put_item(self, TableName, Item, ConditionExpression, ExpressionAttributeNames):
        assert ConditionExpression == "attribute_not_exists(#i)" and ExpressionAttributeNames == {"#i": "item"}
        key = (Item["mandate"]["S"], Item["item"]["S"])
        if key in self.items:
            raise failed("PutItem")
        self.items[key] = dict(Item)

    def get_item(self, TableName, Key, ConsistentRead):
        found = self.items.get(self.key_of(Key))
        return {"Item": dict(found)} if found else {}

    def update_item(self, TableName, Key, UpdateExpression, ConditionExpression, ExpressionAttributeNames,
                    ExpressionAttributeValues):
        names, values = ExpressionAttributeNames, ExpressionAttributeValues
        condition = re.fullmatch(r"attribute_exists\(#i\)(?: AND NOT \(#s IN \(([^)]*)\)\))?", ConditionExpression)
        assert condition, ConditionExpression
        found = self.items.get(self.key_of(Key))
        if found is None:
            raise failed("UpdateItem")
        if condition.group(1):
            blocked = [values[part.strip()]["S"] for part in condition.group(1).split(",")]
            if found.get(names["#s"], {}).get("S") in blocked:
                raise failed("UpdateItem")
        for action, body in re.findall(r"(SET|ADD) ((?:(?!SET |ADD ).)+)", UpdateExpression):
            for part in body.split(","):
                if action == "SET":
                    name, value = (side.strip() for side in part.split("="))
                    found[names[name]] = values[value]
                else:
                    name, value = part.split()
                    before = int(found.get(names[name], {"N": "0"})["N"])
                    found[names[name]] = {"N": str(before + int(values[value]["N"]))}

    def query(self, TableName, KeyConditionExpression, ExpressionAttributeNames, ExpressionAttributeValues,
              ScanIndexForward, ConsistentRead, Limit=None, ExclusiveStartKey=None):
        assert KeyConditionExpression == "#m = :m AND begins_with(#i, :p)"
        mandate, prefix = ExpressionAttributeValues[":m"]["S"], ExpressionAttributeValues[":p"]["S"]
        assert prefix, "begins_with needs a prefix"
        keys = sorted((key for key in self.items if key[0] == mandate and key[1].startswith(prefix)),
                      reverse=not ScanIndexForward)
        if ExclusiveStartKey:
            keys = keys[keys.index(self.key_of(ExclusiveStartKey)) + 1:]
        size = min(Limit or 2, 2)
        answer = {"Items": [dict(self.items[key]) for key in keys[:size]]}
        if len(keys) > size:
            answer["LastEvaluatedKey"] = {"mandate": {"S": keys[size - 1][0]}, "item": {"S": keys[size - 1][1]}}
        return answer

    def describe_table(self, TableName):
        return {"Table": {"TableName": TableName, "TableStatus": "ACTIVE"}}


class FakeSqs:
    """A queue with a redrive policy that moves a message to the dead-letter queue after three receives"""
    URL = "https://sqs.us-east-1.amazonaws.com/123456789012/coe-abc-receipts"
    DEAD = "https://sqs.us-east-1.amazonaws.com/123456789012/coe-abc-receipts-dlq"

    def __init__(self):
        self.queues = {self.URL: [], self.DEAD: []}
        self.number = 0

    def send_message(self, QueueUrl, MessageBody):
        self.number += 1
        self.queues[QueueUrl].append({"id": self.number, "Body": MessageBody, "visible": 0.0, "receives": 0})
        return {"MessageId": str(self.number)}

    def receive_message(self, QueueUrl, MaxNumberOfMessages, WaitTimeSeconds, MessageSystemAttributeNames):
        assert MaxNumberOfMessages == 1 and MessageSystemAttributeNames == ["ApproximateReceiveCount"]
        moment = time.time()
        for message in list(self.queues[QueueUrl]):
            if message["visible"] > moment:
                continue
            if message["receives"] >= 3:
                self.queues[QueueUrl].remove(message)
                self.queues[self.DEAD].append(message)
                continue
            message["receives"] += 1
            message["visible"] = moment + 30
            message["handle"] = f"{message['id']}-{message['receives']}"
            return {"Messages": [{"Body": message["Body"], "ReceiptHandle": message["handle"],
                                  "Attributes": {"ApproximateReceiveCount": str(message["receives"])}}]}
        return {}

    def find(self, QueueUrl, ReceiptHandle):
        return next(message for message in self.queues[QueueUrl] if message.get("handle") == ReceiptHandle)

    def delete_message(self, QueueUrl, ReceiptHandle):
        self.queues[QueueUrl].remove(self.find(QueueUrl, ReceiptHandle))

    def change_message_visibility(self, QueueUrl, ReceiptHandle, VisibilityTimeout):
        self.find(QueueUrl, ReceiptHandle)["visible"] = time.time() + VisibilityTimeout

    def get_queue_attributes(self, QueueUrl, AttributeNames):
        moment = time.time()
        messages = self.queues[QueueUrl]
        attributes = {"ApproximateNumberOfMessages": str(sum(message["visible"] <= moment for message in messages)),
                      "ApproximateNumberOfMessagesNotVisible": str(sum(message["visible"] > moment for message in messages))}
        if QueueUrl == self.URL:
            attributes["RedrivePolicy"] = json.dumps({"deadLetterTargetArn": "arn:aws:sqs:us-east-1:123456789012:"
                                                                             "coe-abc-receipts-dlq", "maxReceiveCount": 3})
        return {"Attributes": attributes}

    def expire(self):
        for message in self.queues[self.URL]:
            message["visible"] = 0.0


class FakeSecrets:
    def __init__(self, value):
        self.value = value
        self.calls = 0

    def get_secret_value(self, SecretId):
        self.calls += 1
        return {"SecretString": self.value}


class FakeTextract:
    """Answers AnalyzeExpense with the fields of a receipt of the load generator, or with an error"""

    def __init__(self):
        self.calls = []
        self.fail = ""

    def analyze_expense(self, Document):
        self.calls.append(Document)
        if self.fail:
            from botocore.exceptions import ClientError
            raise ClientError({"Error": {"Code": self.fail, "Message": "no"}}, "AnalyzeExpense")
        fields = [("VENDOR_NAME", "Papeterie Aarehof"), ("ADDRESS", "Tintenweg"),
                  ("INVOICE_RECEIPT_DATE", "30.11.2026"), ("TOTAL", "41.40"), ("TAX", "3.10"), ("TOTAL", "99.00")]
        return {"ExpenseDocuments": [{"SummaryFields": [{"Type": {"Text": kind}, "ValueDetection": {"Text": value}}
                                                        for kind, value in fields]}]}


class FakeStepFunctions:
    def __init__(self):
        self.executions = {}

    def start_execution(self, stateMachineArn, name, input):
        if name in self.executions:
            from botocore.exceptions import ClientError
            raise ClientError({"Error": {"Code": "ExecutionAlreadyExists", "Message": "exists"}}, "StartExecution")
        self.executions[name] = (stateMachineArn, json.loads(input))
        return {"executionArn": f"{stateMachineArn}:{name}"}


def login(password=PASSWORD, user="treuhand"):
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}


class Base(unittest.TestCase):
    """The receipts on the computer, with SQLite and a folder"""
    env = {}

    def settings(self):
        return {"RECEIPTS_DATA_DIR": self.folder.name, "RECEIPTS_OWNER": "abc", "RECEIPTS_ADMIN_PASSWORD": PASSWORD, **self.env}

    def make_fakes(self):
        return None

    def expire(self):
        """Lets every message in work become visible again, as after the visibility timeout"""
        self.parts.queue.local.transaction(lambda db: db.execute("UPDATE messages SET visible = 0"))

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.fakes = self.make_fakes()
        self.parts = receipts.Parts(self.settings(), place=PLACE, fakes=self.fakes)
        self.app = receipts.create_app(parts=self.parts)
        self.client = self.app.test_client()
        self.worker = receipts.Worker(self.parts, wait=0)

    def new_mandate(self, name="Bäckerei Aebi"):
        answer = self.client.post("/office/mandates", json={"name": name},
                                  headers={**login(), "Accept": "application/json"})
        self.assertEqual(answer.status_code, 201, answer.data)
        opened = self.client.get(answer.get_json()["link"])
        self.assertEqual(opened.status_code, 303)
        return answer.get_json()["mandate"]

    def upload(self, mandate, files, category="receipt"):
        data = {"category": category, "files": [(io.BytesIO(content), name) for name, content in files]}
        return self.client.post(f"/mandate/{mandate}/receipts", data=data, content_type="multipart/form-data",
                                headers={"Accept": "application/json"})

    def receipts(self, mandate):
        answer = self.client.get(f"/mandate/{mandate}/receipts.json")
        self.assertEqual(answer.status_code, 200)
        return answer.get_json()["receipts"]

    def work(self):
        for _ in range(50):
            messages = self.parts.queue.receive(0)
            if not messages:
                return
            for message in messages:
                self.worker.handle(message)


class AwsBase(Base):
    """The receipts with fakes of S3, DynamoDB, SQS and Secrets Manager"""

    def settings(self):
        env = super().settings()
        del env["RECEIPTS_ADMIN_PASSWORD"]
        return {**env, "RECEIPTS_BUCKET": "coe-abc-receipts", "RECEIPTS_TABLE": "coe-abc-receipts",
                "RECEIPTS_QUEUE_URL": FakeSqs.URL, "RECEIPTS_ADMIN_SECRET": "coe-abc-receipts-office"}

    def make_fakes(self):
        return {"s3": FakeS3(), "dynamodb": FakeDynamo(), "sqs": FakeSqs(),
                "secretsmanager": FakeSecrets(json.dumps({"username": "treuhand", "password": PASSWORD}))}

    def expire(self):
        self.fakes["sqs"].expire()


class Flow:
    """The way of a receipt from the upload to the result, for both kinds of backends"""

    def test_a_receipt_is_recorded(self):
        mandate = self.new_mandate()
        answer = self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4711, DAY))])
        self.assertEqual(answer.status_code, 201)
        self.assertEqual(len(answer.get_json()["accepted"]), 1)
        self.assertEqual(self.receipts(mandate)[0]["status"], "received")
        self.assertEqual(self.parts.queue.counts()["visible"], 1)
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual(receipt["status"], "recorded")
        self.assertEqual(receipt["pages"], 1)
        self.assertEqual(receipt["kind"], "pdf")
        self.assertEqual(receipt["attempts"], 1)
        self.assertEqual(receipt["worker"], PLACE["instance"])
        self.assertEqual(receipt["category"], "receipt")
        self.assertEqual(len(receipt["sha256"]), 64)
        self.assertGreaterEqual(receipt["done"], receipt["received"])
        self.assertNotIn("key", receipt)
        self.assertEqual(self.parts.queue.counts()["visible"], 0)
        page = self.client.get(f"/mandate/{mandate}").get_data(as_text=True)
        self.assertIn("quittung.pdf", page)
        self.assertIn("erfasst", page)
        self.assertIn("1 Seite", page)

    def test_the_same_file_twice_is_a_duplicate(self):
        mandate = self.new_mandate()
        receipt = load.receipt_pdf(4712, DAY)
        self.upload(mandate, [("erste.pdf", receipt)])
        self.upload(mandate, [("zweite.pdf", receipt)])
        self.work()
        found = {receipt["name"]: receipt for receipt in self.receipts(mandate)}
        first, second = found["erste.pdf"], found["zweite.pdf"]
        self.assertEqual(first["status"], "recorded")
        self.assertEqual(second["status"], "duplicate")
        self.assertEqual(second["duplicate_of"], first["receipt"])
        self.assertIn("gleiche Datei wie erste.pdf", self.client.get(f"/mandate/{mandate}").get_data(as_text=True))

    def test_the_same_file_of_another_mandate_is_no_duplicate(self):
        receipt = load.receipt_pdf(4713, DAY)
        first, second = self.new_mandate("Garage Fahner"), self.new_mandate("Schreinerei Fahner")
        self.upload(first, [("a.pdf", receipt)])
        self.upload(second, [("a.pdf", receipt)])
        self.work()
        self.assertEqual(self.receipts(first)[0]["status"], "recorded")
        self.assertEqual(self.receipts(second)[0]["status"], "recorded")

    def test_pictures_get_their_size(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("foto.png", load.receipt_png(420, 240)), ("scan.jpg", JPEG)])
        self.work()
        found = {receipt["name"]: receipt for receipt in self.receipts(mandate)}
        self.assertEqual((found["foto.png"]["width"], found["foto.png"]["height"]), (420, 240))
        self.assertEqual((found["scan.jpg"]["width"], found["scan.jpg"]["height"]), (400, 300))
        self.assertEqual(found["scan.jpg"]["kind"], "jpeg")

    def test_the_worker_checks_the_content(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("rechnung.pdf", b"Hello, this is no PDF")])
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["reason"]), ("rejected", "type"))
        self.assertIn("kein PDF, PNG oder JPEG", self.client.get(f"/mandate/{mandate}").get_data(as_text=True))

    def test_a_damaged_pdf_ends_in_the_dead_letters_with_1_0(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("kaputt.pdf", load.damaged_pdf(4714, DAY))])
        for _ in range(3):
            self.work()
            self.expire()
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual(receipt["status"], "failed")
        self.assertEqual(receipt["attempts"], 3)
        self.assertIn("ValueError", receipt["error"])
        counts = self.parts.queue.counts()
        self.assertEqual((counts["visible"], counts["in_flight"], counts["dead_letter"]), (0, 0, 1))

    def test_a_message_twice_changes_nothing(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4715, DAY))])
        message = self.parts.queue.receive(0)[0]
        self.worker.handle(message)
        self.parts.queue.send(json.loads(message.body))
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["attempts"]), ("recorded", 1))
        self.assertEqual(self.parts.queue.counts()["visible"], 0)

    def test_a_stopped_worker_gives_its_message_back(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4716, DAY))])
        receive = self.parts.queue.receive

        def receive_and_stop(wait):
            messages = receive(0)
            self.worker.halt()
            return messages
        self.parts.queue.receive = receive_and_stop
        self.worker.run()
        self.assertEqual(self.parts.queue.counts()["visible"], 1)
        self.assertEqual(self.receipts(mandate)[0]["status"], "received")

    def test_the_office_counts_the_receipts(self):
        mandate = self.new_mandate("Bäckerei Aebi")
        self.new_mandate("Garage Glatthard")
        self.upload(mandate, [("a.pdf", load.receipt_pdf(4717, DAY)), ("b.pdf", load.receipt_pdf(4718, DAY)),
                              ("c.pdf", load.receipt_pdf(4719, DAY))])
        self.work()
        page = self.client.get("/office", headers=login()).get_data(as_text=True)
        self.assertIn("Garage Glatthard", page)
        self.assertIn("Belege: 3", page)
        self.assertIn("erfasst: 3", page)
        self.assertIn("Warteschlange: 0 wartend", page)

    def test_the_receipt_opens(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("Quittung März.pdf", load.receipt_pdf(4720, DAY))])
        receipt = self.receipts(mandate)[0]["receipt"]
        with self.client.get(f"/mandate/{mandate}/receipts/{receipt}") as answer:
            self.assertIn(answer.status_code, (200, 302))
        with self.client.get(f"/office/receipts/{mandate}/{receipt}", headers=login()) as office:
            self.assertEqual(office.status_code, answer.status_code)
        self.assertEqual(self.client.get(f"/mandate/{mandate}/receipts/20260101-000000000-00000000").status_code, 404)

    def test_the_status_names_the_backends(self):
        self.new_mandate()
        answer = self.client.get("/status")
        self.assertEqual(answer.status_code, 200, answer.data)
        body = answer.get_json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["owner"], "abc")
        self.assertEqual(body["version"], "1.0.0")
        self.assertEqual(body["backends"]["queue"]["visible"], 0)
        self.assertIn("dead_letter", body["backends"]["queue"])
        self.assertTrue(body["backends"]["office"]["ok"])


class LocalFlowTest(Flow, Base):
    def test_the_kinds_are_local(self):
        backends = self.client.get("/status").get_json()["backends"]
        self.assertEqual([backends[name]["kind"] for name in ("files", "table", "queue", "office")],
                         ["local", "sqlite", "sqlite", "password"])

    def test_the_receipt_comes_from_the_folder(self):
        mandate = self.new_mandate()
        content = load.receipt_pdf(4721, DAY)
        self.upload(mandate, [("Quittung März.pdf", content)])
        receipt = self.receipts(mandate)[0]["receipt"]
        with self.client.get(f"/mandate/{mandate}/receipts/{receipt}") as answer:
            self.assertEqual(answer.data, content)
            self.assertEqual(answer.mimetype, "application/pdf")
            self.assertIn("filename*=UTF-8''Quittung%20M%C3%A4rz.pdf", answer.headers["Content-Disposition"])


class AwsFlowTest(Flow, AwsBase):
    def test_the_kinds_are_aws(self):
        backends = self.client.get("/status").get_json()["backends"]
        self.assertEqual([backends[name]["kind"] for name in ("files", "table", "queue", "office")],
                         ["s3", "dynamodb", "sqs", "secretsmanager"])

    def test_the_receipt_comes_from_s3_with_a_link(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4722, DAY))])
        receipt = self.receipts(mandate)[0]["receipt"]
        answer = self.client.get(f"/mandate/{mandate}/receipts/{receipt}")
        self.assertEqual(answer.status_code, 302)
        self.assertEqual(answer.location, f"https://coe-abc-receipts.s3.amazonaws.com/receipts/{mandate}/{receipt}.pdf"
                                          "?expires=300")
        stored = self.fakes["s3"].objects[("coe-abc-receipts", f"receipts/{mandate}/{receipt}.pdf")]
        self.assertEqual(stored[1], "application/pdf")

    def test_the_table_holds_numbers_and_texts(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4723, DAY))])
        self.work()
        item = self.fakes["dynamodb"].items[(mandate, "receipt#" + self.receipts(mandate)[0]["receipt"])]
        self.assertEqual(item["attempts"], {"N": "1"})
        self.assertEqual(item["status"], {"S": "recorded"})
        self.assertEqual(item["pages"], {"N": "1"})

    def test_many_receipts_come_in_pages(self):
        mandate = self.new_mandate()
        self.upload(mandate, [(f"{number}.pdf", load.receipt_pdf(number, DAY)) for number in range(5)])
        self.assertEqual(len(self.receipts(mandate)), 5)

    def test_a_new_password_in_the_secret_counts_after_a_minute(self):
        secret = self.fakes["secretsmanager"]
        self.assertEqual(self.client.get("/office", headers=login()).status_code, 200)
        secret.value = "neues-passwort"
        self.assertEqual(self.client.get("/office", headers=login("neues-passwort")).status_code, 401)
        calls = secret.calls
        self.assertEqual(self.client.get("/office", headers=login("noch-ein-versuch")).status_code, 401)
        self.assertEqual(secret.calls, calls)
        self.parts.office.read_at -= 61
        self.assertEqual(self.client.get("/office", headers=login("neues-passwort")).status_code, 200)

    def test_a_secret_with_the_password_alone(self):
        self.fakes["secretsmanager"].value = "nur-das-passwort"
        self.assertEqual(self.client.get("/office", headers=login("nur-das-passwort")).status_code, 200)

    def test_the_status_counts_the_dead_letters(self):
        self.fakes["sqs"].queues[FakeSqs.DEAD].append({"id": 99, "Body": "{}", "visible": 0.0, "receives": 3})
        queue = self.client.get("/status").get_json()["backends"]["queue"]
        self.assertEqual(queue["dead_letter"], 1)


class ReleaseTest(Base):
    env = {"RECEIPTS_RELEASE": "1.1"}

    def test_version_1_1_rejects_a_damaged_pdf(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("kaputt.pdf", load.damaged_pdf(4730, DAY))])
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["reason"], receipt["attempts"]), ("rejected", "damaged", 1))
        self.assertEqual(receipt["version"], "1.1.0")
        self.assertEqual(self.parts.queue.counts()["dead_letter"], 0)
        self.assertIn("Datei beschädigt", self.client.get(f"/mandate/{mandate}").get_data(as_text=True))


class AccessTest(Base):
    def test_the_link_moves_into_a_cookie(self):
        answer = self.client.post("/office/mandates", json={"name": "Bäckerei Aebi"},
                                  headers={**login(), "Accept": "application/json"})
        link = answer.get_json()["link"]
        mandate = answer.get_json()["mandate"]
        self.assertRegex(link, rf"^http://localhost/mandate/{mandate}\?t=[\w-]{{32}}$")
        opened = self.client.get(link)
        self.assertEqual(opened.status_code, 303)
        self.assertEqual(opened.location, f"/mandate/{mandate}")
        cookie = opened.headers["Set-Cookie"]
        self.assertIn(f"Path=/mandate/{mandate}", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertNotIn("Secure", cookie)
        self.assertIn("Bäckerei Aebi", self.client.get(f"/mandate/{mandate}").get_data(as_text=True))

    def test_behind_the_load_balancer_links_and_cookies_use_https(self):
        answer = self.client.post("/office/mandates", json={"name": "Garage Glatthard"},
                                  headers={**login(), "Accept": "application/json", "X-Forwarded-Proto": "https"})
        link = answer.get_json()["link"]
        self.assertTrue(link.startswith("https://localhost/mandate/"))
        opened = self.client.get(link.replace("https://", "http://"), headers={"X-Forwarded-Proto": "https"})
        self.assertIn("Secure", opened.headers["Set-Cookie"])

    def test_the_table_keeps_only_the_hash_of_the_token(self):
        answer = self.client.post("/office/mandates", json={"name": "Bäckerei Aebi"},
                                  headers={**login(), "Accept": "application/json"})
        token = answer.get_json()["link"].rsplit("t=", 1)[1]
        record = self.parts.table.get(receipts.MANDATES, "mandate#" + answer.get_json()["mandate"])
        self.assertEqual(record["token"], receipts.digest(token))
        self.assertNotIn(token, json.dumps(record))

    def test_without_the_token_a_mandate_does_not_exist(self):
        mandate = self.new_mandate()
        other = self.app.test_client()
        self.assertEqual(other.get(f"/mandate/{mandate}").status_code, 404)
        self.assertEqual(other.get(f"/mandate/{mandate}?t=falsch").status_code, 404)
        self.assertEqual(other.get(f"/mandate/{mandate}/receipts.json").status_code, 404)
        self.assertEqual(other.get("/mandate/abc").status_code, 404)
        answer = other.post(f"/mandate/{mandate}/receipts", data={"files": [(io.BytesIO(b"%PDF-"), "a.pdf")]},
                            content_type="multipart/form-data")
        self.assertEqual(answer.status_code, 404)

    def test_the_token_of_one_mandate_does_not_open_another(self):
        first, second = self.new_mandate("Garage Fahner"), self.new_mandate("Schreinerei Fahner")
        token = self.client.get_cookie(f"receipts_{first}", path=f"/mandate/{first}").value
        other = self.app.test_client()
        self.assertEqual(other.get(f"/mandate/{second}?t={token}").status_code, 404)

    def test_a_new_link_replaces_the_old(self):
        answer = self.client.post("/office/mandates", json={"name": "Bäckerei Aebi"},
                                  headers={**login(), "Accept": "application/json"})
        old, mandate = answer.get_json()["link"], answer.get_json()["mandate"]
        renewed = self.client.post(f"/office/mandates/{mandate}/link", headers={**login(), "Accept": "application/json"})
        self.assertEqual(renewed.status_code, 201)
        self.assertEqual(self.app.test_client().get(old).status_code, 404)
        self.assertEqual(self.app.test_client().get(renewed.get_json()["link"]).status_code, 303)

    def test_the_office_needs_the_password(self):
        self.assertEqual(self.client.get("/office").status_code, 401)
        self.assertIn("Basic", self.client.get("/office").headers["WWW-Authenticate"])
        self.assertEqual(self.client.get("/office", headers=login("falsch")).status_code, 401)
        self.assertEqual(self.client.get("/office", headers=login(user="admin")).status_code, 401)
        self.assertEqual(self.client.get("/office", headers=login()).status_code, 200)

    def test_the_office_shows_a_new_link_once(self):
        answer = self.client.post("/office/mandates", data={"name": "Bäckerei Aebi"}, headers=login())
        self.assertEqual(answer.status_code, 201)
        page = answer.get_data(as_text=True)
        self.assertIn("Link für Bäckerei Aebi", page)
        self.assertRegex(page, r"value=\"http://localhost/mandate/[0-9a-f]{10}\?t=")
        self.assertNotIn("?t=", self.client.get("/office", headers=login()).get_data(as_text=True))

    def test_a_mandate_needs_a_name(self):
        self.assertEqual(self.client.post("/office/mandates", data={"name": "  "}, headers=login()).status_code, 400)

    def test_a_form_of_another_website_is_refused(self):
        answer = self.client.post("/office/mandates", data={"name": "Fremd"},
                                  headers={**login(), "Sec-Fetch-Site": "cross-site"})
        self.assertEqual(answer.status_code, 403)

    def test_the_api_refuses_what_is_no_receipt(self):
        mandate = self.new_mandate()
        files = [("notiz.txt", b"text"), ("leer.pdf", b""), ("gross.pdf", b"%PDF-" + b"0" * receipts.MOST_BYTES)]
        answer = self.upload(mandate, files)
        self.assertEqual(answer.status_code, 400)
        reasons = {item["name"]: item["reason"] for item in answer.get_json()["refused"]}
        self.assertEqual(reasons, {"notiz.txt": "type", "leer.pdf": "empty", "gross.pdf": "size"})
        self.assertEqual(self.receipts(mandate), [])

    def test_at_most_ten_files_at_once(self):
        mandate = self.new_mandate()
        answer = self.upload(mandate, [(f"{number}.pdf", load.receipt_pdf(number, DAY)) for number in range(11)])
        self.assertEqual(len(answer.get_json()["accepted"]), 10)
        self.assertEqual(answer.get_json()["refused"], [{"name": "10.pdf", "reason": "count"}])

    def test_the_form_redirects_back_to_the_list(self):
        mandate = self.new_mandate()
        answer = self.client.post(f"/mandate/{mandate}/receipts", content_type="multipart/form-data", data={
            "category": "expenses", "files": [(io.BytesIO(load.receipt_pdf(1, DAY)), "spesen.pdf"),
                                              (io.BytesIO(b"x"), "notiz.txt")]})
        self.assertEqual(answer.status_code, 303)
        page = self.client.get(answer.location).get_data(as_text=True)
        self.assertIn("Eingegangen: 1.", page)
        self.assertIn("Abgewiesen: 1", page)
        self.assertIn("Spesen", page)
        self.assertIn('http-equiv="refresh"', page)

    def test_the_pages_protect_the_links(self):
        mandate = self.new_mandate()
        answer = self.client.get(f"/mandate/{mandate}")
        self.assertEqual(answer.headers["Cache-Control"], "no-store")
        self.assertEqual(answer.headers["Referrer-Policy"], "no-referrer")
        self.assertIn("frame-ancestors 'none'", answer.headers["Content-Security-Policy"])
        self.assertEqual(answer.headers["X-Receipts-Instance"], PLACE["instance"])
        self.assertEqual(answer.headers["X-Receipts-Zone"], PLACE["zone"])
        self.assertEqual(answer.headers["X-Receipts-Version"], "1.0.0")

    def test_health_and_home(self):
        self.assertEqual(self.client.get("/healthz").data, b"ok\n")
        self.assertIn("Den Link zu deinem Mandat", self.client.get("/").get_data(as_text=True))


class ClosedOfficeTest(Base):
    def settings(self):
        env = super().settings()
        del env["RECEIPTS_ADMIN_PASSWORD"]
        return env

    def test_without_a_password_the_office_stays_closed(self):
        self.assertEqual(self.client.get("/office", headers=login()).status_code, 403)
        self.assertEqual(self.client.get("/status").get_json()["backends"]["office"]["kind"], "closed")


class EnglishTest(Base):
    env = {"RECEIPTS_LANG": "en"}

    def test_the_pages_speak_english(self):
        self.assertIn("Receipts for the bookkeeping", self.client.get("/").get_data(as_text=True))
        mandate = self.new_mandate("Bakery Aebi")
        self.upload(mandate, [("receipt.pdf", load.receipt_pdf(1, DAY))])
        self.work()
        page = self.client.get(f"/mandate/{mandate}").get_data(as_text=True)
        self.assertIn("Your receipts", page)
        self.assertIn("recorded", page)


MACHINE = "arn:aws:states:us-east-1:123456789012:stateMachine:coe-abc-receipts"


class TextractTest(AwsBase):
    def settings(self):
        return {**super().settings(), "RECEIPTS_TEXTRACT": "1"}

    def make_fakes(self):
        return {**super().make_fakes(), "textract": FakeTextract()}

    def test_textract_reads_vendor_date_total_and_tax(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4740, DAY))])
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual(json.loads(receipt["expense"]), {"VENDOR_NAME": "Papeterie Aarehof", "TOTAL": "41.40",
                                                          "INVOICE_RECEIPT_DATE": "30.11.2026", "TAX": "3.10"})
        self.assertEqual(self.fakes["textract"].calls, [
            {"S3Object": {"Bucket": "coe-abc-receipts", "Name": f"receipts/{mandate}/{receipt['receipt']}.pdf"}}])
        page = self.client.get(f"/mandate/{mandate}").get_data(as_text=True)
        self.assertIn("Papeterie Aarehof · 30.11.2026 · Total 41.40 · MWST 3.10", page)
        self.assertTrue(self.client.get("/status").get_json()["extensions"]["textract"])

    def test_textract_reads_only_what_the_worker_records(self):
        mandate = self.new_mandate()
        receipt = load.receipt_pdf(4741, DAY)
        self.upload(mandate, [("a.pdf", receipt)])
        self.upload(mandate, [("b.pdf", receipt), ("c.pdf", b"no receipt")])
        self.work()
        self.assertEqual(len(self.fakes["textract"].calls), 1)

    def test_an_unreadable_file_is_recorded_without_fields(self):
        self.fakes["textract"].fail = "UnsupportedDocumentException"
        mandate = self.new_mandate()
        self.upload(mandate, [("foto.png", load.receipt_png())])
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["expense"], receipt["expense_error"]),
                         ("recorded", "{}", "UnsupportedDocumentException"))

    def test_throttling_brings_the_receipt_back(self):
        self.fakes["textract"].fail = "ThrottlingException"
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4742, DAY))])
        self.work()
        self.assertEqual(self.receipts(mandate)[0]["status"], "failed")
        self.assertEqual(self.parts.queue.counts()["in_flight"], 1)


class LocalTextractTest(Base):
    env = {"RECEIPTS_TEXTRACT": "1"}

    def make_fakes(self):
        return {"textract": FakeTextract()}

    def test_without_a_bucket_textract_gets_the_bytes(self):
        mandate = self.new_mandate()
        content = load.receipt_pdf(4743, DAY)
        self.upload(mandate, [("quittung.pdf", content)])
        self.work()
        self.assertEqual(self.fakes["textract"].calls, [{"Bytes": content}])


class StateMachineTest(AwsBase):
    def settings(self):
        return {**super().settings(), "RECEIPTS_STATE_MACHINE": MACHINE}

    def make_fakes(self):
        return {**super().make_fakes(), "stepfunctions": FakeStepFunctions()}

    def test_the_worker_hands_the_checked_receipt_over(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4750, DAY))])
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["pages"], receipt["kind"]), ("processing", 1, "pdf"))
        machine, task = self.fakes["stepfunctions"].executions[receipt["receipt"]]
        self.assertEqual(machine, MACHINE)
        self.assertEqual(task, {"mandate": mandate, "receipt": receipt["receipt"], "checksum": receipt["sha256"],
                                "key": f"receipts/{mandate}/{receipt['receipt']}.pdf", "bucket": "coe-abc-receipts",
                                "textract": False})
        self.assertNotIn((mandate, "hash#" + receipt["sha256"]), self.fakes["dynamodb"].items)
        self.assertEqual(self.parts.queue.counts()["visible"] + self.parts.queue.counts()["in_flight"], 0)

    def test_a_second_message_starts_no_second_execution(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("quittung.pdf", load.receipt_pdf(4751, DAY))])
        message = self.parts.queue.receive(0)[0]
        self.worker.handle(message)
        self.parts.queue.send(json.loads(message.body))
        self.work()
        self.assertEqual(len(self.fakes["stepfunctions"].executions), 1)
        self.assertEqual(self.parts.queue.counts()["visible"] + self.parts.queue.counts()["in_flight"], 0)

    def test_a_rejected_receipt_never_reaches_the_state_machine(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("rechnung.pdf", b"no receipt")])
        self.work()
        self.assertEqual(self.receipts(mandate)[0]["status"], "rejected")
        self.assertEqual(self.fakes["stepfunctions"].executions, {})


class DirectUploadTest(AwsBase):
    def settings(self):
        return {**super().settings(), "RECEIPTS_DIRECT_UPLOAD": "1"}

    def sign(self, mandate, name="quittung.pdf", size=1000):
        return self.client.post(f"/mandate/{mandate}/uploads", json={"name": name, "size": size, "category": "expenses"},
                                headers={"Accept": "application/json"})

    def event(self, key, at="2026-12-12T11:14:35.534Z"):
        body = {"Records": [{"eventName": "ObjectCreated:Post", "eventTime": at,
                             "s3": {"bucket": {"name": "coe-abc-receipts"}, "object": {"key": key, "size": 1000}}}]}
        self.fakes["sqs"].send_message(QueueUrl=FakeSqs.URL, MessageBody=json.dumps(body))

    def test_the_browser_gets_a_form_for_s3(self):
        mandate = self.new_mandate()
        answer = self.sign(mandate)
        self.assertEqual(answer.status_code, 201)
        signed = answer.get_json()
        self.assertEqual(signed["url"], "https://coe-abc-receipts.s3.amazonaws.com/")
        key, fields, conditions, expires = self.fakes["s3"].signed
        self.assertEqual(key, f"receipts/{mandate}/{signed['receipt']}.pdf")
        self.assertEqual(signed["fields"]["key"], key)
        self.assertEqual(fields, {"Content-Type": "application/pdf"})
        self.assertIn(["content-length-range", 1, receipts.MOST_BYTES], conditions)
        self.assertEqual(expires, 300)
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["category"]), ("uploading", "expenses"))
        self.assertEqual(self.parts.queue.counts()["visible"], 0)
        self.assertIn("wird hochgeladen", self.client.get(f"/mandate/{mandate}").get_data(as_text=True))

    def test_a_file_that_never_came_shows_as_missing(self):
        mandate = self.new_mandate()
        signed = self.sign(mandate).get_json()
        self.assertIn('http-equiv="refresh"', self.client.get(f"/mandate/{mandate}").get_data(as_text=True))
        late = receipts.stamp(receipts.now() - datetime.timedelta(minutes=11))
        self.parts.table.update(mandate, "receipt#" + signed["receipt"], {"received": late})
        page = self.client.get(f"/mandate/{mandate}").get_data(as_text=True)
        self.assertIn("nicht angekommen", page)
        self.assertIn("bitte nochmals einreichen", page)
        self.assertNotIn('http-equiv="refresh"', page)

    def test_only_receipts_get_a_form(self):
        mandate = self.new_mandate()
        self.assertEqual(self.sign(mandate, "notiz.txt").get_json()["reason"], "type")
        self.assertEqual(self.sign(mandate, size=receipts.MOST_BYTES + 1).get_json()["reason"], "size")
        self.assertEqual(self.sign(mandate, size=0).get_json()["reason"], "empty")
        other = self.app.test_client().post(f"/mandate/{mandate}/uploads", json={"name": "a.pdf", "size": 5})
        self.assertEqual(other.status_code, 404)

    def test_the_event_of_s3_brings_the_receipt_to_the_worker(self):
        mandate = self.new_mandate()
        signed = self.sign(mandate).get_json()
        key = f"receipts/{mandate}/{signed['receipt']}.pdf"
        self.fakes["s3"].objects[("coe-abc-receipts", key)] = (load.receipt_pdf(4760, DAY), "application/pdf")
        self.fakes["sqs"].send_message(QueueUrl=FakeSqs.URL, MessageBody=json.dumps({"Event": "s3:TestEvent"}))
        self.event(key)
        self.work()
        receipt = self.receipts(mandate)[0]
        self.assertEqual((receipt["status"], receipt["received"]), ("recorded", "2026-12-12T11:14:35.534Z"))
        self.assertEqual(self.parts.queue.counts()["visible"] + self.parts.queue.counts()["in_flight"], 0)

    def test_files_through_the_api_wait_for_the_event(self):
        mandate = self.new_mandate()
        self.upload(mandate, [("a.pdf", load.receipt_pdf(4761, DAY))])
        self.assertEqual(self.parts.queue.counts()["visible"], 0)
        receipt = self.receipts(mandate)[0]
        self.event(f"receipts/{mandate}/{receipt['receipt']}.pdf")
        self.work()
        done = self.receipts(mandate)[0]
        self.assertEqual((done["status"], done["received"]), ("recorded", receipt["received"]))

    def test_events_of_other_files_are_dropped(self):
        self.event("receipts/notiz.txt")
        self.work()
        self.assertEqual(self.parts.queue.counts()["visible"] + self.parts.queue.counts()["in_flight"], 0)

    def test_the_page_may_send_files_to_the_bucket(self):
        mandate = self.new_mandate()
        answer = self.client.get(f"/mandate/{mandate}")
        self.assertIn("connect-src 'self' https://coe-abc-receipts.s3.amazonaws.com "
                      "https://coe-abc-receipts.s3.us-east-1.amazonaws.com;", answer.headers["Content-Security-Policy"])
        page = answer.get_data(as_text=True)
        self.assertIn(f'data-direct="/mandate/{mandate}/uploads"', page)
        self.assertIn('src="/static/upload.js"', page)
        with self.client.get("/static/upload.js") as script:
            self.assertEqual(script.status_code, 200)
            self.assertIn(b"form[data-direct]", script.data)
        self.assertTrue(self.client.get("/status").get_json()["extensions"]["direct_upload"])


class LocalDirectUploadTest(Base):
    env = {"RECEIPTS_DIRECT_UPLOAD": "1"}

    def test_without_a_bucket_the_files_go_through_the_api(self):
        mandate = self.new_mandate()
        self.assertNotIn("data-direct", self.client.get(f"/mandate/{mandate}").get_data(as_text=True))
        self.assertEqual(self.client.post(f"/mandate/{mandate}/uploads", json={"name": "a.pdf", "size": 5}).status_code, 404)
        self.upload(mandate, [("a.pdf", load.receipt_pdf(4762, DAY))])
        self.assertEqual(self.parts.queue.counts()["visible"], 1)


class ExamineTest(unittest.TestCase):
    def test_the_generated_receipts_pass(self):
        self.assertEqual(receipts.examine(load.receipt_pdf(1, DAY), careful=False), {"kind": "pdf", "pages": 1})
        self.assertEqual(receipts.examine(load.receipt_pdf(2, DAY), careful=True), {"kind": "pdf", "pages": 1})
        self.assertEqual(receipts.examine(load.receipt_png(100, 50), careful=True),
                         {"kind": "png", "width": 100, "height": 50})
        self.assertEqual(receipts.examine(JPEG, careful=False), {"kind": "jpeg", "width": 400, "height": 300})

    def test_a_damaged_pdf_breaks_1_0_and_is_rejected_by_1_1(self):
        damaged = load.damaged_pdf(3, DAY)
        with self.assertRaises(ValueError):
            receipts.examine(damaged, careful=False)
        with self.assertRaises(receipts.Rejected) as caught:
            receipts.examine(damaged, careful=True)
        self.assertEqual(caught.exception.reason, "damaged")

    def test_damaged_pictures_are_rejected(self):
        for data in (load.receipt_png()[:20], JPEG[:20]):
            with self.assertRaises(receipts.Rejected):
                receipts.examine(data, careful=False)

    def test_wrong_and_large_files_are_rejected(self):
        for data, reason in ((b"", "empty"), (b"GIF89a", "type"), (b"%PDF-" + b"0" * receipts.MOST_BYTES, "size")):
            with self.assertRaises(receipts.Rejected) as caught:
                receipts.examine(data, careful=True)
            self.assertEqual(caught.exception.reason, reason)

    def test_every_generated_receipt_is_a_file_of_its_own(self):
        self.assertNotEqual(load.receipt_png(), load.receipt_png())
        self.assertNotEqual(load.receipt_pdf(1, DAY), load.receipt_pdf(2, DAY))
        self.assertIn(b"Testbeleg, keine echte Rechnung", load.receipt_pdf(1, DAY))

    def test_times_are_shown_as_in_bern(self):
        utc = datetime.timezone.utc
        for moment, hour in ((datetime.datetime(2026, 12, 12, 10, 0, tzinfo=utc), 11),
                             (datetime.datetime(2026, 7, 1, 10, 0, tzinfo=utc), 12),
                             (datetime.datetime(2026, 3, 29, 0, 59, tzinfo=utc), 1),
                             (datetime.datetime(2026, 3, 29, 1, 0, tzinfo=utc), 3),
                             (datetime.datetime(2026, 10, 25, 0, 59, tzinfo=utc), 2),
                             (datetime.datetime(2026, 10, 25, 1, 0, tzinfo=utc), 2)):
            self.assertEqual(receipts.bern_time(moment).hour, hour, moment)

    def test_names_lose_folders_and_control_characters(self):
        self.assertEqual(receipts.clean_name("C:\\Belege\\quittung\x07.pdf"), "quittung.pdf")
        self.assertEqual(receipts.clean_name("../../etc/passwd"), "passwd")
        self.assertEqual(len(receipts.clean_name("a" * 300)), 120)

    def test_the_load_generator_measures_like_the_api_writes(self):
        moment = receipts.stamp()
        self.assertEqual(load.parse(moment), receipts.parse_stamp(moment))
        self.assertEqual(load.quantile([3, 1, 2, 4], 0.5), 3)
        self.assertEqual(load.span(75), "1 min 15 s")


if __name__ == "__main__":
    unittest.main()
