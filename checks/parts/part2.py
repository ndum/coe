"""Check part2 for assignment 2: the member portal on EC2 in its own VPC"""
from checklib import has_tags, http_json

ADMIN_PORTS = (22, 3389)
WORLD = ("0.0.0.0/0", "::/0")


def reaches(permission, port):
    """True if an inbound rule covers the TCP port"""
    if permission.get("IpProtocol") == "-1":
        return True
    if permission.get("IpProtocol") not in ("tcp", "6"):
        return False
    return permission.get("FromPort", 0) <= port <= permission.get("ToPort", 65535)


def from_world(permission):
    sources = [item["CidrIp"] for item in permission.get("IpRanges", [])]
    sources += [item["CidrIpv6"] for item in permission.get("Ipv6Ranges", [])]
    return any(source in WORLD for source in sources)


def run(ctx):
    ec2 = ctx.client("ec2")
    wanted = {"course": "coe", "owner": ctx.code}
    answer = ctx.call(ec2.describe_instances, Filters=[{"Name": "tag:owner", "Values": [ctx.code]},
                                                      {"Name": "instance-state-name", "Values": ["running"]}])
    if answer is None:
        return
    instances = [item for reservation in answer["Reservations"] for item in reservation["Instances"]
                 if item.get("PublicIpAddress")]
    if not ctx.check(instances, f"Eine Instanz mit dem Tag owner={ctx.code} läuft mit einer öffentlichen IPv4-Adresse",
                     f"An instance with the tag owner={ctx.code} runs with a public IPv4 address",
                     "Starte das Portal wie in Kapitel 2.3 und gib der Instanz die Tags aus Kapitel 0.4.",
                     "Launch the portal as in chapter 2.3 and give the instance the tags of chapter 0.4."):
        return
    # With more than one candidate the one whose portal answers counts
    portal = None
    for item in instances:
        status, body = http_json(f"http://{item['PublicIpAddress']}/status")
        if status and isinstance(body, dict) and body.get("portal") == "wolkenwerk":
            instance, portal = item, (status, body)
            break
    else:
        instance = instances[0]
    instance_id, address = instance["InstanceId"], instance["PublicIpAddress"]
    ctx.note(f"Instanz {instance_id} mit {address} in {instance['Placement']['AvailabilityZone']}",
             f"Instance {instance_id} with {address} in {instance['Placement']['AvailabilityZone']}")
    ctx.check(has_tags(instance, wanted), "Die Instanz trägt die Tags course=coe und owner",
              "The instance has the tags course=coe and owner")

    check_network(ctx, ec2, instance, wanted)
    check_groups(ctx, ec2, instance)

    profile = instance.get("IamInstanceProfile", {}).get("Arn", "")
    ctx.check(profile.endswith("/LabInstanceProfile"), "Die Instanz hat das Instanzprofil LabInstanceProfile",
              "The instance has the instance profile LabInstanceProfile",
              "Ohne Instanzprofil erreicht der Agent von Session Manager AWS nicht (Kapitel 2.3).",
              "Without an instance profile the Session Manager agent cannot reach AWS (chapter 2.3).")
    ctx.check(instance.get("MetadataOptions", {}).get("HttpTokens") == "required",
              "Die Instanz verlangt IMDSv2", "The instance requires IMDSv2")

    info = ctx.call(ctx.client("ssm").describe_instance_information,
                    Filters=[{"Key": "InstanceIds", "Values": [instance_id]}])
    if info is not None:
        found = info["InstanceInformationList"]
        ping = found[0]["PingStatus"] if found else "-"
        ctx.check(ping == "Online", f"Session Manager erreicht die Instanz ({ping})",
                  f"Session Manager reaches the instance ({ping})",
                  "Prüfe Instanzprofil und Weg ins Internet, der Agent meldet sich nach einigen Minuten (Kapitel 2.4).",
                  "Check the instance profile and the path to the internet, the agent reports after a few minutes (chapter 2.4).")

    status, body = portal or http_json(f"http://{address}/status")
    answers = status == 200 and isinstance(body, dict) and body.get("portal") == "wolkenwerk"
    ctx.check(answers, f"Das Portal antwortet unter http://{address}/", f"The portal answers at http://{address}/",
              f"Antwort {status}: {str(body)[:160]}", f"Answer {status}: {str(body)[:160]}")
    if answers:
        ctx.check(body.get("owner") == ctx.code, f"Das Portal zeigt deinen Code ({body.get('owner') or '-'})",
                  f"The portal shows your code ({body.get('owner') or '-'})",
                  "Das Startskript liest den Tag owner beim ersten Start, setze ihn schon beim Starten der Instanz.",
                  "The user data reads the tag owner at the first start, set it when you launch the instance.")

    nat = ctx.call(ec2.describe_nat_gateways, Filter=[{"Name": "state", "Values": ["pending", "available"]}])
    if nat is not None:
        ctx.check(not nat["NatGateways"], "Kein NAT-Gateway läuft mehr", "No NAT gateway is left",
                  "Lösche das NAT-Gateway und gib danach seine Elastic IP frei (Kapitel 2.4).",
                  "Delete the NAT gateway and then release its Elastic IP (chapter 2.4).")


