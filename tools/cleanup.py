#!/usr/bin/env python3
"""Finds what costs money by the hour in your Learner Lab and deletes it on request.

    python3 tools/cleanup.py                    lists everything, deletes nothing
    python3 tools/cleanup.py --delete           deletes after you confirm with yes
    python3 tools/cleanup.py --profile coe      on the laptop, CloudShell needs no profile

The script looks at both regions of the lab, us-east-1 and us-west-2. It lists Auto Scaling groups
with instances, running instances, NAT gateways, Elastic IPs without an instance, interface
endpoints, load balancers, RDS databases, ECS services and EKS clusters, and the buckets with the
tag course=coe, which tofu destroy leaves behind. With --delete it removes them in an order that
works: groups before their instances, services before their load balancers, NAT gateways before
their Elastic IPs, buckets with all their versions. RDS keeps a final snapshot
unless you add --no-snapshot. --tagged restricts everything to resources with the tag course=coe.
Resources of the lab itself have no such tag and are no cost drivers, the script never touches them.
"""
import argparse
import datetime
import os
import sys
import time

REGIONS = ("us-east-1", "us-west-2")
ENGLISH = os.environ.get("COE_LANG", "de") == "en"
# Git Bash on Windows hands Python a pipe in the code page of Windows, umlauts then break
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def tr(de, en):
    return en if ENGLISH else de


def course_tag(tags):
    return any(item.get("Key") == "course" and item.get("Value") == "coe" for item in tags or [])


def release(ec2, allocation):
    """Releases an Elastic IP. Right after its NAT gateway is deleted, AWS still shows the address
    on the gateway's network interface for a little while, so the release is tried again."""
    for attempt in range(30):
        try:
            ec2.release_address(AllocationId=allocation)
            return
        except Exception as error:
            code = getattr(error, "response", {}).get("Error", {}).get("Code", "")
            if code not in ("InvalidNetworkInterfaceID.NotFound", "InvalidIPAddress.InUse") or attempt == 29:
                raise
            time.sleep(10)


