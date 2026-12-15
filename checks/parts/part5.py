"""Check part5 for assignment 5: the stack of parts 2 to 4 as OpenTofu code with its state in S3"""
import datetime
import json

from checklib import has_tags, http_json
from parts.part2 import from_world, reaches
from parts.part3 import ACCESS, answer_or

# RDS keeps its events for 14 days, an older restore no longer shows
EVENT_DAYS = 14
# An empty state after tofu destroy is a few hundred bytes, a state with the stack many kilobytes
EMPTY_SIZE = 2000
FULL_SIZE = 20000
# At most this many versions of the state are read
MAX_VERSIONS = 1000
# The AWS provider names itself in the user agent of every call, under OpenTofu as under Terraform
PROVIDER_AGENT = "terraform-provider-aws"


def run(ctx):
    identity = ctx.client("sts").get_caller_identity()
    arn = identity["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    wanted = {"course": "coe", "owner": ctx.code, "part": "5"}
    state = state_bucket(ctx, f"coe-{ctx.code}-tfstate-{identity['Account']}")
    resources = managed(state)
    tags_in_state(ctx, resources, wanted)
    vpc_id = network(ctx, resources)
    table(ctx, resources, f"coe-{ctx.code}-events")
    database(ctx, resources, f"coe-{ctx.code}-db")
    balancer, group_arn = load_balancer(ctx, f"coe-{ctx.code}-alb")
    auto_scaling(ctx, f"coe-{ctx.code}-portal", wanted, group_arn)
    alarm(ctx, f"coe-{ctx.code}-unhealthy", balancer, group_arn)
    from_code(ctx, vpc_id, balancer, f"coe-{ctx.code}-db")
    portal(ctx, balancer)


def state_bucket(ctx, name):
    """Checks the bucket of the state and returns the newest state as a dict, or None"""
    s3 = ctx.client("s3")
    found = answer_or(None, s3.head_bucket, Bucket=name) is not None
    if not ctx.check(found, f"Der Bucket {name} für den State existiert", f"The bucket {name} for the state exists",
                     "Lege ihn wie in Kapitel 5.2 mit der CLI an, sein Name endet mit deiner Konto-ID.",
                     "Create it with the CLI as in chapter 5.2, its name ends with your account ID."):
        return None
    tags = answer_or({"TagSet": []}, s3.get_bucket_tagging, Bucket=name)["TagSet"]
    ctx.check(has_tags({"Tags": tags}, {"course": "coe", "owner": ctx.code}),
              "Der Bucket trägt die Tags course=coe und owner", "The bucket has the tags course=coe and owner")
    versioning = s3.get_bucket_versioning(Bucket=name).get("Status", "")
    ctx.check(versioning == "Enabled", "Die Versionierung des Buckets ist eingeschaltet", "Versioning of the bucket is enabled",
              f"Status: {versioning or 'nie eingeschaltet'}. Ohne Versionen geht ein kaputter State verloren (Kapitel 5.2).",
              f"Status: {versioning or 'never enabled'}. Without versions a broken state is lost (chapter 5.2).")
    block = answer_or({}, s3.get_public_access_block, Bucket=name).get("PublicAccessBlockConfiguration", {})
    off = [key for key in ACCESS if not block.get(key)]
    ctx.check(not off, "Block Public Access ist für den Bucket ganz eingeschaltet",
              "Block Public Access is fully on for the bucket", "Aus: " + ", ".join(off), "Off: " + ", ".join(off))

    objects = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=name):
        objects += [item for item in page.get("Contents", []) if item["Key"].endswith(".tfstate")]
    if not ctx.check(objects, "Im Bucket liegt ein State von OpenTofu", "The bucket holds a state of OpenTofu",
                     "Trage den Bucket im Block backend \"s3\" ein und führe tofu init -migrate-state aus (Kapitel 5.2).",
                     "Put the bucket into the block backend \"s3\" and run tofu init -migrate-state (chapter 5.2)."):
        return None
    newest = max(objects, key=lambda item: item["LastModified"])
    key = newest["Key"]
    try:
        state = json.loads(s3.get_object(Bucket=name, Key=key)["Body"].read().decode())
    except ValueError:
        ctx.note(f"Der State {key} ist kein lesbares JSON, der Check kann ihn nicht auswerten",
                 f"The state {key} is no readable JSON, the check cannot read it")
        return None
    ctx.note(f"State {key}, geschrieben am {local(newest['LastModified'])} von OpenTofu {state.get('terraform_version', '?')}",
             f"State {key}, written on {local(newest['LastModified'])} by OpenTofu {state.get('terraform_version', '?')}")
    rebuilt(ctx, s3, name, key)
    return state


