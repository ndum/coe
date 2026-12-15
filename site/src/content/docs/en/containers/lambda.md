---
title: Lambda and events
description: Python functions with a handler and an execution environment, cold starts, LabRole, packaging with OpenTofu, logs, the limit of ten concurrent environments in the lab and triggers from S3, SQS and EventBridge Scheduler.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"For every uploaded file, the board wants to be able to prove later that it hasn't changed since. Keeping a server running all day just to wait for that seems excessive to me. We only get a few files a week."
:::

:::goals
After this chapter, you can:

- Explain how Lambda runs a function and what a cold start is
- Package and deploy a Python function with OpenTofu
- Connect a function to S3 events
- Stay within the lab's limit on concurrent executions
- Tell synchronous, asynchronous and polling triggers apart
:::

## Functions instead of servers

AWS Lambda runs code when an event arrives. You upload only the code and name the function that Lambda should call. Lambda provides the servers, the operating system and Python. You pay per invocation and per gigabyte-second, which is memory times run time, down to the millisecond. A function with 128 MB that runs for 200 milliseconds therefore uses 0.025 gigabyte-seconds per invocation. If nobody calls it, it costs nothing.

An invocation may run for 15 minutes at most. That makes Lambda a good fit for short jobs triggered by an event, such as a new file, a message or a point in time. A web server like the portal, which answers requests all the time, stays on Fargate.

## Handler and execution environment

Every invocation needs an **execution environment**, a small isolated environment with Python and your code. If no free one exists, Lambda creates a new one. It loads the code, runs everything outside the handler and then calls the handler. That's a **cold start**. Afterwards, the environment sticks around for a while. The next invocation reuses it and only calls the handler.

The handler is a function with two arguments. `event` holds the event as a dictionary, and its structure depends on the trigger. `context` provides details about the invocation, such as the function name and the remaining time. Whatever the function prints with `print` ends up in CloudWatch Logs in the group `/aws/lambda/<name>`. At the end of every invocation, Lambda writes a `REPORT` line with the duration, the billed duration and the memory. For a cold start, the line also contains `Init Duration`.

## The function files

The function `coe-abc-files` does what the board asked for. S3 calls it for every new file of the portal. It reads the file, computes its SHA-256 checksum and writes an item of the type `file` into the table `coe-abc-events`. The start page of the portal lists it among the events of the day.

::code{file="examples/tofu/modules/functions/src/files.py"}

The clients for S3 and DynamoDB are created outside the handler, so once per environment. An S3 event can carry several entries in `Records`. S3 writes the key of the file URL-encoded into the event, turning `Bericht 2026.txt` into `Bericht+2026.txt`, so `unquote_plus` decodes it first. The function reads the file in chunks of 1 MB, so even large files fit into 128 MB of memory.

## Packaging with OpenTofu

Lambda expects the code as a ZIP archive. The data source `archive_file` packs the Python file again on every plan. Its hash `output_base64sha256` changes only when the code changes, and then OpenTofu uploads a new version.

::code{file="examples/tofu/modules/functions/files.tf" lines="1-39"}

`archive_file` comes from the provider `hashicorp/archive`, so the module lists it in `versions.tf`, and `tofu init` downloads it. The archives end up in the folder `build/` of the module. They don't belong in the repo, so add the folder to `.gitignore`.

`runtime = "python3.14"` selects Python 3.14 on Amazon Linux 2023, which AWS supports until mid-2029. `boto3` is part of the runtime and doesn't need to go into the archive, but any other package would. The function runs with `LabRole`, which may read from S3 and write to DynamoDB. The code creates the log group itself, so that it keeps entries for seven days and `tofu destroy` deletes it too. Otherwise, Lambda would create it on the first invocation without any expiry.

## Concurrent executions in the lab

Every running invocation occupies an environment of its own. If ten files arrive at the same moment, Lambda needs ten environments. The lab allows at most ten at the same time, for all functions in your account together. `aws lambda get-account-settings` shows a higher number, but it doesn't apply in the lab.

`reserved_concurrent_executions = 3` reserves three environments for each function and limits it to them. The two functions of this part therefore occupy at most six. If more invocations arrive than a function has environments, Lambda throttles them. Lambda retries an invocation from S3 later, for up to six hours. An invocation through the API gets an error right away.

## The S3 trigger

::code{file="examples/tofu/modules/functions/files.tf" lines="41-62"}

For S3 to call the function, the function needs a permission, a policy attached to the function itself. `source_arn` and `source_account` restrict it to your bucket in your account. The bucket notification reports every new object under `uploads/` to the function. A bucket has only one notification configuration, and `aws_s3_bucket_notification` replaces it entirely, so describe all notifications of a bucket in one resource.

S3 invokes the function **asynchronously**. S3 doesn't wait for the result, and Lambda puts the event into a queue of its own. If the function fails, Lambda tries twice more. Once in a while, S3 delivers an event twice, so a function that processes an event twice shouldn't produce a wrong result. The function `files` would then write a second item, and `/stats` would count the file twice.

If the function wrote a file under `uploads/` itself, it would keep calling itself. Lambda detects such loops through S3 and stops them after about 16 invocations. The function `files` writes only to the table, and the prefix keeps other files in the bucket away from it.