class Finder:
    def __init__(self, session, tagged, snapshot=True):
        self.session = session
        self.tagged = tagged
        self.snapshot = snapshot
        self.found = []

    def add(self, region, kind, name, tags, remove):
        if self.tagged and not course_tag(tags):
            return
        self.found.append({"region": region, "kind": kind, "name": name, "course": course_tag(tags), "remove": remove})

    def scan(self):
        for region in REGIONS:
            client = lambda service: self.session.client(service, region_name=region)  # noqa: E731
            for step in (self.auto_scaling, self.ecs, self.eks, self.load_balancers, self.databases, self.nat_gateways,
                         self.endpoints, self.instances, self.addresses):
                try:
                    step(region, client)
                except Exception as error:
                    print(tr(f"{region}: {step.__name__} nicht lesbar ({str(error)[:120]})",
                             f"{region}: {step.__name__} not readable ({str(error)[:120]})"))
        self.buckets()
        return self.found

    def auto_scaling(self, region, client):
        autoscaling = client("autoscaling")
        for page in autoscaling.get_paginator("describe_auto_scaling_groups").paginate():
            for group in page["AutoScalingGroups"]:
                if group["DesiredCapacity"] == 0 and not group["Instances"] or group.get("Status"):
                    continue  # an empty group costs nothing, Status appears only while it is deleted
                name = group["AutoScalingGroupName"]
                # A group replaces every instance that is stopped or terminated on its own, so it goes
                # first and takes its instances along
                self.add(region, f"Auto Scaling ({group['DesiredCapacity']})", name, group.get("Tags"),
                         lambda name=name: autoscaling.delete_auto_scaling_group(AutoScalingGroupName=name, ForceDelete=True))

    def ecs(self, region, client):
        ecs = client("ecs")
        for cluster in ecs.list_clusters()["clusterArns"]:
            arns = ecs.list_services(cluster=cluster)["serviceArns"]
            for start in range(0, len(arns), 10):
                for service in ecs.describe_services(cluster=cluster, services=arns[start:start + 10], include=["TAGS"])["services"]:
                    if service["status"] == "ACTIVE":
                        tags = [{"Key": item["key"], "Value": item["value"]} for item in service.get("tags", [])]

                        def remove(cluster=cluster, name=service["serviceName"]):
                            # A service stops its tasks first, force deletes it at once
                            ecs.update_service(cluster=cluster, service=name, desiredCount=0)
                            ecs.delete_service(cluster=cluster, service=name, force=True)
                        self.add(region, "ECS service", service["serviceName"], tags, remove)

    def eks(self, region, client):
        eks = client("eks")
        for name in eks.list_clusters()["clusters"]:
            tags = [{"Key": key, "Value": value} for key, value in eks.describe_cluster(name=name)["cluster"].get("tags", {}).items()]

            def remove(name=name):
                for group in eks.list_nodegroups(clusterName=name)["nodegroups"]:
                    eks.delete_nodegroup(clusterName=name, nodegroupName=group)
                    eks.get_waiter("nodegroup_deleted").wait(clusterName=name, nodegroupName=group)
                for profile in eks.list_fargate_profiles(clusterName=name)["fargateProfileNames"]:
                    eks.delete_fargate_profile(clusterName=name, fargateProfileName=profile)
                    eks.get_waiter("fargate_profile_deleted").wait(clusterName=name, fargateProfileName=profile)
                eks.delete_cluster(name=name)
            self.add(region, "EKS cluster", name, tags, remove)

    def load_balancers(self, region, client):
        elb = client("elbv2")
        for balancer in elb.describe_load_balancers()["LoadBalancers"]:
            arn = balancer["LoadBalancerArn"]
            tags = elb.describe_tags(ResourceArns=[arn])["TagDescriptions"][0]["Tags"]
            self.add(region, "Load balancer", balancer["LoadBalancerName"], tags,
                     lambda arn=arn: elb.delete_load_balancer(LoadBalancerArn=arn))

    def databases(self, region, client):
        rds = client("rds")
        for db in rds.describe_db_instances()["DBInstances"]:
            name = db["DBInstanceIdentifier"]
            if db["DBInstanceStatus"] == "deleting":
                continue

            def remove(name=name, protected=db.get("DeletionProtection")):
                if protected:
                    raise RuntimeError(tr("Löschschutz ist aktiv", "deletion protection is on"))
                if self.snapshot:
                    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d-%H%M")
                    rds.delete_db_instance(DBInstanceIdentifier=name, FinalDBSnapshotIdentifier=f"{name}-final-{stamp}")
                else:
                    rds.delete_db_instance(DBInstanceIdentifier=name, SkipFinalSnapshot=True)
            self.add(region, f"RDS ({db['DBInstanceStatus']})", name, db.get("TagList", []), remove)

    def nat_gateways(self, region, client):
        ec2 = client("ec2")
        for gateway in ec2.describe_nat_gateways(Filter=[{"Name": "state", "Values": ["pending", "available"]}])["NatGateways"]:
            def remove(ident=gateway["NatGatewayId"], addresses=gateway.get("NatGatewayAddresses", [])):
                ec2.delete_nat_gateway(NatGatewayId=ident)
                # The Elastic IP of the gateway can be released only once the gateway is gone, and it
                # costs on its own while nobody uses it
                for _ in range(60):
                    state = ec2.describe_nat_gateways(NatGatewayIds=[ident])["NatGateways"][0]["State"]
                    if state == "deleted":
                        break
                    time.sleep(10)
                for address in addresses:
                    if address.get("AllocationId"):
                        release(ec2, address["AllocationId"])
            self.add(region, "NAT gateway", gateway["NatGatewayId"], gateway.get("Tags"), remove)

    def endpoints(self, region, client):
        ec2 = client("ec2")
        for endpoint in ec2.describe_vpc_endpoints(Filters=[{"Name": "vpc-endpoint-type", "Values": ["Interface"]}])["VpcEndpoints"]:
            if endpoint["State"].lower() not in ("deleting", "deleted"):
                self.add(region, "Interface endpoint", f"{endpoint['VpcEndpointId']} {endpoint['ServiceName']}",
                         endpoint.get("Tags"), lambda ident=endpoint["VpcEndpointId"]: ec2.delete_vpc_endpoints(VpcEndpointIds=[ident]))

    def instances(self, region, client):
        ec2 = client("ec2")
        pages = ec2.get_paginator("describe_instances").paginate(
            Filters=[{"Name": "instance-state-name", "Values": ["pending", "running"]}])
        for page in pages:
            for reservation in page["Reservations"]:
                for instance in reservation["Instances"]:
                    ident = instance["InstanceId"]
                    names = [item["Value"] for item in instance.get("Tags", []) if item["Key"] == "Name"]
                    self.add(region, "EC2", f"{ident} {names[0] if names else ''}".strip(), instance.get("Tags"),
                             lambda ident=ident: ec2.terminate_instances(InstanceIds=[ident]))

    def addresses(self, region, client):
        ec2 = client("ec2")
        for address in ec2.describe_addresses()["Addresses"]:
            # An address that still belongs to a NAT gateway goes together with the gateway
            if "AssociationId" not in address:
                self.add(region, "Elastic IP", address["PublicIp"], address.get("Tags"),
                         lambda ident=address["AllocationId"]: release(ec2, ident))

    def buckets(self):
        s3 = self.session.client("s3", region_name="us-east-1")
        for bucket in s3.list_buckets()["Buckets"]:
            name = bucket["Name"]
            try:
                tags = s3.get_bucket_tagging(Bucket=name)["TagSet"]
            except Exception:
                continue  # NoSuchTagSet, no tags means no course bucket
            if course_tag(tags):
                region = s3.get_bucket_location(Bucket=name).get("LocationConstraint") or "us-east-1"
                self.found.append({"region": region, "kind": "S3 bucket", "name": name, "course": True,
                                   "remove": lambda name=name, region=region: empty_bucket(self.session, name, region)})


