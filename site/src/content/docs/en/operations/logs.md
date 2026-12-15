---
title: Logs and audit
description: Log groups with retention, queries with Logs Insights, a metric filter with an alarm for server errors, the events of CloudTrail, a trail into a bucket of its own, and an overview of GuardDuty and Security Hub.
sidebar:
  order: 1
---

In the session, you first create the bucket of the trail, the key and the vault with the CLI. Then you build the whole module `operations` with a single `tofu apply`, as the [path through the core](../assignment/#path-through-the-core) of assignment 7 shows. Chapters 7.1 to 7.3 explain the module piece by piece.

:::message[Simone Wyss]
"The board met last night. Before the members rely on the portal, it wants logs that let you find errors and a record of who changes what in the account. On top of that come encrypted files, a backup that has been proven to work and a statement of what all of this has cost so far. Start with the logs."
:::

:::goals
After this chapter, you can:

- Find the logs of the portal in CloudWatch and set how long they are kept
- Query logs with Logs Insights
- Turn log lines into a metric with an alarm through a metric filter
- Use CloudTrail to find out who changed something in the account
- Create a trail that writes the events into a bucket of its own
- Explain what GuardDuty and Security Hub do
:::

:::cc
In CC, you collected the logs of the cluster with Loki and searched them with LogQL in Grafana, see [LogQL](https://cc.ndum.ch/en/observability/logs/#logql). Alertmanager grouped the alerts and routed them, see [Alertmanager](https://cc.ndum.ch/en/observability/slo/#alertmanager). In AWS, CloudWatch Logs collects the lines, Logs Insights queries them, and a CloudWatch alarm notifies you through an SNS topic.
:::

## Logs in CloudWatch

Since part 6, the tasks of the portal send everything that gunicorn and the portal print to the log group `/ecs/coe-abc-portal` in CloudWatch Logs. The two functions write to `/aws/lambda/coe-abc-files` and `/aws/lambda/coe-abc-stats`. A log group holds log streams, one per task or per execution environment of a function. Each line in a stream is an event with a timestamp.

The portal writes two kinds of lines. For every request, gunicorn adds a line to the access log. It shows the address of the member from the `X-Forwarded-For` header, the address of the load balancer, the request, the status, the size of the response in bytes and the duration in milliseconds.

```text
198.51.100.7 10.0.1.12 "POST /files HTTP/1.1" 500 265 31ms
```

The portal's own lines start with the date, the time and the level. When a request fails because of an error in the code, Flask writes the level `ERROR` followed by the traceback, each line of it as a separate event.

```text
2026-12-11 17:15:40,431 INFO portal event upload vertrag-7-2.txt
2026-12-11 17:15:55,984 ERROR portal Exception on /files [POST]
Traceback (most recent call last):
  File "/usr/local/lib/python3.14/site-packages/flask/app.py", line 1511, in wsgi_app
    response = self.full_dispatch_request()
```

Most lines come from the load balancer. It requests `/healthz` from each task every ten seconds, which adds up to 8,640 lines a day per task.

## Retention

A new log group keeps its events forever. Ingesting logs is billed per GB and storing them per GB per month. Most of the cost comes from what a program writes, but logs that nobody deletes keep costing money month after month. That's why your code has set a retention of seven days for every log group since part 5. For the portal, it looks like this:

::code{file="examples/tofu/modules/service/main.tf" lines="58-61"}

This matters most for the groups of the functions. If Lambda finds no log group on the first invocation, it creates one itself, and that group has no retention. So your code creates both groups before the functions exist. The CLI shows the retention and the size of every group:

```bash
aws logs describe-log-groups --log-group-name-prefix /ecs/coe-abc \
  --query 'logGroups[].[logGroupName,retentionInDays,storedBytes]' --output table
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/coe-abc \
  --query 'logGroups[].[logGroupName,retentionInDays,storedBytes]' --output table
```

How long you keep logs depends on what they are for. A few days are enough for troubleshooting. If you have to prove who did what and when, you need months or years, and that is what CloudTrail is for, further down this page.

## Queries with Logs Insights

Logs Insights searches one or more log groups with a query language of its own. In the console, open CloudWatch, choose "Logs Insights", select the group `/ecs/coe-abc-portal` and a time range. In the test of December 13, 2026, the console redirected to "Log Analytics", which combines Logs Insights, Live Tail and Contributor Insights. The queries stay the same, and the editor only puts a line with `SOURCE` for the group and the time range in front of them. A query chains commands with `|`. `fields` picks fields, `filter` keeps only matching lines, and `sort` and `limit` order and trim the result. This query shows the last 20 lines that contain `ERROR`:

```text
fields @timestamp, @message
| filter @message like /ERROR/
| sort @timestamp desc
| limit 20
```

CloudWatch provides fields such as `@timestamp` and `@message` for every line. You split the fields of the access log yourself with `parse`. Each `*` in the pattern becomes a field, and the rest of the pattern has to match exactly. This query counts the requests per status and computes their average duration, leaving out the requests of the load balancer:

```text
parse @message '* * "* * *" * * *ms' as client, proxy, method, path, protocol, status, bytes, ms
| filter ispresent(status) and path != "/healthz"
| stats count(*) as requests, avg(ms) as average by status
| sort status
```

In the test, after a few pages and one upload, the query returned these rows, with the duration in milliseconds:

| status | requests | average |
|---|---|---|
| 200 | 7 | 131 |
| 302 | 1 | 47 |
| 404 | 2 | 1 |

The status 302 comes from the upload, after which the portal redirects to the list of files. One of the two requests with 404 didn't come from the test. A few minutes after the build, a scanner on the internet asked the load balancer for a path below `/boaform/` that doesn't exist in the portal. You'll find requests like this in the log of every public service.

In the console the query looks like this. The image comes from a second test. Four requests ended with 200, the upload and the download of the file with 302, and a request for `/favicon.ico` with 404. The download redirects with 302 because the portal delivers the file directly from S3 through a presigned URL.

Logs Insights charges per GB that a query scans. The logs of one session of the portal take up a few MB, so a query over them costs next to nothing. A narrow time range keeps the cost low even for large groups.

::::exercise[The slowest pages (deep dive)]
Open a few pages of the portal and upload a file. Then use Logs Insights to find the five paths with the longest average duration in the last hour. How many requests did each path get?

:::solution
This query groups by path and sorts by the average duration:

```text
parse @message '* * "* * *" * * *ms' as client, proxy, method, path, protocol, status, bytes, ms
| filter ispresent(status) and path != "/healthz"
| stats avg(ms) as average, count(*) as requests by path
| sort average desc
| limit 5
```

In the test, `/status` was the slowest at about 240 ms, because it queries the database, the bucket and the table. The start page took about 150 ms, `/members` about 70 ms and `/files` about 35 ms over three requests. Your numbers depend on the pages you opened.
:::
::::

## Metric filter and alarm

Logs Insights finds errors when you go looking for them. To learn about an error without searching, a **metric filter** counts matching lines into a CloudWatch metric. An alarm on that metric then notifies you through the topic with your email address, as in part 4.

A pattern in square brackets splits a line into fields at the spaces, and text in quotes counts as a single field. `[client, proxy, request, status=5*, size, duration]` names the six fields of the access log and lets through only lines whose fourth field starts with 5. A line with more fields than the pattern can still match. The portal's own lines have the name `portal` in fourth place, though, so they don't count. Before you use a pattern, test it with sample lines:

```bash
aws logs test-metric-filter --filter-pattern '[client, proxy, request, status=5*, size, duration]' \
  --log-event-messages '198.51.100.7 10.0.1.12 "POST /files HTTP/1.1" 500 265 31ms' \
  '198.51.100.7 10.0.1.12 "GET /status HTTP/1.1" 200 412 12ms' \
  --query 'matches[].eventMessage'
```

Only the first line matches. You create the filter, the alarm and everything else of part 7 in a new module called `operations`. Its file `main.tf` reads the account and the region and builds the address of the trail that you create further down.

::code{file="examples/tofu/modules/operations/main.tf"}

::code{file="examples/tofu/modules/operations/variables.tf"}

The file `logs.tf` holds the filter and the alarm:

::code{file="examples/tofu/modules/operations/logs.tf"}

For every matching line, the filter writes the value 1 into the metric `ServerErrors` in the namespace `CoE/Portal`. With `default_value = 0`, it writes a 0 for lines without a match, so the metric shows quiet minutes too. The alarm adds up the errors per minute and goes off at the first one. Missing data counts as good. A filter only counts lines that arrive after you create it. Use Logs Insights for older errors.

In the root module, add the new module and set the tag `part = "7"` in the `default_tags`:

```hcl
module "operations" {
  source       = "./modules/operations"
  code         = var.code
  bucket       = module.data.bucket
  events_table = module.data.events_table
  log_group    = module.service.log_group
  topic_arn    = module.service.topic_arn
}
```

The module `service` needs two outputs for this. `log_group` passes on the name of `aws_cloudwatch_log_group.portal`, and `topic_arn` the address of your topic from assignment 6. You'll trigger the filter in [chapter 7.2](../kms/).

A custom metric and an alarm each cost a monthly fee, prorated by the hour.

## CloudTrail

Logs show what an application does. CloudTrail shows who changes something in the account. It records every call to the AWS API as an event, whether it comes from the console, the CLI, OpenTofu or an AWS service. An event tells you who made the call (`userIdentity`), when (`eventTime`), from where (`sourceIPAddress`), with which program (`userAgent`), what was called (`eventName` with its parameters) and whether it worked (`errorCode`). Since part 0, the checks of the course read the `userAgent` field to see whether a resource came from OpenTofu.

![At the top is CloudWatch Logs. The tasks of the portal on Fargate write every request as a line into the log group /ecs/coe-abc-portal, which keeps its events for seven days. Logs Insights queries the group on demand. A metric filter counts every line with a status 5xx into the metric ServerErrors. The alarm coe-abc-errors goes off as soon as an error occurs within a minute and sends a message to the topic coe-abc-alerts, which passes it on by email. At the bottom is CloudTrail. The console, the CLI and OpenTofu call the AWS API, and CloudTrail records every call as an event. The event history shows the management events for 90 days at no cost. The trail coe-abc-trail covers both regions and writes the events every few minutes as files into the bucket coe-abc-trail-<account>, encrypted with your own key alias/coe-abc and with digest files. Notice that logs show what an application does, and CloudTrail shows who changes something in the account.](../../../../assets/figures/en/p7c1-audit.svg)

CloudTrail knows two kinds of events. **Management events** concern resources, such as `CreateBucket`, `PutMetricFilter` or `DeleteTable`. **Data events** concern the data inside a resource, such as reading a file with `GetObject`, a `PutItem` in DynamoDB or the invocation of a function. Data events are far more frequent, so CloudTrail records them only when you ask for them.

The **event history** shows the management events of the last 90 days at no cost, per region. In the console, you find it under CloudTrail › "Event history". With the CLI, you query it by one attribute, for example by service:

```bash
aws cloudtrail lookup-events --max-results 10 \
  --lookup-attributes AttributeKey=EventSource,AttributeValue=logs.amazonaws.com \
  --query 'Events[].[EventTime,EventName,Username]' --output table
```

The `Username` column shows the name of your lab session. The full event as JSON is in the field `CloudTrailEvent`.

::::exercise[Searching the event history]
Use the event history to find out when and with which program the retention of your log group `/ecs/coe-abc-portal` was last set. The event is called `PutRetentionPolicy`.

:::solution
This query prints the time, the group and the program of the last three events:

```bash
aws cloudtrail lookup-events --max-results 3 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=PutRetentionPolicy \
  --query 'Events[].CloudTrailEvent' --output json \
  | python3 -c 'import json,sys; [print(e["eventTime"], e["requestParameters"]["logGroupName"], e["userAgent"][:110]) for e in map(json.loads, json.load(sys.stdin))]'
```

The newest event comes from your last `tofu apply`. Its `userAgent` starts with `APN/1.0 HashiCorp` and contains `terraform-provider-aws`, the provider that OpenTofu uses. Had you set the retention in the console, the field would name the console instead.
:::
::::

## A trail

The event history has two limits. After 90 days an event is gone, and nobody can prove that an event hasn't been changed. A **trail** writes the events as files into a bucket, where they stay as long as you want. With validation turned on, CloudTrail also writes a signed file every hour with the hashes of all log files of that hour. Later, that file shows whether someone changed or deleted a log file.

Create the bucket with the CLI like the other buckets of the course, because the lab doesn't let OpenTofu create buckets:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api create-bucket --bucket coe-abc-trail-$ACCOUNT
aws s3api put-bucket-tagging --bucket coe-abc-trail-$ACCOUNT \
  --tagging 'TagSet=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=7}]'
```

The file `audit.tf` reads the bucket, gives CloudTrail the right to write into it with a bucket policy and creates the trail:

::code{file="examples/tofu/modules/operations/audit.tf"}

CloudTrail first checks with `GetBucketAcl` who owns the bucket and then writes below `AWSLogs/<account>/` with `PutObject`. The condition on `aws:SourceArn` limits both permissions to your trail. The second condition requires that you, as the owner of the bucket, own every file. `is_multi_region_trail` records the events of both lab regions in one trail, and `enable_log_file_validation` turns validation on. If you build the module chapter by chapter, leave out the line `kms_key_id` and the entry `aws_kms_key_policy.main` in `depends_on` for now. They follow in [chapter 7.2](../kms/), once your key exists. In the session, you create the key before the build and take the file as it is.

In the test, the first file arrived in the bucket four minutes after the trail was created, and new ones followed every few minutes. The files are compressed and stored below `AWSLogs/<account>/CloudTrail/<region>/<year>/<month>/<day>/`, the digest files below `CloudTrail-Digest/`. In the lab, a trail can't send its events to CloudWatch Logs.

The first copy of the management events is free. Every additional copy, such as a second trail with the same events, is billed per 100,000 events, and so are data events. Storage in the bucket comes on top. That makes one trail for both regions cheaper than two trails.

::::exercise[Tracks in the bucket (deep dive)]
Wait ten minutes after `tofu apply`. Then find the newest file from us-east-1 in the bucket of the trail and show the first events in it. Which events do you find?

:::solution
These commands find the newest file and unpack it:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
KEY=$(aws s3api list-objects-v2 --bucket coe-abc-trail-$ACCOUNT \
  --prefix AWSLogs/$ACCOUNT/CloudTrail/us-east-1/ \
  --query 'sort_by(Contents, &LastModified)[-1].Key' --output text)
aws s3 cp s3://coe-abc-trail-$ACCOUNT/$KEY - | gunzip \
  | python3 -c 'import json,sys; [print(r["eventTime"], r["eventSource"], r["eventName"]) for r in json.load(sys.stdin)["Records"][:15]]'
```

The newest file often holds only a few events, in the test just one. CloudTrail writes several small files every few minutes, and after 13 minutes the bucket held 15 files with 165 events. Most of them came from the provider during `tofu apply`, among them 52 calls of `DescribeDBInstances`, which it uses to wait until the database is ready, and write calls such as `CreateService` or `PutMetricAlarm`. Other events are triggered by AWS services on your behalf, such as RDS or ECS. They name the service in the field `invokedBy` of the `userIdentity`. Some come from the lab itself. Its role `vocareum` keeps querying services such as SageMaker, Glue and Redshift with `aws-sdk-php`.
:::
::::

## GuardDuty and Security Hub

This section is a deep dive, you don't need it for the assignment. Two more services analyze what CloudTrail and the network record. **Amazon GuardDuty** looks for suspicious behavior in the CloudTrail events, in the flow logs of the VPC and in the DNS queries. It reports, for example, an instance that talks to a known crypto mining address, or credentials that are suddenly used from another country. GuardDuty charges per region by the amount of data it analyzes.

**AWS Security Hub** gathers the findings of GuardDuty and other services in one place and rates them by severity. Turning on Security Hub also turns on **Security Hub CSPM** (cloud security posture management). This service checks the account continuously against recommendations such as the AWS Foundational Security Best Practices, for example whether a bucket blocks public access. It used to be called Security Hub itself, and older guides still use that name. An account with customer data should use these services.

None of them is turned on in the lab. `aws guardduty list-detectors` returns an empty list, and `aws securityhub describe-hub` reports that the account isn't subscribed to Security Hub CSPM. You don't turn them on in this course. GuardDuty, for example, charges in every region where it runs.