def rebuilt(ctx, s3, name, key):
    """The versions of the state show a full stack, an empty state after tofu destroy and a full stack again"""
    versions = []
    for page in s3.get_paginator("list_object_versions").paginate(Bucket=name, Prefix=key):
        versions += [item for item in page.get("Versions", []) if item["Key"] == key]
        if len(versions) >= MAX_VERSIONS:
            break
    versions.sort(key=lambda item: item["LastModified"])
    found = None
    for index, version in enumerate(versions):
        if version["Size"] > EMPTY_SIZE:
            continue
        before = any(item["Size"] > FULL_SIZE for item in versions[:index])
        after = [item for item in versions[index + 1:] if item["Size"] > FULL_SIZE]
        if not (before and after):
            continue
        try:
            body = json.loads(s3.get_object(Bucket=name, Key=key, VersionId=version["VersionId"])["Body"].read().decode())
        except ValueError:
            continue
        if not managed(body):
            found = (version, after[0])
    ctx.check(found, "Die Versionen des States zeigen einen Abbau und einen Neuaufbau" +
              (f" ({local(found[0]['LastModified'])} und {local(found[1]['LastModified'])})" if found else ""),
              "The versions of the state show a teardown and a rebuild" +
              (f" ({local(found[0]['LastModified'])} and {local(found[1]['LastModified'])})" if found else ""),
              "Baue den ganzen Stack mit tofu destroy ab und mit tofu apply wieder auf (Kapitel 5.4).",
              "Tear the whole stack down with tofu destroy and build it again with tofu apply (chapter 5.4).")


def local(moment):
    """A time of AWS in UTC as text for the report, boto3 gives times in the zone of the machine"""
    if moment.tzinfo is not None:
        moment = moment.astimezone(datetime.timezone.utc)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def managed(state):
    """The managed resource instances of a state as (address, type, attributes)"""
    if not state:
        return []
    found = []
    for resource in state.get("resources", []):
        if resource.get("mode") != "managed":
            continue
        address = ".".join(part for part in (resource.get("module", ""), resource["type"], resource["name"]) if part)
        for instance in resource.get("instances", []):
            index = instance.get("index_key")
            suffix = f"[{json.dumps(index)}]" if index is not None else ""
            found.append((address + suffix, resource["type"], instance.get("attributes", {})))
    return found


def of_type(resources, kind):
    return [attributes for _, type_, attributes in resources if type_ == kind]


def tags_in_state(ctx, resources, wanted):
    tagged = [(address, attributes.get("tags_all") or {}) for address, _, attributes in resources
              if "tags_all" in attributes]
    missing = [address for address, tags in tagged if any(tags.get(key) != value for key, value in wanted.items())]
    ctx.check(tagged and not missing,
              f"Alle {len(tagged)} Ressourcen mit Tags im State tragen course=coe, owner und part=5",
              f"All {len(tagged)} resources with tags in the state have course=coe, owner and part=5",
              "Ohne die Tags: " + (", ".join(missing[:6]) or "keine Ressourcen im State") +
              ". Setze sie mit default_tags im Provider (Kapitel 5.1).",
              "Without the tags: " + (", ".join(missing[:6]) or "no resources in the state") +
              ". Set them with default_tags in the provider (chapter 5.1).")


