"""Shared parts of the checks of CoE: the report, the AWS clients and the warnings about costs.

The checks only read. They run in CloudShell, which brings Python 3.9 and boto3, so this code stays
compatible with Python 3.9.
"""
import datetime
import hashlib
import json
import ssl
import urllib.error
import urllib.request

VERSION = "1.0.0"
REGIONS = ("us-east-1", "us-west-2")


class Context:
    """Holds the personal code, the language, the AWS clients and the lines of the report"""

    def __init__(self, code, lang, session, final=False, idea=""):
        self.code = code
        self.lang = lang
        self.session = session
        # part7 and project know a second mode, the end after the teardown
        self.final = final
        # The project idea whose acceptance criteria the check project reads, empty for an own project
        self.idea = idea
        self.clients = {}
        self.lines = []
        self.warnings = []
        self.passed = 0
        self.failed = 0

    def tr(self, de, en):
        return en if self.lang == "en" else de

    def client(self, service, region="us-east-1"):
        if (service, region) not in self.clients:
            self.clients[(service, region)] = self.session.client(service, region_name=region)
        return self.clients[(service, region)]

    def check(self, ok, de, en, hint_de="", hint_en=""):
        """Adds a line that counts, a failed line gets the hint below it"""
        ok = bool(ok)
        self.lines.append(f"- [{'x' if ok else ' '}] {self.tr(de, en)}")
        if ok:
            self.passed += 1
        else:
            self.failed += 1
            if hint_de or hint_en:
                self.lines.append(f"  {self.tr(hint_de, hint_en)}")
        return ok

    def note(self, de, en):
        """Adds a line that does not count, for values the reader may want to see"""
        self.lines.append(f"- {self.tr(de, en)}")

    def warn(self, de, en):
        self.warnings.append(self.tr(de, en))

    def call(self, function, **arguments):
        """Calls AWS and returns the answer or None, a refused call becomes a failed line"""
        try:
            return function(**arguments)
        except Exception as error:  # botocore raises many classes, the message is what counts
            name = getattr(function, "__name__", "call")
            self.check(False, f"Aufruf {name} gelingt", f"The call {name} succeeds", str(error)[:240], str(error)[:240])
            return None


def has_tags(resource, wanted):
    tags = {tag["Key"]: tag["Value"] for tag in resource.get("Tags", [])}
    return all(tags.get(key) == value for key, value in wanted.items())


def tag(resource, key):
    return {tag["Key"]: tag["Value"] for tag in resource.get("Tags", [])}.get(key, "")


def http_json(url, timeout=6, insecure=False):
    """Fetches a JSON answer, returns (status, body or error text), insecure accepts the self-signed certificate
    that a load balancer in the lab uses, because the lab has no domain for a trusted one"""
    context = None
    if insecure:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(url, timeout=timeout, context=context) as answer:
            return answer.status, json.loads(answer.read().decode())
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read().decode())
        except ValueError:
            return error.code, str(error)
    except (OSError, ValueError) as error:
        return 0, str(error)


def cost_drivers(ctx):
    """Lists what costs by the hour in both regions of the lab, as lines for the warnings"""
    found = []
    for region in REGIONS:
        ec2 = ctx.client("ec2", region)
        listers = [
            # DescribeNatGateways names its parameter Filter, unlike the other calls of EC2
            ("NAT gateway", lambda: [item["NatGatewayId"] for item in ec2.describe_nat_gateways(
                Filter=[{"Name": "state", "Values": ["pending", "available"]}])["NatGateways"]]),
            ("EC2", lambda: [item["InstanceId"] for reservation in ec2.describe_instances(
                Filters=[{"Name": "instance-state-name", "Values": ["pending", "running"]}])["Reservations"]
                for item in reservation["Instances"]]),
            ("Elastic IP", lambda: [item.get("PublicIp", "") for item in ec2.describe_addresses()["Addresses"]
                                    if "AssociationId" not in item]),
            ("Interface endpoint", lambda: [item["VpcEndpointId"] for item in ec2.describe_vpc_endpoints(
                Filters=[{"Name": "vpc-endpoint-type", "Values": ["Interface"]}])["VpcEndpoints"]]),
            # A group with instances brings them back after every stop or termination
            ("Auto Scaling", lambda: [f"{item['AutoScalingGroupName']} ({item['DesiredCapacity']})" for item in
                                      ctx.client("autoscaling", region).describe_auto_scaling_groups()["AutoScalingGroups"]
                                      if item["DesiredCapacity"] > 0]),
            ("Load balancer", lambda: [item["LoadBalancerName"] for item in
                                       ctx.client("elbv2", region).describe_load_balancers()["LoadBalancers"]]),
            ("RDS", lambda: [item["DBInstanceIdentifier"] for item in
                             ctx.client("rds", region).describe_db_instances()["DBInstances"]]),
            ("ECS service", lambda: ecs_services(ctx.client("ecs", region))),
            ("EKS", lambda: ctx.client("eks", region).list_clusters()["clusters"]),
        ]
        for kind, lister in listers:
            try:
                names = lister()
            except Exception as error:
                found.append(f"{region} {kind}: {ctx.tr('nicht lesbar', 'not readable')} ({str(error)[:80]})")
                continue
            if names:
                found.append(f"{region} {kind}: {', '.join(names)}")
    return found


def ecs_services(ecs):
    running = []
    for cluster in ecs.list_clusters()["clusterArns"]:
        arns = ecs.list_services(cluster=cluster)["serviceArns"]
        if arns:
            services = ecs.describe_services(cluster=cluster, services=arns[:10])["services"]
            running += [item["serviceName"] for item in services if item.get("desiredCount", 0) > 0]
    return running


def report(ctx, name, account):
    """Writes the report as Markdown with a hash over its body, returns its text"""
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    head = [
        f"# CoE check {name}",
        "",
        f"- {ctx.tr('Code', 'Code')}: {ctx.code}",
        f"- {ctx.tr('Konto', 'Account')}: {account}",
        f"- {ctx.tr('Zeit', 'Time')}: {stamp}",
        f"- {ctx.tr('Version des Checks', 'Check version')}: {VERSION}",
        "",
        f"## {ctx.tr('Prüfungen', 'Checks')}",
        "",
    ]
    total = ctx.passed + ctx.failed
    foot = ["", ctx.tr(f"{ctx.passed} von {total} Prüfungen erfüllt.", f"{ctx.passed} of {total} checks passed.")]
    if ctx.warnings:
        foot += ["", f"## {ctx.tr('Kosten', 'Costs')}", "",
                 ctx.tr("Diese Ressourcen kosten, solange sie laufen. Entferne sie, sobald du sie nicht mehr brauchst.",
                        "These resources cost money while they run. Remove them as soon as you no longer need them."),
                 ""] + [f"- {line}" for line in ctx.warnings]
    body = "\n".join(head + ctx.lines + foot)
    digest = hashlib.sha256(body.encode()).hexdigest()[:16]
    return stamp, f"{body}\n\nhash {digest}\n"
