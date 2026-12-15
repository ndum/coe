---
title: The portal in containers and functions (assignment 6)
description: Assignment 6 wraps up part 6. The portal runs as an image from ECR in a Fargate service behind the load balancer, and two functions process uploads and answer an HTTP API, all as an extension of the code from part 5.
sidebar:
  label: Assignment 6
  order: 5
---

:::message[Simone Wyss]
"If the move gives us new versions without downtime and doesn't cost more to run, we'll move. Show me that the portal keeps running even when a version goes wrong, and that the board gets its numbers."
:::

Assignment 6 wraps up part 6. You combine the exercises of [chapters 6.1](../ecr/) to 6.4 into one whole and fill in what the chapters leave open. You work on the assignment alone, but you may talk with others about errors and approaches.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive.

1. Build the image of the portal in CloudShell ([6.1 Building in CloudShell](../ecr/#building-in-cloudshell)).
2. Create the repository and set its lifecycle policy ([6.1 The repository in ECR](../ecr/#the-repository-in-ecr)).
3. Log Docker in to ECR, push the image and read the findings of the scan ([6.1 Logging in and pushing](../ecr/#logging-in-and-pushing), [6.1 The scan](../ecr/#the-scan)).
4. Copy the modules `service` and `functions`, move the alarm into the module `service` first and only then delete the module `app`. Add `propagate_tags` and the variable `email` as the requirements below ask ([6.2 The module service](../fargate/#the-module-service)).
5. In the root module, set `part = "6"`, add the variable `image_tag` and call the modules `service` and `functions` with the outputs `url` and `stats_url` ([6.2 The module service](../fargate/#the-module-service), [6.4 The API in code](../api/#the-api-in-code)).
6. Build the stack with `tofu init` and `tofu apply` and confirm the email from AWS afterwards. While the build runs, read [chapters 6.2](../fargate/) to 6.4 ([6.2 Building and watching](../fargate/#building-and-watching)).
7. Do the exercise "Tasks and targets" ([6.2 Building and watching](../fargate/#building-and-watching)).
8. Do the exercise "A version without an image" and go back to `1.0.0` after three minutes ([6.2 The circuit breaker](../fargate/#the-circuit-breaker)).
9. Upload a file through the portal and read the log of the function `files` ([6.3 The S3 trigger](../lambda/#the-s3-trigger)).
10. Read the section on the other triggers and do the exercise "Invoking with the CLI" ([6.3 Other triggers](../lambda/#other-triggers)).
11. Query `/stats` with `curl`, do the exercise "CORS in the browser" and read the section on throttling ([6.4 The API in code](../api/#the-api-in-code), [6.4 CORS](../api/#cors), [6.4 Throttling](../api/#throttling)).
12. Run the check as soon as ECS reports the version with `1.0.0` as `COMPLETED` ([Check](#check)).
13. Write `plan.txt` and tear the stack down with `tofu destroy`. While the teardown runs, write your answers and hand in your work ([Hand-in](#hand-in), [Cost and cleanup](#cost-and-cleanup)).

:::assignment
The portal runs in containers and functions and meets these requirements:

1. The image of the portal is in the repository `coe-abc-portal` in ECR, with immutable tags, scan on push and a lifecycle policy. The repository carries the tags `course=coe`, `owner` and `part=6`.
2. The portal runs as the service `coe-abc-portal` in the cluster `coe-abc` on Fargate, with two tasks in two zones behind the load balancer. The tasks use `LabRole` and send their logs to CloudWatch, and the circuit breaker is on with rollback. The Auto Scaling group from part 5 is gone.
3. The function `coe-abc-files` records every new file under `uploads/` with its checksum in the table `coe-abc-events`. The function `coe-abc-stats` answers `GET /stats` of the HTTP API `coe-abc-api`, with CORS only for the address of the portal and with throttling. Together, both functions reserve at most ten environments.
4. Everything except the repository comes from your code in `tofu/`. Every resource carries the tags `course=coe`, `owner` and `part=6`, the tasks included. The alarm `coe-abc-unhealthy` from assignment 5 watches the new target group and notifies your confirmed email address.
5. Application Auto Scaling controls the number of tasks with target tracking on the average CPU, with at least two and at most four tasks. (deep dive)
:::

In two places, the chapters give you no ready-made code. `default_tags` reaches the service, but not the tasks it starts. The argument `propagate_tags` of the service copies its tags onto every new task. Move the alarm from the old module `app` into the module `service` before you delete the old module. There it needs the variable `email`, which you pass on in the root module. If you do the deep dive of requirement 5, [chapter 6.2](../fargate/) describes the target and the policy in words, and you write the code yourself. Don't forget `ignore_changes` for `desired_count` then.

## Check

The check `part6` verifies requirements 1 to 4. It reads the state in the bucket and checks the tags of every resource in it. It also checks the repository, the lifecycle policy, the service, the task definition, the tasks, the targets and the alarm, both functions with their triggers and the API with CORS and throttling. It looks in the table for an item that the function `files` wrote in the last seven days, and it calls `/stats` with the origin of the portal. CloudTrail has to show that the service, the functions and the API come from OpenTofu. Finally, the check calls `/status` six times through the load balancer and expects answers from at least two tasks.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part6
```

Upload a file through the portal before you run the check, so that the table holds an item from the function. CloudTrail shows an event up to 15 minutes after the call, so after a rebuild, run the check only once the portal has been up for a while. While ECS rolls out a new version, more tasks run than desired, so wait until ECS reports the version as `COMPLETED`. The scan of the image and the autoscaling of requirement 5 show up as notes without a grade.

## Questions

Answer these questions in your own words, each in a few sentences. The question marked as a deep dive is optional:

1. On the first of every month, the association wants a report built from the events, which takes about two minutes. Would you use EC2, Fargate or Lambda for it? Explain your choice with run time, cost and operating effort.
2. What is a cold start? How long did it take for your functions, and why does it hardly matter for `/stats`?
3. Both roles of your tasks are `LabRole`. What could the portal do with it that it doesn't need? Which permissions would its task role get in an account of your own? (deep dive)

## Hand-in

Your hand-in repo contains the folder `tofu/` with your code and the file `.terraform.lock.hcl`, without `.terraform/`, without the state and without the archives in `build/`. The folder `part6/` contains the report of the check, your answers in `answers.md` and the output of `tofu plan` in `plan.txt`, which shows no changes. Download the report in CloudShell with "Actions" › "Download file". Its path is at the end of the output of the check. If AI tools helped you, name them at the end of `answers.md` and say what you used them for.

```bash
cd ~/coe-abc/tofu
mkdir -p ../part6
tofu plan -no-color > ../part6/plan.txt
cd ~/coe-abc
echo "tofu/modules/functions/build/" >> .gitignore
git add .gitignore tofu part6
git status
git commit -m "Assignment 6"
git tag part6
git push origin main part6
```

Before you commit, use `git status` to make sure that neither `terraform.tfstate` nor the folders `.terraform/` and `build/` are included. If you improve your work before your teacher's deadline, add another tag `part6-2`. The newest tag counts.

## Cost and cleanup

An hour with the whole stack costs as much as in part 5. The two tasks with their public addresses, the load balancer and the database are billed for every hour they run. The functions and the API cost money only when something invokes them, and the few invocations of the assignment hardly count. The assignment stays cheap if you finish it in one session and end it with `tofu destroy`. The ECR repository is billed per gigabyte and month for the storage of its images, even after the teardown.

After the hand-in, tear the stack down with `tofu destroy`. The code, the repository, the bucket with the state, the bucket with the files and the two newest snapshots stay for part 7. Delete older snapshots as in [chapter 5.4](../../iac/rebuild/) and run the cleanup script without `--delete` to see what still costs money by the hour.

```bash
cd ~/coe-abc/tofu
tofu destroy
python3 ~/coe/tools/cleanup.py
```
