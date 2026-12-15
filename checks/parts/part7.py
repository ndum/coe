"""Check part7 for assignment 7: logs and audit, a customer managed key, backup and restore, and the end after the teardown"""
import datetime
import json

from checklib import cost_drivers, has_tags
from parts.part3 import ACCESS, answer_or
from parts.part5 import PROVIDER_AGENT, local, managed
from parts.part6 import state_of

# The log groups of the portal and the functions keep their events at most this many days
RETENTION = 30
# Two lines in the format of the access log of the portal, the filter has to count only the first
ERROR_LINE = '198.51.100.7 10.0.1.12 "POST /files HTTP/1.1" 500 265 31ms'
OK_LINE = '198.51.100.7 10.0.1.12 "GET /status HTTP/1.1" 200 412 12ms'
# Errors and alarms count if they happened within this many hours
HOURS = 24
# The newest uploads that the check opens to find one encrypted with the customer managed key
NEWEST = 20
# Cost Explorer charges every request, the check asks once for this many days
COST_DAYS = 30
# Listing stops after this many objects, a bucket of the course holds far fewer
MAX_OBJECTS = 5000
# After the teardown the check opens this many of the newest files to find any that still need the key
FINAL_FILES = 100


def run(ctx):
    identity = ctx.client("sts").get_caller_identity()
    arn = identity["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    code, account = ctx.code, identity["Account"]
    state = state_of(ctx, f"coe-{code}-tfstate-{account}")
    if ctx.final:
        final(ctx, state, account)
        return
    wanted = {"course": "coe", "owner": code, "part": "7"}
    tags_in_state(ctx, managed(state), wanted)
    retention(ctx, [f"/ecs/coe-{code}-portal", f"/aws/lambda/coe-{code}-files", f"/aws/lambda/coe-{code}-stats"])
    filter_name = error_alarm(ctx, f"/ecs/coe-{code}-portal", f"coe-{code}-errors") or f"coe-{code}-server-errors"
    alias = f"alias/coe-{code}"
    key = own_key(ctx, alias, wanted)
    names = key_names(key, alias, account)
    trail(ctx, f"coe-{code}-trail", f"coe-{code}-trail-{account}", account, names)
    files_encrypted(ctx, f"coe-{code}-files-{account}", names, f"coe-{code}-events", f"coe-{code}-files")
    table_backups(ctx, f"coe-{code}-events", f"coe-{code}", account)
    restored(ctx, f"coe-{code}-events-restored", f"coe-{code}-events")
    costs(ctx, counts=False)
    from_code(ctx, f"coe-{code}-trail", key, filter_name)


def key_names(key, alias, account):
    """The ways in which a bucket or a trail may name the customer managed key"""
    if not key:
        return set()
    return {key["Arn"], key["KeyId"], alias, f"arn:aws:kms:us-east-1:{account}:{alias}"}


def tags_in_state(ctx, resources, wanted):
    tagged = [(address, attributes.get("tags_all") or {}) for address, _, attributes in resources
              if "tags_all" in attributes]
    missing = [address for address, tags in tagged if any(tags.get(key) != value for key, value in wanted.items())]
    ctx.check(tagged and not missing,
              f"Alle {len(tagged)} Ressourcen mit Tags im State tragen course=coe, owner und part=7",
              f"All {len(tagged)} resources with tags in the state have course=coe, owner and part=7",
              "Ohne die Tags: " + (", ".join(missing[:6]) or "keine Ressourcen im State") +
              ". Setze part = \"7\" in den default_tags des Providers (Kapitel 7.1).",
              "Without the tags: " + (", ".join(missing[:6]) or "no resources in the state") +
              ". Set part = \"7\" in the default_tags of the provider (chapter 7.1).")


def retention(ctx, names):
    logs = ctx.client("logs")
    days = {}
    for name in names:
        groups = answer_or({"logGroups": []}, logs.describe_log_groups, logGroupNamePrefix=name)["logGroups"]
        group = next((item for item in groups if item["logGroupName"] == name), None)
        days[name] = group.get("retentionInDays") if group else None
    shown_de = ", ".join(f"{name} {value if value else 'ohne Ende'}" for name, value in days.items())
    shown_en = ", ".join(f"{name} {value if value else 'forever'}" for name, value in days.items())
    ctx.check(all(value and value <= RETENTION for value in days.values()),
              f"Die Log-Gruppen von Portal und Funktionen löschen ihre Ereignisse nach höchstens {RETENTION} Tagen",
              f"The log groups of the portal and the functions delete their events after {RETENTION} days at most",
              f"Aufbewahrung in Tagen: {shown_de}. Setze retention_in_days (Kapitel 7.1).",
              f"Retention in days: {shown_en}. Set retention_in_days (chapter 7.1).")


def error_alarm(ctx, group, name):
    """Tests the metric filters of the portal with two lines, follows the alarm on the counting one
    and returns the name of that filter"""
    logs = ctx.client("logs")
    filters = answer_or({"metricFilters": []}, logs.describe_metric_filters, logGroupName=group)["metricFilters"]
    counting = None
    for item in filters:
        matches = answer_or({"matches": []}, logs.test_metric_filter, filterPattern=item["filterPattern"],
                            logEventMessages=[ERROR_LINE, OK_LINE])["matches"]
        if [match.get("eventMessage") for match in matches] == [ERROR_LINE]:
            counting = item
            break
    if not ctx.check(counting, f"Ein Metrikfilter auf {group} zählt die Antworten mit Status 5xx",
                     f"A metric filter on {group} counts the answers with a status 5xx",
                     f"{len(filters)} Filter gefunden, keiner zählt nur die Zeile mit 500. Lege aws_cloudwatch_log_metric_filter "
                     "mit einem Muster für Status 5* an (Kapitel 7.1).",
                     f"{len(filters)} filters found, none counts only the line with 500. Create aws_cloudwatch_log_metric_filter "
                     "with a pattern for status 5* (chapter 7.1)."):
        return None
    transformation = counting["metricTransformations"][0]
    namespace, metric = transformation["metricNamespace"], transformation["metricName"]
    cloudwatch = ctx.client("cloudwatch")
    alarms = answer_or({"MetricAlarms": []}, cloudwatch.describe_alarms, AlarmNames=[name])["MetricAlarms"]
    alarm = alarms[0] if alarms else {}
    topics = [arn for arn in alarm.get("AlarmActions", []) if ":sns:" in arn]
    ctx.check(alarm.get("Namespace") == namespace and alarm.get("MetricName") == metric and topics,
              f"Der Alarm {name} überwacht {namespace}/{metric} und meldet sich bei einem Topic",
              f"The alarm {name} watches {namespace}/{metric} and reports to a topic",
              f"Gefunden: {alarm.get('Namespace', '-')}/{alarm.get('MetricName', '-')}, Topics {len(topics)} (Kapitel 7.1).",
              f"Found: {alarm.get('Namespace', '-')}/{alarm.get('MetricName', '-')}, topics {len(topics)} (chapter 7.1).")
    end = datetime.datetime.now(datetime.timezone.utc)
    start = end - datetime.timedelta(hours=HOURS)
    points = answer_or({"Datapoints": []}, cloudwatch.get_metric_statistics, Namespace=namespace, MetricName=metric,
                       StartTime=start, EndTime=end, Period=3600, Statistics=["Sum"])["Datapoints"]
    errors = int(sum(point.get("Sum", 0) for point in points))
    ctx.check(errors > 0, f"Der Filter zählte in den letzten {HOURS} Stunden {errors} Serverfehler",
              f"The filter counted {errors} server errors in the last {HOURS} hours",
              "Schalte den Schlüssel ab und lade eine Datei über das Portal hoch (Kapitel 7.2).",
              "Disable the key and upload a file through the portal (chapter 7.2).")
    if not alarm:
        return counting["filterName"]
    history = answer_or({"AlarmHistoryItems": []}, cloudwatch.describe_alarm_history, AlarmName=name,
                        HistoryItemType="StateUpdate", StartDate=start, EndDate=end, MaxRecords=100)["AlarmHistoryItems"]
    fired = []
    for item in history:
        try:
            data = json.loads(item.get("HistoryData", "{}"))
        except ValueError:
            continue
        if data.get("newState", {}).get("stateValue") == "ALARM":
            fired.append(item["Timestamp"])
    ctx.check(fired, f"Der Alarm {name} ging in den letzten {HOURS} Stunden {len(fired)} Mal los",
              f"The alarm {name} went off {len(fired)} times in the last {HOURS} hours",
              "Ein Fehler pro Minute löst ihn aus. CloudWatch braucht nach dem Fehler zwei bis drei Minuten (Kapitel 7.2).",
              "One error per minute sets it off. CloudWatch needs two to three minutes after the error (chapter 7.2).")
    mails = 0
    for topic in topics:
        subscriptions = answer_or({"Subscriptions": []}, ctx.client("sns").list_subscriptions_by_topic,
                                  TopicArn=topic)["Subscriptions"]
        mails += len([item for item in subscriptions if item.get("Protocol") in ("email", "email-json")
                      and item.get("SubscriptionArn", "").startswith("arn:")])
    ctx.note(f"Bestätigte Mail-Adressen am Topic des Alarms: {mails}",
             f"Confirmed e-mail addresses on the topic of the alarm: {mails}")
    return counting["filterName"]


def own_key(ctx, alias, wanted):
    """Returns the metadata of the customer managed key or None"""
    kms = ctx.client("kms")
    found = answer_or({}, kms.describe_key, KeyId=alias).get("KeyMetadata")
    state = found.get("KeyState", "-") if found else "-"
    if not ctx.check(found and found.get("KeyManager") == "CUSTOMER" and state == "Enabled",
                     f"Der eigene Schlüssel {alias} ist aktiv", f"Your key {alias} is enabled",
                     f"Zustand: {state}. Lege ihn mit aws kms create-key und dem Alias an oder schalte ihn wieder ein (Kapitel 7.2).",
                     f"State: {state}. Create it with aws kms create-key and the alias or enable it again (chapter 7.2)."):
        return found
    rotation = answer_or({}, kms.get_key_rotation_status, KeyId=found["KeyId"])
    tags = {item["TagKey"]: item["TagValue"] for item in
            answer_or({"Tags": []}, kms.list_resource_tags, KeyId=found["KeyId"])["Tags"]}
    ctx.check(rotation.get("KeyRotationEnabled") and all(tags.get(key) == value for key, value in wanted.items()),
              "Der Schlüssel wechselt sein Material automatisch und trägt course=coe, owner und part=7",
              "The key rotates its material automatically and has course=coe, owner and part=7",
              f"Rotation: {bool(rotation.get('KeyRotationEnabled'))}, Tags: {tags} (Kapitel 7.2).",
              f"Rotation: {bool(rotation.get('KeyRotationEnabled'))}, tags: {tags} (chapter 7.2).")
    if rotation.get("NextRotationDate"):
        ctx.note(f"Rotation alle {rotation.get('RotationPeriodInDays', '-')} Tage, nächste am {local(rotation['NextRotationDate'])}",
                 f"Rotation every {rotation.get('RotationPeriodInDays', '-')} days, next on {local(rotation['NextRotationDate'])}")
    return found


def trail(ctx, name, bucket, account, names):
    cloudtrail = ctx.client("cloudtrail")
    trails = answer_or({"trailList": []}, cloudtrail.describe_trails, trailNameList=[name])["trailList"]
    item = trails[0] if trails else {}
    status = answer_or({}, cloudtrail.get_trail_status, Name=name) if item else {}
    if not ctx.check(item and status.get("IsLogging"), f"Der Trail {name} zeichnet auf", f"The trail {name} is logging",
                     "Lege aws_cloudtrail an (Kapitel 7.1).", "Create aws_cloudtrail (chapter 7.1)."):
        return
    ctx.check(item.get("IsMultiRegionTrail") and item.get("LogFileValidationEnabled") and item.get("S3BucketName") == bucket
              and item.get("KmsKeyId") in names,
              f"Der Trail gilt für beide Regionen, prüft seine Dateien und schreibt mit dem eigenen Schlüssel in {bucket}",
              f"The trail covers both regions, validates its files and writes into {bucket} with your key",
              f"Beide Regionen: {bool(item.get('IsMultiRegionTrail'))}, Prüfung: {bool(item.get('LogFileValidationEnabled'))}, "
              f"Bucket: {item.get('S3BucketName', '-')}, Schlüssel: {item.get('KmsKeyId', 'keiner')} (Kapitel 7.1).",
              f"Both regions: {bool(item.get('IsMultiRegionTrail'))}, validation: {bool(item.get('LogFileValidationEnabled'))}, "
              f"bucket: {item.get('S3BucketName', '-')}, key: {item.get('KmsKeyId', 'none')} (chapter 7.1).")
    s3 = ctx.client("s3")
    files = answer_or({"KeyCount": 0}, s3.list_objects_v2, Bucket=bucket, Prefix=f"AWSLogs/{account}/CloudTrail/", MaxKeys=1)
    last = status.get("LatestDeliveryTime")
    error = status.get("LatestDeliveryError", "")
    ctx.check(files.get("KeyCount", 0) and not error,
              f"Im Bucket liegen Dateien des Trails, die letzte kam {local(last) if last else '-'}",
              f"The bucket holds files of the trail, the last one arrived {local(last) if last else '-'}",
              f"CloudTrail liefert im Mittel nach fünf Minuten. Fehler: {error or 'keiner'} (Kapitel 7.1).",
              f"CloudTrail delivers after five minutes on average. Error: {error or 'none'} (chapter 7.1).")
    block = answer_or({}, s3.get_public_access_block, Bucket=bucket).get("PublicAccessBlockConfiguration", {})
    tags = answer_or({"TagSet": []}, s3.get_bucket_tagging, Bucket=bucket)["TagSet"]
    ctx.check(all(block.get(setting) for setting in ACCESS) and has_tags({"Tags": tags}, {"course": "coe", "owner": ctx.code}),
              f"Der Bucket {bucket} sperrt öffentlichen Zugriff und trägt course=coe und owner",
              f"The bucket {bucket} blocks public access and has course=coe and owner",
              "Lege ihn wie in Kapitel 7.1 mit der CLI an und setze die Tags.",
              "Create it with the CLI as in chapter 7.1 and set the tags.")


def files_encrypted(ctx, bucket, names, table, function_name):
    s3 = ctx.client("s3")
    rules = answer_or({}, s3.get_bucket_encryption, Bucket=bucket).get(
        "ServerSideEncryptionConfiguration", {}).get("Rules", [])
    rule = rules[0] if rules else {}
    default = rule.get("ApplyServerSideEncryptionByDefault", {})
    ctx.check(default.get("SSEAlgorithm") == "aws:kms" and default.get("KMSMasterKeyID") in names
              and rule.get("BucketKeyEnabled"),
              f"Der Bucket {bucket} verschlüsselt neue Dateien mit dem eigenen Schlüssel und einem Bucket Key",
              f"The bucket {bucket} encrypts new files with your key and a bucket key",
              f"Verfahren: {default.get('SSEAlgorithm', '-')}, Schlüssel: {default.get('KMSMasterKeyID', '-')}, "
              f"Bucket Key: {bool(rule.get('BucketKeyEnabled'))} (Kapitel 7.2).",
              f"Algorithm: {default.get('SSEAlgorithm', '-')}, key: {default.get('KMSMasterKeyID', '-')}, "
              f"bucket key: {bool(rule.get('BucketKeyEnabled'))} (chapter 7.2).")
    objects = []
    try:
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="uploads/"):
            objects += page.get("Contents", [])
            if len(objects) >= MAX_OBJECTS:
                break
    except Exception:  # a missing bucket has no files, the line below says what to do
        objects = []
    objects.sort(key=lambda item: item["LastModified"], reverse=True)
    newest = None
    for item in objects[:NEWEST]:
        head = answer_or({}, s3.head_object, Bucket=bucket, Key=item["Key"])
        if head.get("ServerSideEncryption") == "aws:kms" and head.get("SSEKMSKeyId") in names:
            newest = item
            break
    name = newest["Key"].split("/", 1)[-1] if newest else ""
    if not ctx.check(newest, f"{f'Die Datei {name}' if name else 'Eine Datei'} unter uploads/ ist mit dem eigenen Schlüssel verschlüsselt",
                     f"{f'The file {name}' if name else 'A file'} under uploads/ is encrypted with your key",
                     "Lade nach dem Wechsel der Verschlüsselung eine Datei über das Portal hoch (Kapitel 7.2).",
                     "Upload a file through the portal after the change of the encryption (chapter 7.2)."):
        return
    dynamodb = ctx.client("dynamodb")
    found = False
    day = newest["LastModified"].date()
    for offset in (0, 1):
        query = {"TableName": table, "KeyConditionExpression": "#d = :d",
                 "FilterExpression": "#t = :t AND begins_with(#x, :x)",
                 "ExpressionAttributeNames": {"#d": "day", "#t": "type", "#x": "detail"},
                 "ExpressionAttributeValues": {":d": {"S": (day + datetime.timedelta(days=offset)).isoformat()},
                                               ":t": {"S": "file"}, ":x": {"S": f"{name} sha256 "}}}
        if answer_or({"Items": []}, dynamodb.query, **query)["Items"]:
            found = True
            break
    ctx.check(found, f"Die Funktion {function_name} las die verschlüsselte Datei und hielt ihre Prüfsumme fest",
              f"The function {function_name} read the encrypted file and recorded its checksum",
              "Lies das Log der Funktion. Ohne Recht auf den Schlüssel scheitert GetObject (Kapitel 7.2).",
              "Read the log of the function. Without the right to use the key, GetObject fails (chapter 7.2).")


