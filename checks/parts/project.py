"""Check project for the project phase: what the account shows of the mandatory blocks 1 to 4, the readable
acceptance criteria of ideas A, B, C and D with --idea a, --idea b, --idea c and --idea d, and the end of the project
after the teardown with --final"""
import datetime
import json
import re

from checklib import REGIONS, cost_drivers, http_json
from parts.part3 import ACCESS, answer_or
from parts.part5 import local, managed
from parts.part7 import MAX_OBJECTS, costs

# The tag part of every resource of the project
PART = "project"
# Ports that serve the management of servers and data stores, none of them may be open to the internet
ADMIN_PORTS = {22: "SSH", 3389: "RDP", 1433: "SQL Server", 3306: "MySQL", 5432: "PostgreSQL", 6379: "Redis",
               27017: "MongoDB"}
# Environment variables with these words in their name look like a secret
SECRET_WORDS = ("PASSWORD", "PASSWD", "SECRET", "TOKEN", "API_KEY", "APIKEY")
# Values with these beginnings point to a secret instead of holding it, an ARN or the name of a parameter
REFERENCES = ("arn:aws:", "/", "{{resolve:")
# ARNs of things that AWS creates on its own with the tags of their owner: tasks, their network interfaces, instances
# of a group with their volumes, snapshots and backups, the managed secret of RDS
OWN_MAKE = (":task/", ":network-interface/", ":instance/", ":volume/", ":snapshot:", ":snapshot/", ":auto-backup:",
            ":recovery-point:", "/backup/", ":secret:rds!")
# S3 replicates most new files within seconds, files older than this must have arrived
REPLICATION_LAG = datetime.timedelta(minutes=15)
# How many of the newest files the replication line reads at most
REPLICATION_LOOK = 10
# Buckets and repositories outlive every tofu destroy, so the CLI creates them
FROM_CLI = ("arn:aws:s3:::", "arn:aws:ecr:")
# Idea A: the lab terminates every instance beyond nine in a region, so the groups together allow at most this many
LAB_INSTANCES = 9
# Idea A: how often the line on the zones asks the shop through the load balancer
STATUS_TRIES = 12
# Idea D: the newest moment of the database in us-west-2 may be this old, from copied backups or a snapshot copy
COPY_AGE = datetime.timedelta(minutes=30)
# Idea B: the services that the tasks reach through interface endpoints, S3 and DynamoDB come through gateways
RECEIPT_INTERFACES = ("ecr.api", "ecr.dkr", "logs", "sqs", "secretsmanager")
RECEIPT_GATEWAYS = ("s3", "dynamodb")
# Idea B: the month end needs at most eight workers, and a broken receipt gets at most three attempts
MOST_WORKERS = 8
MOST_ATTEMPTS = 3
# Idea B: the dead-letter queue keeps its messages 14 days, the longest that SQS allows
DEAD_RETENTION = 14 * 24 * 3600
# Idea B: receipts stay ten years from the end of the business year, S3 counts from the upload, so eleven years
KEEP_DAYS = 4018
# Idea C: the functions reserve at most the ten environments that the Readme of the lab names for the account
LAB_ENVIRONMENTS = 10
# Idea C: confirm takes at most two batches of confirmations at once
CONFIRM_CONCURRENCY = 2
# Idea C: the daily report comes at 6.00 in the time of Bern
REPORT_ZONE = "Europe/Zurich"


def run(ctx):
    identity = ctx.client("sts").get_caller_identity()
    arn = identity["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    code, account = ctx.code, identity["Account"]
    idea = ctx.idea
    ctx.note(f"Projektidee: {idea.upper() if idea else 'eigenes Projekt'}",
             f"Project idea: {idea.upper() if idea else 'own project'}")
    states = project_states(ctx, code)
    resources = [item for _, _, state in states for item in managed(state)]
    if ctx.final:
        final(ctx, states, resources, code, account, idea)
        return
    tags_in_state(ctx, resources, {"course": "coe", "owner": code, "part": PART})
    outside_state(ctx, states, code)
    open_to_world(ctx, code)
    private_stores(ctx, resources, code, account)
    plain_secrets(ctx, resources)
    servers(ctx, resources)
    stores_with_backup(ctx, states, resources)
    alarms(ctx, resources)
    log_retention(ctx, resources)
    if idea == "a":
        idea_a(ctx, resources)
    if idea == "b":
        idea_b(ctx, resources)
    if idea == "c":
        idea_c(ctx, resources)
    if idea == "d":
        idea_d(ctx, states, resources, code, account)
    costs(ctx)


def region_of(attributes, default="us-east-1"):
    """The region of a resource in the state, read from its ARN"""
    parts = str(attributes.get("arn", "")).split(":")
    return parts[3] if len(parts) > 3 and parts[3] else default


def bucket_region(ctx, name):
    location = answer_or({}, ctx.client("s3").get_bucket_location, Bucket=name).get("LocationConstraint")
    return location or "us-east-1"


def project_states(ctx, code):
    """Every state under project/ in the buckets coe-<code>-tfstate…, as (where, region, state)"""
    found = []
    names = [item["Name"] for item in answer_or({"Buckets": []}, ctx.client("s3").list_buckets)["Buckets"]
             if item["Name"].startswith(f"coe-{code}-tfstate")]
    for name in names:
        region = bucket_region(ctx, name)
        s3 = ctx.client("s3", region)
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=name, Prefix="project/"):
            for item in page.get("Contents", []):
                if not item["Key"].endswith(".tfstate"):
                    continue
                try:
                    state = json.loads(s3.get_object(Bucket=name, Key=item["Key"])["Body"].read().decode())
                except ValueError:
                    ctx.note(f"Der State {name}/{item['Key']} ist kein lesbares JSON",
                             f"The state {name}/{item['Key']} is no readable JSON")
                    continue
                found.append((f"{name}/{item['Key']}", region, state))
                ctx.note(f"State {name}/{item['Key']} in {region} mit {len(managed(state))} Ressourcen, "
                         f"geschrieben am {local(item['LastModified'])}",
                         f"State {name}/{item['Key']} in {region} with {len(managed(state))} resources, "
                         f"written on {local(item['LastModified'])}")
    ctx.check(found, "Der State des Projekts liegt unter project/ in deinem Bucket für den State",
              "The state of the project lies under project/ in your bucket for the state",
              f"Setze im Backend einen Schlüssel wie project/terraform.tfstate, der Bucket coe-{code}-tfstate-<Konto> "
              "stammt aus Teil 5 (Das Projekt).",
              f"Set a key such as project/terraform.tfstate in the backend, the bucket coe-{code}-tfstate-<account> "
              "comes from part 5 (The project).")
    return found


def tags_in_state(ctx, resources, wanted):
    tagged = [(address, attributes.get("tags_all") or {}) for address, _, attributes in resources
              if "tags_all" in attributes]
    missing = [address for address, tags in tagged if any(tags.get(key) != value for key, value in wanted.items())]
    count = f" {len(tagged)}" if tagged else ""
    ctx.check(tagged and not missing, f"Alle{count} Ressourcen mit Tags im State tragen course=coe, owner und part=project",
              f"All{count} resources with tags in the state have course=coe, owner and part=project",
              "Ohne die Tags: " + (", ".join(missing[:6]) or "keine Ressourcen im State") +
              ". Setze part = \"project\" in den default_tags jedes Providers (Das Projekt).",
              "Without the tags: " + (", ".join(missing[:6]) or "no resources in the state") +
              ". Set part = \"project\" in the default_tags of every provider (The project).")


def arns_in(value, found):
    """Collects every ARN anywhere in the attributes of a state, also in nested blocks such as a replica"""
    if isinstance(value, dict):
        for item in value.values():
            arns_in(item, found)
    elif isinstance(value, list):
        for item in value:
            arns_in(item, found)
    elif isinstance(value, str) and value.startswith("arn:aws:"):
        found.add(same_arn(value))
    return found


def same_arn(arn):
    """Log groups appear with and without :*, task definitions with a revision"""
    arn = arn[:-2] if arn.endswith(":*") else arn
    if ":task-definition/" in arn:
        arn = arn.rsplit(":", 1)[0]
    return arn


def outside_state(ctx, states, code):
    """Tagged resources that no state knows, a hint at something built by hand. Data sources count as known,
    because the course creates buckets, repositories and keys with the CLI and reads them in the code"""
    known, ids = set(), set()
    for _, _, state in states:
        for resource in state.get("resources", []):
            for instance in resource.get("instances", []):
                attributes = instance.get("attributes", {})
                arns_in(attributes, known)
                # NAT gateways and rules of security groups keep only their ID in the state, not their ARN
                ids.add(str(attributes.get("id", "")))
                # A replication group of ElastiCache names its nodes, the tagging API lists them as clusters
                ids.update(str(item) for item in attributes.get("member_clusters") or [])
    extra = set()
    for region in REGIONS:
        tagging = ctx.client("resourcegroupstaggingapi", region)
        for page in tagging.get_paginator("get_resources").paginate(
                TagFilters=[{"Key": "owner", "Values": [code]}, {"Key": "part", "Values": [PART]}]):
            for item in page.get("ResourceTagMappingList", []):
                arn = same_arn(item["ResourceARN"])
                # The name ends after the last / or, as with the clusters of ElastiCache, after the last :
                name = arn.rsplit("/", 1)[-1].rsplit(":", 1)[-1]
                # Buckets and repositories come from the CLI, the course asks for that
                if arn in known or name in ids or arn.startswith(FROM_CLI) or \
                        any(mark in arn for mark in OWN_MAKE):
                    continue
                extra.add(arn.split(":", 5)[-1])
    if extra:
        ctx.note(f"Mit part=project getaggt, aber in keinem State ({len(extra)}): {', '.join(sorted(extra)[:8])}. "
                 "Gebaut von Hand oder schon gelöscht, die Tagging-API zeigt gelöschte Ressourcen noch eine Weile an.",
                 f"Tagged with part=project but in no state ({len(extra)}): {', '.join(sorted(extra)[:8])}. "
                 "Built by hand or already deleted, the tagging API lists deleted resources for a while.")


def world_ports(permission):
    """The ports for management that a rule opens to the whole internet"""
    world = any(item.get("CidrIp") == "0.0.0.0/0" for item in permission.get("IpRanges", [])) or \
        any(item.get("CidrIpv6") == "::/0" for item in permission.get("Ipv6Ranges", []))
    if not world:
        return []
    if permission.get("IpProtocol") == "-1":
        return ["*"]
    low, high = permission.get("FromPort", 0), permission.get("ToPort", 65535)
    return [name for port, name in ADMIN_PORTS.items() if low <= port <= high]


def open_to_world(ctx, code):
    found = []
    for region in REGIONS:
        groups = answer_or({"SecurityGroups": []}, ctx.client("ec2", region).describe_security_groups,
                           Filters=[{"Name": "tag:owner", "Values": [code]}, {"Name": "tag:part", "Values": [PART]}])
        for group in groups["SecurityGroups"]:
            for permission in group.get("IpPermissions", []):
                ports = world_ports(permission)
                if ports:
                    label = ctx.tr("alle Ports", "all ports") if ports == ["*"] else "/".join(ports)
                    found.append(f"{group.get('GroupName', group['GroupId'])} ({label})")
    ctx.check(not found, "Keine Sicherheitsgruppe des Projekts öffnet einen Port für die Verwaltung ins Internet",
              "No security group of the project opens a port for management to the internet",
              f"Offen für 0.0.0.0/0: {', '.join(found[:6])}. Verwaltung läuft über Session Manager (Pflichtblock 2).",
              f"Open to 0.0.0.0/0: {', '.join(found[:6])}. Management runs through Session Manager (mandatory block 2).")


