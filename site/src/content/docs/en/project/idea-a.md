---
title: Web shop for peak loads (idea A)
description: The web shop of Veloatelier Matte runs in two zones and grows with a spring Saturday. New versions without interruption and the outage of a zone are extensions.
sidebar:
  label: Idea A
  order: 3
---

:::message[Veloatelier Matte]
"Saturdays at ten, it starts. During the week the shop gets by with little, but on a Saturday in spring it has to stay fast through lunchtime too. New versions should go live without anyone seeing an error page. And if a data center at AWS fails, the shop should keep running."
:::

Idea A moves the web shop of Veloatelier Matte to EC2. The servers run in private subnets of two zones behind a load balancer, and the database gets subnets of its own. An Auto Scaling group adjusts the number of servers to the Saturday. As extensions, you roll out a new version with a second group or simulate the outage of a zone by blocking its subnet.

You already built the network, load balancer, Auto Scaling and database as code in part 5. Idea A goes further. The servers lose their public addresses, so every zone needs its own way to the internet. The group grows by schedule and by load.

## Goal

In the end you show Veloatelier Matte three things. The shop runs in two zones. It holds up through a compressed Saturday, and you know its response times at lunchtime. And when a server fails, you learn about it by email. With the extensions you also show that a new version goes live under load or that the shop survives the outage of a zone.

## Application

The course provides the web shop in the folder `apps/shop`. Like the portal, it runs on Flask and gunicorn. It keeps products, carts and orders in PostgreSQL. Without a database it stores them in SQLite on the server, which only works for a single server. It reads its settings from environment variables.

| Variable | Effect |
|---|---|
| `SHOP_DB_HOST` | Address of the database |
| `SHOP_DB_SECRET` | ARN of the secret with user name and password, such as the secret that RDS manages |
| `SHOP_RELEASE` | Version `1.0` or `1.1`, the second one shows a spring sale |
| `SHOP_LANG` | Language `de` or `en` |
| `WORK_MS` | Computing time per page in milliseconds, so the CPU of the servers becomes the bottleneck in the load test |
| `SHOP_CACHE_URL`, `SHOP_BUCKET`, `SHOP_DB_READ_HOST` | For the extensions described below |

The script `apps/shop/deploy/user-data.sh` installs the shop from the course repo when a server starts for the first time. It writes the settings to `/etc/shop.env` and sets up the CloudWatch agent, which sends the log of the shop to the log group named in `SHOP_LOG_GROUP`. The settings sit at the top of the script. In your launch template you fill them in with `templatefile` from your code, as you did with the portal in part 5.

Every response of the shop carries the headers `X-Shop-Instance`, `X-Shop-Zone` and `X-Shop-Version`, and the footer of every page shows version, server and zone. `/healthz` answers as long as the process runs. `/status` also checks the database and reports `ok` or `degraded`.

## Target architecture

![At the top are the customers with their browsers and the load generator load.py. They reach the load balancer coe-abc-shop, whose listener spreads the requests by the weights of the groups blue and green. Below are the zones us-east-1a and us-east-1b, each with three subnets. The public subnet holds the NAT gateway of the zone, through which the servers download packages and the shop. The subnet of the shop runs the servers of the group blue with version 1.0. The group green has no servers until the next release and is drawn dashed. During the outage test, a network ACL that blocks all traffic sits on the subnet of the shop in us-east-1a. The database subnet of us-east-1a runs the database coe-abc-shop, and the servers of both zones write to it. In us-east-1b the database subnet stays free for the standby of the Multi-AZ extension. On the right is what applies to the whole region. That is Auto Scaling with the schedule for the Saturday and target tracking, CloudWatch with three alarms, a dashboard and logs, Secrets Manager with the password of the database and the state in the bucket coe-abc-tfstate-<account>.](../../../../assets/figures/en/project-a-architecture.svg)

The figure shows the idea with the extensions blue/green and outage of a zone. The core has only the group blue and no network ACL.

Each zone has three subnets. The public subnet holds the load balancer and the NAT gateway of the zone. The servers run in the subnet of the shop and RDS runs in the database subnet. RDS picks which of the two zones the database runs in, in the test it was us-east-1b. Each private subnet of the shop has its own route table that points to the NAT gateway of its zone. If one zone fails, the servers in the other zone keep their way to the internet. The database needs none.

A single NAT gateway costs less. But if its zone fails, the servers of the other zone lose their way to the internet as well, and new servers can no longer install the shop. This variant is therefore only allowed with a justification in the README. A regional NAT gateway is the third option. AWS spreads it across the zones where servers run on its own. According to AWS, it takes 15 to 20 minutes on average and at most an hour until it serves a new zone, and until then it routes that zone's traffic through another zone.