def table_backups(ctx, table, name, account):
    dynamodb = ctx.client("dynamodb")
    pitr = answer_or({}, dynamodb.describe_continuous_backups, TableName=table).get(
        "ContinuousBackupsDescription", {}).get("PointInTimeRecoveryDescription", {})
    if ctx.check(pitr.get("PointInTimeRecoveryStatus") == "ENABLED",
                 f"Die Tabelle {table} lässt sich auf jede Sekunde der letzten {pitr.get('RecoveryPeriodInDays', 35)} Tage zurücksetzen",
                 f"The table {table} can be restored to any second of the last {pitr.get('RecoveryPeriodInDays', 35)} days",
                 "Ergänze point_in_time_recovery in der Tabelle (Kapitel 7.3).",
                 "Add point_in_time_recovery to the table (chapter 7.3).") and pitr.get("LatestRestorableDateTime"):
        ctx.note(f"Wiederherstellbar von {local(pitr['EarliestRestorableDateTime'])} bis {local(pitr['LatestRestorableDateTime'])}",
                 f"Restorable from {local(pitr['EarliestRestorableDateTime'])} to {local(pitr['LatestRestorableDateTime'])}")
    backup = ctx.client("backup")
    table_arn = f"arn:aws:dynamodb:us-east-1:{account}:table/{table}"
    vaults = answer_or({"BackupVaultList": []}, backup.list_backup_vaults)["BackupVaultList"]
    vault = next((item for item in vaults if item["BackupVaultName"] == name), None)
    plans = answer_or({"BackupPlansList": []}, backup.list_backup_plans)["BackupPlansList"]
    plan = next((item for item in plans if item["BackupPlanName"] == name), None)
    daily = covered = False
    if plan:
        detail = answer_or({}, backup.get_backup_plan, BackupPlanId=plan["BackupPlanId"]).get("BackupPlan", {})
        daily = any(rule.get("TargetBackupVaultName") == name and rule.get("ScheduleExpression", "").startswith("cron(")
                    for rule in detail.get("Rules", []))
        selections = answer_or({"BackupSelectionsList": []}, backup.list_backup_selections,
                               BackupPlanId=plan["BackupPlanId"])["BackupSelectionsList"]
        for selection in selections:
            body = answer_or({}, backup.get_backup_selection, BackupPlanId=plan["BackupPlanId"],
                             SelectionId=selection["SelectionId"]).get("BackupSelection", {})
            resources = body.get("Resources", [])
            if table_arn in resources or "*" in resources or body.get("ListOfTags"):
                covered = True
    ctx.check(vault and daily and covered, f"Der Plan {name} sichert die Tabelle täglich in den Tresor {name}",
              f"The plan {name} backs up the table daily into the vault {name}",
              f"Tresor: {bool(vault)}, Plan mit täglicher Regel: {daily}, Tabelle in der Auswahl: {covered} (Kapitel 7.3).",
              f"Vault: {bool(vault)}, plan with a daily rule: {daily}, table in the selection: {covered} (chapter 7.3).")
    points = answer_or({"RecoveryPoints": []}, backup.list_recovery_points_by_backup_vault, BackupVaultName=name,
                       ByResourceArn=table_arn)["RecoveryPoints"] if vault else []
    # AWS Backup names a finished point COMPLETED, for some kinds of resources AVAILABLE
    done = sorted((item for item in points if item.get("Status") in ("COMPLETED", "AVAILABLE")),
                  key=lambda item: item["CreationDate"], reverse=True)
    ctx.check(done, f"Im Tresor liegt ein fertiger Wiederherstellungspunkt der Tabelle{' vom ' + local(done[0]['CreationDate']) if done else ''}",
              f"The vault holds a completed recovery point of the table{' from ' + local(done[0]['CreationDate']) if done else ''}",
              "Starte eine Sicherung auf Abruf mit aws backup start-backup-job (Kapitel 7.3).",
              "Start a backup on demand with aws backup start-backup-job (chapter 7.3).")


