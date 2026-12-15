---
title: Serverless registration portal (idea C)
description: Gemeinde Hinterbüel opens the registration for its Ferienpass on one morning. Lambda functions absorb the rush, never give a place away twice and cost next to nothing for the rest of the year.
sidebar:
  label: Idea C
  order: 5
---

:::message[Gemeinde Hinterbüel]
"For the Ferienpass, local clubs and businesses offer about 40 courses in July. We open the registration on a fixed morning, and then every parent wants the popular courses at the same time. So far it ran on paper and over the phone. From now on, parents should register their children online and see right away whether they got a place. No course may have more children than places. Our Ferienpass team wants a list every morning. The data of the children belongs to us alone. Outside the registration period the system should cost almost nothing."
:::

Idea C builds the registration for the Ferienpass, the municipality's summer holiday program, with Lambda functions. An HTTP API accepts the registrations and also serves the pages. Every registration writes a transaction to DynamoDB that hands out the place only while the course still has room. The confirmations go through an SQS queue, and EventBridge Scheduler starts the report for the team every morning.

In part 6 you built a function behind an HTTP API. Idea C takes it further. Several functions share the ten environments that the lab names for the whole account, and the stage of the API slows the rush down before Lambda runs out of environments. Every new version of the function `web` gets a number. An alias points to the version that is running, so a rollback takes only seconds.

## Goal

At the end you show the municipality four things. Parents register their children over HTTPS and learn right away whether their child got a place, and no course is overbooked. The registration survives the compressed opening, and you know how long a registration takes with its retries. Every registration gets its confirmation and the team gets its report every morning. And you roll back a faulty release as soon as the alarm fires.

## Application

The course supplies the application in the folder `apps/registration`. It consists of Python functions without a framework and needs nothing beyond the boto3 of the runtime. A single archive holds all functions, which differ only in their handler. `web.handler` serves the pages and the API, `confirm.handler` writes the confirmations and `report.handler` the daily report. `stats.handler` belongs to an extension. You upload the front end in the folder `site/` and the courses in `offers.json` to the bucket, and `web` reads them from there.

A family registers up to three children for up to three courses each that fit their age. For each child and course, `web` writes one transaction. It raises the counter of the course only below its capacity and records the registration for the family, for the course and in the log of the day, all or nothing. The answer comes at once, "angemeldet" or "ausgebucht". Then `web` puts a message in the queue, and `confirm` turns it into a confirmation e-mail in the bucket under `outbox/`. Outside the lab the same function would send it through SES or the mail server of the municipality.

Every family gets a personal link with a random token, of which the table stores only the hash. The link shows the state of its registrations and lets it cancel. The overview of the team under `/team` asks for the user `team` and the password from Secrets Manager. It shows how full each course is, with its list, and the daily reports. Without settings everything stays in memory, which is how `local.py` runs the application on your laptop. The application reads its settings from environment variables.

| Variable | Effect |
|---|---|
| `REGISTRATION_TABLE` | Table for families, registrations, counters and the log of the day |
| `REGISTRATION_BUCKET` | Bucket with the front end, the courses, the confirmations and the reports |
| `REGISTRATION_QUEUE_URL` | Address of the queue for the confirmations |
| `REGISTRATION_TOPIC_ARN` | Topic through which the daily report sends its numbers |
| `REGISTRATION_TEAM_SECRET` | ARN of the secret with the password of the team |
| `REGISTRATION_RELEASE` | Version `1.0` or `1.1`, only the second checks the age on the server and fails on courses without an upper age limit |
| `REGISTRATION_LANG` | Language `de` or `en` |
| `REGISTRATION_OWNER` | Your code at the bottom of every page |
| `WORK_MS` | Work per registration in milliseconds, so `web` has something to do in the load test |
| `REGISTRATION_STATE_MACHINE` | For the waiting list extension described below |

Every answer of `web` carries the headers `X-Registration-Version` and `X-Registration-Function`. The second names the version of the function that answered. `/healthz` answers as long as the function runs. `/status` also checks table, bucket, queue and secret.

## Target architecture