def network(ctx, resources):
    """The VPC of the state with its subnets, and no other VPC of the student; returns the VPC ID"""
    vpcs = of_type(resources, "aws_vpc")
    if not ctx.check(vpcs, "Im State steht eine VPC", "The state holds a VPC",
                     "Beschreibe das Netz aus Teil 2 als Code wie in Kapitel 5.1.",
                     "Describe the network of part 2 as code as in chapter 5.1."):
        return None
    vpc_id = vpcs[0]["id"]
    ec2 = ctx.client("ec2")
    subnets = ec2.describe_subnets(Filters=[{"Name": "vpc-id", "Values": [vpc_id]}])["Subnets"]
    public = [item for item in subnets if item.get("MapPublicIpOnLaunch")]
    private = [item for item in subnets if not item.get("MapPublicIpOnLaunch")]
    zones = sorted({item["AvailabilityZone"] for item in subnets})
    ctx.check(len(public) >= 2 and len(private) >= 2 and len(zones) >= 2,
              f"Die VPC {vpc_id} hat {len(public)} öffentliche und {len(private)} private Subnetze in {len(zones)} Zonen",
              f"The VPC {vpc_id} has {len(public)} public and {len(private)} private subnets in {len(zones)} zones",
              "Das Netz braucht je ein öffentliches und ein privates Subnetz in zwei Zonen (Kapitel 5.1).",
              "The network needs a public and a private subnet in each of two zones (chapter 5.1).")
    others = set()
    for filters in ([{"Name": "tag:owner", "Values": [ctx.code]}], [{"Name": "tag:Name", "Values": [f"coe-{ctx.code}-vpc"]}]):
        others |= {item["VpcId"] for item in ec2.describe_vpcs(Filters=filters)["Vpcs"]}
    others.discard(vpc_id)
    ctx.check(not others, "Das Netz aus Teil 2 ist gelöscht", "The network of part 2 is deleted",
              f"Weitere VPC mit deinem Code: {', '.join(sorted(others))}. Lösche sie wie am Anfang von Kapitel 5.1.",
              f"Another VPC with your code: {', '.join(sorted(others))}. Delete it as at the start of chapter 5.1.")
    return vpc_id


def table(ctx, resources, name):
    tables = [item for item in of_type(resources, "aws_dynamodb_table") if item.get("name") == name]
    dynamodb = ctx.client("dynamodb")
    found = answer_or({}, dynamodb.describe_table, TableName=name).get("Table")
    ctx.check(tables and found, f"Die Tabelle {name} steht im State und existiert",
              f"The table {name} is in the state and exists",
              "Übernimm die Tabelle aus Teil 3 mit tofu import oder einem Block import (Kapitel 5.2).",
              "Take over the table of part 3 with tofu import or an import block (chapter 5.2).")


def database(ctx, resources, name):
    in_state = [item for item in of_type(resources, "aws_db_instance") if item.get("identifier") == name]
    final = in_state[0].get("final_snapshot_identifier") if in_state else ""
    ctx.check(in_state and in_state[0].get("skip_final_snapshot") is False and final,
              f"Beim Abbau sichert ein letzter Snapshot die Datenbank ({final or '-'})",
              f"A final snapshot keeps the database at the teardown ({final or '-'})",
              "Im State fehlt die Datenbank oder sie hat skip_final_snapshot = true (Kapitel 5.4).",
              "The state lacks the database or it has skip_final_snapshot = true (chapter 5.4).")
    rds = ctx.client("rds")
    found = answer_or({"DBInstances": []}, rds.describe_db_instances, DBInstanceIdentifier=name)["DBInstances"]
    if not ctx.check(found and found[0]["DBInstanceStatus"] == "available",
                     f"Die Datenbank {name} läuft" + (f" ({found[0]['DBInstanceStatus']})" if found else ""),
                     f"The database {name} runs" + (f" ({found[0]['DBInstanceStatus']})" if found else ""),
                     "Baue den Stack mit tofu apply auf, die Datenbank braucht dabei die meiste Zeit (Kapitel 5.3).",
                     "Build the stack with tofu apply, the database takes most of the time (chapter 5.3)."):
        return
    db = found[0]
    created = db.get("InstanceCreateTime")
    age = (datetime.datetime.now(datetime.timezone.utc) - created).days if created else 0
    if age >= EVENT_DAYS:
        ctx.note(f"Die Datenbank ist {age} Tage alt, ihre Wiederherstellung zeigt RDS nicht mehr",
                 f"The database is {age} days old, RDS no longer shows its restore")
    else:
        events = answer_or({"Events": []}, rds.describe_events, SourceIdentifier=name, SourceType="db-instance",
                           Duration=EVENT_DAYS * 24 * 60)["Events"]
        restored = [item["Message"] for item in events if item["Message"].lower().startswith("restored from")]
        ctx.check(restored, "Die Datenbank entstand aus einem Snapshot" + (f": {restored[-1]}" if restored else ""),
                  "The database was restored from a snapshot" + (f": {restored[-1]}" if restored else ""),
                  "Die Datenbank startet aus dem neusten Snapshot, den ein data-Block findet (Kapitel 5.3).",
                  "The database starts from the newest snapshot that a data block finds (chapter 5.3).")
    secret = db.get("MasterUserSecret", {})
    ctx.check(secret.get("SecretArn") and secret.get("SecretStatus") == "active",
              "RDS verwaltet das Passwort in Secrets Manager", "RDS manages the password in Secrets Manager",
              "Setze manage_master_user_password = true (Kapitel 5.3).", "Set manage_master_user_password = true (chapter 5.3).")
    ctx.check(not db.get("PubliclyAccessible"), "Die Datenbank ist aus dem Internet nicht erreichbar",
              "The database cannot be reached from the internet",
              "Setze publicly_accessible = false (Kapitel 5.3).", "Set publicly_accessible = false (chapter 5.3).")