def count_items(dynamodb, table):
    count, arguments = 0, {"TableName": table, "Select": "COUNT"}
    while True:
        answer = answer_or({}, dynamodb.scan, **arguments)
        count += answer.get("Count", 0)
        if "LastEvaluatedKey" not in answer:
            return count
        arguments["ExclusiveStartKey"] = answer["LastEvaluatedKey"]


def restored(ctx, name, source):
    dynamodb = ctx.client("dynamodb")
    table = answer_or({}, dynamodb.describe_table, TableName=name).get("Table")
    tags = answer_or({"Tags": []}, dynamodb.list_tags_of_resource, ResourceArn=table["TableArn"]) if table else {"Tags": []}
    if not ctx.check(table and table.get("TableStatus") == "ACTIVE" and has_tags(tags, {"course": "coe", "owner": ctx.code}),
                     f"Die Tabelle {name} ist wiederhergestellt und trägt course=coe und owner",
                     f"The table {name} is restored and has course=coe and owner",
                     f"Zustand: {table.get('TableStatus', 'fehlt') if table else 'fehlt'}. Stelle sie mit "
                     "aws dynamodb restore-table-to-point-in-time her und setze die Tags mit aws dynamodb tag-resource (Kapitel 7.3).",
                     f"State: {table.get('TableStatus', 'missing') if table else 'missing'}. Restore it with "
                     "aws dynamodb restore-table-to-point-in-time and set the tags with aws dynamodb tag-resource (chapter 7.3)."):
        return
    summary = table.get("RestoreSummary") or {}
    origin = summary.get("SourceTableArn", "").rsplit("/", 1)[-1]
    moment = local(summary["RestoreDateTime"]) if summary.get("RestoreDateTime") else ""
    if not origin:
        # DescribeTable drops the summary a few minutes after the restore, the event history keeps the request
        events = answer_or({"Events": []}, ctx.client("cloudtrail").lookup_events, MaxResults=50,
                           LookupAttributes=[{"AttributeKey": "EventName",
                                              "AttributeValue": "RestoreTableToPointInTime"}])["Events"]
        for detail in (json.loads(item.get("CloudTrailEvent", "{}")) for item in events):
            request = detail.get("requestParameters") or {}
            if request.get("targetTableName") == name:
                origin = request.get("sourceTableName") or str(request.get("sourceTableArn", "")).rsplit("/", 1)[-1]
                try:
                    moment = local(datetime.datetime.strptime(str(request.get("restoreDateTime")), "%Y-%m-%dT%H:%M:%SZ")
                                   .replace(tzinfo=datetime.timezone.utc))
                except ValueError:
                    moment = ""
                break
    items, original = count_items(dynamodb, name), count_items(dynamodb, source)
    ctx.check(origin == source and items > 0,
              f"Sie stammt aus {source} und enthält {items} Einträge, das Original heute {original}",
              f"It comes from {source} and holds {items} items, the original {original} today",
              f"Quelle: {origin or 'keine gefunden'}, Einträge: {items}. Die Anfrage steht erst nach einigen Minuten "
              "im Ereignisverlauf von CloudTrail (Kapitel 7.3).",
              f"Source: {origin or 'none found'}, items: {items}. The request shows up in the CloudTrail event history "
              "only after a few minutes (chapter 7.3).")
    if moment:
        ctx.note(f"Stand vom {moment}, angelegt am {local(table['CreationDateTime'])}",
                 f"State of {moment}, created on {local(table['CreationDateTime'])}")