def private_stores(ctx, resources, code, account):
    """Databases are not publicly accessible and the buckets of the project block public access"""
    public = []
    for _, kind, attributes in resources:
        if kind in ("aws_db_instance", "aws_rds_cluster_instance") and attributes.get("publicly_accessible"):
            public.append(attributes.get("identifier") or attributes.get("id", "?"))
    account_block = answer_or({}, ctx.client("s3control").get_public_access_block, AccountId=account)
    account_wide = all(account_block.get("PublicAccessBlockConfiguration", {}).get(key) for key in ACCESS)
    for name in project_buckets(ctx, code):
        settings = answer_or({}, ctx.client("s3", bucket_region(ctx, name)).get_public_access_block, Bucket=name)
        if not account_wide and not all(settings.get("PublicAccessBlockConfiguration", {}).get(key) for key in ACCESS):
            public.append(name)
    ctx.check(not public, "Datenbanken und Buckets des Projekts sind nicht öffentlich",
              "The databases and buckets of the project are not public",
              f"Öffentlich oder ohne Block Public Access: {', '.join(public[:6])} (Pflichtblock 2).",
              f"Public or without Block Public Access: {', '.join(public[:6])} (mandatory block 2).")


def project_buckets(ctx, code):
    return [item["Name"] for item in answer_or({"Buckets": []}, ctx.client("s3").list_buckets)["Buckets"]
            if item["Name"].startswith(f"coe-{code}-")]


def environments(resources):
    """The environment variables of functions and task definitions in the state as (owner, name, value)"""
    found = []
    for address, kind, attributes in resources:
        if kind == "aws_lambda_function":
            for block in attributes.get("environment") or []:
                found += [(address, name, value) for name, value in (block.get("variables") or {}).items()]
        elif kind == "aws_ecs_task_definition":
            try:
                containers = json.loads(attributes.get("container_definitions") or "[]")
            except ValueError:
                containers = []
            for container in containers:
                found += [(address, item.get("name", ""), item.get("value", ""))
                          for item in container.get("environment") or []]
    return found


def plain_secrets(ctx, resources):
    suspicious = [f"{address} {name}" for address, name, value in environments(resources)
                  if any(word in name.upper() for word in SECRET_WORDS) and value
                  and not str(value).startswith(REFERENCES)]
    ctx.check(not suspicious, "Keine Funktion und keine Task-Definition hat ein Geheimnis im Klartext in der Umgebung",
              "No function and no task definition holds a secret in plain text in its environment",
              f"Verdächtig: {', '.join(suspicious[:4])}. Lege Geheimnisse in Secrets Manager oder SSM ab "
              "und gib nur ihre ARN weiter (Pflichtblock 2).",
              f"Suspicious: {', '.join(suspicious[:4])}. Keep secrets in Secrets Manager or SSM "
              "and pass only their ARN (mandatory block 2).")


def servers(ctx, resources):
    """Instances and launch templates use an instance profile and no key pair, so access runs through Session Manager"""
    found = []
    for address, kind, attributes in resources:
        if kind == "aws_instance":
            profile = attributes.get("iam_instance_profile")
        elif kind == "aws_launch_template":
            profile = [item for item in attributes.get("iam_instance_profile") or [] if item.get("name") or item.get("arn")]
        else:
            continue
        found.append((address, bool(attributes.get("key_name")), bool(profile)))
    if not found:
        ctx.note("Das Projekt hat keine Instanzen und keine Startvorlagen", "The project has no instances and no launch templates")
        return
    wrong = [address for address, key, profile in found if key or not profile]
    ctx.check(not wrong, "Instanzen und Startvorlagen haben ein Instanzprofil und kein Schlüsselpaar",
              "Instances and launch templates have an instance profile and no key pair",
              f"Anders: {', '.join(wrong[:4])}. Nimm LabInstanceProfile und Session Manager (Pflichtblock 2).",
              f"Different: {', '.join(wrong[:4])}. Use LabInstanceProfile and Session Manager (mandatory block 2).")


def stores_with_backup(ctx, states, resources):
    """Every managed data store of the project has a backup, PITR or versioning"""
    stores = []
    for _, kind, attributes in resources:
        if kind == "aws_db_instance" and not attributes.get("replicate_source_db"):
            retention = attributes.get("backup_retention_period") or 0
            stores.append((f"RDS {attributes.get('identifier', '?')}", retention > 0,
                           ctx.tr(f"Backups {retention} Tage", f"backups {retention} days")))
        elif kind == "aws_rds_cluster":
            retention = attributes.get("backup_retention_period") or 0
            stores.append((f"RDS {attributes.get('cluster_identifier', '?')}", retention > 0,
                           ctx.tr(f"Backups {retention} Tage", f"backups {retention} days")))
        elif kind == "aws_dynamodb_table":
            name, region = attributes.get("name", "?"), region_of(attributes)
            status = answer_or({}, ctx.client("dynamodb", region).describe_continuous_backups, TableName=name) \
                .get("ContinuousBackupsDescription", {}).get("PointInTimeRecoveryDescription", {}) \
                .get("PointInTimeRecoveryStatus", "")
            stores.append((f"DynamoDB {name}", status == "ENABLED", f"PITR {status or '-'}"))
    buckets = set()
    for _, _, state in states:
        for resource in state.get("resources", []):
            if resource.get("type") in ("aws_s3_bucket", "aws_s3_bucket_versioning"):
                for instance in resource.get("instances", []):
                    attributes = instance.get("attributes", {})
                    buckets.add(attributes.get("bucket") or attributes.get("id"))
    for name in sorted(item for item in buckets if item and "tfstate" not in item):
        status = answer_or({}, ctx.client("s3", bucket_region(ctx, name)).get_bucket_versioning, Bucket=name).get("Status", "")
        stores.append((f"S3 {name}", status == "Enabled", ctx.tr(f"Versionierung {status or 'aus'}",
                                                                   f"versioning {status or 'off'}")))
    for label, _, detail in stores:
        ctx.note(f"Datenspeicher {label}: {detail}", f"Data store {label}: {detail}")
    with_backup = [label for label, ok, _ in stores if ok]
    ctx.check(with_backup, "Mindestens ein Datenspeicher des Projekts hat ein Backup, PITR oder eine Versionierung",
              "At least one data store of the project has backups, PITR or versioning",
              ("Kein Datenspeicher im State. " if not stores else "") +
              "Schalte Backups der Datenbank, PITR der Tabelle oder die Versionierung des Buckets ein (Pflichtblock 3).",
              ("No data store in the state. " if not stores else "") +
              "Turn on backups of the database, PITR of the table or versioning of the bucket (mandatory block 3).")


def alarms(ctx, resources):
    """At least one alarm of the project reports to a topic, the confirmed addresses appear as a note"""
    with_topic, confirmed = [], 0
    for _, kind, attributes in resources:
        if kind != "aws_cloudwatch_metric_alarm":
            continue
        region = region_of(attributes)
        name = attributes.get("alarm_name", "")
        found = answer_or({"MetricAlarms": []}, ctx.client("cloudwatch", region).describe_alarms,
                          AlarmNames=[name])["MetricAlarms"]
        topics = [action for item in found for action in item.get("AlarmActions", []) if ":sns:" in action]
        # Idea D has an alarm of the same name in each region, the region tells them apart
        if topics:
            with_topic.append(f"{name} ({region})")
        for topic in topics:
            subscriptions = answer_or({"Subscriptions": []}, ctx.client("sns", topic.split(":")[3]).list_subscriptions_by_topic,
                                      TopicArn=topic)["Subscriptions"]
            confirmed += len([item for item in subscriptions if item.get("SubscriptionArn", "").startswith("arn:")])
    ctx.check(with_topic, f"Mindestens ein Alarm meldet sich bei einem Topic{': ' + ', '.join(with_topic[:3]) if with_topic else ''}",
              f"At least one alarm reports to a topic{': ' + ', '.join(with_topic[:3]) if with_topic else ''}",
              "Ein Alarm im Code braucht alarm_actions mit dem ARN eines Topics (Pflichtblock 4).",
              "An alarm in the code needs alarm_actions with the ARN of a topic (mandatory block 4).")
    ctx.note(f"Bestätigte Mail-Adressen an den Topics der Alarme: {confirmed}",
             f"Confirmed e-mail addresses at the topics of the alarms: {confirmed}")


def log_retention(ctx, resources):
    """The log groups of the project keep their events for a limited time, also the ones Lambda would create"""
    groups = {}
    for _, kind, attributes in resources:
        if kind == "aws_cloudwatch_log_group":
            groups[(attributes.get("name", ""), region_of(attributes))] = None
        elif kind == "aws_lambda_function":
            groups[(f"/aws/lambda/{attributes.get('function_name', '')}", region_of(attributes))] = None
    without = []
    for (name, region) in groups:
        found = [item for item in answer_or({"logGroups": []}, ctx.client("logs", region).describe_log_groups,
                                            logGroupNamePrefix=name)["logGroups"] if item["logGroupName"] == name]
        # A function that never ran has no group yet, Lambda would create it without a retention
        if found and not found[0].get("retentionInDays"):
            without.append(name)
    if len(groups) == 1:
        title = ("Die Log-Gruppe des Projekts hat eine Aufbewahrung", "The log group of the project has a retention")
    else:
        count = f" {len(groups)}" if groups else ""
        title = (f"Alle{count} Log-Gruppen des Projekts haben eine Aufbewahrung",
                 f"All{count} log groups of the project have a retention")
    ctx.check(groups and not without, title[0], title[1],
              f"Ohne Aufbewahrung: {', '.join(without[:4]) or 'keine Log-Gruppe im State'}. Lege die Gruppen im Code "
              "mit retention_in_days an, auch die der Funktionen (Pflichtblock 4).",
              f"Without retention: {', '.join(without[:4]) or 'no log group in the state'}. Create the groups in the code "
              "with retention_in_days, the ones of the functions too (mandatory block 4).")


def idea_d(ctx, states, resources, code, account):
    """The acceptance criteria of idea D that the account shows"""
    replication(ctx, f"coe-{code}-files-{account}")
    table_replica(ctx, f"coe-{code}-events")
    database_copy(ctx, f"coe-{code}-db")
    image_copy(ctx, f"coe-{code}-portal", resources)
    west = [where for where, region, _ in states if region == "us-west-2"]
    ctx.check(west, "Der Code für us-west-2 hat seinen State in einem Bucket in us-west-2",
              "The code for us-west-2 keeps its state in a bucket in us-west-2",
              f"Lege den Bucket coe-{code}-tfstate-west-<Konto> in us-west-2 an und setze ihn im Backend des "
              "Wurzelmoduls für us-west-2. Der State entsteht beim ersten tofu apply, also spätestens im "
              "Ausfalltest (Idee D).",
              f"Create the bucket coe-{code}-tfstate-west-<account> in us-west-2 and set it in the backend of the "
              "root module for us-west-2. The state appears with the first tofu apply, at the latest in the "
              "failure test (idea D).")
    standby_portal(ctx, code)


