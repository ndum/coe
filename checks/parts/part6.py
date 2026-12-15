"""Check part6 for assignment 6: the portal in containers on Fargate, a function behind S3 and an API"""
import datetime
import json
import urllib.error
import urllib.request

from checklib import has_tags
from parts.part2 import from_world, reaches
from parts.part3 import answer_or
from parts.part5 import PROVIDER_AGENT, local, managed

# The container of the portal listens on this port
PORT = 8080
# The lab allows at most this many Lambda environments at the same time
LAMBDA_LIMIT = 10
# The function coe-<code>-files writes items of this type, the check looks back this many days
FILE_TYPE = "file"
DAYS = 7


def run(ctx):
    identity = ctx.client("sts").get_caller_identity()
    arn = identity["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    code, account = ctx.code, identity["Account"]
    wanted = {"course": "coe", "owner": code, "part": "6"}
    state = state_of(ctx, f"coe-{code}-tfstate-{account}")
    tags_in_state(ctx, managed(state), wanted)
    repository = image_repository(ctx, f"coe-{code}-portal")
    group_replaced(ctx, f"coe-{code}-portal")
    balancer, group_arn = load_balancer(ctx, f"coe-{code}-alb")
    service(ctx, f"coe-{code}", f"coe-{code}-portal", repository, wanted, group_arn)
    alarm(ctx, f"coe-{code}-unhealthy", balancer, group_arn)
    portal_origin = f"http://{balancer['DNSName']}" if balancer else ""
    files_function(ctx, f"coe-{code}-files", f"coe-{code}-files-{account}", f"coe-{code}-events")
    api = stats_api(ctx, f"coe-{code}-api", f"coe-{code}-stats", portal_origin)
    concurrency(ctx, [f"coe-{code}-files", f"coe-{code}-stats"])
    from_code(ctx, f"coe-{code}", f"coe-{code}-portal", f"coe-{code}-files", api)
    portal(ctx, portal_origin)


def state_of(ctx, name):
    """Returns the newest state in the bucket of part 5 as a dict, or None"""
    s3 = ctx.client("s3")
    objects = []
    if answer_or(None, s3.head_bucket, Bucket=name) is not None:
        for page in s3.get_paginator("list_objects_v2").paginate(Bucket=name):
            objects += [item for item in page.get("Contents", []) if item["Key"].endswith(".tfstate")]
    if not ctx.check(objects, f"Der State liegt im Bucket {name}", f"The state lies in the bucket {name}",
                     "Der Code aus Teil 5 behält sein Backend, der Bucket bleibt über alle Sitzungen (Kapitel 5.2).",
                     "The code of part 5 keeps its backend, the bucket stays across all sessions (chapter 5.2)."):
        return None
    newest = max(objects, key=lambda item: item["LastModified"])
    try:
        state = json.loads(s3.get_object(Bucket=name, Key=newest["Key"])["Body"].read().decode())
    except ValueError:
        ctx.note(f"Der State {newest['Key']} ist kein lesbares JSON", f"The state {newest['Key']} is no readable JSON")
        return None
    ctx.note(f"State {newest['Key']}, geschrieben am {local(newest['LastModified'])}",
             f"State {newest['Key']}, written on {local(newest['LastModified'])}")
    return state


def tags_in_state(ctx, resources, wanted):
    tagged = [(address, attributes.get("tags_all") or {}) for address, _, attributes in resources
              if "tags_all" in attributes]
    missing = [address for address, tags in tagged if any(tags.get(key) != value for key, value in wanted.items())]
    ctx.check(tagged and not missing,
              f"Alle {len(tagged)} Ressourcen mit Tags im State tragen course=coe, owner und part=6",
              f"All {len(tagged)} resources with tags in the state have course=coe, owner and part=6",
              "Ohne die Tags: " + (", ".join(missing[:6]) or "keine Ressourcen im State") +
              ". Setze part = \"6\" in den default_tags des Providers (Kapitel 6.2).",
              "Without the tags: " + (", ".join(missing[:6]) or "no resources in the state") +
              ". Set part = \"6\" in the default_tags of the provider (chapter 6.2).")


def ecs_tags(item):
    """ECS writes the keys of its tags in lowercase, the other services with a capital letter"""
    return {"Tags": [{"Key": tag["key"], "Value": tag["value"]} for tag in item.get("tags", [])]}


def image_repository(ctx, name):
    """Checks the repository of the image, returns it as a dict or None"""
    ecr = ctx.client("ecr")
    found = answer_or({"repositories": []}, ecr.describe_repositories, repositoryNames=[name])["repositories"]
    if not ctx.check(found, f"Das Repository {name} existiert in ECR", f"The repository {name} exists in ECR",
                     "Lege es wie in Kapitel 6.1 mit der CLI an.", "Create it with the CLI as in chapter 6.1."):
        return None
    repository = found[0]
    tags = answer_or({"tags": []}, ecr.list_tags_for_resource, resourceArn=repository["repositoryArn"])["tags"]
    ctx.check(has_tags({"Tags": tags}, {"course": "coe", "owner": ctx.code}),
              "Das Repository trägt die Tags course=coe und owner", "The repository has the tags course=coe and owner",
              "Setze sie mit aws ecr tag-resource (Kapitel 6.1).", "Set them with aws ecr tag-resource (chapter 6.1).")
    scan = repository.get("imageScanningConfiguration", {}).get("scanOnPush")
    mutability = repository.get("imageTagMutability", "")
    ctx.check(scan and mutability == "IMMUTABLE",
              "ECR prüft jedes neue Image und kein Tag lässt sich überschreiben",
              "ECR scans every new image and no tag can be overwritten",
              f"Scan beim Push: {bool(scan)}, Tags: {mutability} statt IMMUTABLE (Kapitel 6.1).",
              f"Scan on push: {bool(scan)}, tags: {mutability} instead of IMMUTABLE (chapter 6.1).")
    policy = answer_or({}, ecr.get_lifecycle_policy, repositoryName=name).get("lifecyclePolicyText")
    ctx.check(policy, "Eine Lifecycle Policy räumt alte Images weg", "A lifecycle policy removes old images",
              "Setze sie mit aws ecr put-lifecycle-policy (Kapitel 6.1).",
              "Set it with aws ecr put-lifecycle-policy (chapter 6.1).")
    return repository


def group_replaced(ctx, name):
    groups = ctx.client("autoscaling").describe_auto_scaling_groups(AutoScalingGroupNames=[name])["AutoScalingGroups"]
    ctx.check(not groups, f"Die Auto Scaling Group {name} aus Teil 5 ist ersetzt",
              f"The Auto Scaling group {name} of part 5 is replaced",
              "Entferne das Modul app aus dem Wurzelmodul, das Modul service tritt an seine Stelle (Kapitel 6.2).",
              "Remove the module app from the root module, the module service takes its place (chapter 6.2).")


def load_balancer(ctx, name):
    """Checks the load balancer and its target group of type ip, returns the balancer and the group ARN"""
    elb = ctx.client("elbv2")
    found = answer_or({"LoadBalancers": []}, elb.describe_load_balancers, Names=[name])["LoadBalancers"]
    zones = sorted(item["ZoneName"] for item in found[0].get("AvailabilityZones", [])) if found else []
    if not ctx.check(found and found[0]["Scheme"] == "internet-facing" and len(zones) >= 2,
                     f"Der Load Balancer {name} nimmt Anfragen aus dem Internet in {len(zones)} Zonen an",
                     f"The load balancer {name} takes requests from the internet in {len(zones)} zones",
                     "Beschreibe ihn im Modul service wie in Kapitel 6.2.", "Describe it in the module service as in chapter 6.2."):
        return None, None
    balancer = found[0]
    group_arn = None
    for listener in elb.describe_listeners(LoadBalancerArn=balancer["LoadBalancerArn"])["Listeners"]:
        for action in listener.get("DefaultActions", []):
            if listener["Port"] == 80 and action["Type"] == "forward":
                group_arn = action.get("TargetGroupArn") or \
                    action.get("ForwardConfig", {}).get("TargetGroups", [{}])[0].get("TargetGroupArn")
    group = elb.describe_target_groups(TargetGroupArns=[group_arn])["TargetGroups"][0] if group_arn else {}
    ctx.check(group.get("TargetType") == "ip" and group.get("Port") == PORT and group.get("HealthCheckPath") == "/healthz",
              f"Port 80 leitet an eine Zielgruppe für die Adressen der Tasks auf Port {PORT} weiter, die /healthz prüft",
              f"Port 80 forwards to a target group for the addresses of the tasks on port {PORT} that checks /healthz",
              f"Zielgruppe {group.get('TargetGroupName', '-')}: Typ {group.get('TargetType', '-')}, Port {group.get('Port', '-')}, "
              f"Pfad {group.get('HealthCheckPath', '-')}. Fargate braucht target_type = \"ip\" (Kapitel 6.2).",
              f"Target group {group.get('TargetGroupName', '-')}: type {group.get('TargetType', '-')}, port {group.get('Port', '-')}, "
              f"path {group.get('HealthCheckPath', '-')}. Fargate needs target_type = \"ip\" (chapter 6.2).")
    return balancer, group_arn


def service(ctx, cluster, name, repository, wanted, group_arn):
    ecs = ctx.client("ecs")
    clusters = [item for item in ecs.describe_clusters(clusters=[cluster])["clusters"] if item.get("status") == "ACTIVE"]
    found = ecs.describe_services(cluster=cluster, services=[name], include=["TAGS"])["services"] if clusters else []
    found = [item for item in found if item.get("status") == "ACTIVE"]
    if not ctx.check(found, f"Der Service {name} läuft im Cluster {cluster}", f"The service {name} runs in the cluster {cluster}",
                     "Beschreibe Cluster und Service im Modul service wie in Kapitel 6.2.",
                     "Describe the cluster and the service in the module service as in chapter 6.2."):
        return
    item = found[0]
    fargate = item.get("launchType") == "FARGATE" or any(
        entry.get("capacityProvider", "").startswith("FARGATE") for entry in item.get("capacityProviderStrategy", []))
    definition = ecs.describe_task_definition(taskDefinition=item["taskDefinition"])["taskDefinition"]
    roles = {definition.get("taskRoleArn", "").split("/")[-1], definition.get("executionRoleArn", "").split("/")[-1]}
    container = (definition.get("containerDefinitions") or [{}])[0]
    logs = container.get("logConfiguration", {}).get("logDriver")
    ctx.check(fargate and roles == {"LabRole"} and logs == "awslogs",
              f"Die Tasks laufen auf Fargate mit LabRole und schreiben ihre Logs nach CloudWatch ({item['taskDefinition'].split('/')[-1]})",
              f"The tasks run on Fargate with LabRole and write their logs to CloudWatch ({item['taskDefinition'].split('/')[-1]})",
              f"Start: {item.get('launchType', 'Kapazitätsanbieter')}, Rollen: {', '.join(sorted(roles))}, Logs: {logs or '-'} (Kapitel 6.2).",
              f"Launch: {item.get('launchType', 'capacity provider')}, roles: {', '.join(sorted(roles))}, logs: {logs or '-'} (chapter 6.2).")
    image = container.get("image", "")
    uri = repository["repositoryUri"] if repository else "-"
    tag = image.split(":", 1)[1] if image.startswith(uri + ":") else ""
    images = answer_or({"imageDetails": []}, ctx.client("ecr").describe_images, repositoryName=uri.split("/")[-1],
                       imageIds=[{"imageTag": tag}])["imageDetails"] if tag else []
    ctx.check(images, f"Die Tasks starten das Image {image.split('/')[-1]} aus deinem Repository",
              f"The tasks start the image {image.split('/')[-1]} from your repository",
              f"Image der Aufgabendefinition: {image or '-'}. Es muss in {uri} mit seinem Tag liegen (Kapitel 6.1).",
              f"Image of the task definition: {image or '-'}. It must be in {uri} with its tag (chapter 6.1).")
    if images:
        # describe_images leaves the status of a basic scan empty, the findings call reports it
        scan = answer_or({}, ctx.client("ecr").describe_image_scan_findings, repositoryName=uri.split("/")[-1],
                         imageId={"imageTag": tag})
        status = scan.get("imageScanStatus", {}).get("status", "-")
        summary = scan.get("imageScanFindings", {}).get("findingSeverityCounts")
        counts = ", ".join(f"{key} {value}" for key, value in sorted((summary or {}).items())) or "-"
        ctx.note(f"Scan des Images: {status}, Befunde {counts}", f"Scan of the image: {status}, findings {counts}")
    breaker = item.get("deploymentConfiguration", {}).get("deploymentCircuitBreaker", {})
    ctx.check(breaker.get("enable") and breaker.get("rollback"),
              "Der Circuit Breaker ist mit Rollback eingeschaltet",
              "The circuit breaker is on with rollback",
              "Schalte deployment_circuit_breaker mit rollback = true ein (Kapitel 6.2).",
              "Turn on deployment_circuit_breaker with rollback = true (chapter 6.2).")
    tasks = running_tasks(ecs, cluster, name)
    zones = sorted({task.get("availabilityZone", "") for task in tasks})
    ctx.check(len(tasks) >= 2 and len(tasks) == item.get("desiredCount") and len(zones) >= 2,
              f"{len(tasks)} von {item.get('desiredCount')} gewünschten Tasks laufen in {len(zones)} Zonen",
              f"{len(tasks)} of {item.get('desiredCount')} desired tasks run in {len(zones)} zones",
              "Der Service braucht mindestens zwei laufende Tasks in zwei Zonen. Gestoppte Tasks und ihr Grund stehen "
              "unter aws ecs describe-tasks (Kapitel 6.2).",
              "The service needs at least two running tasks in two zones. Stopped tasks and their reason are shown by "
              "aws ecs describe-tasks (chapter 6.2).")
    untagged = [task["taskArn"].split("/")[-1][:12] for task in tasks if not has_tags(ecs_tags(task), wanted)]
    ctx.check(tasks and not untagged and has_tags(ecs_tags(item), wanted),
              "Der Service und seine Tasks tragen die Tags", "The service and its tasks have the tags",
              "Ohne die Tags: " + (", ".join(untagged[:4]) or name) + ". default_tags erreicht die Tasks nicht, siehe Auftrag 6.",
              "Without the tags: " + (", ".join(untagged[:4]) or name) + ". default_tags does not reach the tasks, see assignment 6.")
    task_groups(ctx, item)
    targets(ctx, group_arn, tasks, item)
    scaling(ctx, cluster, name)


def running_tasks(ecs, cluster, name):
    arns = ecs.list_tasks(cluster=cluster, serviceName=name, desiredStatus="RUNNING")["taskArns"]
    if not arns:
        return []
    tasks = ecs.describe_tasks(cluster=cluster, tasks=arns[:100], include=["TAGS"])["tasks"]
    return [task for task in tasks if task.get("lastStatus") == "RUNNING"]


def task_groups(ctx, item):
    """The tasks take the port of the portal only from the load balancer"""
    attached = item.get("networkConfiguration", {}).get("awsvpcConfiguration", {}).get("securityGroups", [])
    ec2 = ctx.client("ec2")
    groups = ec2.describe_security_groups(GroupIds=attached)["SecurityGroups"] if attached else []
    rules = [rule for group in groups for rule in group["IpPermissions"] if reaches(rule, PORT)]
    ctx.check(any(rule.get("UserIdGroupPairs") for rule in rules) and not any(from_world(rule) for rule in rules),
              f"Die Tasks nehmen Port {PORT} nur vom Load Balancer an",
              f"The tasks accept port {PORT} only from the load balancer",
              f"Die Gruppe der Tasks braucht eine Regel für Port {PORT} aus der Gruppe alb, nicht aus 0.0.0.0/0 (Kapitel 6.2).",
              f"The group of the tasks needs a rule for port {PORT} from the group alb, not from 0.0.0.0/0 (chapter 6.2).")


def targets(ctx, group_arn, tasks, item):
    if not group_arn:
        return
    addresses = set()
    for task in tasks:
        for attachment in task.get("attachments", []):
            addresses |= {detail["value"] for detail in attachment.get("details", []) if detail["name"] == "privateIPv4Address"}
    health = ctx.client("elbv2").describe_target_health(TargetGroupArn=group_arn)["TargetHealthDescriptions"]
    healthy = [entry["Target"]["Id"] for entry in health if entry["TargetHealth"]["State"] == "healthy"]
    linked = group_arn in [entry.get("targetGroupArn") for entry in item.get("loadBalancers", [])]
    ours = [address for address in healthy if address in addresses]
    ctx.check(linked and len(ours) >= 2, f"{len(ours)} Tasks sind gesunde Ziele des Load Balancers",
              f"{len(ours)} tasks are healthy targets of the load balancer",
              "Zustände: " + (", ".join(entry["TargetHealth"]["State"] for entry in health) or "keine Ziele") +
              ". Ein neuer Task braucht ein bis zwei Minuten, der Block load_balancer verbindet Service und Zielgruppe.",
              "States: " + (", ".join(entry["TargetHealth"]["State"] for entry in health) or "no targets") +
              ". A new task takes one to two minutes, the block load_balancer links the service and the target group.")


def scaling(ctx, cluster, name):
    """The autoscaling of the service is a deep dive of chapter 6.2, so it shows as a note that does not count"""
    autoscaling = ctx.client("application-autoscaling")
    resource = f"service/{cluster}/{name}"
    found = answer_or({"ScalableTargets": []}, autoscaling.describe_scalable_targets, ServiceNamespace="ecs",
                      ResourceIds=[resource], ScalableDimension="ecs:service:DesiredCount")["ScalableTargets"]
    policies = answer_or({"ScalingPolicies": []}, autoscaling.describe_scaling_policies, ServiceNamespace="ecs",
                         ResourceId=resource, ScalableDimension="ecs:service:DesiredCount")["ScalingPolicies"]
    tracking = [policy["PolicyName"] for policy in policies if policy["PolicyType"] == "TargetTrackingScaling"]
    if found and tracking:
        low, high = found[0]["MinCapacity"], found[0]["MaxCapacity"]
        ctx.note(f"Vertiefung: Target Tracking hält {low} bis {high} Tasks ({', '.join(tracking)})",
                 f"Deep dive: target tracking keeps {low} to {high} tasks ({', '.join(tracking)})")
    else:
        ctx.note("Vertiefung: kein Target Tracking für den Service, Auftrag 6 verlangt es nicht (Kapitel 6.2)",
                 "Deep dive: no target tracking for the service, assignment 6 does not require it (chapter 6.2)")


def alarm(ctx, name, balancer, group_arn):
    found = ctx.client("cloudwatch").describe_alarms(AlarmNames=[name])["MetricAlarms"]
    item = found[0] if found else {}
    dimensions = {entry["Name"]: entry["Value"] for entry in item.get("Dimensions", [])}
    wanted_balancer = balancer["LoadBalancerArn"].split(":loadbalancer/")[-1] if balancer else None
    wanted_group = group_arn.split(":")[-1] if group_arn else None
    ctx.check(item.get("MetricName") == "UnHealthyHostCount" and dimensions.get("LoadBalancer") == wanted_balancer
              and dimensions.get("TargetGroup") == wanted_group,
              f"Der Alarm {name} misst die kranken Tasks der aktuellen Zielgruppe",
              f"The alarm {name} measures the unhealthy tasks of the current target group",
              "Verschiebe alarm.tf aus dem Modul app ins Modul service (Auftrag 6).",
              "Move alarm.tf from the module app into the module service (assignment 6).")
    sns = ctx.client("sns")
    confirmed = []
    for topic in [action for action in item.get("AlarmActions", []) if action.startswith("arn:aws:sns:")]:
        subscriptions = answer_or({"Subscriptions": []}, sns.list_subscriptions_by_topic, TopicArn=topic)["Subscriptions"]
        confirmed += [entry for entry in subscriptions if entry["Protocol"] in ("email", "email-json")
                      and entry["SubscriptionArn"].startswith("arn:")]
    ctx.check(confirmed, "Eine bestätigte Mail-Adresse erhält den Alarm", "A confirmed e-mail address receives the alarm",
              "Nach jedem Neuaufbau bestätigst du den Link in der neuen Mail von AWS (Auftrag 5).",
              "After every rebuild you confirm the link in the new e-mail of AWS (assignment 5).")


def function(ctx, name):
    """Returns the configuration of a function with its tags, or None"""
    found = answer_or(None, ctx.client("lambda").get_function, FunctionName=name)
    if not found:
        return None
    configuration = found["Configuration"]
    configuration["Tags"] = found.get("Tags", {})
    configuration["Concurrency"] = found.get("Concurrency", {}).get("ReservedConcurrentExecutions")
    return configuration


def function_ok(ctx, name, configuration, wanted):
    tags = configuration.get("Tags", {}) if configuration else {}
    ok = (configuration and configuration.get("Runtime", "").startswith("python3")
          and configuration.get("Role", "").endswith("/LabRole") and all(tags.get(k) == v for k, v in wanted.items()))
    ctx.check(ok, f"Die Funktion {name} läuft mit Python und LabRole und trägt die Tags",
              f"The function {name} runs with Python and LabRole and has the tags",
              "Funktion, Laufzeit, Rolle oder Tags fehlen: " +
              (f"{configuration.get('Runtime', '-')}, {configuration.get('Role', '-').split('/')[-1]}" if configuration else name) +
              " (Kapitel 6.3).",
              "Function, runtime, role or tags are missing: " +
              (f"{configuration.get('Runtime', '-')}, {configuration.get('Role', '-').split('/')[-1]}" if configuration else name) +
              " (chapter 6.3).")
    return bool(ok)


def files_function(ctx, name, bucket, table):
    wanted = {"course": "coe", "owner": ctx.code, "part": "6"}
    configuration = function(ctx, name)
    function_ok(ctx, name, configuration, wanted)
    arn = configuration["FunctionArn"] if configuration else "-"
    notifications = answer_or({}, ctx.client("s3").get_bucket_notification_configuration,
                              Bucket=bucket).get("LambdaFunctionConfigurations", [])
    hits = []
    for entry in notifications:
        rules = {rule["Name"].lower(): rule["Value"] for rule in entry.get("Filter", {}).get("Key", {}).get("FilterRules", [])}
        created = any(event.startswith("s3:ObjectCreated:") for event in entry.get("Events", []))
        if entry.get("LambdaFunctionArn") == arn and created and rules.get("prefix", "") == "uploads/":
            hits.append(entry)
    ctx.check(hits, f"Jede neue Datei unter uploads/ im Bucket {bucket} ruft die Funktion auf",
              f"Every new file under uploads/ in the bucket {bucket} calls the function",
              "Lege aws_s3_bucket_notification mit dem Präfix uploads/ und die Erlaubnis für S3 an (Kapitel 6.3).",
              "Create aws_s3_bucket_notification with the prefix uploads/ and the permission for S3 (chapter 6.3).")
    dynamodb = ctx.client("dynamodb")
    today = datetime.datetime.now(datetime.timezone.utc).date()
    found = None
    for offset in range(DAYS):
        day = (today - datetime.timedelta(days=offset)).isoformat()
        query = {"TableName": table, "KeyConditionExpression": "#d = :d", "FilterExpression": "#t = :t AND #s = :s",
                 "ExpressionAttributeNames": {"#d": "day", "#t": "type", "#s": "source"},
                 "ExpressionAttributeValues": {":d": {"S": day}, ":t": {"S": FILE_TYPE}, ":s": {"S": name}}}
        items = answer_or({"Items": []}, dynamodb.query, **query)["Items"]
        if items:
            found = items[-1]
            break
    detail = found.get("detail", {}).get("S", "") if found else ""
    ctx.check(found and found.get("sha256"), f"Die Funktion hat eine Datei in der Tabelle festgehalten: {detail}",
              f"The function recorded a file in the table: {detail}",
              f"Kein Eintrag vom Typ file aus {name} in den letzten {DAYS} Tagen. Lade über das Portal eine Datei hoch "
              f"und lies das Log der Funktion (Kapitel 6.3).",
              f"No item of the type file from {name} in the last {DAYS} days. Upload a file through the portal "
              f"and read the log of the function (chapter 6.3).")


def stats_api(ctx, name, function_name, origin):
    """Checks the HTTP API with its route, CORS and throttling and calls it, returns the API or None"""
    wanted = {"course": "coe", "owner": ctx.code, "part": "6"}
    function_ok(ctx, function_name, function(ctx, function_name), wanted)
    apigateway = ctx.client("apigatewayv2")
    apis = [item for item in apigateway.get_apis(MaxResults="500")["Items"] if item["Name"] == name]
    if not ctx.check(apis and apis[0].get("ProtocolType") == "HTTP", f"Die HTTP API {name} existiert",
                     f"The HTTP API {name} exists", "Beschreibe sie im Modul functions wie in Kapitel 6.4.",
                     "Describe it in the module functions as in chapter 6.4."):
        return None
    api = apis[0]
    routes = apigateway.get_routes(ApiId=api["ApiId"])["Items"]
    route = [item for item in routes if item.get("RouteKey") == "GET /stats"]
    target = route[0].get("Target", "") if route else ""
    integration = answer_or({}, apigateway.get_integration, ApiId=api["ApiId"],
                            IntegrationId=target.split("/")[-1]) if target.startswith("integrations/") else {}
    ctx.check(f":function:{function_name}" in integration.get("IntegrationUri", ""),
              f"Die Route GET /stats führt zur Funktion {function_name}",
              f"The route GET /stats leads to the function {function_name}",
              "Route und Integration fehlen oder zeigen auf eine andere Funktion (Kapitel 6.4).",
              "The route and the integration are missing or point to another function (chapter 6.4).")
    stages = apigateway.get_stages(ApiId=api["ApiId"])["Items"]
    limits = [(stage.get("DefaultRouteSettings") or {}) for stage in stages if stage.get("StageName") == "$default"]
    rate = limits[0].get("ThrottlingRateLimit") if limits else None
    burst = limits[0].get("ThrottlingBurstLimit") if limits else None
    ctx.check(rate and burst and rate <= 100 and burst <= 200,
              f"Die Stufe $default begrenzt die Anfragen auf {rate} pro Sekunde mit Spitzen bis {burst}",
              f"The stage $default limits the requests to {rate} per second with bursts up to {burst}",
              "Setze in default_route_settings eine Rate von höchstens 100 und einen Burst von höchstens 200 (Kapitel 6.4).",
              "Set a rate of at most 100 and a burst of at most 200 in default_route_settings (chapter 6.4).")
    origins = (api.get("CorsConfiguration") or {}).get("AllowOrigins", [])
    ctx.check(origin and origin in origins and "*" not in origins,
              "Nur Seiten des Portals dürfen die API im Browser lesen (CORS)",
              "Only pages of the portal may read the API in the browser (CORS)",
              f"Erlaubte Herkunft: {', '.join(origins) or '-'}, erwartet {origin or 'die Adresse des Portals'} (Kapitel 6.4).",
              f"Allowed origins: {', '.join(origins) or '-'}, expected {origin or 'the address of the portal'} (chapter 6.4).")
    status, headers, body = fetch(f"{api['ApiEndpoint']}/stats", origin)
    try:
        answer = json.loads(body)
    except ValueError:
        answer = {}
    ok = status == 200 and "events" in answer and "files" in answer
    ctx.check(ok and headers.get("access-control-allow-origin") == origin,
              f"GET {api['ApiEndpoint']}/stats antwortet mit {len(answer.get('events', {}))} Arten von Ereignissen "
              f"und {answer.get('files', {}).get('count', 0)} Dateien",
              f"GET {api['ApiEndpoint']}/stats answers with {len(answer.get('events', {}))} types of events "
              f"and {answer.get('files', {}).get('count', 0)} files",
              f"Antwort {status}, Access-Control-Allow-Origin {headers.get('access-control-allow-origin', '-')}: {body[:160]}",
              f"Answer {status}, Access-Control-Allow-Origin {headers.get('access-control-allow-origin', '-')}: {body[:160]}")
    return api


def fetch(url, origin, timeout=8):
    """Calls a URL with the header Origin like a page of the portal, returns status, headers and body"""
    request = urllib.request.Request(url, headers={"Origin": origin} if origin else {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return answer.status, {key.lower(): value for key, value in answer.headers.items()}, answer.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, {key.lower(): value for key, value in error.headers.items()}, error.read().decode(errors="replace")
    except (OSError, ValueError) as error:
        return 0, {}, str(error)


def concurrency(ctx, names):
    """Both functions together stay below the limit of the lab"""
    reserved = {name: (function(ctx, name) or {}).get("Concurrency") for name in names}
    total = sum(value or 0 for value in reserved.values())
    ctx.check(all(reserved.values()) and total <= LAMBDA_LIMIT,
              f"Die Funktionen reservieren zusammen {total} von {LAMBDA_LIMIT} gleichzeitigen Umgebungen des Labs",
              f"The functions reserve {total} of the {LAMBDA_LIMIT} concurrent environments of the lab together",
              "Setze reserved_concurrent_executions für jede Funktion, zusammen höchstens 10 (Kapitel 6.3).",
              "Set reserved_concurrent_executions for every function, at most 10 together (chapter 6.3).")


def from_code(ctx, cluster, service_name, function_name, api):
    """CloudTrail shows which program created the service, the function and the API"""
    def requested(event, key):
        return (event.get("requestParameters") or {}).get(key)
    wanted = [("CreateService", lambda event: requested(event, "serviceName") == service_name, "Service"),
              ("CreateFunction20150331", lambda event: requested(event, "functionName") == function_name, "Funktion"),
              ("CreateApi", lambda event: api is not None and api["ApiId"] in json.dumps(event.get("responseElements") or {}), "API")]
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
    english = {"Funktion": "function"}
    ctx.check(not missing and not other, "Service, Funktion und API kamen aus OpenTofu",
              "The service, the function and the API came from OpenTofu",
              (f"Noch kein Ereignis in CloudTrail für: {', '.join(missing)}. Das kann nach dem Aufbau bis zu 15 Minuten dauern. " if missing else "") +
              (f"Nicht aus OpenTofu: {', '.join(other)}." if other else ""),
              (f"No event in CloudTrail yet for: {', '.join(english.get(x, x) for x in missing)}. "
               "It can take up to 15 minutes after the build. " if missing else "") +
              (f"Not from OpenTofu: {', '.join(english.get(x, x) for x in other)}." if other else ""))


def portal(ctx, address):
    if not address:
        return
    answers = [fetch(f"{address}/status", None) for _ in range(6)]
    bodies = []
    for _, _, body in answers:
        try:
            bodies.append(json.loads(body))
        except ValueError:
            continue
    bodies = [body for body in bodies if isinstance(body, dict) and body.get("portal") == "wolkenwerk"]
    copies = sorted({body.get("instance", "") for body in bodies if body.get("instance", "").startswith("task ")})
    if not ctx.check(len(copies) >= 2, f"Das Portal antwortet unter {address}/ aus {len(copies)} Tasks",
                     f"The portal answers at {address}/ from {len(copies)} tasks",
                     f"Antwort {answers[-1][0]}: {answers[-1][2][:160]}", f"Answer {answers[-1][0]}: {answers[-1][2][:160]}"):
        return
    body = bodies[-1]
    backends = body.get("backends", {})
    broken = "; ".join(f"{name}: {part.get('error', '')[:120]}" for name, part in backends.items() if not part.get("ok"))
    database = backends.get("database", {})
    ctx.check(body.get("status") == "ok" and database.get("kind") == "postgresql" and database.get("tls") == "verified"
              and backends.get("files", {}).get("kind") == "s3" and backends.get("events", {}).get("kind") == "dynamodb",
              "Das Portal nutzt RDS, S3 und DynamoDB wie in Teil 3", "The portal uses RDS, S3 and DynamoDB as in part 3",
              broken or "Prüfe die Umgebungsvariablen der Aufgabendefinition (Kapitel 6.2).",
              broken or "Check the environment variables of the task definition (chapter 6.2).")