def costs(ctx, counts=True):
    """Reads the costs of the last days by service, one request, which Cost Explorer bills.
    The check project counts the answer. Assignment 7 only notes it, because chapter 7.4 opens the project"""
    end = datetime.datetime.now(datetime.timezone.utc).date()
    start = end - datetime.timedelta(days=COST_DAYS)
    # The lab books a credit against every usage, so without the filter every amount nets out to zero
    answer = answer_or(None, ctx.client("ce").get_cost_and_usage,
                       TimePeriod={"Start": start.isoformat(), "End": end.isoformat()}, Granularity="MONTHLY",
                       Metrics=["UnblendedCost"], GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
                       Filter={"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Usage"]}})
    hint_de = "Öffne Cost Explorer einmal in der Konsole und versuche es später wieder (Kapitel 7.4)."
    hint_en = "Open Cost Explorer once in the console and try again later (chapter 7.4)."
    if counts:
        if not ctx.check(answer, f"Cost Explorer liefert die Kosten der letzten {COST_DAYS} Tage",
                         f"Cost Explorer returns the costs of the last {COST_DAYS} days", hint_de, hint_en):
            return
    elif not answer:
        ctx.note(f"Cost Explorer lieferte keine Kosten der letzten {COST_DAYS} Tage. {hint_de}",
                 f"Cost Explorer returned no costs of the last {COST_DAYS} days. {hint_en}")
        return
    services = {}
    for period in answer.get("ResultsByTime", []):
        for group in period.get("Groups", []):
            amount = float(group["Metrics"]["UnblendedCost"]["Amount"])
            services[group["Keys"][0]] = services.get(group["Keys"][0], 0.0) + amount
    total = sum(services.values())
    top = ", ".join(f"{service} {amount:.2f}" for service, amount in
                    sorted(services.items(), key=lambda pair: pair[1], reverse=True)[:5])
    ctx.note(f"Kosten vom {start} bis {end} in USD: {total:.2f}, am meisten {top or '-'}",
             f"Costs from {start} to {end} in USD: {total:.2f}, most of all {top or '-'}")