def load_balancer(ctx, name):
    """Checks the load balancer, its listener and its targets, returns the balancer and the target group ARN"""
    elb = ctx.client("elbv2")
    found = answer_or({"LoadBalancers": []}, elb.describe_load_balancers, Names=[name])["LoadBalancers"]
    zones = sorted(item["ZoneName"] for item in found[0].get("AvailabilityZones", [])) if found else []
    if not ctx.check(found and found[0]["Type"] == "application" and found[0]["Scheme"] == "internet-facing" and len(zones) >= 2,
                     f"Der Application Load Balancer {name} nimmt Anfragen aus dem Internet in {len(zones)} Zonen an",
                     f"The Application Load Balancer {name} takes requests from the internet in {len(zones)} zones",
                     "Beschreibe ihn im Modul app wie in Kapitel 5.3.", "Describe it in the module app as in chapter 5.3."):
        return (found[0] if found else None), None
    balancer = found[0]
    group_arn = None
    for listener in elb.describe_listeners(LoadBalancerArn=balancer["LoadBalancerArn"])["Listeners"]:
        for action in listener.get("DefaultActions", []):
            if listener["Port"] == 80 and action["Type"] == "forward":
                group_arn = action.get("TargetGroupArn") or \
                    action.get("ForwardConfig", {}).get("TargetGroups", [{}])[0].get("TargetGroupArn")
    group = elb.describe_target_groups(TargetGroupArns=[group_arn])["TargetGroups"][0] if group_arn else {}
    ctx.check(group.get("HealthCheckPath") == "/healthz",
              "Ein Listener auf Port 80 leitet an eine Zielgruppe weiter, die /healthz prüft",
              "A listener on port 80 forwards to a target group that checks /healthz",
              f"Zielgruppe {group.get('TargetGroupName', '-')}, Pfad {group.get('HealthCheckPath', '-')} (Kapitel 5.3).",
              f"Target group {group.get('TargetGroupName', '-')}, path {group.get('HealthCheckPath', '-')} (chapter 5.3).")
    if not group_arn:
        return balancer, None
    states = [item["TargetHealth"]["State"] for item in
              elb.describe_target_health(TargetGroupArn=group_arn)["TargetHealthDescriptions"]]
    healthy = states.count("healthy")
    ctx.check(healthy >= 2, f"{healthy} Ziele sind gesund", f"{healthy} targets are healthy",
              "Zustände: " + (", ".join(states) or "keine Ziele") + ". Neue Instanzen brauchen rund zwei Minuten.",
              "States: " + (", ".join(states) or "no targets") + ". New instances take about two minutes.")
    return balancer, group_arn


