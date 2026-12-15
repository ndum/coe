---
title: Receipt processing with containers (idea B)
description: Clients of Treuhand Aaregg hand in receipts through an API, and workers on Fargate process them from a queue, grow at the end of the month and lose no receipt.
sidebar:
  label: Idea B
  order: 4
---

:::message[Treuhand Aaregg]
"At the end of every month, nearly all our clients send us their receipts within the same few days. From now on, they should upload the receipts themselves and see what became of them. Even if everyone arrives on the last day at once, not a single receipt may get lost. Receipts are confidential. Nobody but us and the client they belong to gets to see them. The rest of the month is quiet, and then the system should cost little."
:::

Idea B builds the receipt processing of Treuhand Aaregg on ECS Fargate. An API accepts the receipts, stores them in S3 and leaves a message for each one in an SQS queue. Workers pick up the messages, check the receipts and record the result in DynamoDB. At the end of the month the workers grow with the queue, and afterwards they shrink again.

In part 6 the portal ran on Fargate, and its tasks had public addresses. The core of idea B keeps them that way. What is new is a queue between API and workers that absorbs the end of the month. It loses no receipt, even when a worker stops in the middle of its work. The workers scale with the receipts that are waiting, and from the second one on they run on Fargate Spot. Private subnets with no way to the internet, from which the tasks reach the AWS services through VPC endpoints, are an extension.

## Goal

In the end you show the Treuhand three things. Its clients upload receipts over HTTPS, and every mandate sees only its own. The processing holds up through a compressed end of the month, even when a worker fails in the middle of the peak. No receipt gets lost, and you know the time from upload to result. And when a receipt keeps failing, it ends up in the dead-letter queue, and an alarm tells you by email.

## Application

The course provides the application in the folder `apps/receipts`. Like the portal and the shop, it runs on Flask and gunicorn. A single image contains two roles. The API accepts receipts as PDF, PNG or JPEG up to 5 MB. It puts the file into the bucket, writes an item into the table and a message into the queue. The worker takes the messages one at a time, checks type and size, and recognizes receipts handed in twice by the SHA-256 checksum of the file. It deletes a message only once the result is in the table. Without any settings, everything runs on your laptop, with the files in a folder and table and queue in SQLite. The application reads its settings from environment variables.

| Variable | Effect |
|---|---|
| `RECEIPTS_ROLE` | Role `api` or `worker`, the image sets `api` |
| `RECEIPTS_BUCKET` | Bucket for the receipts |
| `RECEIPTS_TABLE` | Table for mandates and receipts |
| `RECEIPTS_QUEUE_URL` | Address of the queue |
| `RECEIPTS_ADMIN_SECRET` | ARN of the secret with the password of the overview |
| `RECEIPTS_RELEASE` | Version `1.0` or `1.1`, only the second one rejects a damaged PDF cleanly |
| `RECEIPTS_LANG` | Language `de` or `en` |
| `RECEIPTS_OWNER` | Your code in the footer of every page |
| `WORK_MS` | Computing time per receipt in milliseconds, 0 to 10,000, so the workers have something to do in the load test |
| `RECEIPTS_TEXTRACT`, `RECEIPTS_STATE_MACHINE`, `RECEIPTS_DIRECT_UPLOAD` | For the extensions described below |