def from_code(ctx, trail_name, key, filter_name):
    """CloudTrail shows which program created the trail, the metric filter and the policy of the key"""
    def requested(event, field):
        return (event.get("requestParameters") or {}).get(field)
    key_id = key.get("KeyId", "") if key else ""
    wanted = [("CreateTrail", lambda event: requested(event, "name") == trail_name, "Trail"),
              ("PutMetricFilter", lambda event: requested(event, "filterName") == filter_name, "Metrikfilter"),
              ("PutKeyPolicy", lambda event: key_id and key_id in str(requested(event, "keyId")), "Schlüsselrichtlinie")]
    cloudtrail = ctx.client("cloudtrail")
    missing, other = [], []
    for event_name, match, label in wanted:
        events = answer_or({"Events": []}, cloudtrail.lookup_events, MaxResults=50,
                           LookupAttributes=[{"AttributeKey": "EventName", "AttributeValue": event_name}])["Events"]
        hits = [detail for detail in (json.loads(item.get("CloudTrailEvent", "{}")) for item in events) if match(detail)]
        if not hits:
            missing.append(label)
        elif PROVIDER_AGENT not in hits[0].get("userAgent", ""):
            other.append(label)
    english = {"Metrikfilter": "metric filter", "Schlüsselrichtlinie": "key policy", "Trail": "trail"}
    ctx.check(not missing and not other, "Trail, Metrikfilter und Schlüsselrichtlinie kamen aus OpenTofu",
              "The trail, the metric filter and the key policy came from OpenTofu",
              (f"Noch kein Ereignis in CloudTrail für: {', '.join(missing)}. Das kann nach dem Aufbau bis zu 15 Minuten dauern. " if missing else "") +
              (f"Nicht aus OpenTofu: {', '.join(other)}." if other else ""),
              (f"No event in CloudTrail yet for: {', '.join(english.get(x, x) for x in missing)}. "
               "It can take up to 15 minutes after the build. " if missing else "") +
              (f"Not from OpenTofu: {', '.join(english.get(x, x) for x in other)}." if other else ""))