![At the top are the families and the Ferienpass team with their browsers and the load generator load.py. They reach the HTTP API coe-abc-registration over HTTPS. Its stage $default lets 15 requests per second through with a burst of 6 and answers 429 above that. Below is Lambda without a VPC. The API calls the alias live, which points to a version of the function web. web delivers the pages and the API and reserves six environments. Below it are three more functions. confirm takes the confirmations from the queue in at most two environments. report writes the daily report when the scheduler calls it every morning at 6:00 in Europe/Zurich. stats, an extension, counts the new entries of the day log from the stream of the table. The two other extensions are dashed, the state machine of the waiting list in Step Functions and the canary, for which the alias sends a share of the calls to a second version. On the right is what the functions reach through the public endpoints of AWS. That is the private bucket coe-abc-registration-<account> with the front end, the courses, the confirmations and the reports, the table coe-abc-registration with PITR and TTL, the queue coe-abc-registration with its dead-letter queue after three attempts, Secrets Manager with the password of the team, EventBridge Scheduler, SNS for the alarms and the report, CloudWatch with four alarms, a dashboard and logs, and the state in the bucket coe-abc-tfstate-<account>. Notice that no bucket is public and the API calls only the alias.](../../../../assets/figures/en/project-c-architecture.svg)

The figure shows four alarms, a dashboard and the extensions. The core gets by with the alarms on the errors of `web` and on the dead-letter queue.

The functions run without a VPC. They reach DynamoDB, S3, SQS, SNS and Secrets Manager through their public endpoints, over HTTPS and with LabRole. In private subnets they would need five interface endpoints, which cost money by the hour. The municipality's budget asks for the opposite. For most of the year the registration portal should cost almost nothing.

The front end sits in a private bucket with Block Public Access, and `web` serves it through the HTTP API. Pages and API come from the same address, so the browser needs no CORS. An S3 website endpoint speaks only HTTP and requires a public bucket. Outside the lab, CloudFront with an origin access control serves the files from a private bucket, but the lab has no CloudFront.

The Readme of the Learner Lab allows at most ten concurrent Lambda environments for the whole account. The functions therefore reserve at most ten together, such as six for `web`, two for `confirm` and one for `report`. The stage of the API throttles to 15 requests per second with a burst of 6 and answers 429 above that. A request that the stage lets through but that finds no free environment gets a 503 from Lambda. The page and `load.py` retry both answers with exponential backoff and jitter. A registration may arrive twice, since the same family with the same token changes nothing the second time.

## Core in two sessions

The core of idea C starts from the module `functions` of part 6, taken from your code at the tag `part6` or from `examples/tofu/modules`. It shows you how OpenTofu packs an archive, creates a function with LabRole and puts an HTTP API in front of it. From there you build the functions `web`, `confirm` and `report` from `apps/registration` with the alias `live`. On top come the queue of the confirmations, the table, the secret of the team and the schedule for the report. Of the four alarms in the figure you need two, on the errors of `web` and on the dead-letter queue. The dashboard is not part of the core.

Your project is done when it meets these acceptance criteria:

1. The functions run in Lambda without a VPC. Everything comes from your code, and every resource carries `part=project`.
2. The front end sits in a private bucket with Block Public Access. The HTTP API serves the pages and the API over HTTPS, calls `web` through the alias `live`, and its stage throttles the requests.
3. Every function reserves environments, at most ten together. `web` publishes every change as a version, and an alarm with a topic watches its errors.
4. The confirmations run through a queue whose dead-letter queue takes a message after at most three attempts, keeps it 14 days and is watched by an alarm. `confirm` takes messages in at most two environments at once. EventBridge Scheduler calls `report` every morning at 6:00 in Europe/Zurich.
5. In the opening of `load.py` with its default values, no registration fails for good, and a registration takes at most 8 seconds at p95, with its retries.
6. When version 1.1 goes live, the alarm on the errors of `web` fires. You roll the release back with the alias, and after that no registration fails anymore.