def empty_bucket(session, name, region):
    """Deletes every version and delete marker, then the bucket"""
    s3 = session.client("s3", region_name=region)
    for page in s3.get_paginator("list_object_versions").paginate(Bucket=name):
        items = [{"Key": item["Key"], "VersionId": item["VersionId"]}
                 for item in page.get("Versions", []) + page.get("DeleteMarkers", [])]
        if items:
            s3.delete_objects(Bucket=name, Delete={"Objects": items, "Quiet": True})
    s3.delete_bucket(Bucket=name)


def main():
    parser = argparse.ArgumentParser(description=tr("Findet Kostentreiber im Learner Lab und löscht sie auf Wunsch",
                                                    "Finds cost drivers in the Learner Lab and deletes them on request"))
    parser.add_argument("--delete", action="store_true", help="delete what the list shows")
    parser.add_argument("--yes", action="store_true", help="delete without asking")
    parser.add_argument("--tagged", action="store_true", help="only resources with the tag course=coe")
    parser.add_argument("--no-snapshot", action="store_true", help="delete RDS without a final snapshot")
    parser.add_argument("--profile", help="AWS profile, only needed outside CloudShell")
    args = parser.parse_args()
    try:
        import boto3
        session = boto3.Session(profile_name=args.profile)
        session.client("sts", region_name="us-east-1").get_caller_identity()
    except Exception as error:
        sys.exit(tr("Kein Zugriff auf AWS: ", "No access to AWS: ") + str(error)[:300])

    found = Finder(session, args.tagged, snapshot=not args.no_snapshot).scan()
    if not found:
        print(tr("Nichts gefunden, das nach Stunden kostet.", "Nothing found that costs by the hour."))
        return
    for item in found:
        mark = "course=coe" if item["course"] else ""
        print(f"{item['region']:10} {item['kind']:20} {item['name']}  {mark}")
    if not args.delete:
        print(tr(f"\n{len(found)} Ressourcen. Mit --delete löscht das Skript sie.",
                 f"\n{len(found)} resources. With --delete the script deletes them."))
        return
    if not args.yes:
        answer = input(tr(f"\n{len(found)} Ressourcen löschen? Tippe yes: ", f"\nDelete {len(found)} resources? Type yes: "))
        if answer.strip() != "yes":
            print(tr("Abgebrochen, nichts gelöscht.", "Cancelled, nothing deleted."))
            return
    failed = 0
    for item in found:
        try:
            item["remove"]()
            print(tr(f"gelöscht: {item['kind']} {item['name']}", f"deleted: {item['kind']} {item['name']}"))
        except Exception as error:
            failed += 1
            print(tr(f"nicht gelöscht: {item['kind']} {item['name']}: {str(error)[:200]}",
                     f"not deleted: {item['kind']} {item['name']}: {str(error)[:200]}"))
        time.sleep(0.2)
    print(tr("Fertig. Instanzen, NAT-Gateways und Datenbanken brauchen einige Minuten, bis sie ganz weg sind.",
             "Done. Instances, NAT gateways and databases take a few minutes until they are gone."))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