def final(ctx, state, account):
    """After tofu destroy: nothing left in the state, nothing that costs by the hour, the key waits for its deletion"""
    code = ctx.code
    left = [address for address, _, _ in managed(state)]
    ctx.check(state is not None and not left, "Der State enthält keine Ressourcen mehr",
              "The state holds no resources any more",
              f"Noch im State: {', '.join(left[:6])}. Rufe tofu destroy auf (Auftrag 7).",
              f"Still in the state: {', '.join(left[:6])}. Run tofu destroy (assignment 7).")
    drivers = cost_drivers(ctx)
    ctx.check(not drivers, "In beiden Regionen läuft nichts mehr, das pro Stunde kostet",
              "Nothing that costs by the hour runs in either region", "; ".join(drivers)[:400], "; ".join(drivers)[:400])
    kms = ctx.client("kms")
    states = []
    for page in kms.get_paginator("list_keys").paginate():
        for item in page.get("Keys", []):
            meta = answer_or({}, kms.describe_key, KeyId=item["KeyId"]).get("KeyMetadata", {})
            if meta.get("KeyManager") != "CUSTOMER":
                continue
            tags = {tag["TagKey"]: tag["TagValue"] for tag in
                    answer_or({"Tags": []}, kms.list_resource_tags, KeyId=item["KeyId"])["Tags"]}
            if tags.get("owner") == code and tags.get("part") == "7":
                states.append(meta)
    waiting = [meta for meta in states if meta.get("KeyState") == "PendingDeletion"]
    active = [meta for meta in states if meta.get("KeyState") in ("Enabled", "Disabled")]
    ctx.check(waiting and not active,
              f"Der eigene Schlüssel wartet auf seine Löschung{' am ' + local(waiting[0]['DeletionDate']) if waiting else ''}",
              f"Your key waits for its deletion{' on ' + local(waiting[0]['DeletionDate']) if waiting else ''}",
              f"Schlüssel mit owner={code} und part=7: {len(waiting)} warten, {len(active)} noch aktiv. "
              "Merke ihn mit aws kms schedule-key-deletion zum Löschen vor (Auftrag 7).",
              f"Keys with owner={code} and part=7: {len(waiting)} waiting, {len(active)} still active. "
              "Schedule its deletion with aws kms schedule-key-deletion (assignment 7).")
    names = {meta["Arn"] for meta in states} | {meta["KeyId"] for meta in states}
    files_without_key(ctx, f"coe-{code}-files-{account}", names)
    gone = answer_or(None, ctx.client("dynamodb").describe_table, TableName=f"coe-{code}-events-restored") is None
    ctx.check(gone, f"Die Tabelle coe-{code}-events-restored ist gelöscht", f"The table coe-{code}-events-restored is deleted",
              "Lösche sie mit aws dynamodb delete-table, sie liegt nicht im State (Kapitel 7.3).",
              "Delete it with aws dynamodb delete-table, it is not in the state (chapter 7.3).")
    vaults = [item["BackupVaultName"] for item in
              answer_or({"BackupVaultList": []}, ctx.client("backup").list_backup_vaults)["BackupVaultList"]]
    trails = answer_or({"trailList": []}, ctx.client("cloudtrail").describe_trails,
                       trailNameList=[f"coe-{code}-trail"])["trailList"]
    ctx.check(f"coe-{code}" not in vaults and not trails, "Tresor und Trail sind abgebaut", "The vault and the trail are gone",
              f"Tresor da: {f'coe-{code}' in vaults}, Trail da: {bool(trails)} (Auftrag 7).",
              f"Vault there: {f'coe-{code}' in vaults}, trail there: {bool(trails)} (assignment 7).")
    remains(ctx, code, account)


