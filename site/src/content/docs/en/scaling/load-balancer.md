---
title: Load balancers
description: The database from the snapshot of part 3, Application and Network Load Balancers, listeners, target groups and health checks, a launch template with the settings of the portal, and the cost of a load balancer.
sidebar:
  order: 1
---

:::message[Simone Wyss]
"This year's general assembly takes place online. On one evening, all members vote in the portal at the same time. If our only server fails that evening, the assembly is over. I want the portal to survive an evening like that."
:::

:::goals
After this chapter you can:

- Restore a database from a snapshot and hand its password back to RDS
- Tell Application and Network Load Balancers apart
- Set up the listener, target group and health check of an Application Load Balancer
- Launch identical instances from a launch template
- Estimate what a load balancer costs
:::

## Getting the database back

After assignment 3 you deleted the database and kept a final snapshot, `coe-abc-db-final`. The database now comes back from it, with the members and announcements of part 3. Start the restore first, because it takes the longest. In the tests, the database was available after seven to a little over eight minutes.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
DB_GROUP=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=db \
  --query 'SecurityGroups[0].GroupId' --output text)
aws rds restore-db-instance-from-db-snapshot --db-instance-identifier coe-abc-db \
  --db-snapshot-identifier coe-abc-db-final --db-instance-class db.t4g.micro --storage-type gp2 \
  --no-multi-az --db-subnet-group-name coe-abc-db --vpc-security-group-ids $DB_GROUP --no-publicly-accessible \
  --backup-retention-period 7 --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query DBInstance.DBInstanceStatus --output text
```

Without `--storage-type`, a restore picks gp3, but the Learner Lab allows only gp2. Without the subnet group and the security group, the database would land in the default VPC and its group `default`. You pass the tags again. The final snapshot carries none, so without `--tags` the new database would have no tags.

The snapshot also holds the password of the user `postgres` as it was when you deleted the database. RDS deleted the secret with the old database, though. At restore time RDS can create a new secret for Oracle only, so for PostgreSQL you add it with a change once the database runs. RDS then sets a new password and stores it in a new secret:

```bash
aws rds wait db-instance-available --db-instance-identifier coe-abc-db
aws rds modify-db-instance --db-instance-identifier coe-abc-db --manage-master-user-password --apply-immediately \
  --query DBInstance.DBInstanceStatus --output text
aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].[DBInstanceStatus, Endpoint.Address, MasterUserSecret.SecretStatus]' --output text
```

In the test, the new secret was ready after a little over a minute. Its name starts with `rds!db-` again, but the ID after it is new. The portal therefore needs a new value for `PORTAL_DB_SECRET`. `PORTAL_DB_HOST` stays the same, because the endpoint comes from the name of the database.

## Load balancing at AWS

A load balancer takes all requests under one name and spreads them over several targets. When a target stops answering, it no longer sends requests there. Elastic Load Balancing offers three types:

| Type | Works with | Suits |
|---|---|---|
| Application Load Balancer (ALB) | HTTP and HTTPS | web applications, rules by path or host name, targets are instances, IP addresses or Lambda functions |
| Network Load Balancer (NLB) | TCP, UDP and TLS | protocols other than HTTP, very many connections, one fixed IP address per zone |
| Gateway Load Balancer | IP packets | firewalls and other appliances that all traffic has to pass |

The Classic Load Balancer is the previous generation, and AWS recommends an ALB or NLB for new applications. The portal speaks HTTP, so you use an ALB. It runs in at least two zones, with a node of its own in each. Its DNS name resolves to the addresses of these nodes. Every node spreads requests over the targets in all zones, and for an ALB this cross-zone load balancing is always on.

## Listener, target group and health check

The listener waits on a port and protocol, here HTTP on port 80. Its rules decide where a request goes. The default rule forwards everything to a target group. The target group knows the targets, the instances with the portal, and checks regularly whether they answer.

![At the top, members open the portal over HTTP on port 80. In the VPC coe-abc-vpc, the Application Load Balancer coe-abc-alb in the group alb takes the requests, and its listener forwards them to the target group coe-abc-portal. Below are the zones us-east-1a on the left and us-east-1b on the right. Each public subnet runs an instance with the portal in the group web, which accepts port 80 only from the group alb. The load balancer asks both for /healthz. Both instances connect to the database coe-abc-db in the private subnet of us-east-1a, restored from the snapshot of part 3. The private subnet of us-east-1b stays empty, a copy would exist only with Multi-AZ. A band at the bottom names the Auto Scaling group coe-abc-portal, which launches two to four instances in both public subnets. Notice that the instances in both zones use the same database.](../../../../assets/figures/en/p4c1-load-balancer.svg)

That check is the health check. By default, the ALB asks for `/` over HTTP every 30 seconds, waits five seconds for an answer, declares a target healthy after five good answers and unhealthy after two bad ones. Only the code 200 counts as good. For the course you ask for `/healthz` every ten seconds and need two equal answers in a row. A new instance thus gets requests after about 20 seconds, and a failed one loses them just as fast.

`/healthz` only reports whether the portal runs. `/status` also checks the database, the bucket and the table. If the health check asked for `/status`, an outage of the database would make all instances unhealthy at once, although each of them is fine. A health check therefore tests only what replacing the instance can fix. If all targets are unhealthy anyway, the ALB spreads the requests over all of them again, because that beats no answer at all.

A target goes through these states:

| State | Meaning |
|---|---|
| `initial` | just registered, the first health checks are running |
| `healthy` | receives requests |
| `unhealthy` | failed the health checks and receives no requests |
| `draining` | being deregistered and only finishes the requests in flight |
| `unused` | belongs to no zone of the load balancer or is stopped |

When a target is deregistered, the ALB waits for requests in flight to finish, by default for up to 300 seconds. The pages of the portal answer in milliseconds, so 30 seconds are enough.

:::cc
In CC, Traefik spread the requests over the pods of the web shop, and Kubernetes asked `/healthz` with its probes, see [The web shop](https://cc.ndum.ch/en/platform/gitops/#the-web-shop). The listener of the ALB takes the role of Traefik, its health check that of the readiness probe. Who replaces unhealthy instances is the subject of [chapter 4.2](../auto-scaling/).
:::

## The groups for the load balancer and the instances

The load balancer gets a security group of its own, `alb`, which accepts port 80 from the internet. After that, the group `web` of the instances lets port 80 in only from the group `alb`. The portal is then reachable only through the load balancer, where its health checks and metrics come from.

```bash
ALB_GROUP=$(aws ec2 create-security-group --vpc-id $VPC --group-name alb --description "Load balancer over HTTP" \
  --tag-specifications 'ResourceType=security-group,Tags=[{Key=Name,Value=coe-abc-alb},{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=4}]' \
  --query GroupId --output text)