def replication(ctx, source):
    s3 = ctx.client("s3")
    rules = answer_or({}, s3.get_bucket_replication, Bucket=source).get("ReplicationConfiguration", {}).get("Rules", [])
    enabled = [rule for rule in rules if rule.get("Status") == "Enabled"]
    target = enabled[0].get("Destination", {}).get("Bucket", "").split(":::")[-1] if enabled else ""
    west = bool(target) and bucket_region(ctx, target) == "us-west-2"
    versioned = west and answer_or({}, ctx.client("s3", "us-west-2").get_bucket_versioning,
                                   Bucket=target).get("Status") == "Enabled"
    into = ctx.tr(f"den versionierten Bucket {target}" if target else "einen versionierten Bucket",
                  f"the versioned bucket {target}" if target else "a versioned bucket")
    ctx.check(enabled and west and versioned, f"Der Bucket {source} repliziert in {into} in us-west-2",
              f"The bucket {source} replicates into {into} in us-west-2",
              "Lege den Bucket in us-west-2 mit der CLI an, schalte dort die Versionierung ein und setze eine Regel "
              "für die Replikation mit LabRole (Idee D).",
              "Create the bucket in us-west-2 with the CLI, turn on versioning there and add a replication rule "
              "with LabRole (idea D).")
    if not (enabled and west):
        return
    files = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=source, Prefix="uploads/"):
        files.extend(page.get("Contents", []))
    if not files:
        ctx.check(False, "Eine Datei unter uploads/ ist repliziert", "A file under uploads/ is replicated",
                  "Lade über das Portal eine Datei hoch.", "Upload a file through the portal.")
        return
    # S3 needs a moment for a new file, so a young file that is still pending lets the next older one decide
    now = datetime.datetime.now(datetime.timezone.utc)
    west3 = ctx.client("s3", "us-west-2")
    young = 0
    for item in sorted(files, key=lambda entry: entry["LastModified"], reverse=True)[:REPLICATION_LOOK]:
        key = item["Key"]
        status = answer_or({}, s3.head_object, Bucket=source, Key=key).get("ReplicationStatus", "")
        if status == "PENDING" and now - item["LastModified"] <= REPLICATION_LAG:
            young += 1
            continue
        there = answer_or(None, west3.head_object, Bucket=target, Key=key) is not None
        ctx.check(status == "COMPLETED" and there, f"Die neuste fertige Datei {key} liegt auch in {target}",
                  f"The newest settled file {key} also lies in {target}",
                  f"Status der Replikation: {status or 'keiner'}. Dateien von vor der Regel repliziert S3 nicht, "
                  "eine Datei mit PENDING nach 15 Minuten hängt fest (Idee D).",
                  f"Replication status: {status or 'none'}. S3 does not replicate files from before the rule, "
                  "and a file still PENDING after 15 minutes is stuck (idea D).")
        if young:
            ctx.note(f"Neuere Dateien, die S3 noch kopiert: {young}", f"Newer files that S3 is still copying: {young}")
        return
    ctx.check(False, "Eine Datei unter uploads/ ist repliziert", "A file under uploads/ is replicated",
              "Alle neuen Dateien warten noch auf die Replikation, starte den Check in einer Minute noch einmal.",
              "All new files still wait for replication, run the check again in a minute.")


def table_replica(ctx, name):
    table = answer_or({}, ctx.client("dynamodb").describe_table, TableName=name).get("Table", {})
    replicas = {item.get("RegionName"): item.get("ReplicaStatus") for item in table.get("Replicas", [])}
    ctx.check(replicas.get("us-west-2") == "ACTIVE", f"Die Tabelle {name} hat eine aktive Replik in us-west-2",
              f"The table {name} has an active replica in us-west-2",
              f"Repliken: {replicas or 'keine'}. Ergänze in der Tabelle einen Block replica für us-west-2, "
              "das Anlegen dauert über zehn Minuten (Idee D).",
              f"Replicas: {replicas or 'none'}. Add a replica block for us-west-2 to the table, "
              "creating it takes more than ten minutes (idea D).")