def files_without_key(ctx, bucket, names):
    """After the teardown no current file under uploads/ may still need the key that waits for its deletion"""
    s3 = ctx.client("s3")
    objects = []
    if answer_or(None, s3.head_bucket, Bucket=bucket) is not None:
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix="uploads/"):
            objects.extend(page.get("Contents", []))
            if len(objects) >= MAX_OBJECTS:
                break
    newest = sorted(objects, key=lambda item: item["LastModified"], reverse=True)[:FINAL_FILES]
    locked = []
    for item in newest:
        head = answer_or({}, s3.head_object, Bucket=bucket, Key=item["Key"])
        if head.get("ServerSideEncryption") == "aws:kms" and head.get("SSEKMSKeyId") in names:
            locked.append(item["Key"].split("/", 1)[-1])
    shown = ", ".join(locked[:5])
    ctx.check(not locked, "Keine Datei unter uploads/ braucht noch den eigenen Schlüssel",
              "No file under uploads/ needs your key any more",
              f"Noch mit deinem Schlüssel verschlüsselt: {shown}. Ein wartender Schlüssel entschlüsselt nichts. "
              "Brich das Löschen mit aws kms cancel-key-deletion ab, schalte ihn mit enable-key ein, kopiere die "
              "Dateien mit --sse AES256 auf sich selbst und merke ihn wieder vor (Auftrag 7).",
              f"Still encrypted with your key: {shown}. A key that waits decrypts nothing. Cancel the deletion "
              "with aws kms cancel-key-deletion, enable the key, copy the files onto themselves with --sse "
              "AES256 and schedule the deletion again (assignment 7).")