The check with `--idea c` covers criteria 1 to 4. Criterion 5 is your test, one run of `load.py` with two limits, as [The compressed opening](#the-compressed-opening) describes. Its summary also shows that no course is overbooked and when the confirmations landed in the outbox. Criterion 6 triggers the alarm, as [A faulty release](#a-faulty-release) describes. The times of release, alarm and rollback go into your README.

By the end of the first session, `/status` answers `ok` through the HTTP API, and the check with `--idea c` meets its lines. The second session brings the opening, the faulty release with the alarm and the screencast.

## Mandatory blocks

| Block | In idea C |
|---|---|
| 1 Everything in OpenTofu | Functions with their archive, versions and alias, HTTP API, queues, table, secret, schedule, topics, alarms and log groups come from your code, and so do the files of the front end in the bucket. You create the bucket itself with the CLI. |
| 2 Access | The bucket is private, and only the HTTP API is public, with HTTPS. Each family sees only its own registrations, and the overview of the team sits behind a password from Secrets Manager that never lands in the state. |
| 3 Data store with backup | The table with point-in-time recovery. A time to live deletes every registration 30 days after the end of the Ferienpass, and a lifecycle rule deletes the confirmations and reports in the bucket after 30 days. |
| 4 Alarm and logs | Alarms on the errors of `web` and on the dead-letter queue report to a topic. Every function writes to a log group with a retention period. |
| 5 Test | The compressed opening, measured with `load.py`. |
| 6 Costs | The estimate covers a month with the opening and the courses in July. The costs measured in the lab go next to it. |
| 7 Documentation and screencast | The README holds the measurements of the opening and the times of the rollback. The screencast shows the opening, the release with its rollback and the email of the alarm. |

The municipality falls under the data protection act of the canton of Bern (KDSG). Real registrations therefore belong in a region in Switzerland, and the table stores only what the courses need. In the lab you enter only fictitious families, and `load.py` uses made-up names.

## The compressed opening

`load.py` in the folder `apps/registration` plays the morning of the opening in 15 minutes. In the first two minutes, a few parents browse the courses. Then 200 families register within five minutes, half of them in the first quarter. Each family registers one to three children for one to three courses each that fit the age and still have room. Afterwards some families cancel a course. The script needs only the Python standard library, so it also runs in CloudShell:

```bash
export REGISTRATION_PASSWORD=$(aws secretsmanager get-secret-value --secret-id <name of the secret> --query SecretString --output text)
python3 load.py https://<API ID>.execute-api.us-east-1.amazonaws.com
```

Every ten seconds the script prints the families, the requests, the 429 and 503 answers, the registrations that failed for good, the places taken and p50 and p95 of a registration with its retries. At the end it waits until every confirmation is in the outbox. Then it uses the password of the team to compare the counter with the list in every course. This summary backs acceptance criterion 5 in your README.

In the test of December 13, 2026, all 537 places were gone three minutes after the opening, and 48 families found no free course after that. Of 878 requests, the stage answered 59 with 429 and Lambda 54 with 503. Nearly all of them fell into the first ten seconds, when 38 families arrived at once. After 45 retries, no registration failed. A registration took p50 0.63 seconds and p95 4.2 seconds with its retries, and 7.2 seconds in the first ten seconds. `web` ran in all six environments without a single error. No course was overbooked. The 560 confirmations landed in the outbox p95 15.3 seconds after their registration, the last one after 20.5 seconds.

## A faulty release

This release triggers the alarm of the core. An application without servers has no server and no zone that can fail. Its most common outage is a faulty release. Version 1.1 also checks the age of the children on the server. For the courses without an upper age limit it fails with a `TypeError`, and the API answers 500. Because `web` keeps every version, you simply point the alias back to the previous one.

1. Set `REGISTRATION_RELEASE` to `1.1` and apply the code. The new version then stands behind the alias `live`. Note the time.
2. Run a shorter `load.py`, for example with `--minutes 6 --before 0.5 --peak 3 --families 80 --cancel 0`.
3. Wait for the alarm on the errors of `web` and note the time.
4. Point the alias back to the previous version with `aws lambda update-alias --function-name <function web> --name live --function-version <previous version>`. Then set the same version in your code, so the next plan does not move the alias again.
5. Read in the summary of `load.py` how many families failed and which versions answered.

In the test of December 13, 2026, the first errors came with the opening. The alarm fired about 63 seconds later, and one second after that the alias pointed to version 1 again. The errors lasted about 70 seconds. 29 of 80 families failed for good, each of them had picked a course without an upper age limit. None got half a registration, because version 1.1 checks every child before it writes anything. If you first have to read the e-mail of the alarm, it takes a few minutes longer.

## Extensions

For a grade above 5.0, build one of these extensions. These two take about an hour and fit into the second session if your core is up early:

- Statistics with DynamoDB Streams. A fourth function `stats` reads the stream of the table. A filter lets only new entries of the day log through. The function counts them per hour, per course and per year of birth into the table, and the overview of the team shows the numbers. `stats` reserves one environment, which brings the total to ten. Lambda passes every record of the stream at least once, and after an error a second time. You show that every entry still counts exactly once.
- Canary release with the alias. The alias `live` sends a share of the calls, such as 10%, to a new version. An alarm watches the errors of that version, which Lambda names in the dimension `ExecutedVersion`. With `tofu apply` you switch over fully or back. You compare the failed families with the full rollout from the release test.

These two need a third session:

- Export and Athena. DynamoDB exports the table as of one moment to `exports/` in the bucket. The export reads from point-in-time recovery and takes no capacity from the table. A table in the Glue catalog sits on top of the export. Three saved queries in an Athena workgroup count the registrations per course, per year of birth and per hour of the opening.
- Waiting list with Step Functions. With `REGISTRATION_STATE_MACHINE` set to the ARN of a state machine, a child in a fully booked course goes on the waiting list. When a family cancels a child, `web` holds the place for the waiting list and starts an execution. The state machine offers the place to the first child and sends the offer with a task token into the queue. Then it waits, without cost, for the family to accept or decline through its link. After a refusal or when the deadline passes, the place goes to the next child. You show in the console one execution with an acceptance and one with an expired deadline.

In the test of December 13, 2026, all four extensions ran. In the opening with the waiting list, 226 children went on a waiting list. After 23 cancellations, the families accepted 11 places and declined 4, and no free place passed a waiting child. An expired deadline of three minutes led to the next offer within the same second. `stats` counted exactly as many entries as the day log. With 10 % for version 1.1, about 6 % of the calls went to the new version. 7 of 80 families failed instead of 29 with the full rollout. The canary alarm fired after 38 seconds, while the alarm on all errors of `web` stayed quiet. The export took 2 minutes 36 seconds, and each of the three queries 1.4 seconds.

## Notes on the Learner Lab

- Functions, scheduler and state machine use LabRole, since the lab does not let you create roles. LabRole may also read the stream and start Step Functions. Export, Glue and Athena work in the lab as well.
- `aws lambda get-account-settings` reported 400 concurrent environments in the test. Plan with the ten from the Readme all the same.
- `aws_s3_bucket` fails in the lab because OpenTofu may not read the Object Lock configuration. Create the bucket with the CLI and read it with `data "aws_s3_bucket"`. OpenTofu manages Block Public Access, the lifecycle rule and the files.
- OpenTofu generates the password of the team with an ephemeral resource and writes it to Secrets Manager with `secret_string_wo`. That way it never lands in the state.
- A one-time schedule with `at(...)` a few minutes after `tofu apply` shows the daily report during the test already. In the test it ran 43 seconds after its time.
- If you delete the table with point-in-time recovery turned on, DynamoDB keeps a system backup. It stays 35 days and costs nothing.
- The first build with the buckets and `tofu apply` took under two minutes for 36 resources in the test. A release of `web` took about 20 seconds.

## Costs per session

Without load, the registration portal costs next to nothing. Lambda, the HTTP API, DynamoDB, SQS and S3 cost only when someone calls them. Secret, alarms, dashboard and logs together hardly add anything. The HTTP API bills per million requests, Lambda per million calls and per GB-second. DynamoDB on demand bills per million write units. A transaction needs two write units per item up to 1 KB, so a registration with its four items needs eight. The roughly 900 requests of the opening with `WORK_MS` 200 and the 537 registrations thus stay cheap.

The extensions change little. Step Functions bills per state transition, and an offer needs about ten of them. Athena bills per TB and at least 10 MB per query, so a query over the export costs next to nothing. End every session with `tofu destroy` anyway, so no data of test families stays behind.