def auto_scaling(ctx, name, wanted, group_arn):
    autoscaling = ctx.client("autoscaling")
    found = autoscaling.describe_auto_scaling_groups(AutoScalingGroupNames=[name])["AutoScalingGroups"]
    if not ctx.check(found, f"Die Auto Scaling Group {name} existiert", f"The Auto Scaling group {name} exists",
                     "Beschreibe sie im Modul app wie in Kapitel 5.3.", "Describe it in the module app as in chapter 5.3."):
        return
    group = found[0]
    running = [item for item in group["Instances"] if item["LifecycleState"] == "InService"]
    zones = sorted({item["AvailabilityZone"] for item in running})
    grace = group.get("HealthCheckGracePeriod", 0)
    # The hint names only the conditions that are not met
    missing = []
    if group["MinSize"] < 2:
        missing.append(("Minimum mindestens 2", "minimum at least 2"))
    if group["MaxSize"] > 9:
        missing.append(("Maximum höchstens 9, weitere Instanzen beendet das Lab",
                        "maximum at most 9, the lab terminates further instances"))
    if len(zones) < 2:
        missing.append(("laufende Instanzen in zwei Zonen", "running instances in two zones"))
    if group["HealthCheckType"] != "ELB":
        missing.append((f"Health Check ELB statt {group['HealthCheckType']}",
                        f"health check ELB instead of {group['HealthCheckType']}"))
    if grace < 120:
        missing.append(("Karenzzeit mindestens 120 s", "grace period at least 120 s"))
    if group_arn not in group.get("TargetGroupARNs", []):
        missing.append(("die Zielgruppe des Load Balancers", "the target group of the load balancer"))
    ctx.check(not missing, f"Die Gruppe hält {group['MinSize']} bis {group['MaxSize']} Instanzen in {len(zones)} Zonen "
              f"hinter dem Load Balancer und ersetzt kranke nach {grace} s",
              f"The group keeps {group['MinSize']} to {group['MaxSize']} instances in {len(zones)} zones behind the "
              f"load balancer and replaces unhealthy ones after {grace} s",
              "Noch nicht erfüllt: " + ", ".join(de for de, _ in missing) + " (Kapitel 5.3).",
              "Not met yet: " + ", ".join(en for _, en in missing) + " (chapter 5.3).")
    untagged = [] if has_tags(group, wanted) else [name]
    if running:
        ec2 = ctx.client("ec2")
        ids = [item["InstanceId"] for item in running]
        instances = [item for reservation in ec2.describe_instances(InstanceIds=ids)["Reservations"]
                     for item in reservation["Instances"]]
        untagged += [item["InstanceId"] for item in instances if not has_tags(item, wanted)]
        volumes = ec2.describe_volumes(Filters=[{"Name": "attachment.instance-id", "Values": ids}])["Volumes"]
        untagged += [item["VolumeId"] for item in volumes if not has_tags(item, wanted)]
        instance_groups(ctx, ec2, instances)
    ctx.check(not untagged, "Die Gruppe, ihre Instanzen und deren Volumes tragen die Tags",
              "The group, its instances and their volumes have the tags",
              "Ohne die Tags: " + ", ".join(untagged[:6]) + ". default_tags erreicht sie nicht, siehe Auftrag 5.",
              "Without the tags: " + ", ".join(untagged[:6]) + ". default_tags does not reach them, see assignment 5.")
    policies = autoscaling.describe_policies(AutoScalingGroupName=name, PolicyTypes=["TargetTrackingScaling"])["ScalingPolicies"]
    ctx.check(policies, "Eine Target-Tracking-Richtlinie steuert die Gruppe: " + ", ".join(p["PolicyName"] for p in policies),
              "A target tracking policy controls the group: " + ", ".join(p["PolicyName"] for p in policies),
              "Beschreibe die Richtlinie im Modul app wie in Kapitel 5.3.", "Describe the policy in the module app as in chapter 5.3.")


def instance_groups(ctx, ec2, instances):
    """The instances take port 80 only from the load balancer"""
    attached = sorted({group["GroupId"] for item in instances for group in item.get("SecurityGroups", [])})
    groups = ec2.describe_security_groups(GroupIds=attached)["SecurityGroups"] if attached else []
    rules = [rule for group in groups for rule in group["IpPermissions"] if reaches(rule, 80)]
    ctx.check(any(rule.get("UserIdGroupPairs") for rule in rules) and not any(from_world(rule) for rule in rules),
              "Die Instanzen nehmen Port 80 nur vom Load Balancer an", "The instances accept port 80 only from the load balancer",
              "Die Gruppe web braucht eine Regel aus der Gruppe alb statt aus 0.0.0.0/0 (Kapitel 5.1).",
              "The group web needs a rule from the group alb instead of 0.0.0.0/0 (chapter 5.1).")


def alarm(ctx, name, balancer, group_arn):
    cloudwatch = ctx.client("cloudwatch")
    found = cloudwatch.describe_alarms(AlarmNames=[name])["MetricAlarms"]
    item = found[0] if found else {}
    dimensions = {entry["Name"]: entry["Value"] for entry in item.get("Dimensions", [])}
    wanted_balancer = balancer["LoadBalancerArn"].split(":loadbalancer/")[-1] if balancer else None
    wanted_group = group_arn.split(":")[-1] if group_arn else None
    ctx.check(item.get("MetricName") == "UnHealthyHostCount" and dimensions.get("LoadBalancer") == wanted_balancer
              and dimensions.get("TargetGroup") == wanted_group,
              f"Der Alarm {name} misst die kranken Ziele des aktuellen Load Balancers",
              f"The alarm {name} measures the unhealthy targets of the current load balancer",
              "Beschreibe den Alarm aus Teil 4 als Code, die Dimensionen liefert arn_suffix (Auftrag 5).",
              "Describe the alarm of part 4 as code, arn_suffix gives the dimensions (assignment 5).")
    sns = ctx.client("sns")
    confirmed = []
    for topic in [action for action in item.get("AlarmActions", []) if action.startswith("arn:aws:sns:")]:
        subscriptions = answer_or({"Subscriptions": []}, sns.list_subscriptions_by_topic, TopicArn=topic)["Subscriptions"]
        confirmed += [entry for entry in subscriptions if entry["Protocol"] in ("email", "email-json")
                      and entry["SubscriptionArn"].startswith("arn:")]
    ctx.check(confirmed, "Eine bestätigte Mail-Adresse erhält den Alarm", "A confirmed e-mail address receives the alarm",
              "Nach jedem Neuaufbau bestätigst du den Link in der neuen Mail von AWS (Auftrag 5).",
              "After every rebuild you confirm the link in the new e-mail of AWS (assignment 5).")


