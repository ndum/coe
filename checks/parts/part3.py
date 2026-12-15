"""Check part3 for assignment 3: the data of the portal in S3, in RDS with Secrets Manager and in DynamoDB"""
from checklib import has_tags, http_json
from parts.part2 import reaches

ACCESS = ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")


def run(ctx):
    identity = ctx.client("sts").get_caller_identity()
    arn = identity["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    wanted = {"course": "coe", "owner": ctx.code}
    bucket(ctx, f"coe-{ctx.code}-files-{identity['Account']}", wanted)
    database(ctx, f"coe-{ctx.code}-db", wanted)
    table(ctx, f"coe-{ctx.code}-events", wanted)
    portal(ctx)


def answer_or(default, function, **arguments):
    """Calls AWS where a missing configuration is an answer, not an error"""
    try:
        return function(**arguments)
    except Exception:  # NoSuchTagSet, NoSuchLifecycleConfiguration and their kin
        return default


def bucket(ctx, name, wanted):
    s3 = ctx.client("s3")
    found = answer_or(None, s3.head_bucket, Bucket=name) is not None
    if not ctx.check(found, f"Der Bucket {name} existiert", f"The bucket {name} exists",
                     "Der Name endet mit deiner Konto-ID wie in Kapitel 3.1.",
                     "The name ends with your account ID as in chapter 3.1."):
        return
    tags = answer_or({"TagSet": []}, s3.get_bucket_tagging, Bucket=name)["TagSet"]
    ctx.check(has_tags({"Tags": tags}, wanted), "Der Bucket trägt die Tags course=coe und owner",
              "The bucket has the tags course=coe and owner")
    versioning = s3.get_bucket_versioning(Bucket=name).get("Status", "")
    ctx.check(versioning == "Enabled", "Die Versionierung ist eingeschaltet", "Versioning is enabled",
              f"Status: {versioning or 'nie eingeschaltet'}", f"Status: {versioning or 'never enabled'}")
    block = answer_or({}, s3.get_public_access_block, Bucket=name).get("PublicAccessBlockConfiguration", {})
    off = [key for key in ACCESS if not block.get(key)]
    ctx.check(not off, "Block Public Access ist für den Bucket ganz eingeschaltet",
              "Block Public Access is fully on for the bucket", "Aus: " + ", ".join(off), "Off: " + ", ".join(off))
    rules = answer_or({"Rules": []}, s3.get_bucket_lifecycle_configuration, Bucket=name)["Rules"]
    ctx.check(any(rule.get("Status") == "Enabled" and rule.get("NoncurrentVersionExpiration") for rule in rules),
              "Eine aktive Lebenszyklusregel löscht ältere Versionen", "An active lifecycle rule deletes older versions",
              "Die Regel braucht NoncurrentVersionExpiration und den Status Enabled (Kapitel 3.1).",
              "The rule needs NoncurrentVersionExpiration and the status Enabled (chapter 3.1).")
    listed = s3.list_objects_v2(Bucket=name, Prefix="uploads/", MaxKeys=5)
    ctx.check(listed.get("KeyCount", 0) > 0, "Im Bucket liegen Dateien des Portals unter uploads/",
              "The bucket holds files of the portal under uploads/",
              "Lade im Portal eine Datei hoch, sobald es den Bucket nutzt.",
              "Upload a file in the portal once it uses the bucket.")


def private(ec2, vpc_id, subnet_ids):
    """Returns the subnets of the list that have a route to an internet gateway"""
    tables = ec2.describe_route_tables(Filters=[{"Name": "vpc-id", "Values": [vpc_id]}])["RouteTables"]
    main = [item for item in tables if any(link.get("Main") for link in item.get("Associations", []))]
    linked = {link["SubnetId"]: item for item in tables for link in item.get("Associations", []) if link.get("SubnetId")}
    exposed = []
    for subnet_id in subnet_ids:
        # A subnet without an own route table uses the main route table of the VPC
        routes = linked.get(subnet_id, main[0] if main else {"Routes": []})["Routes"]
        if any(route.get("GatewayId", "").startswith("igw-") for route in routes):
            exposed.append(subnet_id)
    return exposed


def database(ctx, name, wanted):
    rds = ctx.client("rds")
    found = answer_or({"DBInstances": []}, rds.describe_db_instances, DBInstanceIdentifier=name)["DBInstances"]
    if not ctx.check(found, f"Die Datenbank {name} existiert", f"The database {name} exists",
                     "Lege sie wie in Kapitel 3.2 an.", "Create it as in chapter 3.2."):
        return
    db = found[0]
    status = db["DBInstanceStatus"]
    ctx.check(status == "available", f"Die Datenbank läuft ({status})", f"The database runs ({status})",
              "Eine gestoppte Datenbank startest du mit aws rds start-db-instance, das dauert einige Minuten.",
              "Start a stopped database with aws rds start-db-instance, it takes a few minutes.")
    ctx.note(f"{db['Engine']} {db['EngineVersion']} auf {db['DBInstanceClass']} mit {db['AllocatedStorage']} GB {db['StorageType']}",
             f"{db['Engine']} {db['EngineVersion']} on {db['DBInstanceClass']} with {db['AllocatedStorage']} GB {db['StorageType']}")
    ctx.check(has_tags({"Tags": db.get("TagList", [])}, wanted), "Die Datenbank trägt die Tags course=coe und owner",
              "The database has the tags course=coe and owner")
    ctx.check(not db.get("PubliclyAccessible"), "Die Datenbank ist nicht öffentlich zugänglich",
              "The database is not publicly accessible",
              "Ändere «Public access» auf No (Kapitel 3.2).", "Change «Public access» to No (chapter 3.2).")

    ec2 = ctx.client("ec2")
    group = db.get("DBSubnetGroup", {})
    subnet_ids = [item["SubnetIdentifier"] for item in group.get("Subnets", [])]
    exposed = private(ec2, group.get("VpcId", ""), subnet_ids)
    ctx.check(subnet_ids and not exposed, f"Die Subnetzgruppe {group.get('DBSubnetGroupName', '-')} enthält nur private Subnetze",
              f"The subnet group {group.get('DBSubnetGroupName', '-')} holds private subnets only",
              "Öffentlich: " + ", ".join(exposed), "Public: " + ", ".join(exposed))

    port = db.get("Endpoint", {}).get("Port", 5432)
    attached = [item["VpcSecurityGroupId"] for item in db.get("VpcSecurityGroups", [])]
    groups = ec2.describe_security_groups(Filters=[{"Name": "vpc-id", "Values": [group.get("VpcId", "")]}])["SecurityGroups"]
    web = {item["GroupId"] for item in groups if item["GroupName"].lower().endswith("web")}
    rules = [rule for item in groups if item["GroupId"] in attached for rule in item["IpPermissions"]]
    from_web = any(reaches(rule, port) and any(pair.get("GroupId") in web for pair in rule.get("UserIdGroupPairs", []))
                   for rule in rules)
    # Any other source, an address range or another group such as default, opens the database wider
    others = [rule for rule in rules if rule.get("IpRanges") or rule.get("Ipv6Ranges") or rule.get("PrefixListIds")
              or any(pair.get("GroupId") not in web for pair in rule.get("UserIdGroupPairs", []))]
    names = ", ".join(item["GroupName"] for item in groups if item["GroupId"] in attached) or "-"
    ctx.check(from_web and not others, f"Nur die Gruppe web erreicht die Datenbank auf Port {port} ({names})",
              f"Only the group web reaches the database on port {port} ({names})",
              "Die Datenbank nutzt allein die Gruppe db, die Port 5432 nur aus der Gruppe web zulässt (Kapitel 2.2).",
              "The database uses the group db alone, which lets port 5432 in only from the group web (chapter 2.2).")

    days = db.get("BackupRetentionPeriod", 0)
    ctx.check(days >= 7, f"Automatische Backups bleiben {days} Tage", f"Automated backups are kept for {days} days",
              "Setze die Aufbewahrung auf mindestens sieben Tage.", "Set the retention to at least seven days.")
    secret = db.get("MasterUserSecret", {})
    ctx.check(secret.get("SecretArn") and secret.get("SecretStatus") == "active",
              "RDS verwaltet das Passwort in Secrets Manager", "RDS manages the password in Secrets Manager",
              "Wähle beim Anlegen «Managed in AWS Secrets Manager» oder ändere die Datenbank mit --manage-master-user-password.",
              "Choose «Managed in AWS Secrets Manager» when you create it or modify the database with --manage-master-user-password.")


def table(ctx, name, wanted):
    dynamodb = ctx.client("dynamodb")
    described = answer_or({}, dynamodb.describe_table, TableName=name).get("Table")
    if not ctx.check(described, f"Die Tabelle {name} existiert", f"The table {name} exists",
                     "Lege sie wie in Kapitel 3.4 an.", "Create it as in chapter 3.4."):
        return
    keys = {item["KeyType"]: item["AttributeName"] for item in described["KeySchema"]}
    ctx.check(keys == {"HASH": "day", "RANGE": "at"}, "Die Tabelle hat den Partitionsschlüssel day und den Sortierschlüssel at",
              "The table has the partition key day and the sort key at",
              f"Schlüssel: {keys}", f"Keys: {keys}")
    mode = described.get("BillingModeSummary", {}).get("BillingMode", "PROVISIONED")
    ctx.check(mode == "PAY_PER_REQUEST", "Die Tabelle rechnet pro Anfrage ab (On-Demand)",
              "The table bills per request (on-demand)", f"Modus: {mode}", f"Mode: {mode}")
    tags = answer_or({"Tags": []}, dynamodb.list_tags_of_resource, ResourceArn=described["TableArn"])["Tags"]
    ctx.check(has_tags({"Tags": tags}, wanted), "Die Tabelle trägt die Tags course=coe und owner",
              "The table has the tags course=coe and owner")
    count = dynamodb.scan(TableName=name, Limit=5, Select="COUNT")["Count"]
    ctx.check(count > 0, "Die Tabelle enthält Ereignisse des Portals", "The table holds events of the portal",
              "Schreibe im Portal eine Mitteilung, sobald es die Tabelle nutzt.",
              "Publish an announcement in the portal once it uses the table.")


def portal(ctx):
    ec2 = ctx.client("ec2")
    answer = ctx.call(ec2.describe_instances, Filters=[{"Name": "tag:owner", "Values": [ctx.code]},
                                                      {"Name": "instance-state-name", "Values": ["running"]}])
    if answer is None:
        return
    instances = [item for reservation in answer["Reservations"] for item in reservation["Instances"]
                 if item.get("PublicIpAddress")]
    if not ctx.check(instances, f"Eine Instanz mit dem Tag owner={ctx.code} läuft mit einer öffentlichen IPv4-Adresse",
                     f"An instance with the tag owner={ctx.code} runs with a public IPv4 address",
                     "Starte das Portal wie in Kapitel 2.3 und trage die Einstellungen aus Teil 3 ein.",
                     "Launch the portal as in chapter 2.3 and add the settings of part 3."):
        return
    # With more than one candidate the one whose portal answers counts
    status, body, address = 0, "", instances[0]["PublicIpAddress"]
    for item in instances:
        status, body = http_json(f"http://{item['PublicIpAddress']}/status")
        if isinstance(body, dict) and body.get("portal") == "wolkenwerk":
            address = item["PublicIpAddress"]
            break
    answers = isinstance(body, dict) and body.get("portal") == "wolkenwerk"
    if not ctx.check(answers, f"Das Portal antwortet unter http://{address}/", f"The portal answers at http://{address}/",
                     f"Antwort {status}: {str(body)[:160]}", f"Answer {status}: {str(body)[:160]}"):
        return
    backends = body.get("backends", {})
    broken = "; ".join(f"{name}: {part.get('error', '')[:120]}" for name, part in backends.items() if not part.get("ok"))
    ctx.check(body.get("status") == "ok", "Datenbank, Dateien und Ereignisse des Portals funktionieren",
              "The database, files and events of the portal work", broken, broken)
    database = backends.get("database", {})
    ctx.check(database.get("kind") == "postgresql" and database.get("tls") == "verified",
              "Das Portal nutzt PostgreSQL und prüft das Zertifikat von RDS",
              "The portal uses PostgreSQL and verifies the certificate of RDS",
              f"Datenbank {database.get('kind', '-')}, TLS {database.get('tls', '-')}",
              f"Database {database.get('kind', '-')}, TLS {database.get('tls', '-')}")
    ctx.check(backends.get("files", {}).get("kind") == "s3", "Das Portal legt seine Dateien in S3 ab",
              "The portal stores its files in S3", "In /etc/portal.env fehlt PORTAL_BUCKET.",
              "PORTAL_BUCKET is missing in /etc/portal.env.")
    ctx.check(backends.get("events", {}).get("kind") == "dynamodb", "Das Portal schreibt Ereignisse in DynamoDB",
              "The portal writes events into DynamoDB", "In /etc/portal.env fehlt PORTAL_EVENTS_TABLE.",
              "PORTAL_EVENTS_TABLE is missing in /etc/portal.env.")