WEB=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=web \
  --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 authorize-security-group-ingress --group-id $ALB_GROUP --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $WEB --protocol tcp --port 80 --source-group $ALB_GROUP
aws ec2 revoke-security-group-ingress --group-id $WEB --protocol tcp --port 80 --cidr 0.0.0.0/0
```

## Creating the load balancer

Three commands create the target group, the load balancer and the listener. The load balancer sits in the two public subnets.

```bash
PUBLIC=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*public*" \
  --query 'Subnets[].SubnetId' --output text)
TG=$(aws elbv2 create-target-group --name coe-abc-portal --protocol HTTP --port 80 --vpc-id $VPC \
  --health-check-path /healthz --health-check-interval-seconds 10 --healthy-threshold-count 2 \
  --unhealthy-threshold-count 2 --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 modify-target-group-attributes --target-group-arn $TG \
  --attributes Key=deregistration_delay.timeout_seconds,Value=30
ALB=$(aws elbv2 create-load-balancer --name coe-abc-alb --subnets $PUBLIC --security-groups $ALB_GROUP \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 create-listener --load-balancer-arn $ALB --protocol HTTP --port 80 \
  --default-actions Type=forward,TargetGroupArn=$TG
aws elbv2 wait load-balancer-available --load-balancer-arns $ALB
DNS=$(aws elbv2 describe-load-balancers --load-balancer-arns $ALB --query 'LoadBalancers[0].DNSName' --output text)
echo $DNS
```

In the test, the load balancer was ready after about two minutes. The target group has no targets yet, so `curl http://$DNS/` gets the code 503.

## The launch template

A launch template records how an instance starts, with its image, type, instance profile, network, tags and user data. Every instance from the template starts the same way. When something changes, you create a new version, and the old ones remain. The group in [chapter 4.2](../auto-scaling/) launches its instances from this template.

The portal's script has a block of settings at the top that stayed empty in part 2. For the template, you fill them with the values from part 3. The last line switches the portal to English. Create the folder `part4` in your hand-in repo for this, the commands of part 4 run in it:

```bash
mkdir -p ~/coe-abc/part4 && cd ~/coe-abc/part4
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
DB_HOST=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].Endpoint.Address' --output text)
SECRET=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
sed -e "s|^PORTAL_DB_HOST=.*|PORTAL_DB_HOST=\"$DB_HOST\"|" \
    -e "s|^PORTAL_DB_SECRET=.*|PORTAL_DB_SECRET=\"$SECRET\"|" \
    -e "s|^PORTAL_BUCKET=.*|PORTAL_BUCKET=\"coe-abc-files-$ACCOUNT\"|" \
    -e "s|^PORTAL_EVENTS_TABLE=.*|PORTAL_EVENTS_TABLE=\"coe-abc-events\"|" \
    -e "s|^PORTAL_LANG=.*|PORTAL_LANG=\"en\"|" \
    ~/coe/apps/portal/deploy/user-data.sh > user-data.sh
grep '^PORTAL_' user-data.sh
```

`grep` shows the filled lines. If one of them says `None`, a command before it ran too early, for instance before the new secret was ready. The template itself is a file in JSON. While writing it, the shell fills in the ID of the group `web` and the user data in Base64, as EC2 expects it:

```bash
cat > template.json <<EOF
{
  "ImageId": "resolve:ssm:/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64",
  "InstanceType": "t3.micro",
  "IamInstanceProfile": {"Name": "LabInstanceProfile"},
  "NetworkInterfaces": [{"DeviceIndex": 0, "AssociatePublicIpAddress": true, "Groups": ["$WEB"]}],
  "MetadataOptions": {"HttpTokens": "required"},
  "Monitoring": {"Enabled": true},
  "TagSpecifications": [
    {"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": "coe-abc-portal"},
      {"Key": "course", "Value": "coe"}, {"Key": "owner", "Value": "abc"}, {"Key": "part", "Value": "4"}]},
    {"ResourceType": "volume", "Tags": [{"Key": "course", "Value": "coe"}, {"Key": "owner", "Value": "abc"},
      {"Key": "part", "Value": "4"}]}
  ],
  "UserData": "$(base64 < user-data.sh | tr -d '\n')"
}
EOF
aws ec2 create-launch-template --launch-template-name coe-abc-portal --launch-template-data file://template.json \
  --tag-specifications 'ResourceType=launch-template,Tags=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=4}]'
```

Instead of a fixed image ID, the template names a parameter of Systems Manager that AWS updates with every new image of Amazon Linux 2023, so every new instance starts with the current image. The instances need a public address to download Python and the portal without a NAT gateway. `Monitoring` turns on detailed monitoring, which makes EC2 deliver values every minute instead of every five minutes. That lets the group in [chapter 4.2](../auto-scaling/) react to load sooner.

## Two instances behind the load balancer

This section is a deep dive, you don't need it for the assignment. To try it out, you launch one instance from the template in each of the two public subnets and register them with the target group. In [chapter 4.2](../auto-scaling/), the group takes this over.

```bash
IDS=""
for SUBNET in $PUBLIC; do
  IDS="$IDS $(aws ec2 run-instances --launch-template LaunchTemplateName=coe-abc-portal \
    --network-interfaces "DeviceIndex=0,SubnetId=$SUBNET,AssociatePublicIpAddress=true,Groups=$WEB" \
    --query 'Instances[0].InstanceId' --output text)"
done
aws ec2 wait instance-running --instance-ids $IDS
aws elbv2 register-targets --target-group-arn $TG --targets $(for ID in $IDS; do echo Id=$ID; done)
aws elbv2 describe-target-health --target-group-arn $TG \
  --query 'TargetHealthDescriptions[].[Target.Id, TargetHealth.State, TargetHealth.Reason]' --output table
```

`run-instances` takes the network interface again with a subnet, because the template sets no subnet. The targets start as `initial` and become healthy as soon as the script has started the portal. The header `X-Portal-Instance` shows which instance answered a request:

```bash
for i in 1 2 3 4 5 6; do curl -sI http://$DNS/healthz | grep -i x-portal-instance; done
```

## Cost

An ALB costs money for every hour it runs. On top of that, AWS bills by the hour for every Load Balancer Capacity Unit (LCU) it uses, a unit that combines new connections, active connections, data volume and rules. The load tests of the course need less than one LCU. The public IPv4 addresses of its two nodes are billed by the hour as well. An ALB thus costs money even without a single request. The Learner Lab does not stop it when a session ends. [Chapter 4.2](../auto-scaling/) shows how to delete it at the end of every session and create it again at the start of the next.

::::exercise[Database from the snapshot]
Restore the database from the snapshot and hand its password back to RDS. Compare the name of the new secret with the one from part 3 in your notes or your report. Why must the launch template know the new name, while the endpoint needs no update?

:::solution
The database is available after seven to a little over eight minutes, and the secret is ready a little over a minute later. Its name starts with `rds!db-`, but the ID after it differs from the one in part 3, because RDS created the secret anew. RDS deleted the old secret with the old database, so a portal with the old name would find no password. The endpoint stays the same, because it consists of the name `coe-abc-db`, a fixed ID of your account in the region and `.us-east-1.rds.amazonaws.com`.
:::
::::

::::exercise[Two instances (deep dive)]
Launch the two instances from the launch template and register them with the target group. How long does it take until both targets are healthy? Open the portal six times through the load balancer. What does the header `X-Portal-Instance` show? Then try to reach one of the instances directly at its public address.

:::solution
In the test, both targets were healthy about 80 seconds after `run-instances`. The header names both instances, though not strictly in turn, because each of the two nodes of the load balancer spreads its own requests round-robin. Neither instance answers at its public address any more, and `curl` waits until it times out. The group `web` now lets port 80 in only from the group `alb`. The instances need the public address only for the way out to the internet, for updates for example.
:::
::::