def from_code(ctx, vpc_id, balancer, db_name):
    """CloudTrail shows which program created the VPC, the load balancer and the database"""
    wanted = [("CreateVpc", lambda event: (event.get("responseElements") or {}).get("vpc", {}).get("vpcId") == vpc_id, "VPC"),
              ("CreateLoadBalancer", lambda event: balancer is not None and any(
                  item.get("loadBalancerArn") == balancer["LoadBalancerArn"]
                  for item in (event.get("responseElements") or {}).get("loadBalancers", [])), "Load Balancer"),
              ("RestoreDBInstanceFromDBSnapshot", lambda event: (event.get("requestParameters") or {}).get(
                  "dBInstanceIdentifier") == db_name, "Datenbank")]
    cloudtrail = ctx.client("cloudtrail")
    missing, other = [], []
    for event_name, match, label in wanted:
        events = answer_or({"Events": []}, cloudtrail.lookup_events, MaxResults=50,
                           LookupAttributes=[{"AttributeKey": "EventName", "AttributeValue": event_name}])["Events"]
        details = [json.loads(item.get("CloudTrailEvent", "{}")) for item in events]
        hits = [item for item in details if match(item)]
        if not hits:
            missing.append(label)
        elif PROVIDER_AGENT not in hits[0].get("userAgent", ""):
            other.append(label)
    english = {"Datenbank": "database"}
    ctx.check(not missing and not other, "VPC, Load Balancer und Datenbank kamen aus OpenTofu",
              "VPC, load balancer and database came from OpenTofu",
              (f"Noch kein Ereignis in CloudTrail für: {', '.join(missing)}. Das kann nach dem Aufbau bis zu 15 Minuten dauern. " if missing else "") +
              (f"Nicht aus OpenTofu: {', '.join(other)}." if other else ""),
              (f"No event in CloudTrail yet for: {', '.join(english.get(x, x) for x in missing)}. "
               "It can take up to 15 minutes after the build. " if missing else "") +
              (f"Not from OpenTofu: {', '.join(english.get(x, x) for x in other)}." if other else ""))


def portal(ctx, balancer):
    if not balancer:
        return
    address = f"http://{balancer['DNSName']}"
    answers = [http_json(f"{address}/status") for _ in range(6)]
    bodies = [body for _, body in answers if isinstance(body, dict) and body.get("portal") == "wolkenwerk"]
    copies = sorted({body.get("instance", "") for body in bodies})
    if not ctx.check(len(copies) >= 2, f"Das Portal antwortet unter {address}/ von {len(copies)} Instanzen",
                     f"The portal answers at {address}/ from {len(copies)} instances",
                     f"Antwort {answers[-1][0]}: {str(answers[-1][1])[:160]}",
                     f"Answer {answers[-1][0]}: {str(answers[-1][1])[:160]}"):
        return
    body = bodies[-1]
    backends = body.get("backends", {})
    broken = "; ".join(f"{name}: {part.get('error', '')[:120]}" for name, part in backends.items() if not part.get("ok"))
    database = backends.get("database", {})
    ctx.check(body.get("status") == "ok" and database.get("kind") == "postgresql" and database.get("tls") == "verified"
              and backends.get("files", {}).get("kind") == "s3" and backends.get("events", {}).get("kind") == "dynamodb",
              "Das Portal nutzt RDS, S3 und DynamoDB wie in Teil 3", "The portal uses RDS, S3 and DynamoDB as in part 3",
              broken or "Prüfe die Werte, die templatefile in die User Data schreibt (Kapitel 5.3).",
              broken or "Check the values that templatefile writes into the user data (chapter 5.3).")