The script from [Certificate and image](#certificate-and-image) builds the image from `apps/receipts` as in part 6 and pushes it to your repository. API and worker run as two services from the same image. With `RECEIPTS_ROLE=worker` a task opens no port and only fetches messages, so it needs no load balancer.

The Treuhand creates a mandate for every client. Its overview at `/office` asks for the user `treuhand` and the password from Secrets Manager. It shows all mandates with their receipts and creates a personal link for each mandate with a random token, of which the table stores only the hash. Whoever opens the link gets the token as a cookie and sees only the receipts of that mandate. A receipt goes from "received" through "processing" to "recorded", "duplicate" or "rejected".

Every response of the API carries the headers `X-Receipts-Instance`, `X-Receipts-Zone` and `X-Receipts-Version`. `/healthz` answers as long as the process runs. `/status` also checks bucket, table, queue and secret, and it reports the waiting receipts, the receipts in progress and the messages in the dead-letter queue.

## Target architecture

![At the top are the clients and the Treuhand with their browsers and the load generator load.py. They reach the load balancer coe-abc-alb over HTTPS with an imported certificate, and it redirects requests over HTTP to HTTPS with 301. Below are the zones us-east-1a and us-east-1b. The public subnet of each zone holds only the load balancer. The private subnet of each zone runs one task of the API on Fargate, and the load balancer spreads the requests across both. Next to the API in us-east-1a, the first worker runs on Fargate. At the end of the month up to seven workers on Fargate Spot join, which ECS spreads across both zones. The figure draws them dashed in us-east-1b. The tasks reach the AWS services through VPC endpoints. Each zone has interface endpoints for ecr.api, ecr.dkr, logs, sqs and secretsmanager, and the route table holds gateway endpoints for S3 and DynamoDB and no route to the internet. On the right is what applies to the whole region. That is the bucket coe-abc-receipts-<account> with versioning, which deletes receipts after eleven years, the table coe-abc-receipts with PITR, the queue coe-abc-receipts with its dead-letter queue after three attempts, the repository coe-abc-receipts with the image for API and worker, Secrets Manager with the password of the overview, Auto Scaling with a target of 20 waiting receipts per worker, CloudWatch with three alarms, a dashboard and logs, and the state in the bucket coe-abc-tfstate-<account>. Notice that no task has a public address and every way to a service leads through an endpoint.](../../../../assets/figures/en/project-b-architecture.svg)

The figure shows the idea with the extension "Private network with endpoints". The core runs the tasks as in part 6, with a public address in the public subnets. The security group of the API allows only requests from the load balancer, and that of the workers allows none at all.

In the extension, the route table of the private subnets has no route to the internet. VPC endpoints lead to the AWS services instead. For S3 and DynamoDB these are gateway endpoints, entries in the route table that cost nothing. For ECR, CloudWatch Logs, SQS and Secrets Manager, AWS creates each interface endpoint as a network interface with a private address in every subnet. With private DNS, the usual names of the services point to these addresses, so the application notices nothing. ECR needs two endpoints, `ecr.api` for the login and `ecr.dkr` for the image. S3 delivers the layers of the image through the gateway endpoint.

An interface endpoint costs money per zone and hour, so five endpoints in two zones are a fixed cost, like NAT gateways. In return, the receipts never travel over public addresses and no task can reach the internet. Endpoints in a single zone cost less. But if that zone fails, the tasks of the other zone lose their services too. This variant is therefore only allowed with a justification in the README.

The load balancer speaks HTTPS and redirects requests over HTTP there with the status 301. ACM issues a certificate that every browser trusts only for a domain of your own, and the lab has none. So the script from [Certificate and image](#certificate-and-image) creates a self-signed certificate and imports it into ACM. The browser warns on the first visit, but the connection is encrypted all the same.

## Core in two sessions

The core of idea B starts from the modules `network` and `service` of part 6, taken from your code at the tag `part6` or from `examples/tofu/modules`. The module `service` turns into two services from the same image, the API behind the load balancer and the workers without one. The tasks run as in part 6, with a public address in the public subnets. Private subnets behind a NAT gateway are allowed as well, but the NAT gateway costs money even without a single receipt. On top of that you write the queue with its dead-letter queue and the alarm, the table, the secret of the overview, the listener with HTTPS, the strategy with Fargate Spot and the scaling of the workers. The scaling policy is printed in [The compressed month end](#the-compressed-month-end). A script of the course creates the certificate and the image. You create the bucket of the receipts with versioning and a lifecycle rule with the CLI, so it outlives every teardown. The private network with endpoints is an extension.

Your project is done when it meets these acceptance criteria:

1. API and workers run as two services from one image on Fargate in two zones. The API accepts requests only from the load balancer, and the workers accept none at all. Everything comes from your code, and every resource carries `part=project`.
2. The load balancer speaks HTTPS with the imported certificate and redirects HTTP to it.
3. After at most three attempts, the queue hands a receipt to a dead-letter queue that keeps it for 14 days. An alarm reports every message in it.
4. Target tracking scales the workers by the waiting receipts per worker, between one and at most eight workers. The first worker runs on Fargate, every further one on Fargate Spot, and the API only on Fargate.
5. During the month end of `load.py` with its defaults, `--damaged 3` and `WORK_MS=2000`, you stop a worker as soon as several workers run at the peak. All the same, no request fails and no receipt goes missing. At the peak, the p95 from upload to result stays at six minutes or less.

The check with `--idea b` reads criteria 1 to 4. Criterion 5 is your test, one run of `load.py` with two limits. [The compressed month end](#the-compressed-month-end) describes the run, and [Failure of a worker](#failure-of-a-worker) shows how you stop a worker. The summary of `load.py` and the scaling activities of the workers back up the result in your README.

The three damaged receipts trigger the alarm in the same run. Version 1.0 of the worker fails on them. After three attempts the queue hands them to the dead-letter queue, and the alarm goes off. [Damaged receipts](#damaged-receipts) shows what happens to them afterwards.

If you want the workers to shrink to zero during the month, the first worker needs an additional policy with step scaling. Without a running worker, target tracking cannot compute the waiting receipts per worker. Justify this variant in the README.

By the end of the first session, both services run, `/status` answers `ok` over HTTPS, and the check with `--idea b` meets its lines. The second session brings the month end, the alarm and the screencast.

## Certificate and image

The certificate and the image are not what the project is about, and they outlive every `tofu destroy`. That is why the script `apps/receipts/deploy/prepare.sh` in the course repo creates them with the CLI. It creates the repository `coe-abc-receipts` in ECR with immutable tags and the lifecycle policy of part 6, builds the image and pushes it. Then it creates a self-signed certificate with `openssl` and imports it into ACM. Run it in CloudShell, where Docker is installed:

```bash
cd ~/coe && git pull
bash ~/coe/apps/receipts/deploy/prepare.sh
```

Like the checks, the script reads your code from `COE_CODE`. At the end it prints the ARN of the certificate for the listener and the address of the image for the task definitions. It saves the certificate in `~/receipts.pem`. A second run finds the repository, the image and the certificate again and creates nothing twice. For a new image you set a new tag before the call, such as `TAG=1.0.1`. Your code reads the repository with a data source, as in part 6.

::code{file="apps/receipts/deploy/prepare.sh"}

## Mandatory blocks

| Block | For idea B |
|---|---|
| 1 Everything in OpenTofu | Network, load balancer, cluster, services, queues, table, secret, scaling, alarm and log groups come from your code. You create the bucket of the receipts with the CLI, and the script `prepare.sh` creates the repository, the image and the certificate. |
| 2 Access | The API accepts requests only from the load balancer, and the workers accept none at all. The load balancer speaks HTTPS. Every mandate sees only its receipts, and the overview of the Treuhand sits behind a password from Secrets Manager that never lands in the state. |
| 3 Data store with backup | The table with point-in-time recovery, and the bucket with versioning and a lifecycle rule that deletes receipts after eleven years. |
| 4 Alarm and logs | An alarm on the dead-letter queue reports to a topic. API and workers write to log groups with retention. |
| 5 Test | The compressed month end with a stopped worker, measured with `load.py`. |
| 6 Costs | The estimate covers a month of operation around the clock with one month end. Next to it stand the measured costs in the lab. |
| 7 Documentation and screencast | The README contains the measurements of the month end. The screencast shows the workers growing, the result of the month end and the email of the alarm. |

Swiss law (Art. 958f of the Code of Obligations) requires a business to keep its receipts for ten years, counted from the end of the business year. S3 counts from the upload, so a rule of ten years would delete a receipt from January up to a year too early. The lifecycle rule for `receipts/` therefore waits 4018 days, eleven years, for current and older versions.

## The compressed month end

`load.py` in the folder `apps/receipts` plays the end of a month in 15 minutes. In the first five minutes, someone hands in a receipt now and then. Then 30 mandates upload 20 receipts each over five minutes, one to four at a time. The last five minutes are quiet again. The script creates the mandates of the test with the password of the overview and builds fictitious receipts as PDF and PNG. It sends some of them twice, so the worker finds duplicates. It needs only the standard library of Python, so it runs in CloudShell too:

```bash
export RECEIPTS_PASSWORD=$(aws secretsmanager get-secret-value --secret-id <name of the secret> --query SecretString --output text)
python3 load.py https://<address of the load balancer> --insecure
```

`--insecure` accepts the self-signed certificate. For the test of the core you add `--damaged 3`, and the script then sends three damaged PDFs during the peak. Every ten seconds the script shows the receipts handed in, the errors, the length of the queue, the receipts in progress, the messages in the dead-letter queue, the receipts done, the workers, and p50 and p95 of the time from upload to result. After the month end it waits until every receipt is done. Then it sums up what it measured. This summary backs up acceptance criterion 5 in your README.

You scale the workers with target tracking on the waiting receipts per worker. CloudWatch computes this number with metric math from two metrics, the visible messages of the queue (`ApproximateNumberOfMessagesVisible`) divided by the running tasks of the workers (`RunningTaskCount` from Container Insights). You turn on Container Insights at the cluster. The CPU says little about the backlog. A worker handles one receipt after the other and runs at full CPU whether ten or a thousand receipts are waiting. In the test, one worker with `WORK_MS=2000` handled about 26 receipts per minute. With a target of 20 waiting receipts per worker, a receipt therefore waits less than a minute once enough workers run.

This is the policy in OpenTofu. Adapt the names of the resources to your code. If the queue lives in another module, pass its name on as a variable. On the service of the workers, `ignore_changes = [desired_count]` keeps the next plan from resetting the number of workers.

```hcl
resource "aws_appautoscaling_target" "worker" {
  service_namespace  = "ecs"
  resource_id        = "service/${aws_ecs_cluster.main.name}/${aws_ecs_service.worker.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  min_capacity       = 1
  max_capacity       = 8
}

resource "aws_appautoscaling_policy" "backlog" {
  name               = "coe-${var.code}-receipts-backlog"
  policy_type        = "TargetTrackingScaling"
  service_namespace  = aws_appautoscaling_target.worker.service_namespace
  resource_id        = aws_appautoscaling_target.worker.resource_id
  scalable_dimension = aws_appautoscaling_target.worker.scalable_dimension

  target_tracking_scaling_policy_configuration {
    target_value       = 20
    scale_out_cooldown = 60
    scale_in_cooldown  = 120

    customized_metric_specification {
      metrics {
        id          = "waiting"
        label       = "Receipts waiting in the queue"
        return_data = false

        metric_stat {
          stat = "Sum"

          metric {
            namespace   = "AWS/SQS"
            metric_name = "ApproximateNumberOfMessagesVisible"

            dimensions {
              name  = "QueueName"
              value = aws_sqs_queue.receipts.name
            }
          }
        }
      }

      metrics {
        id          = "workers"
        label       = "Running workers"
        return_data = false

        metric_stat {
          stat = "Average"

          metric {
            namespace   = "ECS/ContainerInsights"
            metric_name = "RunningTaskCount"

            dimensions {
              name  = "ClusterName"
              value = aws_ecs_cluster.main.name
            }

            dimensions {
              name  = "ServiceName"
              value = aws_ecs_service.worker.name
            }
          }
        }
      }

      metrics {
        id          = "backlog"
        label       = "Receipts waiting per worker"
        expression  = "waiting / workers"
        return_data = true
      }
    }
  }
}
```

In the test on December 12, 2026, the 30 mandates handed in 667 receipts in 320 requests. No request failed and no receipt got lost, and the worker recognized 24 as duplicates. At the peak the queue grew to about 440 receipts. Target tracking raised the workers from one to eight, but only about four minutes after the waiting receipts per worker had passed the target. Its alarm for scaling out waits for three periods of one minute, and the delay of the metrics and the start of the tasks come on top. Seven of the eight workers ran on Fargate Spot, spread across both zones. Together they handled 210 to 245 receipts per minute, and the queue was empty three minutes after the end of the peak. From upload to result, p50 was 165 seconds and p95 250 seconds, and the oldest receipt waited 266 seconds. The two tasks of the API never went above 13% CPU. In the test on December 14, 2026, 656 receipts came in 294 requests. The queue grew to 462 receipts, the workers went from one to eight in a single step, and the queue was empty 4.5 minutes after the peak. The p95 from upload to result was 330 seconds, just under the limit of six minutes.

Shrinking took longer. The alarm for scaling in waits for 15 periods below 90% of the target. After that, target tracking removed one worker every three minutes. 40 minutes after the end of the peak, a single worker was running again. AWS designs target tracking to put availability first. It scales out as fast as the metric demands but scales in only step by step. The scaling activities of the workers show every step with its time:

```bash
aws application-autoscaling describe-scaling-activities --service-namespace ecs --resource-id service/<cluster>/<service of the workers> --query 'ScalingActivities[].[StartTime,Description]' --output text
```

## Failure of a worker

A worker can disappear at any time. On Fargate Spot, AWS takes the capacity back with a two-minute warning, and a release replaces all workers one after the other. ECS then sends SIGTERM to the container and waits for the time in `stopTimeout`, 30 seconds unless you set it. Only then does it end the container with SIGKILL. After SIGTERM the worker takes no new receipt and finishes the current one. A message it has already fetched but not yet started goes straight back to the queue. If a worker dies in the middle of its work, its message becomes visible again after the visibility timeout of the queue, and another worker takes it over. Every write to the table carries a condition, so it does no harm when a receipt is processed twice.

1. Start `load.py` and wait until several workers run at the peak.
2. Stop a worker with `aws ecs stop-task --cluster <cluster> --task <ID of the task>` and note the time.
3. Look up in the log of the worker when SIGTERM arrived and when the worker ended. ECS starts a new worker right away.
4. Check in the summary of `load.py` that no receipt is missing.

In the test on December 12, 2026, SIGTERM reached the worker three seconds after the command. It took no new receipt and ended three seconds later. Of 43 receipts, none was missing. In the test on December 14, 2026, the stop hit a worker on Fargate Spot while 380 receipts were waiting. SIGTERM arrived within two seconds, the worker ended 1.9 seconds later, and its replacement ran after 24 seconds.

## Damaged receipts

Version 1.0 of the worker fails on a damaged PDF. It does not delete the message, and after the visibility timeout the next worker fetches it again. After three attempts the queue hands it to the dead-letter queue. An alarm on its messages goes off. The receipt stays there for 14 days until you have fixed the error. Version 1.1 rejects a damaged PDF cleanly.

For the core it is enough to add `--damaged 3` to the month end, as criterion 5 asks. The damaged receipts then trigger the alarm in the same run. Steps 1 and 2 show the same in a short run, and steps 3 to 5 belong to the extension "Release with redrive".

1. Start `load.py` with damaged receipts, for example with `--minutes 3 --clients 6 --receipts 5 --damaged 3`.
2. Wait until the three messages lie in the dead-letter queue and the alarm goes off. `load.py` shows them in the column `dead`.
3. Set `RECEIPTS_RELEASE` to `1.1` and wait until ECS has replaced all workers.
4. Bring the messages back with `aws sqs start-message-move-task --source-arn <ARN of the dead-letter queue>`. Without a destination, SQS sends them to the queue they came from.
5. Check that version 1.1 rejects the three receipts as damaged and that the dead-letter queue is empty.

In the test on December 12, 2026, each of the three PDFs failed three times, and they lay in the dead-letter queue five minutes after the start of `load.py`. The alarm went off two minutes later. Version 1.1 ran on all tasks after four and a half minutes. The redrive brought the three messages back in about 20 seconds, and version 1.1 rejected the receipts at the fourth attempt.

## Extensions

For a grade above 5.0, you build one of these extensions. These two take about an hour and fit into the second session if your core is up early:

- Text recognition with Textract. With `RECEIPTS_TEXTRACT=1` the worker reads every receipt it records with AnalyzeExpense and keeps vendor, date, total and tax, which the pages show under the result. In the private network the tasks need the interface endpoint `textract` for it. You show a few receipts in the screencast and work out what Textract would cost for a month end.
- Release with redrive. After the month end, the damaged receipts lie in the dead-letter queue. You roll out version 1.1 and bring them back with a redrive, as [Damaged receipts](#damaged-receipts) describes. Version 1.1 rejects them, and the dead-letter queue is empty afterwards. You measure how long the release and the redrive take and write a runbook for receipts in the dead-letter queue into your README.

These three need a third session:

- Private network with endpoints. The tasks run without a public address in private subnets with no route to the internet. They reach S3 and DynamoDB through gateway endpoints and ECR, CloudWatch Logs, SQS and Secrets Manager through interface endpoints, as the [target architecture](#target-architecture) describes. In the README you justify what the endpoints cost and what they protect. The check lists the endpoints in its notes.
- Processing with Step Functions. With `RECEIPTS_STATE_MACHINE` set to the ARN of a state machine, the worker checks type and size, computes the checksum and hands the receipt to an execution named after the receipt. The state machine claims the checksum with a conditional PutItem and finds duplicates that way. With Textract switched on, it reads the receipt. It records the result with UpdateItem and retries when it is throttled. In the private network the tasks need the endpoint `states` for it. You show a successful execution, a duplicate and an error in the console.
- Direct upload to S3. With `RECEIPTS_DIRECT_UPLOAD=1` the API gives the browser a presigned POST for every file, valid for five minutes and for at most 5 MB. The browser sends the file straight to S3, and S3 reports every new file under `receipts/` to the queue. For that, the bucket needs CORS for the address of the load balancer, and the queue needs a policy that allows S3 to send. You show that the files no longer pass through the tasks and measure the time from upload to result.

In the test on December 12, 2026, Textract, Step Functions and the direct upload ran together. S3 accepted a presigned POST in about 0.33 seconds and refused a file above 5 MB with `EntityTooLarge`. With the state machine and Textract, the receipts were recorded with vendor, date, total and tax 5.7 to 5.9 seconds after the event of S3. A PNG without text took 10.3 seconds and a duplicate 4.1 seconds. When the worker read the receipts with Textract itself, it took 3.2 to 5.8 seconds. A file that never arrives at S3 after signing shows up as "never arrived" on the page after ten minutes.

## Notes on the Learner Lab

- The tasks use LabRole as task role and execution role, because you cannot create roles of your own in the lab. LabRole may also call Textract and Step Functions.
- In the private network, private DNS of the interface endpoints requires `enable_dns_support` and `enable_dns_hostnames` in the VPC. Let the services come up only once the endpoints are ready, for example with `depends_on`. Otherwise the first tasks cannot find their way to ECR, and ECS keeps restarting them.
- The script `prepare.sh` creates the certificate with `openssl` and imports it with `aws acm import-certificate`. That way its private key never lands in the state. Besides its own name, the certificate carries the name `*.us-east-1.elb.amazonaws.com`, so `curl --cacert ~/receipts.pem` can verify the connection to the load balancer without `--insecure`.
- You create the bucket of the receipts with the CLI, and the script creates the repository and the certificate. All three stay after `tofu destroy`.
- In the test, two tasks of the API and eight workers ran at the same time, seven of them on Fargate Spot. Textract and Step Functions work in the lab as well.
- The load balancer and the tasks cost money even without a single receipt, and in the private network the endpoints do too. End every session with `tofu destroy`.
- When you delete the table with point-in-time recovery turned on, DynamoDB creates a system backup. It stays for 35 days and costs nothing.
- The first build with the image, the buckets and `tofu apply` took about five minutes for 55 resources in the test, with the private network. A release of both services took four to four and a half minutes.

## Costs per session

Even without load, the core costs money by the hour for the load balancer with its two addresses and the three tasks with 0.25 vCPU, 0.5 GB and a public address each. Container Insights is billed by its roughly 60 metrics. Queues, table, bucket, secret, alarm and logs together cost next to nothing. The additional workers of the month end ran a little over three task hours together in the test. That hardly matters even at the regular price of Fargate, and on Spot AWS charges even less.

In the private network the public addresses of the tasks go away, but you add five interface endpoints in two zones, each billed per zone and hour.

Textract costs money per page, so the month end with 667 receipts gets expensive. Run it without Textract and show the extension with a few receipts. In the private network the endpoints `textract` and `states` come on top, also billed per zone and hour. End every session with `tofu destroy`, because the load balancer and the tasks cost money even without a single receipt.