def database_copy(ctx, name):
    """The database can be restored in us-west-2, from replicated automated backups or from a recent snapshot copy"""
    now = datetime.datetime.now(datetime.timezone.utc)
    rds = ctx.client("rds", "us-west-2")
    backups = answer_or({"DBInstanceAutomatedBackups": []}, rds.describe_db_instance_automated_backups,
                        DBInstanceIdentifier=name)["DBInstanceAutomatedBackups"]
    latest = [item["RestoreWindow"]["LatestTime"] for item in backups
              if item.get("Status") == "replicating" and item.get("RestoreWindow", {}).get("LatestTime")]
    snapshots = answer_or({"DBSnapshots": []}, rds.describe_db_snapshots, DBInstanceIdentifier=name,
                          SnapshotType="manual")["DBSnapshots"]
    # A copy keeps the time of the original snapshot, and that is how old its data are
    newest = [item.get("OriginalSnapshotCreateTime") or item.get("SnapshotCreateTime") for item in snapshots
              if item.get("Status") == "available"]
    newest = [moment for moment in newest if moment]
    moments = latest + newest
    starting = any(item.get("Status") in ("pending", "replicating") for item in backups)
    if starting and not moments:
        hint = ("Die Replikation der Backups läuft an. Bis zum ersten Zeitpunkt in us-west-2 dauert es "
                "einige Minuten, starte den Check dann noch einmal (Idee D).",
                "The replication of the backups is starting. The first moment takes a few minutes "
                "to arrive in us-west-2, run the check again then (idea D).")
    else:
        hint = ("Repliziere die automatischen Backups nach us-west-2 oder kopiere regelmässig Snapshots dorthin. "
                "Der neuste Zeitpunkt darf höchstens 30 Minuten alt sein (Idee D).",
                "Replicate the automated backups into us-west-2 or copy snapshots there regularly. "
                "The newest moment may be at most 30 minutes old (idea D).")
    ctx.check(bool(moments) and now - max(moments) <= COPY_AGE,
              f"Die Datenbank {name} lässt sich in us-west-2 wiederherstellen",
              f"The database {name} can be restored in us-west-2", *hint)
    for found, german, english in ((latest, "Neuster Zeitpunkt", "Newest moment"),
                                   (newest, "Neuster Snapshot", "Newest snapshot")):
        if found:
            minutes = int((now - max(found)).total_seconds() // 60)
            ctx.note(f"{german} der Datenbank in us-west-2: {local(max(found))}, "
                     f"{minutes} {'Minute' if minutes == 1 else 'Minuten'} zurück",
                     f"{english} of the database in us-west-2: {local(max(found))}, "
                     f"{minutes} {'minute' if minutes == 1 else 'minutes'} ago")


def image_copy(ctx, repository, resources):
    """The image that the portal uses in us-east-1 also lies in us-west-2"""
    used = set()
    for _, kind, attributes in resources:
        if kind != "aws_ecs_task_definition" or region_of(attributes) != "us-east-1":
            continue
        try:
            containers = json.loads(attributes.get("container_definitions") or "[]")
        except ValueError:
            containers = []
        used |= {container.get("image", "").rsplit(":", 1)[-1] for container in containers
                 if f"/{repository}:" in container.get("image", "")}
    images = answer_or({"imageDetails": []}, ctx.client("ecr", "us-west-2").describe_images,
                       repositoryName=repository)["imageDetails"]
    tags = {tag for item in images for tag in item.get("imageTags", [])}
    wanted = ", ".join(sorted(used)) or "?"
    ctx.check(images and (not used or used & tags), f"Das Image {repository}:{wanted} liegt auch in us-west-2",
              f"The image {repository}:{wanted} also lies in us-west-2",
              f"In us-west-2: {', '.join(sorted(tags)) or 'kein Image'}. Repliziere das Repository oder lade das "
              "Image auch dorthin hoch (Idee D).",
              f"In us-west-2: {', '.join(sorted(tags)) or 'no image'}. Replicate the repository or push the "
              "image there too (idea D).")


def standby_portal(ctx, code):
    """Runs the portal in us-west-2, the note shows its answer, a check would fail outside the failover test"""
    balancers = [item for item in answer_or({"LoadBalancers": []}, ctx.client("elbv2", "us-west-2").describe_load_balancers)
                 ["LoadBalancers"] if item["LoadBalancerName"].startswith(f"coe-{code}")]
    for item in balancers[:1]:
        status, body = http_json(f"http://{item['DNSName']}/status")
        portal = body.get("status", "?") if isinstance(body, dict) else "-"
        ctx.note(f"Das Portal in us-west-2 antwortet auf /status mit HTTP {status} und dem Status {portal}",
                 f"The portal in us-west-2 answers /status with HTTP {status} and the status {portal}")


def idea_a(ctx, resources):
    """The acceptance criteria of idea A that the account shows"""
    names = [attributes.get("name", "") for _, kind, attributes in resources if kind == "aws_autoscaling_group"]
    groups = answer_or({"AutoScalingGroups": []}, ctx.client("autoscaling").describe_auto_scaling_groups,
                       AutoScalingGroupNames=names)["AutoScalingGroups"] if names else []
    if not ctx.check(groups, f"Der Shop läuft in {len(groups)} Auto Scaling Group{'s' if len(groups) != 1 else ''}",
                     f"The shop runs in {len(groups)} Auto Scaling group{'s' if len(groups) != 1 else ''}",
                     "Im State steht keine Gruppe. Die Server des Shops gehören in eine Auto Scaling Group (Idee A).",
                     "The state holds no group. The servers of the shop belong in an Auto Scaling group (idea A)."):
        return
    group_limit(ctx, groups)
    shop_zones(ctx, resources)
    instances = [item["InstanceId"] for group in groups for item in group["Instances"]
                 if item["LifecycleState"] == "InService"]
    private_servers(ctx, instances)
    subnets = sorted({subnet for group in groups for subnet in group["VPCZoneIdentifier"].split(",") if subnet})
    nat_per_zone(ctx, subnets)
    database_apart(ctx, resources, subnets)
    scaling(ctx, [group for group in groups if group["MaxSize"] > 0])
    release_ready(ctx, resources)


def group_limit(ctx, groups):
    """The lab terminates instances beyond nine per region, so the groups must not be allowed more"""
    total = sum(group["MaxSize"] for group in groups)
    sizes = ", ".join(f"{group['AutoScalingGroupName']} {group['MaxSize']}" for group in groups)
    ctx.check(total <= LAB_INSTANCES, f"Die Gruppen erlauben zusammen höchstens {LAB_INSTANCES} Server ({sizes})",
              f"The groups allow at most {LAB_INSTANCES} servers together ({sizes})",
              f"Zusammen {total}. Das Lab beendet jede Instanz über neun in einer Region und sperrt das Konto ab 20. "
              "Senke max_size, auch für die Zeit eines Release (Idee A).",
              f"{total} together. The lab terminates every instance beyond nine in a region and closes the account "
              "at 20. Lower max_size, also for the time of a release (idea A).")


def shop_zones(ctx, resources):
    """The shop answers through the load balancer from servers in at least two zones"""
    balancers = [attributes.get("dns_name", "") for _, kind, attributes in resources
                 if kind in ("aws_lb", "aws_alb") and attributes.get("load_balancer_type", "application") == "application"]
    if not ctx.check(balancers, "Ein Application Load Balancer steht vor dem Shop",
                     "An Application Load Balancer stands in front of the shop",
                     "Im State steht kein Load Balancer (Idee A).", "The state holds no load balancer (idea A)."):
        return
    zones, versions, answers = set(), set(), []
    for _ in range(STATUS_TRIES):
        status, body = http_json(f"http://{balancers[0]}/status")
        answers.append(status)
        if status == 200 and isinstance(body, dict) and body.get("status") == "ok":
            zones.add(body.get("zone", "?"))
            versions.add(body.get("version", "?"))
        if len(zones) >= 2:
            break
    good = answers.count(200)
    ctx.check(len(zones) >= 2, f"Der Shop antwortet über den Load Balancer aus {len(zones)} Zonen mit ok",
              f"The shop answers through the load balancer from {len(zones)} zones with ok",
              f"{good} von {len(answers)} Antworten auf /status mit ok, Zonen: {', '.join(sorted(zones)) or 'keine'}. "
              "Die Gruppe braucht Subnetze in zwei Zonen und mindestens zwei gesunde Server (Idee A).",
              f"{good} of {len(answers)} answers to /status with ok, zones: {', '.join(sorted(zones)) or 'none'}. "
              "The group needs subnets in two zones and at least two healthy servers (idea A).")
    if versions:
        ctx.note(f"Version des Shops: {', '.join(sorted(versions))}", f"Version of the shop: {', '.join(sorted(versions))}")


def private_servers(ctx, instances):
    """No server of the groups has a public address"""
    if not instances:
        ctx.check(False, "Die Gruppen haben Server in Betrieb", "The groups have servers in service",
                  "Keine Instanz ist InService. Warte, bis die Gruppe ihre Server gestartet hat (Idee A).",
                  "No instance is InService. Wait until the group has started its servers (idea A).")
        return
    found = answer_or({"Reservations": []}, ctx.client("ec2").describe_instances, InstanceIds=instances)
    public = [item["InstanceId"] for page in found["Reservations"] for item in page["Instances"]
              if item.get("PublicIpAddress")]
    ctx.check(not public, f"Keiner der {len(instances)} Server hat eine öffentliche Adresse",
              f"None of the {len(instances)} servers has a public address",
              f"Mit öffentlicher Adresse: {', '.join(public[:4])}. Die Server gehören in private Subnetze, "
              "nur der Load Balancer ist öffentlich (Idee A).",
              f"With a public address: {', '.join(public[:4])}. The servers belong in private subnets, "
              "only the load balancer is public (idea A).")


def route_table(ec2, subnet):
    """The route table of a subnet, its own or the main table of the VPC"""
    tables = answer_or({"RouteTables": []}, ec2.describe_route_tables,
                       Filters=[{"Name": "association.subnet-id", "Values": [subnet]}])["RouteTables"]
    if tables:
        return tables[0]
    vpc = answer_or({"Subnets": [{}]}, ec2.describe_subnets, SubnetIds=[subnet])["Subnets"][0].get("VpcId", "")
    main = answer_or({"RouteTables": []}, ec2.describe_route_tables,
                     Filters=[{"Name": "vpc-id", "Values": [vpc]}, {"Name": "association.main", "Values": ["true"]}])
    return main["RouteTables"][0] if main["RouteTables"] else {}


def nat_per_zone(ctx, subnets):
    """Every subnet of the servers is private and reaches the internet through a NAT gateway of its own zone
    or through a regional one"""
    ec2 = ctx.client("ec2")
    info = {item["SubnetId"]: item["AvailabilityZone"] for item in
            answer_or({"Subnets": []}, ec2.describe_subnets, SubnetIds=subnets)["Subnets"]}
    public, missing, foreign, used = [], [], [], set()
    for subnet in subnets:
        routes = route_table(ec2, subnet).get("Routes", [])
        default = [route for route in routes if route.get("DestinationCidrBlock") == "0.0.0.0/0"]
        if any(route.get("GatewayId", "").startswith("igw-") for route in default):
            public.append(subnet)
            continue
        nats = [route["NatGatewayId"] for route in default if route.get("NatGatewayId")]
        if not nats:
            missing.append(subnet)
            continue
        nat = answer_or({"NatGateways": [{}]}, ec2.describe_nat_gateways, NatGatewayIds=nats[:1])["NatGateways"][0]
        used.add(nats[0])
        if str(nat.get("AvailabilityMode", "zonal")).lower() == "regional":
            continue
        zone = answer_or({"Subnets": [{}]}, ec2.describe_subnets,
                         SubnetIds=[nat.get("SubnetId", "")])["Subnets"][0].get("AvailabilityZone", "?")
        if zone != info.get(subnet):
            foreign.append(f"{info.get(subnet, '?')} -> {zone}")
    ctx.check(not public, "Die Subnetze der Server haben keine Route zum Internet Gateway",
              "The subnets of the servers have no route to the internet gateway",
              f"Öffentlich: {', '.join(public)}. Die Server gehören in private Subnetze (Idee A).",
              f"Public: {', '.join(public)}. The servers belong in private subnets (idea A).")
    ctx.check(not missing, "Die Subnetze der Server erreichen das Internet über ein NAT-Gateway",
              "The subnets of the servers reach the internet through a NAT gateway",
              f"Ohne Route über ein NAT-Gateway: {', '.join(missing)}. Die Server laden beim Start Pakete und den "
              "Shop aus dem Internet (Idee A).",
              f"Without a route through a NAT gateway: {', '.join(missing)}. The servers download packages and "
              "the shop from the internet at their start (idea A).")
    if foreign:
        ctx.note(f"Zonen, deren Server über das NAT-Gateway einer anderen Zone gehen: {', '.join(sorted(set(foreign)))}. "
                 "Fällt dessen Zone aus, verlieren sie den Weg ins Internet. Begründe die Wahl in der README.",
                 f"Zones whose servers go through the NAT gateway of another zone: {', '.join(sorted(set(foreign)))}. "
                 "If that zone fails, they lose their way to the internet. Justify the choice in the README.")
    elif used and not missing:
        ctx.note(f"NAT-Gateways der Server: {len(used)}", f"NAT gateways of the servers: {len(used)}")


def database_apart(ctx, resources, subnets):
    """The database lies in subnets of its own, apart from the servers"""
    names = [attributes.get("identifier", "") for _, kind, attributes in resources
             if kind == "aws_db_instance" and not attributes.get("replicate_source_db")]
    if not names:
        ctx.note("Das Projekt hat keine Datenbank in RDS", "The project has no database in RDS")
        return
    found = answer_or({"DBInstances": [{}]}, ctx.client("rds").describe_db_instances,
                      DBInstanceIdentifier=names[0])["DBInstances"][0]
    own = {item["SubnetIdentifier"] for item in found.get("DBSubnetGroup", {}).get("Subnets", [])}
    shared = own & set(subnets)
    ctx.check(own and not shared, f"Die Datenbank {names[0]} liegt in eigenen Subnetzen, getrennt von den Servern",
              f"The database {names[0]} lies in subnets of its own, apart from the servers",
              f"Gemeinsame Subnetze: {', '.join(sorted(shared)) or '-'}. Lege für die Datenbank eigene private "
              "Subnetze an, so trifft eine Network ACL auf den Servern sie nicht (Idee A).",
              f"Shared subnets: {', '.join(sorted(shared)) or '-'}. Give the database private subnets of its own, "
              "so a network ACL on the servers does not hit it (idea A).")
    ctx.note(f"Multi-AZ der Datenbank: {'ja' if found.get('MultiAZ') else 'nein'}",
             f"Multi-AZ of the database: {'yes' if found.get('MultiAZ') else 'no'}")


def scaling(ctx, groups):
    """The groups that may run servers have a scheduled action and target tracking"""
    autoscaling = ctx.client("autoscaling")
    for group in groups:
        name = group["AutoScalingGroupName"]
        actions = answer_or({"ScheduledUpdateGroupActions": []}, autoscaling.describe_scheduled_actions,
                            AutoScalingGroupName=name)["ScheduledUpdateGroupActions"]
        raising = [item for item in actions if item.get("MinSize", 0) > group["MinSize"]]
        ctx.check(raising, f"Eine geplante Aktion hebt das Minimum von {name} an",
                  f"A scheduled action raises the minimum of {name}",
                  f"Geplante Aktionen: {len(actions)}, keine setzt ein Minimum über {group['MinSize']}. "
                  "Vor der Öffnung am Samstag braucht der Shop mehr Server (Idee A).",
                  f"Scheduled actions: {len(actions)}, none sets a minimum above {group['MinSize']}. "
                  "Before the opening on Saturday the shop needs more servers (idea A).")
        policies = answer_or({"ScalingPolicies": []}, autoscaling.describe_policies,
                             AutoScalingGroupName=name)["ScalingPolicies"]
        tracking = [item for item in policies if item.get("PolicyType") == "TargetTrackingScaling"]
        ctx.check(tracking, f"Target Tracking skaliert {name}", f"Target tracking scales {name}",
                  "Ohne Richtlinie wächst die Gruppe über Mittag nicht mit. Lege eine Richtlinie mit "
                  "TargetTrackingScaling an (Idee A).",
                  "Without a policy the group does not grow at noon. Add a policy with TargetTrackingScaling (idea A).")


def release_ready(ctx, resources):
    """How the listener forwards, a note, because blue/green and create_before_destroy are both allowed"""
    listeners = [attributes for _, kind, attributes in resources if kind in ("aws_lb_listener", "aws_alb_listener")]
    for listener in listeners[:1]:
        weights = []
        for action in listener.get("default_action") or []:
            for forward in action.get("forward") or []:
                for group in forward.get("target_group") or []:
                    weights.append((group.get("arn", "").split("/")[-2] if "/" in group.get("arn", "") else "?",
                                    group.get("weight", 1)))
            if not weights and action.get("target_group_arn"):
                weights.append((action["target_group_arn"].split("/")[-2], 1))
        text = ", ".join(f"{name} {weight}" for name, weight in weights) or "-"
        ctx.note(f"Der Listener leitet an {len(weights)} Zielgruppe{'n' if len(weights) != 1 else ''} weiter: {text}",
                 f"The listener forwards to {len(weights)} target group{'s' if len(weights) != 1 else ''}: {text}")


def idea_b(ctx, resources):
    """The acceptance criteria of idea B that the account shows. The core runs the tasks as in part 6, so the
    private network with endpoints is an extension and shows only in notes"""
    services = receipt_services(ctx, resources)
    if not ctx.check(services, f"Die Belege laufen in {len(services)} Services auf ECS",
                     f"The receipts run in {len(services)} services on ECS",
                     "Im State steht kein aktiver Service von ECS. API und Worker gehören je in einen Service (Idee B).",
                     "The state holds no active ECS service. API and worker belong in a service each (idea B)."):
        return
    apis = [item for item in services if item.get("loadBalancers")]
    workers = [item for item in services if not item.get("loadBalancers")]
    subnets = task_zones(ctx, services)
    if subnets:
        private_network(ctx, services, subnets)
    access_rules(ctx, apis, workers)
    https_only(ctx, resources)
    dead_letters(ctx, resources)
    worker_scaling(ctx, workers)
    capacity(ctx, apis, workers)
    receipts_bucket(ctx, resources)


def access_rules(ctx, apis, workers):
    """Criterion 1: the API takes requests only from the load balancer and the workers take none. With
    public addresses in the core, the security groups are all that keeps the tasks closed"""
    ec2, elbv2 = ctx.client("ec2"), ctx.client("elbv2")

    def groups_of(services):
        ids = sorted({group for service in services for group in service.get("networkConfiguration", {})
                      .get("awsvpcConfiguration", {}).get("securityGroups", [])})
        if not ids:
            return []
        return answer_or({"SecurityGroups": []}, ec2.describe_security_groups, GroupIds=ids)["SecurityGroups"]

    balancer_groups = set()
    for service in apis:
        for target in service.get("loadBalancers", []):
            found = answer_or({"TargetGroups": []}, elbv2.describe_target_groups,
                              TargetGroupArns=[target["targetGroupArn"]])["TargetGroups"]
            arns = [arn for group in found for arn in group.get("LoadBalancerArns", [])]
            if arns:
                for balancer in answer_or({"LoadBalancers": []}, elbv2.describe_load_balancers,
                                          LoadBalancerArns=arns)["LoadBalancers"]:
                    balancer_groups.update(balancer.get("SecurityGroups", []))
    open_api = []
    for group in groups_of(apis):
        for permission in group.get("IpPermissions", []):
            sources = {pair.get("GroupId") for pair in permission.get("UserIdGroupPairs", [])}
            if (permission.get("IpRanges") or permission.get("Ipv6Ranges") or permission.get("PrefixListIds")
                    or not sources <= balancer_groups):
                open_api.append(group.get("GroupName", group["GroupId"]))
    if apis:
        ctx.check(not open_api, "Die API nimmt nur Anfragen des Load Balancers an",
                  "The API takes requests only from the load balancer",
                  f"Weitere Quellen in {', '.join(sorted(set(open_api)))}. Eingehend gehört nur die Gruppe des Load Balancers (Kriterium 1).",
                  f"Other sources in {', '.join(sorted(set(open_api)))}. Inbound belongs only to the group of the load balancer (criterion 1).")
    open_workers = [group.get("GroupName", group["GroupId"]) for group in groups_of(workers) if group.get("IpPermissions")]
    if workers:
        ctx.check(not open_workers, "Die Worker nehmen keine Anfragen an",
                  "The workers take no requests",
                  f"Eingehende Regeln in {', '.join(sorted(set(open_workers)))}. Die Worker holen ihre Arbeit aus der Queue und brauchen keine (Kriterium 1).",
                  f"Inbound rules in {', '.join(sorted(set(open_workers)))}. The workers fetch their work from the queue and need none (criterion 1).")


def receipt_services(ctx, resources):
    """The active services of the state as ECS describes them"""
    by_cluster = {}
    for _, kind, attributes in resources:
        if kind == "aws_ecs_service" and attributes.get("cluster"):
            by_cluster.setdefault(attributes["cluster"], []).append(attributes.get("name", ""))
    ecs, found = ctx.client("ecs"), []
    for cluster, names in by_cluster.items():
        # DescribeServices takes at most ten services per call
        for start in range(0, len(names), 10):
            found += answer_or({"services": []}, ecs.describe_services, cluster=cluster,
                               services=names[start:start + 10])["services"]
    return [item for item in found if item.get("status") == "ACTIVE"]


def network_of(service):
    return service.get("networkConfiguration", {}).get("awsvpcConfiguration", {})


def task_zones(ctx, services):
    """The subnets of the tasks lie in two zones, returns the subnets with their zones"""
    subnets = sorted({subnet for item in services for subnet in network_of(item).get("subnets", [])})
    if not subnets:
        ctx.check(False, "Die Tasks laufen in zwei Zonen", "The tasks run in two zones",
                  "Kein Service nennt Subnetze. Gib den Services Subnetze in zwei Zonen (Idee B).",
                  "No service names subnets. Give the services subnets in two zones (idea B).")
        return []
    zones = {item["SubnetId"]: item["AvailabilityZone"] for item in
             answer_or({"Subnets": []}, ctx.client("ec2").describe_subnets, SubnetIds=subnets)["Subnets"]}
    names = ", ".join(sorted(set(zones.values()))) or "-"
    ctx.check(len(set(zones.values())) >= 2, f"Die Tasks laufen in den Zonen {names}",
              f"The tasks run in the zones {names}",
              "Gib den Services Subnetze in zwei Zonen (Idee B).",
              "Give the services subnets in two zones (idea B).")
    return [(subnet, zones.get(subnet, "?")) for subnet in subnets]


def private_network(ctx, services, subnets):
    """Notes on the network of the tasks. In the core they run as in part 6 with a public address or behind a
    NAT gateway. The extension runs them in private subnets without a route to the internet, where every
    service of AWS needs an endpoint, so only then the notes go on to the endpoints"""
    public = [item["serviceName"] for item in services if network_of(item).get("assignPublicIp") == "ENABLED"]
    ec2 = ctx.client("ec2")
    open_ways = [subnet for subnet, _ in subnets if any(
        route.get("DestinationCidrBlock") == "0.0.0.0/0" or route.get("DestinationIpv6CidrBlock") == "::/0"
        for route in route_table(ec2, subnet).get("Routes", []))]
    if public:
        ctx.note(f"Services, deren Tasks eine öffentliche Adresse haben: {', '.join(public)}",
                 f"Services whose tasks have a public address: {', '.join(public)}")
    if open_ways:
        ctx.note(f"Subnetze der Tasks mit einer Route ins Internet: {', '.join(open_ways)}",
                 f"Subnets of the tasks with a route to the internet: {', '.join(open_ways)}")
    if public or open_ways:
        return
    ctx.note("Die Tasks laufen ohne öffentliche Adresse in Subnetzen ohne Route ins Internet, wie in der Erweiterung "
             "mit Endpunkten (Idee B)",
             "The tasks run without a public address in subnets without a route to the internet, as in the extension "
             "with endpoints (idea B)")
    receipt_endpoints(ctx, subnets)


def service_of(endpoint):
    """The short name of the service of an endpoint, ecr.api from com.amazonaws.us-east-1.ecr.api"""
    return endpoint.get("ServiceName", "").split(".", 3)[-1]


def receipt_endpoints(ctx, subnets):
    """Notes on the endpoints of tasks without a way to the internet: S3 and DynamoDB through gateway endpoints in
    the route tables of the tasks, the other services through interface endpoints with private DNS, and the
    endpoints that miss a zone of the tasks"""
    ec2 = ctx.client("ec2")
    vpc = answer_or({"Subnets": [{}]}, ec2.describe_subnets, SubnetIds=[subnets[0][0]])["Subnets"][0].get("VpcId", "")
    endpoints = [item for item in answer_or({"VpcEndpoints": []}, ec2.describe_vpc_endpoints,
                                            Filters=[{"Name": "vpc-id", "Values": [vpc]}])["VpcEndpoints"]
                 if str(item.get("State", "")).lower() == "available"]
    tables = {route_table(ec2, subnet).get("RouteTableId", "?") for subnet, _ in subnets}
    gateways = {}
    for item in endpoints:
        if item.get("VpcEndpointType") == "Gateway":
            gateways.setdefault(service_of(item), set()).update(item.get("RouteTableIds", []))
    missing = [name for name in RECEIPT_GATEWAYS if not tables <= gateways.get(name, set())]
    if missing:
        ctx.note(f"Gateway-Endpunkte fehlen in der Routentabelle der Tasks für {', '.join(missing)}. Ohne den Endpunkt "
                 "für S3 startet kein Task, denn ECR liefert die Schichten der Images aus S3 (Idee B).",
                 f"Gateway endpoints are missing in the route table of the tasks for {', '.join(missing)}. Without the "
                 "endpoint for S3 no task starts, because ECR delivers the layers of the images from S3 (idea B).")
    else:
        ctx.note("Die Tasks erreichen S3 und DynamoDB über Gateway-Endpunkte in ihrer Routentabelle",
                 "The tasks reach S3 and DynamoDB through gateway endpoints in their route table")
    interfaces = {}
    for item in endpoints:
        if item.get("VpcEndpointType") == "Interface" and item.get("PrivateDnsEnabled"):
            interfaces.setdefault(service_of(item), set()).update(item.get("SubnetIds", []))
    missing = [name for name in RECEIPT_INTERFACES if name not in interfaces]
    if missing:
        ctx.note(f"Interface-Endpunkte mit privatem DNS fehlen für {', '.join(missing)}. Ohne sie holen die Tasks kein "
                 "Image, schreiben keine Logs und erreichen Queue und Geheimnis nicht (Idee B).",
                 f"Interface endpoints with private DNS are missing for {', '.join(missing)}. Without them the tasks "
                 "fetch no image, write no logs and reach neither queue nor secret (idea B).")
    else:
        ctx.note(f"Interface-Endpunkte mit privatem DNS für {', '.join(RECEIPT_INTERFACES)}",
                 f"Interface endpoints with private DNS for {', '.join(RECEIPT_INTERFACES)}")
    used = sorted({subnet for ids in interfaces.values() for subnet in ids})
    zone_of = {item["SubnetId"]: item["AvailabilityZone"] for item in
               answer_or({"Subnets": []}, ec2.describe_subnets, SubnetIds=used)["Subnets"]} if used else {}
    zones = {zone for _, zone in subnets}
    partial = [name for name in RECEIPT_INTERFACES
               if name in interfaces and not zones <= {zone_of.get(subnet) for subnet in interfaces[name]}]
    if partial:
        ctx.note(f"Endpunkte nicht in allen Zonen der Tasks: {', '.join(partial)}. Fällt ihre Zone aus, erreichen die "
                 "Tasks diese Dienste nicht mehr. Begründe die Wahl in der README.",
                 f"Endpoints not in every zone of the tasks: {', '.join(partial)}. If their zone fails, the tasks lose "
                 "these services. Justify the choice in the README.")
    extra = sorted(set(interfaces) - set(RECEIPT_INTERFACES))
    if extra:
        ctx.note(f"Weitere Interface-Endpunkte: {', '.join(extra)}", f"More interface endpoints: {', '.join(extra)}")


def https_only(ctx, resources):
    """The load balancer speaks HTTPS with a certificate, HTTP redirects to it, and the API answers over HTTPS"""
    listeners = [attributes for _, kind, attributes in resources if kind in ("aws_lb_listener", "aws_alb_listener")]
    secure = [item for item in listeners if item.get("protocol") == "HTTPS" and item.get("certificate_arn")]
    plain = [item for item in listeners if item.get("protocol") == "HTTP"]
    direct = [item for item in plain if not any(
        action.get("type") == "redirect" and any(target.get("protocol") == "HTTPS" for target in action.get("redirect") or [])
        for action in item.get("default_action") or [])]
    ctx.check(secure and not direct, "Der Load Balancer spricht HTTPS mit einem Zertifikat und leitet HTTP darauf um",
              "The load balancer speaks HTTPS with a certificate and redirects HTTP to it",
              f"Listener mit HTTPS: {len(secure)}, mit HTTP ohne Umleitung: {len(direct)}. Belege gehen nur "
              "verschlüsselt über das Netz, HTTP leitet mit 301 auf HTTPS um (Idee B).",
              f"Listeners with HTTPS: {len(secure)}, with HTTP and no redirect: {len(direct)}. Receipts travel only "
              "encrypted, HTTP redirects to HTTPS with 301 (idea B).")
    balancers = [attributes.get("dns_name", "") for _, kind, attributes in resources
                 if kind in ("aws_lb", "aws_alb") and attributes.get("dns_name")]
    if not (secure and balancers):
        return
    status, body = http_json(f"https://{balancers[0]}/status", insecure=True)
    state = body.get("status", "?") if isinstance(body, dict) else "-"
    if isinstance(body, dict):
        detail = (f"HTTP {status}. /status meldet degraded, wenn die API Bucket, Tabelle, Queue oder Geheimnis nicht "
                  "erreicht, oft fehlt dann eine Einstellung oder in privaten Subnetzen ein Endpunkt (Idee B).",
                  f"HTTP {status}. /status reports degraded when the API cannot reach bucket, table, queue or secret, "
                  "often a setting is missing, or an endpoint in private subnets (idea B).")
    else:
        # The load balancer answers itself while no task of the API is healthy
        detail = (f"HTTP {status} vom Load Balancer ohne Antwort der API. Direkt nach tofu apply starten die Tasks noch, "
                  "im Test dauerte das rund drei Minuten. Wiederhole den Check danach (Idee B).",
                  f"HTTP {status} from the load balancer without an answer of the API. Right after tofu apply the tasks "
                  "are still starting, in the test it took about three minutes. Run the check again then (idea B).")
    ctx.check(status == 200 and state == "ok", f"Die API antwortet über HTTPS auf /status mit {state}",
              f"The API answers /status over HTTPS with {state}", *detail)
    if isinstance(body, dict):
        switched = sorted(name for name, on in (body.get("extensions") or {}).items() if on)
        ctx.note(f"Version {body.get('version', '?')}, Erweiterungen: {', '.join(switched) or 'keine'}",
                 f"Version {body.get('version', '?')}, extensions: {', '.join(switched) or 'none'}")


def dead_letters(ctx, resources):
    """A queue hands a receipt to a dead-letter queue after at most three attempts, the dead-letter queue keeps it
    14 days and an alarm with a topic watches it"""
    sqs = ctx.client("sqs")
    found = []
    for _, kind, attributes in resources:
        if kind != "aws_sqs_queue" or not attributes.get("url"):
            continue
        values = answer_or({"Attributes": {}}, sqs.get_queue_attributes, QueueUrl=attributes["url"],
                           AttributeNames=["RedrivePolicy", "VisibilityTimeout"]).get("Attributes", {})
        if values.get("RedrivePolicy"):
            try:
                policy = json.loads(values["RedrivePolicy"])
            except ValueError:
                policy = {}
            found.append((attributes.get("name", "?"), policy, values.get("VisibilityTimeout", "?")))
    if not ctx.check(found, "Eine Queue gibt gescheiterte Belege an eine Dead-Letter-Queue weiter",
                     "A queue hands failed receipts to a dead-letter queue",
                     "Keine Queue im State hat eine Redrive Policy. Ohne sie holt der Worker einen kaputten Beleg "
                     "immer wieder, bis die Queue ihn nach Ablauf der Aufbewahrung löscht (Idee B).",
                     "No queue in the state has a redrive policy. Without it the worker fetches a broken receipt "
                     "again and again until the queue deletes it at the end of the retention (idea B)."):
        return
    name, policy, visibility = found[0]
    attempts = int(policy.get("maxReceiveCount", 0) or 0)
    ctx.check(0 < attempts <= MOST_ATTEMPTS, f"Die Queue {name} gibt einen Beleg nach {attempts} Versuchen weiter",
              f"The queue {name} hands a receipt on after {attempts} attempts",
              f"Setze maxReceiveCount auf höchstens {MOST_ATTEMPTS} (Idee B).",
              f"Set maxReceiveCount to at most {MOST_ATTEMPTS} (idea B).")
    ctx.note(f"Visibility Timeout der Queue {name}: {visibility} s", f"Visibility timeout of the queue {name}: {visibility} s")
    dead = str(policy.get("deadLetterTargetArn", "")).split(":")[-1]
    url = answer_or({}, sqs.get_queue_url, QueueName=dead).get("QueueUrl", "") if dead else ""
    retention = int(answer_or({"Attributes": {}}, sqs.get_queue_attributes, QueueUrl=url,
                              AttributeNames=["MessageRetentionPeriod"]).get("Attributes", {})
                    .get("MessageRetentionPeriod", 0) or 0) if url else 0
    ctx.check(retention >= DEAD_RETENTION, f"Die Dead-Letter-Queue {dead or '-'} behält Nachrichten {retention / 86400:g} Tage",
              f"The dead-letter queue {dead or '-'} keeps messages for {retention / 86400:g} days",
              "Setze message_retention_seconds auf 1209600, 14 Tage. Die Frist zählt ab dem ersten Eintreffen in der "
              "Queue, nicht ab dem Wechsel in die Dead-Letter-Queue (Idee B).",
              "Set message_retention_seconds to 1209600, 14 days. The period counts from the first arrival in the "
              "queue, not from the move to the dead-letter queue (idea B).")
    names = [attributes.get("alarm_name", "") for _, kind, attributes in resources if kind == "aws_cloudwatch_metric_alarm"]
    alarms_found = answer_or({"MetricAlarms": []}, ctx.client("cloudwatch").describe_alarms,
                             AlarmNames=names[:100])["MetricAlarms"] if names else []
    watching = []
    for alarm in alarms_found:
        dimensions = list(alarm.get("Dimensions", []))
        for metric in alarm.get("Metrics", []):
            dimensions += metric.get("MetricStat", {}).get("Metric", {}).get("Dimensions", [])
        if any(item.get("Name") == "QueueName" and item.get("Value") == dead for item in dimensions) and \
                any(":sns:" in action for action in alarm.get("AlarmActions", [])):
            watching.append(alarm["AlarmName"])
    ctx.check(watching, f"Ein Alarm mit Topic wacht über die Dead-Letter-Queue{': ' + watching[0] if watching else ''}",
              f"An alarm with a topic watches the dead-letter queue{': ' + watching[0] if watching else ''}",
              f"Kein Alarm auf {dead or 'die Dead-Letter-Queue'} meldet sich bei einem Topic. Nimm "
              "ApproximateNumberOfMessagesVisible mit dem Schwellwert 1 (Idee B).",
              f"No alarm on {dead or 'the dead-letter queue'} reports to a topic. Use ApproximateNumberOfMessagesVisible "
              "with the threshold 1 (idea B).")


def worker_scaling(ctx, workers):
    """Target tracking on the receipts waiting per worker between one and eight workers, the scaling activities
    as a note for acceptance criterion 5"""
    if not ctx.check(workers, f"{len(workers)} Service{'s' if len(workers) != 1 else ''} ohne Load Balancer für die Worker",
                     f"{len(workers)} service{'s' if len(workers) != 1 else ''} without a load balancer for the workers",
                     "Jeder Service im State hängt an einem Load Balancer. Die Worker holen Nachrichten und brauchen "
                     "keinen (Idee B).",
                     "Every service in the state sits behind a load balancer. The workers fetch messages and need "
                     "none (idea B)."):
        return
    scaling = ctx.client("application-autoscaling")
    for service in workers:
        name = service["serviceName"]
        resource = f"service/{service['clusterArn'].split('/')[-1]}/{name}"
        policies = answer_or({"ScalingPolicies": []}, scaling.describe_scaling_policies, ServiceNamespace="ecs",
                             ResourceId=resource)["ScalingPolicies"]
        on_queue = [item for item in policies if item.get("PolicyType") == "TargetTrackingScaling" and "AWS/SQS" in json.dumps(
            item.get("TargetTrackingScalingPolicyConfiguration", {}).get("CustomizedMetricSpecification", {}))]
        ctx.check(on_queue, f"Target Tracking skaliert {name} nach den wartenden Belegen",
                  f"Target tracking scales {name} by the waiting receipts",
                  "Ohne Richtlinie auf die Queue wachsen die Worker am Monatsende nicht mit. Teile die sichtbaren "
                  "Nachrichten der Queue durch RunningTaskCount aus Container Insights (Idee B).",
                  "Without a policy on the queue the workers do not grow at the end of the month. Divide the visible "
                  "messages of the queue by RunningTaskCount from Container Insights (idea B).")
        targets = answer_or({"ScalableTargets": []}, scaling.describe_scalable_targets, ServiceNamespace="ecs",
                            ResourceIds=[resource])["ScalableTargets"]
        low, high = (targets[0]["MinCapacity"], targets[0]["MaxCapacity"]) if targets else (0, 0)
        stepping = [item for item in policies if item.get("PolicyType") == "StepScaling"]
        ctx.check(targets and low < high <= MOST_WORKERS and (low >= 1 or stepping),
                  f"{name} skaliert zwischen {low} und {high} Workern", f"{name} scales between {low} and {high} workers",
                  f"Erlaubt sind ein bis {MOST_WORKERS} Worker mit aws_appautoscaling_target. Mit dem Minimum 0 braucht "
                  "der erste Worker eine Richtlinie mit Step Scaling (Idee B).",
                  f"Allowed are one to {MOST_WORKERS} workers with aws_appautoscaling_target. With the minimum 0 the "
                  "first worker needs a policy with step scaling (idea B).")
        if targets:
            activities(ctx, scaling, resource, low, service.get("createdAt"))


def activities(ctx, scaling, resource, low, since=None):
    """The way of the workers up to their highest count and back to the minimum, from the scaling activities.
    Application Auto Scaling keeps the activities of a service that had the same name before, only those after
    the creation of this service count"""
    found = answer_or({"ScalingActivities": []}, scaling.describe_scaling_activities, ServiceNamespace="ecs",
                      ResourceId=resource)["ScalingActivities"]
    steps = []
    for item in found:
        match = re.search(r"desired count to (\d+)", item.get("Description", ""))
        if match and item.get("StatusCode") in ("Successful", "InProgress") and (since is None or item["StartTime"] >= since):
            steps.append((item["StartTime"], int(match.group(1))))
    steps.sort(key=lambda step: step[0])
    if not steps:
        ctx.note("Noch keine Skalierungsaktivitäten der Worker", "No scaling activities of the workers yet")
        return
    top = max(count for _, count in steps)
    index = next(number for number, (_, count) in enumerate(steps) if count == top)
    reached = steps[index][0]
    back = next((moment for moment, count in steps[index + 1:] if count <= low), None)
    if back is None:
        ctx.note(f"Skalierungsaktivitäten der Worker: {top} ab {local(reached)}, noch nicht zurück beim Minimum {low}",
                 f"Scaling activities of the workers: {top} from {local(reached)}, not back at the minimum {low} yet")
        return
    minutes = round((back - reached).total_seconds() / 60)
    ctx.note(f"Skalierungsaktivitäten der Worker: {top} ab {local(reached)}, wieder {low} ab {local(back)}, "
             f"{minutes} Minuten später",
             f"Scaling activities of the workers: {top} from {local(reached)}, back to {low} from {local(back)}, "
             f"{minutes} minutes later")


def strategy(ctx, service):
    """The capacity providers of a service as {name: (base, weight)}, a service without its own strategy uses the
    default of its cluster"""
    if service.get("launchType") == "FARGATE":
        return {"FARGATE": (0, 1)}
    items = service.get("capacityProviderStrategy") or []
    if not items:
        cluster = answer_or({"clusters": [{}]}, ctx.client("ecs").describe_clusters,
                            clusters=[service.get("clusterArn", "")])["clusters"]
        items = (cluster[0] if cluster else {}).get("defaultCapacityProviderStrategy") or []
    return {item["capacityProvider"]: (item.get("base", 0), item.get("weight", 0)) for item in items}


def capacity(ctx, apis, workers):
    """The API runs only on Fargate, the first worker on Fargate and every further one on Fargate Spot"""
    ecs = ctx.client("ecs")
    for service in apis:
        providers = strategy(ctx, service)
        ctx.check(providers and set(providers) <= {"FARGATE"}, f"Die API {service['serviceName']} läuft nur auf Fargate",
                  f"The API {service['serviceName']} runs only on Fargate",
                  f"Kapazität: {', '.join(sorted(providers)) or '-'}. Spot darf einen Task jederzeit beenden, der Upload "
                  "am Monatsende darf nicht scheitern (Idee B).",
                  f"Capacity: {', '.join(sorted(providers)) or '-'}. Spot may end a task at any time, and the upload at "
                  "the end of the month must not fail (idea B).")
    for service in workers:
        providers = strategy(ctx, service)
        base, weight = providers.get("FARGATE", (0, 0))
        text = ", ".join(f"{name} base {first} weight {second}" for name, (first, second) in sorted(providers.items())) or "-"
        ctx.check(base >= 1 and weight == 0 and providers.get("FARGATE_SPOT", (0, 0))[1] > 0,
                  f"Der erste Worker von {service['serviceName']} läuft auf Fargate, jeder weitere auf Fargate Spot",
                  f"The first worker of {service['serviceName']} runs on Fargate, every further one on Fargate Spot",
                  f"Strategie: {text}. Gib FARGATE die Basis 1 und das Gewicht 0 und FARGATE_SPOT ein Gewicht, der "
                  "Cluster braucht beide Capacity Provider (Idee B).",
                  f"Strategy: {text}. Give FARGATE the base 1 and the weight 0 and FARGATE_SPOT a weight, the cluster "
                  "needs both capacity providers (idea B).")
        arns = answer_or({"taskArns": []}, ecs.list_tasks, cluster=service.get("clusterArn", ""),
                         serviceName=service["serviceName"], desiredStatus="RUNNING")["taskArns"]
        tasks = answer_or({"tasks": []}, ecs.describe_tasks, cluster=service.get("clusterArn", ""),
                          tasks=arns[:100])["tasks"] if arns else []
        counts = {}
        for task in tasks:
            kind = task.get("capacityProviderName") or task.get("launchType", "?")
            counts[kind] = counts.get(kind, 0) + 1
        ctx.note(f"Laufende Worker von {service['serviceName']}: "
                 f"{', '.join(f'{count} auf {name}' for name, count in sorted(counts.items())) or 'keine'}",
                 f"Running workers of {service['serviceName']}: "
                 f"{', '.join(f'{count} on {name}' for name, count in sorted(counts.items())) or 'none'}")


def receipts_bucket(ctx, resources):
    """The bucket of the receipts keeps versions and deletes receipts at the earliest after eleven years"""
    names = sorted({str(value) for _, name, value in environments(resources) if name == "RECEIPTS_BUCKET" and value})
    if not names:
        ctx.note("Keine Task-Definition nennt RECEIPTS_BUCKET", "No task definition names RECEIPTS_BUCKET")
        return
    name = names[0]
    s3 = ctx.client("s3", bucket_region(ctx, name))
    status = answer_or({}, s3.get_bucket_versioning, Bucket=name).get("Status", "")
    ctx.check(status == "Enabled", f"Der Bucket {name} hat die Versionierung eingeschaltet",
              f"The bucket {name} has versioning turned on",
              "Schalte die Versionierung mit der CLI ein, sie schützt Belege vor dem Überschreiben und Löschen "
              "(Pflichtblock 3).",
              "Turn on versioning with the CLI, it protects receipts from being overwritten or deleted (mandatory block 3).")
    days = []
    for rule in answer_or({"Rules": []}, s3.get_bucket_lifecycle_configuration, Bucket=name)["Rules"]:
        if rule.get("Status") != "Enabled":
            continue
        found = rule.get("Filter", {})
        prefix = found.get("Prefix", found.get("And", {}).get("Prefix", rule.get("Prefix", ""))) or ""
        # A rule for the whole bucket or for receipts/ deletes receipts
        if not "receipts/".startswith(prefix):
            continue
        days += [value for value in (rule.get("Expiration", {}).get("Days"),
                                     rule.get("NoncurrentVersionExpiration", {}).get("NoncurrentDays")) if value]
    shortest = min(days) if days else 0
    ctx.check(days and shortest >= KEEP_DAYS,
              f"Die Lifecycle-Regel für receipts/ löscht Belege frühestens nach {shortest or '-'} Tagen",
              f"The lifecycle rule for receipts/ deletes receipts after {shortest or '-'} days at the earliest",
              f"Belege bleiben nach Art. 958f OR zehn Jahre ab dem Ende des Geschäftsjahres. S3 zählt ab dem Upload, "
              f"die Regel braucht deshalb mindestens {KEEP_DAYS} Tage, auch für ältere Versionen (Pflichtblock 3).",
              f"Swiss law keeps receipts ten years from the end of the business year (Art. 958f CO). S3 counts from "
              f"the upload, so the rule needs at least {KEEP_DAYS} days, for older versions too (mandatory block 3).")


def idea_c(ctx, resources):
    """The acceptance criteria of idea C that the account shows"""
    functions = registration_functions(resources)
    if not ctx.check(functions, f"Die Anmeldung läuft in {len(functions)} Funktionen von Lambda",
                     f"The registration runs in {len(functions)} Lambda functions",
                     "Im State steht keine Funktion mit dem Handler web.handler, confirm.handler oder report.handler. "
                     "Die Funktionen kommen aus apps/registration (Idee C).",
                     "The state holds no function with the handler web.handler, confirm.handler or report.handler. "
                     "The functions come from apps/registration (idea C)."):
        return
    lam = ctx.client("lambda")
    settings = {role: answer_or({}, lam.get_function_configuration, FunctionName=name) for role, name in functions.items()}
    in_vpc = [functions[role] for role, found in settings.items() if (found.get("VpcConfig") or {}).get("SubnetIds")]
    ctx.check(not in_vpc, "Die Funktionen laufen ohne VPC und erreichen die Dienste über ihre öffentlichen Endpunkte",
              "The functions run without a VPC and reach the services through their public endpoints",
              f"In einer VPC: {', '.join(in_vpc)}. Ohne NAT-Gateway oder Endpunkte erreichen sie dort weder DynamoDB "
              "noch SQS (Idee C).",
              f"In a VPC: {', '.join(in_vpc)}. Without a NAT gateway or endpoints they reach neither DynamoDB nor SQS "
              "there (idea C).")
    reserved_environments(ctx, lam, functions)
    if "web" in functions:
        live_api(ctx, lam, resources, functions["web"])
        web_alarm(ctx, resources, functions["web"])
    confirmations_queue(ctx, lam, resources, functions.get("confirm"))
    if "report" in functions:
        morning_report(ctx, resources, settings["report"].get("FunctionArn", ""))
    extensions_of_c(ctx, lam, resources, functions)


def registration_functions(resources):
    """The functions of the state by the handler that apps/registration gives them, web, confirm, report and stats"""
    found = {}
    for _, kind, attributes in resources:
        handler = str(attributes.get("handler", ""))
        if kind == "aws_lambda_function" and handler.endswith(".handler"):
            role = handler.split(".")[0]
            if role in ("web", "confirm", "report", "stats"):
                found[role] = attributes.get("function_name", "")
    return found


def reserved_environments(ctx, lam, functions):
    """Every function reserves environments, together at most the ten that the Readme of the lab names"""
    reserved = {name: answer_or({}, lam.get_function_concurrency, FunctionName=name).get("ReservedConcurrentExecutions")
                for name in functions.values()}
    missing = [name for name, count in reserved.items() if not count]
    total = sum(count or 0 for count in reserved.values())
    shown = ", ".join(f"{name.split('-')[-1]} {count or '-'}" for name, count in sorted(reserved.items()))
    ctx.check(not missing and total <= LAB_ENVIRONMENTS,
              f"Die Funktionen reservieren zusammen {total} Umgebungen ({shown})",
              f"The functions reserve {total} environments together ({shown})",
              f"Ohne Reservierung: {', '.join(missing) or '-'}. Jede Funktion braucht reserved_concurrent_executions, "
              f"zusammen höchstens {LAB_ENVIRONMENTS} für das ganze Konto (Idee C).",
              f"Without a reservation: {', '.join(missing) or '-'}. Every function needs reserved_concurrent_executions, "
              f"together at most {LAB_ENVIRONMENTS} for the whole account (idea C).")


def live_api(ctx, lam, resources, web):
    """web keeps numbered versions behind an alias, the HTTP API calls the alias, its stage throttles, and the
    function answers /status over HTTPS"""
    aliases = answer_or({"Aliases": []}, lam.list_aliases, FunctionName=web)["Aliases"]
    numbered = [item for item in aliases if str(item.get("FunctionVersion", "")).isdigit()]
    names = ", ".join(f"{item['Name']} {item['FunctionVersion']}" for item in numbered) or "-"
    ctx.check(numbered, f"web hat einen Alias auf eine Version: {names}", f"web has an alias on a version: {names}",
              "Setze publish = true und lege einen Alias wie live auf die Version. Ein Rollback zeigt mit dem Alias "
              "auf die Version davor, ohne neues Deployment (Idee C).",
              "Set publish = true and put an alias such as live on the version. A rollback points the alias to the "
              "version before, without a new deployment (idea C).")
    alias_names = {item["Name"] for item in numbered}
    targets = [str(attributes.get("integration_uri", "")) for _, kind, attributes in resources
               if kind == "aws_apigatewayv2_integration"]
    on_alias = [uri for uri in targets if any(f"function:{web}:{name}" in uri for name in alias_names)]
    ctx.check(on_alias, "Die HTTP API ruft web über den Alias auf", "The HTTP API calls web through the alias",
              f"Integrationen im State: {len(targets)}, keine zeigt auf {web}:<Alias>. Nimm invoke_arn des Alias, "
              "sonst trifft ein Rollback die API nicht (Idee C).",
              f"Integrations in the state: {len(targets)}, none points to {web}:<alias>. Use the invoke_arn of the "
              "alias, otherwise a rollback misses the API (idea C).")
    apis = sorted({attributes.get("api_id", "") for _, kind, attributes in resources
                   if kind == "aws_apigatewayv2_stage" and attributes.get("api_id")})
    if not apis:
        ctx.check(False, "Eine Stage der HTTP API", "A stage of the HTTP API",
                  "Im State steht keine Stage einer HTTP API (Idee C).", "The state holds no stage of an HTTP API (idea C).")
        return
    gateway = ctx.client("apigatewayv2")
    stages = answer_or({"Items": []}, gateway.get_stages, ApiId=apis[0])["Items"]
    limits = [(item.get("StageName"), item.get("DefaultRouteSettings", {}).get("ThrottlingRateLimit"),
               item.get("DefaultRouteSettings", {}).get("ThrottlingBurstLimit")) for item in stages]
    throttled = [(name, rate, burst) for name, rate, burst in limits if rate and burst]
    shown = ", ".join(f"{name} {rate:g}/s, Burst {burst}" for name, rate, burst in throttled) or "-"
    ctx.check(throttled, f"Die Stage drosselt die Anfragen: {shown}", f"The stage throttles the requests: {shown}",
              "Setze in default_route_settings throttling_rate_limit und throttling_burst_limit. Die Stage antwortet "
              "dann mit 429, bevor Lambda keine Umgebung mehr frei hat (Idee C).",
              "Set throttling_rate_limit and throttling_burst_limit in default_route_settings. The stage then answers "
              "429 before Lambda runs out of environments (idea C).")
    endpoint = answer_or({}, gateway.get_api, ApiId=apis[0]).get("ApiEndpoint", "")
    if not endpoint:
        return
    status, body = http_json(f"{endpoint}/status")
    state = body.get("status", "?") if isinstance(body, dict) else "-"
    ctx.check(status == 200 and state == "ok", f"web antwortet über HTTPS auf /status mit {state}",
              f"web answers /status over HTTPS with {state}",
              f"HTTP {status}. /status meldet degraded, wenn web Tabelle, Bucket, Queue oder Geheimnis nicht erreicht, "
              "oft fehlt eine Einstellung oder offers.json im Bucket (Idee C).",
              f"HTTP {status}. /status reports degraded when web cannot reach table, bucket, queue or secret, often a "
              "setting or offers.json in the bucket is missing (idea C).")
    if isinstance(body, dict):
        ctx.note(f"Version {body.get('version', '?')}, Warteliste: {body.get('backends', {}).get('waitlist', '?')}",
                 f"Version {body.get('version', '?')}, waiting list: {body.get('backends', {}).get('waitlist', '?')}")


def web_alarm(ctx, resources, web):
    """An alarm with a topic watches the errors of web, as a faulty release causes them"""
    names = [attributes.get("alarm_name", "") for _, kind, attributes in resources if kind == "aws_cloudwatch_metric_alarm"]
    found = answer_or({"MetricAlarms": []}, ctx.client("cloudwatch").describe_alarms,
                      AlarmNames=names[:100])["MetricAlarms"] if names else []
    watching = [item["AlarmName"] for item in found if item.get("MetricName") == "Errors"
                and any(dimension.get("Name") == "FunctionName" and dimension.get("Value") == web
                        for dimension in item.get("Dimensions", []))
                and any(":sns:" in action for action in item.get("AlarmActions", []))]
    ctx.check(watching, f"Ein Alarm mit Topic wacht über die Fehler von web{': ' + watching[0] if watching else ''}",
              f"An alarm with a topic watches the errors of web{': ' + watching[0] if watching else ''}",
              f"Kein Alarm auf Errors mit FunctionName {web} meldet sich bei einem Topic. Er meldet ein fehlerhaftes "
              "Release, auf das der Rollback folgt (Idee C).",
              f"No alarm on Errors with FunctionName {web} reports to a topic. It reports a faulty release, which the "
              "rollback follows (idea C).")


def confirmations_queue(ctx, lam, resources, confirm):
    """The confirmations run through a queue with a dead-letter queue after at most three attempts, which keeps
    messages 14 days under the watch of an alarm, and confirm takes at most two batches at once"""
    sqs = ctx.client("sqs")
    found = []
    for _, kind, attributes in resources:
        if kind != "aws_sqs_queue" or not attributes.get("url"):
            continue
        values = answer_or({"Attributes": {}}, sqs.get_queue_attributes, QueueUrl=attributes["url"],
                           AttributeNames=["RedrivePolicy", "QueueArn"]).get("Attributes", {})
        if values.get("RedrivePolicy"):
            try:
                found.append((attributes.get("name", "?"), values.get("QueueArn", ""), json.loads(values["RedrivePolicy"])))
            except ValueError:
                pass
    if not ctx.check(found, "Die Bestätigungen laufen durch eine Queue mit Dead-Letter-Queue",
                     "The confirmations run through a queue with a dead-letter queue",
                     "Keine Queue im State hat eine Redrive Policy. Ohne sie versucht confirm eine kaputte Nachricht, "
                     "bis die Queue sie nach Ablauf der Aufbewahrung löscht (Idee C).",
                     "No queue in the state has a redrive policy. Without it confirm tries a broken message until the "
                     "queue deletes it at the end of the retention (idea C)."):
        return
    name, queue_arn, policy = found[0]
    attempts = int(policy.get("maxReceiveCount", 0) or 0)
    dead = str(policy.get("deadLetterTargetArn", "")).split(":")[-1]
    url = answer_or({}, sqs.get_queue_url, QueueName=dead).get("QueueUrl", "") if dead else ""
    retention = int(answer_or({"Attributes": {}}, sqs.get_queue_attributes, QueueUrl=url,
                              AttributeNames=["MessageRetentionPeriod"]).get("Attributes", {})
                    .get("MessageRetentionPeriod", 0) or 0) if url else 0
    ctx.check(0 < attempts <= MOST_ATTEMPTS and retention >= DEAD_RETENTION,
              f"{name} gibt eine Nachricht nach {attempts} Versuchen an {dead or '-'} weiter, die sie "
              f"{retention / 86400:g} Tage behält",
              f"{name} hands a message to {dead or '-'} after {attempts} attempts, which keeps it {retention / 86400:g} days",
              f"Setze maxReceiveCount auf höchstens {MOST_ATTEMPTS} und message_retention_seconds der Dead-Letter-Queue "
              "auf 1209600, 14 Tage (Idee C).",
              f"Set maxReceiveCount to at most {MOST_ATTEMPTS} and message_retention_seconds of the dead-letter queue "
              "to 1209600, 14 days (idea C).")
    names = [attributes.get("alarm_name", "") for _, kind, attributes in resources if kind == "aws_cloudwatch_metric_alarm"]
    alarms_found = answer_or({"MetricAlarms": []}, ctx.client("cloudwatch").describe_alarms,
                             AlarmNames=names[:100])["MetricAlarms"] if names else []
    watching = [item["AlarmName"] for item in alarms_found
                if any(dimension.get("Name") == "QueueName" and dimension.get("Value") == dead
                       for dimension in item.get("Dimensions", []))
                and any(":sns:" in action for action in item.get("AlarmActions", []))]
    ctx.check(watching, f"Ein Alarm mit Topic wacht über die Dead-Letter-Queue{': ' + watching[0] if watching else ''}",
              f"An alarm with a topic watches the dead-letter queue{': ' + watching[0] if watching else ''}",
              f"Kein Alarm auf {dead or 'die Dead-Letter-Queue'} meldet sich bei einem Topic. Nimm "
              "ApproximateNumberOfMessagesVisible mit dem Schwellwert 1 (Idee C).",
              f"No alarm on {dead or 'the dead-letter queue'} reports to a topic. Use ApproximateNumberOfMessagesVisible "
              "with the threshold 1 (idea C).")
    if not confirm:
        return
    mappings = [item for item in answer_or({"EventSourceMappings": []}, lam.list_event_source_mappings,
                                           FunctionName=confirm)["EventSourceMappings"]
                if item.get("EventSourceArn") == queue_arn]
    most = (mappings[0].get("ScalingConfig") or {}).get("MaximumConcurrency") if mappings else None
    ctx.check(mappings and most and most <= CONFIRM_CONCURRENCY,
              f"confirm holt die Bestätigungen aus {name} mit höchstens {most or '-'} Umgebungen gleichzeitig",
              f"confirm takes the confirmations from {name} with at most {most or '-'} environments at once",
              f"Verbinde Queue und confirm mit aws_lambda_event_source_mapping und setze in scaling_config "
              f"maximum_concurrency auf höchstens {CONFIRM_CONCURRENCY} (Idee C).",
              f"Connect queue and confirm with aws_lambda_event_source_mapping and set maximum_concurrency in "
              f"scaling_config to at most {CONFIRM_CONCURRENCY} (idea C).")
    if mappings and "ReportBatchItemFailures" not in (mappings[0].get("FunctionResponseTypes") or []):
        ctx.note("Ohne ReportBatchItemFailures kommt bei einem Fehler der ganze Batch zurück in die Queue",
                 "Without ReportBatchItemFailures a failure sends the whole batch back to the queue")


def morning_report(ctx, resources, report_arn):
    """EventBridge Scheduler calls report every morning at 6.00 in the time of Bern"""
    scheduler = ctx.client("scheduler")
    found = []
    for _, kind, attributes in resources:
        if kind != "aws_scheduler_schedule":
            continue
        item = answer_or({}, scheduler.get_schedule, Name=attributes.get("name", ""),
                         GroupName=attributes.get("group_name") or "default")
        if item:
            found.append(item)
    daily = [item for item in found if item.get("Target", {}).get("Arn", "").split(":")[:7] == report_arn.split(":")[:7]
             and str(item.get("ScheduleExpression", "")).startswith("cron(")
             and item.get("ScheduleExpressionTimezone") == REPORT_ZONE and item.get("State") == "ENABLED"]
    shown = ", ".join(f"{item['Name']} {item['ScheduleExpression']} {item.get('ScheduleExpressionTimezone', 'UTC')}"
                      for item in found) or "-"
    at_six = [item for item in daily if re.match(r"cron\(0 6 ", item["ScheduleExpression"])]
    ctx.check(at_six, f"Der Scheduler ruft report jeden Morgen um 6.00 Uhr in {REPORT_ZONE} auf",
              f"The scheduler calls report every morning at 6:00 in {REPORT_ZONE}",
              f"Zeitpläne im State: {shown}. Nimm cron(0 6 * * ? *) mit schedule_expression_timezone = "
              f"\"{REPORT_ZONE}\", dann bleibt der Bericht auch nach der Umstellung auf Sommerzeit um 6.00 Uhr (Idee C).",
              f"Schedules in the state: {shown}. Use cron(0 6 * * ? *) with schedule_expression_timezone = "
              f"\"{REPORT_ZONE}\", then the report stays at 6:00 also after the change to summer time (idea C).")


def extensions_of_c(ctx, lam, resources, functions):
    """Which extensions the state shows, as a note for the README"""
    kinds = {kind for _, kind, _ in resources}
    shown = []
    if "aws_sfn_state_machine" in kinds:
        shown.append("Warteliste/waiting list")
    if "stats" in functions:
        shown.append("stats")
    if "web" in functions:
        weights = [item.get("RoutingConfig", {}).get("AdditionalVersionWeights") for item in
                   answer_or({"Aliases": []}, lam.list_aliases, FunctionName=functions["web"])["Aliases"]]
        if any(weights):
            shown.append("Canary " + ", ".join(f"{version} {share:.0%}" for found in weights if found
                                               for version, share in found.items()))
    if "aws_dynamodb_table_export" in kinds or "aws_athena_workgroup" in kinds:
        shown.append("Export/Athena")
    ctx.note(f"Erweiterungen im State: {', '.join(shown) or 'keine'}", f"Extensions in the state: {', '.join(shown) or 'none'}")


def final(ctx, states, resources, code, account, idea):
    """After tofu destroy in every root module: empty states, nothing that costs by the hour, no replication left"""
    left = [address for address, _, _ in resources]
    if states:
        detail = (f"Noch im State: {', '.join(left[:6])}. Rufe tofu destroy in jedem Wurzelmodul auf (Das Projekt).",
                  f"Still in the state: {', '.join(left[:6])}. Run tofu destroy in every root module (The project).")
    else:
        # Without a state the check cannot tell an empty stack from a lost one
        detail = ("Kein State des Projekts gefunden. Lass den Bucket für den State stehen, bis der Check mit --final "
                  "gelaufen ist (Das Projekt).",
                  "No state of the project found. Keep the bucket for the state until the check with --final has run "
                  "(The project).")
    ctx.check(states and not left, "Die States des Projekts enthalten keine Ressourcen mehr",
              "The states of the project hold no resources any more", *detail)
    drivers = cost_drivers(ctx)
    ctx.check(not drivers, "In beiden Regionen läuft nichts mehr, das pro Stunde kostet",
              "Nothing that costs by the hour runs in either region", "; ".join(drivers)[:400], "; ".join(drivers)[:400])
    if idea == "d":
        final_d(ctx, code, account)
    remains(ctx, code)


def final_d(ctx, code, account):
    """Idea D: no backups replicate into us-west-2 any more and no new file would replicate"""
    replicating = []
    for region in REGIONS:
        backups = answer_or({"DBInstanceAutomatedBackups": []},
                            ctx.client("rds", region).describe_db_instance_automated_backups)
        replicating += [f"{item.get('DBInstanceIdentifier', '?')} ({region})" for item in
                        backups["DBInstanceAutomatedBackups"] if item.get("Status") == "replicating"]
    rules = answer_or({}, ctx.client("s3").get_bucket_replication, Bucket=f"coe-{code}-files-{account}") \
        .get("ReplicationConfiguration", {}).get("Rules", [])
    ctx.check(not replicating and not rules, "Keine Replikation des Projekts läuft mehr",
              "No replication of the project is left",
              f"Backups: {', '.join(replicating) or '-'}, Regeln im Bucket der Dateien: {len(rules)}. "
              "tofu destroy im Wurzelmodul für us-east-1 beendet beides (Idee D).",
              f"Backups: {', '.join(replicating) or '-'}, rules in the bucket of the files: {len(rules)}. "
              "tofu destroy in the root module for us-east-1 ends both (idea D).")


def remains(ctx, code):
    """What stays for nothing or for cents, with its size"""
    for name in project_buckets(ctx, code):
        s3 = ctx.client("s3", bucket_region(ctx, name))
        count = size = 0
        for page in s3.get_paginator("list_object_versions").paginate(Bucket=name):
            for item in page.get("Versions", []):
                count += 1
                size += item.get("Size", 0)
            if count >= MAX_OBJECTS:
                break
        ctx.note(f"Bleibt: Bucket {name} mit {count} Version{'' if count == 1 else 'en'}, {size / 1e6:.1f} MB",
                 f"Stays: bucket {name} with {count} version{'' if count == 1 else 's'}, {size / 1e6:.1f} MB")
    for region in REGIONS:
        ecr = ctx.client("ecr", region)
        for repository in answer_or({"repositories": []}, ecr.describe_repositories)["repositories"]:
            if not repository["repositoryName"].startswith(f"coe-{code}-"):
                continue
            images = answer_or({"imageDetails": []}, ecr.describe_images,
                               repositoryName=repository["repositoryName"])["imageDetails"]
            size = sum(item.get("imageSizeInBytes", 0) for item in images)
            ctx.note(f"Bleibt: Repository {repository['repositoryName']} in {region} mit {len(images)} "
                     f"Image{'' if len(images) == 1 else 's'}, {size / 1e6:.0f} MB",
                     f"Stays: repository {repository['repositoryName']} in {region} with {len(images)} "
                     f"image{'' if len(images) == 1 else 's'}, {size / 1e6:.0f} MB")
        kept = [item.get("DBInstanceIdentifier", "?") for item in
                answer_or({"DBInstanceAutomatedBackups": []}, ctx.client("rds", region).describe_db_instance_automated_backups)
                ["DBInstanceAutomatedBackups"] if item.get("DBInstanceIdentifier", "").startswith(f"coe-{code}-")]
        if kept:
            ctx.note(f"Bleibt: automatische Backups von {', '.join(kept)} in {region}, sie kosten Speicher, bis du sie löschst",
                     f"Stays: automated backups of {', '.join(kept)} in {region}, they cost storage until you delete them")
        tables = [name for name in answer_or({"TableNames": []}, ctx.client("dynamodb", region).list_tables)["TableNames"]
                  if name.startswith(f"coe-{code}-")]
        if tables:
            ctx.note(f"Bleibt: Tabelle{'n' if len(tables) > 1 else ''} {', '.join(tables)} in {region}",
                     f"Stays: table{'s' if len(tables) > 1 else ''} {', '.join(tables)} in {region}")
        snapshots = [item for item in answer_or({"DBSnapshots": []}, ctx.client("rds", region).describe_db_snapshots,
                                                SnapshotType="manual")["DBSnapshots"]
                     if item["DBSnapshotIdentifier"].startswith(f"coe-{code}-")]
        if snapshots:
            newest = max(item["SnapshotCreateTime"] for item in snapshots)
            ctx.note(f"Bleibt: {len(snapshots)} Snapshot{'s' if len(snapshots) > 1 else ''} der Datenbank in {region}, "
                     f"der neuste vom {local(newest)}",
                     f"Stays: {len(snapshots)} snapshot{'s' if len(snapshots) > 1 else ''} of the database in {region}, "
                     f"the newest from {local(newest)}")
