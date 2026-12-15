---
title: ECS with Fargate
description: Cluster, task definition and service in ECS, LabRole as the role of the tasks, awsvpc networking with a target group of type ip, logs in CloudWatch, new versions with the circuit breaker and service autoscaling.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"The image is at AWS now. What next? I don't want to look after servers again just because the portal has to run somewhere. And if a new version doesn't work, the old one should keep running."
:::

:::goals
After this chapter, you can:

- Tell a cluster, a task definition, a task and a service apart
- Explain the two roles of a task and use LabRole for both
- Run the portal as a Fargate service behind the load balancer
- Roll out a new version and replace a broken one
- Scale the number of tasks with the CPU load
:::

:::cc
In CC, a Deployment kept the pods of the web shop running, see [Desired state and controllers](https://cc.ndum.ch/en/platform/kubernetes/#desired-state-and-controllers). The ECS service takes over that role, and a task corresponds to a pod. Requests and limits are called `cpu` and `memory` in the task definition. Fargate reserves them for each task.
:::

## ECS and Fargate

Amazon ECS (Elastic Container Service) starts containers and keeps them running. It uses four terms:

| Term | Meaning |
|---|---|
| Cluster | a group of services and tasks, here `coe-abc` |
| Task definition | the template of a task with image, CPU, memory, roles, environment variables and logs, every change creates a new revision |
| Task | a running copy of a task definition with one or more containers |
| Service | keeps a desired number of tasks running and registers them with the load balancer |

The launch type decides where the tasks run. With EC2, they run on instances in your account that you launch, patch and pay for yourself. With **Fargate**, AWS provides a separate, isolated environment for each task. You only specify CPU and memory and pay for them by the second, with a minimum of one minute per task. A public IPv4 address of the task adds an hourly charge.

## LabRole as the role of the tasks

A task needs two roles. ECS uses the **execution role** to pull the image from ECR before your container starts and to send the container's logs to CloudWatch. The portal inside the container uses the **task role** to call AWS, that is S3, DynamoDB and Secrets Manager. The SDK gets the keys for it from an endpoint that ECS provides inside the task, much like the instance profile on an instance.

The lab doesn't let you create roles, so both roles are `LabRole`. In an account of your own, you would give the portal a task role that reaches only its bucket, its table and its secret.

## The module service

The code of this part builds on the code of part 5. The module `app` with the launch template and the Auto Scaling group goes away, and the module `service` takes its place. The examples are in the course repo. First move the alarm from assignment 5 into `modules/service`, because that's where the load balancer and the target group are created now. Only then delete the old module:

```bash
cd ~/coe && git pull
cd ~/coe-abc/tofu
cp -r ~/coe/examples/tofu/modules/service ~/coe/examples/tofu/modules/functions modules/
mv modules/app/alarm.tf modules/service/
rm -r modules/app
```

If your alarm lives in another file, move that one instead. The alarm now needs the variable `email` in the module `service`, as assignment 6 describes. The module `functions` follows in [chapter 6.3](../lambda/). You tore the stack down at the end of part 5, so none of these resources exist and you don't need any `moved` blocks.

In the root module, set the tag `part` to `"6"`, add the variable `image_tag` with the default `"1.0.0"` and replace the call of the module `app`:

```hcl
module "service" {
  source            = "./modules/service"
  code              = var.code
  vpc_id            = module.network.vpc_id
  public_subnet_ids = module.network.public_subnet_ids
  alb_group_id      = module.network.alb_group_id
  web_group_id      = module.network.web_group_id
  image_tag         = var.image_tag
  db_host           = module.data.db_host
  db_secret_arn     = module.data.db_secret_arn
  bucket            = module.data.bucket
  events_table      = module.data.events_table
  lang              = var.lang
}
```

The output `url` now takes `module.service.dns_name`. You can keep or drop the `moved` block for the table from part 5, since the table has long been in the module `data`.

### Load balancer and target group

::code{file="examples/tofu/modules/service/main.tf" lines="1-56"}

The module reads the region, `LabRole` and your repository. The load balancer and the listener are the same as in part 5, but the target group has the type `ip`. A Fargate task isn't an instance. Its container gets a network interface of its own with its own private address in the subnet, a kind of networking called `awsvpc`. The load balancer sends requests straight to that address on port 8080, because the portal runs without root and may not open port 80. The group `web` therefore needs a rule for port 8080 from the group `alb`. With `deregistration_delay = 30`, the load balancer waits 30 seconds instead of 300 for running requests when a task leaves, so new versions go through faster.

### The task definition

::code{file="examples/tofu/modules/service/main.tf" lines="58-106"}

`cpu = 256` stands for 0.25 vCPU and `memory = 512` for 512 MB. Fargate allows only certain pairs. With 0.25 vCPU, you can pick 0.5, 1 or 2 GB. The architecture `X86_64` matches the image built in CloudShell. ARM would cost less, but it needs an ARM image.

The environment variables are the settings from part 3. ECS now sets them when it starts the container, instead of the user data. They are sorted by name, because ECS returns them in that order and OpenTofu compares them in that order. The driver `awslogs` sends everything the portal prints to the log group `/ecs/coe-abc-portal`, which keeps the entries for seven days.

### The service

::code{file="examples/tofu/modules/service/main.tf" lines="108-139"}

The service keeps two tasks running and registers each of them in the target group. `health_check_grace_period_seconds` gives a new task 60 seconds before the health checks of the load balancer count. The tasks start in the public subnets and get a public address, which they use to pull the image from ECR and to reach S3, DynamoDB and Secrets Manager. In private subnets, they would need a NAT gateway or VPC endpoints for that, and both cost money by the hour. Still, nobody can reach the container from outside, because the group `web` allows port 8080 only from the group `alb`.

![At the top, members open the portal over HTTP on port 80. In the VPC coe-abc-vpc, the load balancer coe-abc-alb takes the requests. Its listener forwards them to the target group coe-abc-portal of type ip, which addresses port 8080 of the tasks. Below are the zones us-east-1a on the left and us-east-1b on the right. Each public subnet runs a task of the portal with 0.25 vCPU and 0.5 GB. It has a network interface of its own in the group web with a private and a public address. The load balancer asks both for /healthz on port 8080. Both tasks connect to the database coe-abc-db in the private subnet of us-east-1a. On the right, outside the VPC, are the services the tasks use with LabRole, namely ECR for the image, CloudWatch Logs for the output of the portal, and S3, DynamoDB and Secrets Manager for files, events and password. A band at the bottom names the service coe-abc-portal in the cluster coe-abc, which keeps two tasks running and starts new versions one after the other. Notice that tasks now stand where the instances of part 5 stood.](../../../../assets/figures/en/p6c2-service.svg)

## Building and watching

```bash
cd ~/coe-abc/tofu
tofu init
tofu apply
```

`tofu init` loads the modules again, and `tofu apply` builds the stack. In the tests, the whole build took ten to just over twelve minutes. As in part 5, the database restored from the snapshot takes most of that time. The service itself was created in one second, because OpenTofu doesn't wait for its tasks. ECS started them one after the other. The portal answered 42 to 48 seconds after `tofu apply` had finished, and after 80 seconds ECS reported a steady state. The footer of the portal and `/status` now show `task` with the beginning of the task ID instead of an instance.

```bash
aws ecs list-tasks --cluster coe-abc --service-name coe-abc-portal
aws ecs describe-services --cluster coe-abc --services coe-abc-portal \
  --query 'services[0].events[0:5].[createdAt,message]' --output text
aws logs tail /ecs/coe-abc-portal --since 10m
```

The service events tell you what ECS is doing, for example `has started 2 tasks` and `has reached a steady state`. If a task doesn't start, the reason is in its `stoppedReason`:

```bash
aws ecs list-tasks --cluster coe-abc --desired-status STOPPED
aws ecs describe-tasks --cluster coe-abc --tasks <ARN> \
  --query 'tasks[0].[stoppedReason,containers[0].reason]'
```

::::exercise[Tasks and targets]
List the private addresses and zones of your tasks with `aws ecs describe-tasks` and compare them with the targets of the target group from `aws elbv2 describe-target-health`. Then stop one task with `aws ecs stop-task --cluster coe-abc --task <ARN>` and watch what the service does.

:::solution
Each target of the target group is the private address of a task with port 8080, one in us-east-1a and one in us-east-1b. In the tests, the stopped task kept answering requests for another 21 to 42 seconds. Then ECS deregistered it from the load balancer, the target switched to `draining`, and the replacement started right after. Two healthy tasks were back after just over one to just over two minutes. The portal answered every request without an error during that time.
:::
::::

## New versions

When you change the task definition, for example an environment variable or the image tag, OpenTofu creates a new revision and hands it to the service. ECS rolls it out without taking the portal down. With `deployment_minimum_healthy_percent = 100`, the two old tasks stay until new ones are healthy, and `deployment_maximum_percent = 200` allows up to four tasks at the same time for that. Once the new tasks are healthy, ECS deregisters the old ones from the load balancer and stops them.

In the test, `lang = "en"` switched the language of the portal. `tofu apply` was done after twelve seconds. The first English answer came 55 seconds after the start, the last German one after 2 minutes 23 seconds. In between, the portal answered in German and English by turns, but never with an error in 334 requests. After three and a half minutes, ECS reported the new version as `COMPLETED`.

### The circuit breaker

If the new version doesn't start, say because its image is missing, ECS would keep trying forever. The **circuit breaker** counts the tasks that fail. Once it reaches a threshold, it stops the rollout and rolls back to the last version that ran completely. The threshold is half the desired number of tasks, at least 3 and at most 200. With two tasks, that's three failures.

In the test, `image_tag = "9.9.9"` pointed to an image that doesn't exist. ECS started one task of the new version at a time, and each one failed after one and a half to two minutes with `CannotPullContainerError`. After the third failure, ECS didn't start another task for several minutes, and `failedTasks` stayed at 2 that whole time. According to the [documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-throttle-logic.html), ECS waits longer and longer between attempts when tasks keep failing to start. In the first run, the version was still `IN_PROGRESS` after 9 minutes. In the second, ECS started a fourth task after a pause of four and a half minutes, and only then did `failedTasks` rise to 3. Even after 14 minutes, the circuit breaker hadn't fired. The old tasks kept running the whole time, so the portal stayed reachable.

So don't wait for the circuit breaker. Set the tag back in `terraform.tfvars` and run `tofu apply` again. OpenTofu creates a new revision, and ECS rolls it out like any other version. If the circuit breaker does fire, OpenTofu knows nothing about the rollback. The state still holds the new revision, and `tofu plan` wants to put the service back on it. In that case, too, you fix the tag and run `tofu apply`.

::::exercise[A version without an image]
Set `image_tag = "9.9.9"` in `terraform.tfvars` and run `tofu apply`. Watch ECS roll out the version for three minutes with `aws ecs describe-services --cluster coe-abc --services coe-abc-portal --query 'services[0].deployments'`. Read the service events with `--query 'services[0].events[0:4]'` too. Go back to `1.0.0` afterwards.

:::solution
`tofu apply` finishes successfully after a few seconds, because it doesn't wait for the tasks. In `deployments`, the new revision shows up as `PRIMARY` with `IN_PROGRESS`, a `runningCount` of 0 and a slowly growing `failedTasks`. The old one stays `ACTIVE`, and its tasks keep running. The events give the reason, `CannotPullContainerError` for the tag `9.9.9`. In the test, the circuit breaker still hadn't fired after 14 minutes. After the switch back to `1.0.0`, ECS reported the new revision as `COMPLETED` after just under four minutes, and `tofu plan` showed no more changes.
:::
::::

## Service autoscaling

This section is a deep dive, you don't need it for the assignment. As in [chapter 4.2](../../scaling/auto-scaling/), a target tracking policy controls the number of tasks, but this time through Application Auto Scaling. You need two resources. `aws_appautoscaling_target` registers the number of tasks as a scalable dimension, with `service_namespace = "ecs"`, a `resource_id` of the form `service/coe-abc/coe-abc-portal` and `scalable_dimension = "ecs:service:DesiredCount"`, plus a minimum and a maximum. `aws_appautoscaling_policy` with `policy_type = "TargetTrackingScaling"` then keeps the metric `ECSServiceAverageCPUUtilization` at a target value.

Now two places decide the number of tasks, the policy and `desired_count` in the code. Without anything else, every `tofu apply` resets the number to two, even in the middle of a load peak. With `lifecycle { ignore_changes = [desired_count] }` on the service, OpenTofu uses the value only for the first build.

In the test with 20 users on `/work?ms=100` and a target value of 50 percent, two tasks answered about 42 requests per second, with a median of 460 milliseconds. After 5 minutes 11 seconds, the policy raised the desired count from 2 to 4. A little over a minute later, four tasks were running, and the third one was already answering requests. In part 4, four instances answered only a minute and a half after the alarm.

::::exercise[Load test on Fargate (deep dive)]
Add the target and the policy to the module `service`, with two to four tasks and a target value of 50 percent. Then start the load generator from [chapter 4.4](../../scaling/tests/) with `python3 ~/coe/apps/portal/load.py http://<DNS>/work?ms=100 --users 20 --minutes 9` and watch the number of tasks.

:::solution
The policy creates two alarms in CloudWatch, `TargetTracking-service/coe-abc/coe-abc-portal-AlarmHigh-…` and `…-AlarmLow-…`. In the test, `AlarmHigh` went off a little over five minutes after the load started. Application Auto Scaling reported `Setting desired count to 4`, which `aws application-autoscaling describe-scaling-activities --service-namespace ecs` shows. Shortly afterwards, the load generator counted three tasks under `copies` instead of two, and a little over a minute after the alarm, four were running. `AlarmHigh` needs three minutes above 50 percent CPU, `AlarmLow` fifteen minutes below 45 percent. So once the load ends, the policy removes the extra tasks after a quarter of an hour at the earliest.
:::
::::