def check_network(ctx, ec2, instance, wanted):
    vpc_id = instance["VpcId"]
    vpc = ec2.describe_vpcs(VpcIds=[vpc_id])["Vpcs"][0]
    ctx.check(not vpc.get("IsDefault"), f"Die Instanz läuft in einer eigenen VPC ({vpc_id}, {vpc['CidrBlock']})",
              f"The instance runs in a VPC of its own ({vpc_id}, {vpc['CidrBlock']})",
              "Die Default-VPC zählt nicht, baue die VPC aus Kapitel 2.1.", "The default VPC does not count, build the VPC of chapter 2.1.")
    ctx.check(has_tags(vpc, wanted), "Die VPC trägt die Tags course=coe und owner", "The VPC has the tags course=coe and owner")
    in_vpc = [{"Name": "vpc-id", "Values": [vpc_id]}]
    subnets = ec2.describe_subnets(Filters=in_vpc)["Subnets"]
    tables = ec2.describe_route_tables(Filters=in_vpc)["RouteTables"]
    main = [table for table in tables if any(link.get("Main") for link in table.get("Associations", []))]
    linked = {link["SubnetId"]: table for table in tables for link in table.get("Associations", []) if link.get("SubnetId")}

    def public(subnet_id):
        # A subnet without an own route table uses the main route table of the VPC
        table = linked.get(subnet_id, main[0] if main else {"Routes": []})
        return any(route.get("GatewayId", "").startswith("igw-") and route.get("DestinationCidrBlock") == "0.0.0.0/0"
                   for route in table["Routes"])

    open_zones = sorted({item["AvailabilityZone"] for item in subnets if public(item["SubnetId"])})
    closed_zones = sorted({item["AvailabilityZone"] for item in subnets if not public(item["SubnetId"])})
    ctx.check(len(open_zones) >= 2, f"Öffentliche Subnetze liegen in zwei Zonen ({', '.join(open_zones) or '-'})",
              f"Public subnets lie in two zones ({', '.join(open_zones) or '-'})",
              "Ein öffentliches Subnetz hat eine Route 0.0.0.0/0 zum Internet Gateway.",
              "A public subnet has a route 0.0.0.0/0 to the internet gateway.")
    ctx.check(len(closed_zones) >= 2, f"Private Subnetze liegen in zwei Zonen ({', '.join(closed_zones) or '-'})",
              f"Private subnets lie in two zones ({', '.join(closed_zones) or '-'})",
              "Ein privates Subnetz hat keine Route zum Internet Gateway, auch nicht über die Haupt-Routentabelle.",
              "A private subnet has no route to the internet gateway, not even through the main route table.")
    ctx.check(public(instance["SubnetId"]), "Die Instanz liegt in einem öffentlichen Subnetz",
              "The instance lies in a public subnet")


def check_groups(ctx, ec2, instance):
    groups = ec2.describe_security_groups(Filters=[{"Name": "vpc-id", "Values": [instance["VpcId"]]}])["SecurityGroups"]
    attached = {item["GroupId"] for item in instance["SecurityGroups"]}
    web = [item for item in groups if item["GroupName"].lower().endswith("web")]
    db = [item for item in groups if item["GroupName"].lower().endswith("db")]
    if ctx.check(web, "Die Security Group web existiert", "The security group web exists"):
        ctx.check(web[0]["GroupId"] in attached, "Die Instanz nutzt die Gruppe web", "The instance uses the group web")
        ctx.check(any(reaches(rule, 80) and from_world(rule) for rule in web[0]["IpPermissions"]),
                  "web lässt HTTP auf Port 80 aus dem Internet zu", "web lets HTTP on port 80 in from the internet")
    if ctx.check(db, "Die Security Group db existiert", "The security group db exists"):
        rules = db[0]["IpPermissions"]
        web_id = web[0]["GroupId"] if web else ""
        from_web = any(reaches(rule, 5432) and any(pair.get("GroupId") == web_id for pair in rule.get("UserIdGroupPairs", []))
                       for rule in rules)
        only_groups = all(not rule.get("IpRanges") and not rule.get("Ipv6Ranges") for rule in rules)
        ctx.check(from_web and only_groups, "db lässt PostgreSQL (5432) nur aus der Gruppe web zu",
                  "db lets PostgreSQL (5432) in only from the group web",
                  "Die Regel nennt als Quelle die Gruppe web, keinen Adressbereich (Kapitel 2.2).",
                  "The rule names the group web as its source, no address range (chapter 2.2).")
    exposed = sorted({f"{item['GroupName']} {port}" for item in groups for rule in item["IpPermissions"]
                      for port in ADMIN_PORTS if reaches(rule, port) and from_world(rule)})
    ctx.check(not exposed, "Kein Admin-Port (22, 3389) ist aus dem Internet erreichbar",
              "No admin port (22, 3389) can be reached from the internet",
              "Offen: " + ", ".join(exposed), "Open: " + ", ".join(exposed))