def remains(ctx, code, account):
    """Notes what stays after the teardown and how large it is"""
    s3 = ctx.client("s3")
    for kind, name in (("State", f"coe-{code}-tfstate-{account}"), ("Dateien", f"coe-{code}-files-{account}"),
                       ("Trail", f"coe-{code}-trail-{account}")):
        if answer_or(None, s3.head_bucket, Bucket=name) is None:
            continue
        count = size = 0
        for page in s3.get_paginator("list_object_versions").paginate(Bucket=name):
            for item in page.get("Versions", []):
                count += 1
                size += item.get("Size", 0)
            if count >= MAX_OBJECTS:
                break
        english = {"State": "state", "Dateien": "files", "Trail": "trail"}[kind]
        ctx.note(f"Bleibt: Bucket {name} ({kind}) mit {count} Version{'' if count == 1 else 'en'}, {size / 1e6:.1f} MB",
                 f"Stays: bucket {name} ({english}) with {count} version{'' if count == 1 else 's'}, {size / 1e6:.1f} MB")
    images = answer_or({"imageDetails": []}, ctx.client("ecr").describe_images,
                       repositoryName=f"coe-{code}-portal")["imageDetails"]
    if images:
        size = sum(item.get("imageSizeInBytes", 0) for item in images)
        count = len(images)
        ctx.note(f"Bleibt: Repository coe-{code}-portal mit {count} Image{'' if count == 1 else 's'}, {size / 1e6:.0f} MB",
                 f"Stays: repository coe-{code}-portal with {count} image{'' if count == 1 else 's'}, {size / 1e6:.0f} MB")
    snapshots = answer_or({"DBSnapshots": []}, ctx.client("rds").describe_db_snapshots,
                          DBInstanceIdentifier=f"coe-{code}-db", SnapshotType="manual")["DBSnapshots"]
    if snapshots:
        newest = max(item["SnapshotCreateTime"] for item in snapshots)
        if len(snapshots) == 1:
            ctx.note(f"Bleibt: 1 Snapshot der Datenbank vom {local(newest)}",
                     f"Stays: 1 snapshot of the database from {local(newest)}")
        else:
            ctx.note(f"Bleibt: {len(snapshots)} Snapshots der Datenbank, der neuste vom {local(newest)}",
                     f"Stays: {len(snapshots)} snapshots of the database, the newest from {local(newest)}")
