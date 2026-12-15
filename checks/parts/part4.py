"""Check part4 for assignment 4: the portal behind a load balancer in an Auto Scaling group"""
import datetime
import json
import re

from checklib import has_tags, http_json
from parts.part2 import from_world, reaches
from parts.part3 import answer_or

# RDS keeps its events for 14 days, an older restore no longer shows
EVENT_DAYS = 14
# The alarm of the failure test fires a few minutes after the group takes the instance out of service
FAILURE_BEFORE = datetime.timedelta(minutes=2)
FAILURE_AFTER = datetime.timedelta(minutes=10)


def run(ctx):
    arn = ctx.client("sts").get_caller_identity()["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    wanted = {"course": "coe", "owner": ctx.code}
    database(ctx, f"coe-{ctx.code}-db")
    balancer, group_arn = load_balancer(ctx, f"coe-{ctx.code}-alb", wanted)
    replaced = auto_scaling(ctx, f"coe-{ctx.code}-portal", wanted, group_arn) or []
    alarm(ctx, f"coe-{ctx.code}-unhealthy", balancer, group_arn, replaced)
    portal(ctx, balancer)


def database(ctx, name):
    rds = ctx.client("rds")
    found = answer_or({"DBInstances": []}, rds.describe_db_instances, DBInstanceIdentifier=name)["DBInstances"]
    if not ctx.check(found, f"Die Datenbank {name} existiert", f"The database {name} exists",
                     "Stelle sie wie in Kapitel 4.1 aus dem Snapshot von Teil 3 wieder her.",
                     "Restore it from the snapshot of part 3 as in chapter 4.1."):
        return
    db = found[0]
    status = db["DBInstanceStatus"]
    ctx.check(status == "available", f"Die Datenbank läuft ({status})", f"The database runs ({status})",
              "Eine gestoppte Datenbank startest du mit aws rds start-db-instance, das dauert einige Minuten.",
              "Start a stopped database with aws rds start-db-instance, it takes a few minutes.")
    created = db.get("InstanceCreateTime")
    age = (datetime.datetime.now(datetime.timezone.utc) - created).days if created else 0
    if age >= EVENT_DAYS:
        ctx.note(f"Die Datenbank ist {age} Tage alt, ihre Wiederherstellung zeigt RDS nicht mehr",
                 f"The database is {age} days old, RDS no longer shows its restore")
    else:
        events = answer_or({"Events": []}, rds.describe_events, SourceIdentifier=name, SourceType="db-instance",
                           Duration=EVENT_DAYS * 24 * 60)["Events"]
        restored = [item["Message"] for item in events if item["Message"].lower().startswith("restored from")]
        ctx.check(restored, "Die Datenbank entstand aus einem Snapshot", "The database was restored from a snapshot",
                  "Lösche sie und stelle sie aus dem Snapshot coe-<code>-db-final wieder her (Kapitel 4.1).",
                  "Delete it and restore it from the snapshot coe-<code>-db-final (chapter 4.1).")
    secret = db.get("MasterUserSecret", {})
    ctx.check(secret.get("SecretArn") and secret.get("SecretStatus") == "active",
              "RDS verwaltet das Passwort wieder in Secrets Manager", "RDS manages the password in Secrets Manager again",
              "Nach der Wiederherstellung braucht es aws rds modify-db-instance --manage-master-user-password (Kapitel 4.1).",
              "After the restore it takes aws rds modify-db-instance --manage-master-user-password (chapter 4.1).")


def load_balancer(ctx, name, wanted):
    """Checks the load balancer and its listener, returns the balancer and the target group ARN"""
    elb = ctx.client("elbv2")
    found = answer_or({"LoadBalancers": []}, elb.describe_load_balancers, Names=[name])["LoadBalancers"]
    if not ctx.check(found, f"Der Load Balancer {name} existiert", f"The load balancer {name} exists",
                     "Lege ihn wie in Kapitel 4.1 an, nach einer neuen Sitzung mit denselben Befehlen.",
                     "Create it as in chapter 4.1, after a new session with the same commands."):
        return None, None
    balancer = found[0]
    zones = sorted(item["ZoneName"] for item in balancer.get("AvailabilityZones", []))
    ctx.check(balancer["Type"] == "application" and balancer["Scheme"] == "internet-facing" and len(zones) >= 2,
              f"Ein Application Load Balancer nimmt Anfragen aus dem Internet in {len(zones)} Zonen an",
              f"An Application Load Balancer takes requests from the internet in {len(zones)} zones",
              f"Typ {balancer['Type']}, {balancer['Scheme']}, Zonen {', '.join(zones)}",
              f"Type {balancer['Type']}, {balancer['Scheme']}, zones {', '.join(zones)}")
    tags = elb.describe_tags(ResourceArns=[balancer["LoadBalancerArn"]])["TagDescriptions"][0]["Tags"]
    ctx.check(has_tags({"Tags": tags}, wanted), "Der Load Balancer trägt die Tags course=coe und owner",
              "The load balancer has the tags course=coe and owner")

    listeners = elb.describe_listeners(LoadBalancerArn=balancer["LoadBalancerArn"])["Listeners"]
    group_arn = None
    for listener in listeners:
        for action in listener.get("DefaultActions", []):
            if listener["Port"] == 80 and action["Type"] == "forward":
                group_arn = action.get("TargetGroupArn") or \
                    action.get("ForwardConfig", {}).get("TargetGroups", [{}])[0].get("TargetGroupArn")
    if not ctx.check(group_arn, "Ein Listener auf Port 80 leitet an eine Zielgruppe weiter",
                     "A listener on port 80 forwards to a target group",
                     "Lege den Listener wie in Kapitel 4.1 an.", "Create the listener as in chapter 4.1."):
        return balancer, None
    group = elb.describe_target_groups(TargetGroupArns=[group_arn])["TargetGroups"][0]
    path = group.get("HealthCheckPath", "/")
    ctx.check(path == "/healthz", f"Die Zielgruppe {group['TargetGroupName']} prüft {path}",
              f"The target group {group['TargetGroupName']} checks {path}",
              "Der Health Check fragt /healthz, das nur meldet, ob das Portal läuft (Kapitel 4.1).",
              "The health check asks /healthz, which only reports whether the portal runs (chapter 4.1).")
    states = [item["TargetHealth"]["State"] for item in
              elb.describe_target_health(TargetGroupArn=group_arn)["TargetHealthDescriptions"]]
    healthy = states.count("healthy")
    ctx.check(healthy >= 2, f"{healthy} Ziele sind gesund", f"{healthy} targets are healthy",
              "Zustände: " + (", ".join(states) or "keine Ziele"), "States: " + (", ".join(states) or "no targets"))
    return balancer, group_arn


def auto_scaling(ctx, name, wanted, group_arn):
    autoscaling = ctx.client("autoscaling")
    found = autoscaling.describe_auto_scaling_groups(AutoScalingGroupNames=[name])["AutoScalingGroups"]
    if not ctx.check(found, f"Die Auto Scaling Group {name} existiert", f"The Auto Scaling group {name} exists",
                     "Lege sie wie in Kapitel 4.2 an.", "Create it as in chapter 4.2."):
        return
    group = found[0]
    ctx.check(has_tags(group, wanted), "Die Gruppe trägt die Tags course=coe und owner",
              "The group has the tags course=coe and owner")
    low, high = group["MinSize"], group["MaxSize"]
    ctx.check(low >= 2 and high <= 9, f"Die Gruppe hält mindestens zwei Instanzen (Minimum {low}, Maximum {high})",
              f"The group keeps at least two instances (minimum {low}, maximum {high})",
              "Das Minimum ist 2, das Maximum höchstens 9, mehr Instanzen beendet das Lab (Kapitel 4.2).",
              "The minimum is 2, the maximum at most 9, the lab terminates more instances (chapter 4.2).")
    running = [item for item in group["Instances"] if item["LifecycleState"] == "InService"]
    zones = sorted({item["AvailabilityZone"] for item in running})
    ctx.check(len(group["AvailabilityZones"]) >= 2 and len(zones) >= 2,
              f"Die Instanzen laufen in {len(zones)} Zonen ({', '.join(zones)})",
              f"The instances run in {len(zones)} zones ({', '.join(zones)})",
              "Die Gruppe braucht die Subnetze public1 und public2 (Kapitel 4.2).",
              "The group needs the subnets public1 and public2 (chapter 4.2).")
    grace = group.get("HealthCheckGracePeriod", 0)
    ctx.check(group["HealthCheckType"] == "ELB" and grace >= 120,
              f"Die Gruppe ersetzt Instanzen nach dem Health Check des Load Balancers (Karenzzeit {grace} s)",
              f"The group replaces instances after the health check of the load balancer (grace period {grace} s)",
              f"Typ {group['HealthCheckType']}, Karenzzeit {grace} s, die Gruppe braucht ELB und mindestens 120 s.",
              f"Type {group['HealthCheckType']}, grace period {grace} s, the group needs ELB and at least 120 s.")
    ctx.check(group_arn and group_arn in group.get("TargetGroupARNs", []),
              "Die Gruppe meldet ihre Instanzen bei der Zielgruppe des Load Balancers an",
              "The group registers its instances with the target group of the load balancer",
              "Gib beim Anlegen --target-group-arns an (Kapitel 4.2).", "Pass --target-group-arns when you create it (chapter 4.2).")
    instance_groups(ctx, running)

    policies = autoscaling.describe_policies(AutoScalingGroupName=name, PolicyTypes=["TargetTrackingScaling"])["ScalingPolicies"]
    names = ", ".join(f"{item['PolicyName']} ({target(item)})" for item in policies)
    ctx.check(policies, f"Eine Target-Tracking-Richtlinie steuert die Gruppe: {names or '-'}",
              f"A target tracking policy controls the group: {names or '-'}",
              "Lege die Richtlinie wie in Kapitel 4.2 an.", "Create the policy as in chapter 4.2.")
    activities = autoscaling.describe_scaling_activities(AutoScalingGroupName=name, MaxRecords=100)["Activities"]
    grown = [item for item in activities if grew(item.get("Cause", ""))]
    ctx.check(grown, "Die Richtlinie hat die Gruppe beim Lasttest vergrössert",
              "The policy grew the group during the load test",
              "Der Verlauf der Gruppe zeigt keine Vergrösserung durch die Richtlinie (Kapitel 4.4).",
              "The history of the group shows no growth by the policy (chapter 4.4).")
    # A stopped or terminated instance is replaced after the health check of EC2, only the failure test
    # with the stopped portal leads to a replacement after the health check of the load balancer
    replaced = [item for item in activities if item.get("Description", "").startswith("Terminating")
                and "ELB system health check" in item.get("Cause", "") and item["StartTime"] >= group["CreatedTime"]]
    ctx.check(replaced, "Die Gruppe hat beim Ausfalltest eine Instanz ersetzt",
              "The group replaced an instance during the failure test",
              "Der Verlauf zeigt keine Instanz, die nach dem Health Check des Load Balancers ersetzt wurde (Kapitel 4.4).",
              "The history shows no instance replaced after the health check of the load balancer (chapter 4.4).")
    return [item["StartTime"] for item in replaced]


def target(policy):
    config = policy.get("TargetTrackingConfiguration", {})
    metric = config.get("PredefinedMetricSpecification", {}).get("PredefinedMetricType", "custom")
    return f"{metric} {config.get('TargetValue', '-'):g}" if config.get("TargetValue") is not None else metric


def grew(cause):
    """True for the cause of an activity that a policy started to add instances"""
    change = re.search(r"from (\d+) to (\d+)", cause)
    return "policy" in cause and bool(change) and int(change.group(2)) > int(change.group(1))


def instance_groups(ctx, running):
    """The instances take port 80 only from the load balancer, no longer from the whole internet"""
    if not running:
        return
    ec2 = ctx.client("ec2")
    reservations = ec2.describe_instances(InstanceIds=[item["InstanceId"] for item in running])["Reservations"]
    attached = {group["GroupId"] for reservation in reservations for item in reservation["Instances"]
                for group in item.get("SecurityGroups", [])}
    groups = ec2.describe_security_groups(GroupIds=sorted(attached))["SecurityGroups"]
    rules = [rule for group in groups for rule in group["IpPermissions"] if reaches(rule, 80)]
    open_rules = [rule for rule in rules if from_world(rule)]
    from_groups = [rule for rule in rules if rule.get("UserIdGroupPairs")]
    ctx.check(from_groups and not open_rules, "Die Instanzen nehmen Port 80 nur vom Load Balancer an",
              "The instances accept port 80 only from the load balancer",
              "Die Gruppe web braucht eine Regel aus der Gruppe alb statt aus 0.0.0.0/0 (Kapitel 4.1).",
              "The group web needs a rule from the group alb instead of 0.0.0.0/0 (chapter 4.1).")


def alarm(ctx, name, balancer, group_arn, replaced):
    cloudwatch = ctx.client("cloudwatch")
    found = cloudwatch.describe_alarms(AlarmNames=[name])["MetricAlarms"]
    if not ctx.check(found, f"Der Alarm {name} existiert", f"The alarm {name} exists",
                     "Lege ihn wie in Kapitel 4.3 an.", "Create it as in chapter 4.3."):
        return
    item = found[0]
    dimensions = {entry["Name"]: entry["Value"] for entry in item.get("Dimensions", [])}
    wanted_balancer = balancer["LoadBalancerArn"].split(":loadbalancer/")[-1] if balancer else None
    wanted_group = group_arn.split(":")[-1] if group_arn else None
    ctx.check(item.get("MetricName") == "UnHealthyHostCount" and dimensions.get("LoadBalancer") == wanted_balancer
              and dimensions.get("TargetGroup") == wanted_group,
              "Der Alarm misst die kranken Ziele deines Load Balancers",
              "The alarm measures the unhealthy targets of your load balancer",
              f"Metrik {item.get('MetricName')}, {dimensions}. Nach einem neuen Load Balancer setzt du den Alarm neu (Kapitel 4.3).",
              f"Metric {item.get('MetricName')}, {dimensions}. After a new load balancer you put the alarm again (chapter 4.3).")
    history = cloudwatch.describe_alarm_history(AlarmName=name, HistoryItemType="StateUpdate", MaxRecords=100)
    fired = [entry["Timestamp"] for entry in history["AlarmHistoryItems"] if breached(entry.get("HistoryData", ""))]
    # The alarm also fires while the group grows, because new instances count as unhealthy until their portal
    # runs, and the history may hold an earlier alarm with the same name. Only a change to ALARM in the minutes
    # after the group replaced an unhealthy instance shows the failure test.
    during = [moment for moment in fired for start in replaced if start - FAILURE_BEFORE <= moment <= start + FAILURE_AFTER]
    ctx.check(during, "Der Alarm hat bei einem Ausfall ausgelöst", "The alarm went off during a failure",
              "Der Verlauf zeigt keinen Wechsel nach ALARM durch einen Messwert in den Minuten, in denen die Gruppe eine "
              "kranke Instanz ersetzte. set-alarm-state zählt nicht, ein Alarm beim Wachsen der Gruppe auch nicht (Kapitel 4.4).",
              "The history shows no change to ALARM caused by a value in the minutes in which the group replaced an "
              "unhealthy instance. set-alarm-state does not count, and neither does an alarm while the group grows (chapter 4.4).")
    sns = ctx.client("sns")
    topics = [action for action in item.get("AlarmActions", []) if action.startswith("arn:aws:sns:")]
    confirmed = []
    for topic in topics:
        subscriptions = answer_or({"Subscriptions": []}, sns.list_subscriptions_by_topic, TopicArn=topic)["Subscriptions"]
        confirmed += [entry for entry in subscriptions if entry["Protocol"] in ("email", "email-json")
                      and entry["SubscriptionArn"].startswith("arn:")]
    ctx.check(confirmed, "Eine bestätigte Mail-Adresse erhält den Alarm", "A confirmed e-mail address receives the alarm",
              "Der Alarm braucht ein Topic von SNS als Aktion und eine Mail-Adresse, deren Link du bestätigt hast (Kapitel 4.3).",
              "The alarm needs an SNS topic as its action and an e-mail address whose link you confirmed (chapter 4.3).")


def breached(data):
    """True for a change to ALARM caused by a value, not by set-alarm-state"""
    try:
        state = json.loads(data).get("newState", {})
    except ValueError:
        return False
    return state.get("stateValue") == "ALARM" and state.get("stateReason", "").startswith("Threshold Crossed")


def portal(ctx, balancer):
    if not balancer:
        return
    address = f"http://{balancer['DNSName']}"
    answers = [http_json(f"{address}/status") for _ in range(6)]
    bodies = [body for _, body in answers if isinstance(body, dict) and body.get("portal") == "wolkenwerk"]
    if not ctx.check(bodies, f"Das Portal antwortet unter {address}/", f"The portal answers at {address}/",
                     f"Antwort {answers[-1][0]}: {str(answers[-1][1])[:160]}", f"Answer {answers[-1][0]}: {str(answers[-1][1])[:160]}"):
        return
    copies = sorted({body.get("instance", "") for body in bodies})
    ctx.check(len(copies) >= 2, f"Anfragen landen auf {len(copies)} Instanzen", f"Requests reach {len(copies)} instances",
              "Der Load Balancer verteilt erst, wenn zwei Ziele gesund sind.", "The load balancer spreads only once two targets are healthy.")
    body = bodies[-1]
    backends = body.get("backends", {})
    broken = "; ".join(f"{name}: {part.get('error', '')[:120]}" for name, part in backends.items() if not part.get("ok"))
    database = backends.get("database", {})
    ctx.check(body.get("status") == "ok" and database.get("kind") == "postgresql" and database.get("tls") == "verified"
              and backends.get("files", {}).get("kind") == "s3" and backends.get("events", {}).get("kind") == "dynamodb",
              "Das Portal nutzt RDS, S3 und DynamoDB wie in Teil 3", "The portal uses RDS, S3 and DynamoDB as in part 3",
              broken or "Prüfe die Einstellungen in der User Data der Startvorlage (Kapitel 4.1).",
              broken or "Check the settings in the user data of the launch template (chapter 4.1).")