In the test, the item was in the table five seconds after the upload through the portal. The first invocation was a cold start. Its `REPORT` line showed `Init Duration: 564.43 ms` and 536 milliseconds for the handler. The billed duration was 1101 milliseconds, so Lambda bills the init phase as well. The next invocation took 77 milliseconds. Both times, the function used 98 of its 128 MB.

```bash
aws logs tail /aws/lambda/coe-abc-files --since 10m
```

::::exercise[A file with a space (deep dive)]
Upload a file with a space in its name straight into the bucket, for example with `aws s3 cp report.txt "s3://coe-abc-files-<ID>/uploads/Report 2026.txt"`. Find the item on the start page of the portal and the lines of the function in the log. What would have happened without `unquote_plus`?

:::solution
The start page shows a `file` event with `Report 2026.txt sha256` and the first 16 characters of the checksum. The log contains `recorded uploads/Report 2026.txt` and the `REPORT` line. Without `unquote_plus`, the function would have tried to read `uploads/Report+2026.txt`. That key doesn't exist, so `GetObject` would have failed with `NoSuchKey`. Lambda would have tried twice more and then dropped the event.
:::
::::

## Other triggers

How a trigger invokes the function decides who waits for the result and who sees errors:

| Type | Examples | Behavior |
|---|---|---|
| synchronous | API Gateway, `aws lambda invoke` | the caller waits for the answer and sees errors itself |
| asynchronous | S3, EventBridge Scheduler, SNS | Lambda accepts the event, invokes the function later and retries on errors |
| polling | SQS, DynamoDB Streams | Lambda fetches events in batches and invokes the function with them |

![At the top, a member uploads a file through a task of the portal. The task stores it in the bucket coe-abc-files under uploads/. S3 reports the new object and calls the function coe-abc-files asynchronously. It reads the file, computes its SHA-256 checksum and writes an item of the type file into the table coe-abc-events on the right. At the bottom, a page of the portal in the browser calls GET /stats at the HTTP API coe-abc-api, with the address of the portal as its origin. The API checks CORS and lets through at most 5 requests per second with bursts up to 10, more get the answer 429. It calls the function coe-abc-stats synchronously and waits for its answer. The function queries one partition of the table for each of the last seven days and counts the events. Both functions run with LabRole and reserve 3 of the 10 concurrent environments that the lab allows. Notice that S3 does not wait for the function, while the API does.](../../../../assets/figures/en/p6c3-functions.svg)

An **SQS** queue between the source and the function absorbs peaks. Lambda fetches the messages as fast as the reserved environments allow. Messages that keep failing move to a second queue for errors, the dead-letter queue, instead of getting lost. **EventBridge Scheduler** invokes a function at fixed times, time zones included, for example every weekday at 7 a.m. with `cron(0 7 ? * MON-FRI *)` and `Europe/Zurich`. The schedule needs a role to invoke the function with, and in the lab that is `LabRole` again.

::::exercise[Invoking with the CLI]
Invoke the function `coe-abc-stats` from [chapter 6.4](../api/) directly and read the answer:

```bash
aws lambda invoke --function-name coe-abc-stats \
  --cli-binary-format raw-in-base64-out --payload '{}' answer.json
cat answer.json
```

Invoke it again right away. What changes in `cold` and `calls`?

:::solution
The CLI reports `"StatusCode": 200`, and `answer.json` holds the answer in the format for API Gateway, with `statusCode`, `headers` and `body`. In the body, the function counts the events of the last seven days. On the first invocation after a break, it says `"cold": true` and `"calls": 1`, because Lambda created a new environment. On the second invocation, `cold` is false and `calls` is 2, since the same environment answered. The counter lives outside the handler, so it survives between invocations.
:::
::::

::::exercise[A schedule (deep dive)]
Have EventBridge Scheduler invoke the function `coe-abc-stats` every minute:

```bash
ARN=$(aws lambda get-function --function-name coe-abc-stats --query Configuration.FunctionArn --output text)
ROLE=$(aws iam get-role --role-name LabRole --query Role.Arn --output text)
aws scheduler create-schedule --name coe-abc-stats-minute \
  --schedule-expression "rate(1 minute)" --flexible-time-window Mode=OFF \
  --target "{\"Arn\":\"$ARN\",\"RoleArn\":\"$ROLE\"}"
```

After three minutes, read the `REPORT` lines in the log of the function. How many cold starts do you see? Delete the schedule afterwards with `aws scheduler delete-schedule --name coe-abc-stats-minute`.

This exercise helps if you choose [idea C](../../project/idea-c/) for the project. There, EventBridge Scheduler invokes the function for the daily report every morning.

:::solution
In the test, the schedule first invoked the function 43 seconds after it was created and then about once a minute. None of the `REPORT` lines contained `Init Duration`, because the environment was still warm from earlier invocations. After a break, only the first invocation shows a cold start, and the schedule then keeps the environment warm. That doesn't help against cold starts when several invocations arrive at once. One last invocation came eight seconds after the deletion. A schedule carries no tags, so delete it right after the exercise to keep it from running on forgotten.
:::
::::