## Core in two sessions

The core of idea A starts from the modules `network`, `data` and `app` of part 5, taken from your code at the tag `part5` or from `examples/tofu/modules`. The network gets a third layer of subnets for the database and a NAT gateway per zone with a route table of its own. The database of the shop starts empty, and the shop creates its tables at its first start. The launch template installs the shop instead of the portal, and the group runs in the private subnets with scheduled actions for the Saturday. On top come a log group for the CloudWatch agent and the alarm on unhealthy servers with its topic from assignment 5. Blue/green and the outage of a zone are extensions.

Your project is done when it meets these acceptance criteria:

1. The shop runs on servers without public addresses in two zones behind a load balancer. The database lies in private subnets of its own. Everything comes from your code, and every resource carries `part=project`.
2. Every zone has its own way to the internet, a NAT gateway per zone or a regional NAT gateway.
3. A scheduled action raises the minimum of the group before the opening, and target tracking adapts the group to the load. The groups allow at most nine servers together.
4. During the compressed Saturday with `--peak 40 --think 0.5` and `WORK_MS=50`, the p95 of the response time stays below 800 ms between noon and 2 p.m., and at most 1% of the requests fail.

The check with `--idea a` reads criteria 1 to 3. Criterion 4 is your test, one run of `load.py` with two limits, as described in [The compressed Saturday](#the-compressed-saturday). Its summary backs up the result in your README.

You trigger the alarm on unhealthy servers after the Saturday, as in the failure test of part 4. Stop the shop on one server. The server keeps running but no longer answers requests:

```bash
ID=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <name of the group> \
  --query 'AutoScalingGroups[0].Instances[0].InstanceId' --output text)
aws ssm send-command --instance-ids $ID --document-name AWS-RunShellScript \
  --parameters 'commands=["systemctl stop shop"]' --query Command.Status --output text
```

The load balancer takes the server out of rotation after two failed health checks. The group replaces it, and the alarm goes off only after that. In the test on December 14, 2026, it came after a little over three and a half minutes, when the new server was almost healthy. It also goes off when the group starts a new server, because a server counts as unhealthy for a little over a minute while it installs. For the screencast, stop the shop only once every alarm shows OK again.

By the end of the first session, `tofu apply` builds the core and the check with `--idea a` meets its lines. The second session brings the Saturday, the alarm and the screencast.

## Mandatory blocks

| Block | In idea A |
|---|---|
| 1 Everything in OpenTofu | Network, load balancer, group, database, alarm and log group come from your code. You create the bucket for the images of the extension with the CLI. |
| 2 Access | The servers have no public address and accept requests only from the load balancer. The database accepts connections only from the servers, and its password is kept in Secrets Manager. |
| 3 Data store with backup | Backups of the database, seven days are enough for the test. |
| 4 Alarm and logs | An alarm on unhealthy servers reports to a topic. The CloudWatch agent sends the log of the shop to a log group with a retention. |
| 5 Test | The compressed Saturday, measured with `load.py`. |
| 6 Costs | The estimate covers a month with four Saturdays in spring. Next to it are the costs measured in the lab. |
| 7 Documentation and screencast | The README contains the measurements of the Saturday. The screencast shows the result of the Saturday and the email of the alarm. |

## The compressed Saturday

`load.py` in the folder `apps/shop` plays a spring Saturday in 20 minutes. The first customers arrive at 9 a.m., the shop opens at 10, and the load jumps to half of the peak. Noon to 2 p.m. is the busiest stretch, and the afternoon calms down until closing time at 5. Every simulated user has a cookie of their own, looks at products, puts some of them in the cart and orders now and then. The script needs nothing beyond the Python standard library, so it also runs in CloudShell. For criterion 4, start it there, in us-east-1. From a laptop it mostly measures the way across the Atlantic, in the test on December 14, 2026 a p95 of 908 ms, while the load balancer itself measured 336 to 367 ms:

```bash
python3 load.py http://<address of the load balancer> --peak 40 --think 0.5
```

`--peak` sets the number of users at the peak and `--think` the seconds a user waits between two pages. Every ten seconds the script prints the time of the Saturday, the number of users, the requests per second, the share of errors, p50 and p95 of the response time and which servers, zones and versions answered. At the end it sums up the whole Saturday and the peak. In your README, that summary is the evidence for acceptance criterion 4.

On a real Saturday, a scheduled action with `recurrence` in the time zone `Europe/Zurich` raises the minimum before 10 a.m., and a second one lowers it after closing time. For the test you add two more actions with `start_time`. The first one raises the minimum a few minutes after your `tofu apply`, and the second one lowers it again 25 minutes later. Start `load.py` one minute after the first action, so the extra server is ready by 10 a.m. Set `desired_capacity = -1` in every action. Without it, the provider sends a desired capacity of 0, and AWS rejects the action because that is below the new minimum.

In the test on December 11, 2026, the action raised the minimum from two to three servers, and the third server was healthy 1 minute 41 seconds later. At the peak, with 40 users and 53 requests per second, the three servers averaged 56% CPU. `load.py` measured a p95 of 586 ms for the peak and a single failed request in almost 45,000 over the whole Saturday. Target tracking adds a server only after the CPU has stayed above the target for three minutes, so the fourth server was ready just six seconds before the peak ended. In the compressed Saturday one minute stands for 24 minutes of the shop, which is why the scheduled action has to carry the peak. On a real Saturday, three minutes hardly matter.

The database reached 55% CPU at the peak as well, almost as much as the servers, because the shop opens a new connection for every query. With many more users it becomes a bottleneck that more servers cannot remove. The cache and read replica extensions address that.

## A new version without interruption

This section belongs to the extension blue/green. Outside the lab, an instance refresh of Auto Scaling replaces the servers of a group step by step with servers from the new launch template. The Learner Lab blocks it, as you saw in [chapter 4.2](../../scaling/auto-scaling/). So you bring a new version online with blue/green. Two groups, blue and green, each have their own launch template and their own target group. The listener of the load balancer splits the requests between the two target groups by weight. A variable in your code sets the version, the number of servers and the weight of each color. A group without servers has a maximum of 0 and neither a schedule nor target tracking.

Keep `load.py` running with a constant load for the whole release, for example with `--users 8 --think 0.5 --minutes 15`. Its lines show the share of each version and every error.

1. Give the free color the new version and two servers, but a weight of 0. Apply the code and wait until both servers are healthy in their target group.
2. Check the new version before customers see it. A listener rule forwards requests with the header `X-Shop-Color: green` straight to green, as in `curl -s -H "X-Shop-Color: green" http://<address>/status`.
3. Set the weight of the new color to 100 and that of the old one to 0. New requests go to the new version right away.
4. Test the way back. Swap the weights, check the old version and then switch forward again.
5. Set the old color to zero servers. Its group stays in place and takes the next release.

In the test on December 11, 2026, the release ran with eight users and about twelve requests per second. Both green servers were healthy 72 seconds after the first `tofu apply`. Each change of the weights took 14 seconds with `tofu apply`, and in the very next ten-second window only the new version answered. The whole release, including the way back, took six minutes, and `load.py` counted not one failed request. The first step also lowered the minimum of blue that the scheduled action of the Saturday had raised, because `tofu apply` sets every size of the group back to the value in your code. Blue still had four servers left over from the Saturday, so six servers ran during the release. With at most four servers per group, the worst case is eight, one instance below the limit of the lab.

## Outage of a zone

This section belongs to the extension "Outage of a zone". You cannot switch off an AWS zone, and the lab blocks zonal shift and the Fault Injection Service. So you simulate the outage with a network ACL. An ACL without rules of its own blocks all traffic into and out of a subnet. Put it on the subnet of the shop in one zone, and the servers there keep running but can no longer reach the load balancer, the database or the internet. A variable in your code attaches the ACL to the subnet and removes it again. After that, the subnet falls back to the default ACL of the VPC, which allows all traffic. The database stays reachable even if it runs in the blocked zone. The Multi-AZ extension covers the outage of its zone.

1. Start `load.py` with a constant load.
2. Attach the ACL to the subnet of the shop in us-east-1a and note the time. The clock starts now.
3. Watch the lines of `load.py` to see how long requests fail and from when on only servers in us-east-1b answer. The group and the dashboard show what Auto Scaling does with the servers in us-east-1a.
4. Follow your runbook until the shop runs with its full number of servers again.
5. Remove the ACL, bring the zone back and check that servers in both zones answer again.

In the test on December 11, 2026, eight users sent about twelve requests per second, and green had one server in each zone. After the zone was blocked, requests failed for a little over 40 seconds, until the load balancer stopped using the server in us-east-1a after two failed health checks. From then on the server in us-east-1b answered alone and without errors. The group replaced the unhealthy server, but again in us-east-1a, because it spreads its servers evenly across its zones. The new server could reach neither the NAT gateway nor the load balancer and stayed unhealthy. After the grace period of five minutes, the group replaced it with the next one in the same zone. Only when the runbook took us-east-1a out of the subnets of the group did it launch a server in us-east-1b, which was healthy 98 seconds later. When the zone came back, the group spread its servers across both zones again right away. It terminated a server in us-east-1b before the new one in us-east-1a was healthy, so for one minute a single server carried the load, again without errors.

## Extensions

For a grade above 5.0, build one of these extensions. These three take about an hour and fit into the second session if your core is up early:

- Outage of a zone. A network ACL blocks the subnet of the shop in one zone, as [Outage of a zone](#outage-of-a-zone) describes. After at most two minutes the shop answers without errors again. The runbook in your README leads through the outage and back.
- Multi-AZ for the database. RDS keeps a standby in the other zone and fails over to it on its own. You trigger the failover under load with `aws rds reboot-db-instance --force-failover` and measure how long requests fail.
- Images from S3. The product images live in a bucket that you create with the CLI, and `SHOP_BUCKET` switches the shop over. The shop then sends the browser straight to S3 with a signed address. You show that the servers no longer deliver images, and you work out the cost for a Saturday.

These three need a third session:

- Blue/green. A new version goes live under load, and the way back to the old version is tested, as [A new version without interruption](#a-new-version-without-interruption) describes. At most 0.1% of the requests fail meanwhile.
- Carts in a cache. Valkey on ElastiCache with TLS keeps the carts instead of the database, and `SHOP_CACHE_URL` switches the shop over. You compare the CPU of the database and the p95 at the peak of the Saturday with and without the cache.
- Read replica. A replica of the database answers the queries that only read, and `SHOP_DB_READ_HOST` switches the shop over. You compare the CPU of the database and the p95 at the peak of the Saturday with and without the replica.

In the test on December 11, 2026, RDS converted the running database to Multi-AZ in eight minutes without a single failed request. The cache in ElastiCache was ready after almost seven minutes. With the cache and the images from S3, the p95 for eight users dropped from about 430 to 280 ms, because a page with the cart no longer opens a connection to the database. Under the load of the peak, the database ran at 43% CPU with the cache instead of 55%. During the failover, requests failed for about 15 seconds, and after 18 seconds the shop answered without errors again. It opens a new connection for every query, so it reaches the new database as soon as its name points to it. On December 12, the read replica joined the cache. Under the load of the peak, the CPU of the database dropped to 5 to 8%, and the replica carried the read queries at about 40% CPU. The two servers, at more than 70% CPU, remained the bottleneck, and the p95 was 490 ms.

## Notes on the Learner Lab

- The lab runs at most nine instances per region at the same time and terminates any further one right away. At 20 instances running at the same time, AWS Academy closes the account and deletes everything in it. That is why your groups together allow at most nine servers, with blue/green during a release as well. The check adds up the maximum sizes of the groups for that.
- The lab blocks the instance refresh of Auto Scaling, zonal shift of Application Recovery Controller and the Fault Injection Service. That is where blue/green and the network ACL come in.
- NAT gateways and the load balancer keep running after a session ends, and they keep costing money. The lab does stop the servers, but the group treats stopped servers as unhealthy and launches new ones. End every session with `tofu destroy`.
- You create the bucket for the images of the extension with the CLI, like every bucket in the course. `tofu destroy` leaves it in place.
- In the test, the first build took 8 minutes 20 seconds, 7 minutes 43 seconds of it for the database. A new server was healthy after 70 to 100 seconds.
- Multi-AZ, ElastiCache and a read replica work in the lab. In the test, converting the running database to Multi-AZ took eight minutes, a Valkey cache on cache.t4g.micro almost seven minutes and the read replica eight minutes.
- In the test, RDS refused to create a read replica of a database whose password RDS manages in Secrets Manager. For the replica, your code therefore sets the password itself. It takes a random password from the ephemeral resource `aws_secretsmanager_random_password` and passes it to the database with `password_wo` and to a secret of your own with `secret_string_wo`. Give the replica `storage_encrypted = true`, or OpenTofu will plan to replace it every time.
- When you switch to your own password, RDS deletes its secret right away, and running servers can no longer log in until the next release. So build the database with your own password from the start, or switch during a maintenance window.
- If target tracking or a scheduled action changes the size of a group while `tofu apply` waits for its servers after a change of the minimum size, the apply fails after ten minutes even though the group is healthy. In the test, this happened on a Saturday morning after the scheduled action had raised the group to three servers. So set `wait_for_capacity_timeout = "0"` on every group and check the target group yourself.

## Costs per session

When the shop runs with two servers, its two NAT gateways make up the largest item. Each costs money by the hour, plus its public address. The load balancer with its two addresses, the database with its storage and each server are billed by the hour as well. Multi-AZ and a read replica each run another database instance, which is billed by the hour too. Work out the cost of the cache for your estimate with the Pricing Calculator. End every session with `tofu destroy`, because NAT gateways and the load balancer cost money even without a single request.
