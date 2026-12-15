---
title: Load and failure tests
description: Plan a test with an expectation and measurements, let the group grow with the course's load generator, recreate the failure of an instance, watch the alarm and the replacement, and record what the tests do not show.
sidebar:
  order: 4
---

:::message[Simone Wyss]
"The board will believe that the portal survives the evening only once we have tried it. Rehearse the assembly before it takes place. And feel free to switch off a server while you are at it."
:::

:::goals
After this chapter you can:

- Plan a test with an expectation, a measurement and a point to stop
- Let a group grow with a load generator and measure the times
- Recreate the failure of an instance and watch the alarm and the replacement
- Record the results of a test
- Name the failures that the tests do not cover
:::

## Planning a test

A test answers a question. Before you start, you write down what you expect, how you measure it and when you stop. For the load test, the question is whether the group grows before the answers get too slow. You expect it to grow from two to four instances within a few minutes and the response time to drop afterwards. You take the times with the clock and read the number of instances and the response time. You would stop if errors pile up and the group does not grow.

Record every result with the time of day. For the assignment, a table in `tests.md` in your folder `part4` is enough:

| Test | Expected | Measured |
|---|---|---|
| Load test, time to the first new instance | a few minutes | |
| Load test, instances at the end | 4 | |
| Load test, response time p95 before and after growing | drops | |
| Failure, time until the target is unhealthy | about 20 seconds | |
| Failure, time until the e-mail | a few minutes | |
| Failure, time until the replacement is healthy | a few minutes | |
| Failure, failed requests | few | |

## The load test

The load generator `load.py` from the course repo needs nothing but Python. It sends requests from several users as fast as the portal answers. Every ten seconds it prints how many requests succeeded, how long they took and which instances answered. It runs best in CloudShell, which sits in the same region as the portal. The page `/work?ms=100` makes a CPU compute for 100 milliseconds per request, so the load shows in the CPU.

```bash
cd ~/coe && git pull
DNS=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].DNSName' --output text)
python3 ~/coe/apps/portal/load.py "http://$DNS/work?ms=100" --users 20 --minutes 12
```

While the test runs, you watch the group in a second CloudShell tab:

```bash
while true; do
  aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names coe-abc-portal \
    --query 'AutoScalingGroups[0].[DesiredCapacity, length(Instances[?LifecycleState==`InService`])]' --output text
  sleep 15
done
```

The loop prints the desired capacity and the number of instances in service every 15 seconds, and `Ctrl+C` ends it. If you created the dashboard in the deep dive of [chapter 4.3](../alarms/), it also shows you the requests and the response time in the console.

In the test on December 9, 2026, the load generator ran in us-east-1. Two instances answered about 110 requests per second, with a median (p50) of a little over 170 milliseconds and a p95 between 250 and 290 milliseconds, and their CPU was close to 100 %. After a little over four and a half minutes, `AlarmHigh` went off and the group raised its desired capacity from 2 to 4. After six minutes, four instances were answering. Now about 146 requests per second got through, the median dropped to 128 milliseconds and p95 to about 195. There were no errors. The CPU still stayed above 90 %, because each user sends the next request as soon as the last one returns. The policy would have asked for more instances, but the maximum of the group is 4.

The test also works from your laptop, but then it mostly measures the way across the Atlantic. From Switzerland, the 20 users sent only about 64 requests per second in the test. The group grew there as well, yet the median only dropped from 305 to 290 milliseconds.

## The group shrinks

This section is a deep dive, you don't need it for the assignment. After the test, the group waits until the CPU has stayed below the target long enough and then shrinks back to two instances. In the test, that took a little over 18 minutes, and the group gave back one instance at a time. The loop from the load test shows you when its desired capacity drops.

## The failure test

Start the failure test no earlier than about ten minutes after the load test began. By then the group has grown and its new instances are healthy, which took five to six minutes in the tests. In the middle of the growth, a failure would be hard to tell from the start of the new instances, because new instances also count as unhealthy until their portal runs. If the load test is still running, start the failure test in another tab.

For the failure, you stop the portal on one instance. The instance keeps running but no longer answers requests, as after a crash of the portal. So you can see whether members notice anything, two users keep loading the start page in the meantime:

```bash
DNS=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].DNSName' --output text)
python3 ~/coe/apps/portal/load.py "http://$DNS/" --users 2 --minutes 10 &
ID=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names coe-abc-portal \
  --query 'AutoScalingGroups[0].Instances[0].InstanceId' --output text)
aws ssm send-command --instance-ids $ID --document-name AWS-RunShellScript \
  --parameters 'commands=["systemctl stop portal"]' --query Command.Status --output text
date +%H:%M:%S
```

`send-command` runs the command as root on the instance through the Session Manager agent, as you would with `sudo` in a shell. The `&` keeps the load generator running in the background, and its lines appear between your commands. You follow the instance through the state of its target, the alarm and the history of the group:

```bash
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 describe-target-health --target-group-arn $TG \
  --query 'TargetHealthDescriptions[].[Target.Id, TargetHealth.State]' --output text
aws cloudwatch describe-alarms --alarm-names coe-abc-unhealthy --query 'MetricAlarms[0].StateValue' --output text
aws autoscaling describe-scaling-activities --auto-scaling-group-name coe-abc-portal \
  --query 'Activities[:2].[StartTime, Description, Cause]' --output text
```

In the test on December 9, 2026, the number of healthy targets dropped after a little over 20 seconds, and after 37 seconds the target counted as unhealthy. Until then, requests went to the instance without a portal and failed, 6.8 percent of all requests in the first minute and none afterwards. After 72 seconds, the group took the instance out of service with the cause "ELB system health check failure" and launched a replacement, which was healthy after 2.6 minutes. The alarm went off only after 3.5 minutes, because CloudWatch evaluated the values of a minute two to three minutes after that minute ended. By then, the replacement was already running. After 5.5 minutes, the alarm returned to `OK`. In the test on December 14, 2026, the target counted as unhealthy after only 17 seconds. The alarm went off after 2.6 minutes, eleven seconds before the replacement was healthy. Of 4,373 requests, 16 failed, all in the first 25 seconds. So the notification goes out at about the time the group repairs the damage. The alarm had gone off once before during the load test, because new instances also count as unhealthy until their portal runs.

If you terminate an instance with `aws ec2 terminate-instances` instead of stopping its portal, the group replaces it just the same. In the test, it noticed after just under two minutes and launched a replacement right away, which was healthy after three and a half minutes. The load balancer does not count a terminated target as unhealthy. The alarm went off anyway, because the replacement counted as unhealthy until its portal ran.

## Limits of the tests

The tests show that the portal carries more load with more instances and survives the failure of an instance. They do not cover other failures. The database runs in a single zone. If it fails, no number of instances helps, and the portal reports `degraded`. Only Multi-AZ from [chapter 3.2](../../storage/rds/) removes this single point of failure. For that, RDS runs a standby in a second zone, which you pay for as well. You cannot trigger the failure of a whole zone in the Learner Lab. The group would then launch all instances in the remaining zone, as long as it has room. Only a second region protects against the failure of the region, as project idea D builds it.

The load is an assumption, too. 20 users who request pages computing for 100 milliseconds without a pause are not 300 members casting their votes. A test only tells you something about the load it creates.

:::cc
In CC you loaded the web shop with `load.py` and watched the HorizontalPodAutoscaler, see [The load test](https://cc.ndum.ch/en/observability/autoscaling/#the-load-test). Pods started in seconds, instances take minutes. That is why scheduled scaling before a known date helps more with EC2 than in Kubernetes.
:::

::::exercise[Load test]
Run the load test and record the times in your table. When does the group launch the first new instance? From when on do more than two instances answer? What happens to the response time?

:::solution
In the tests, the group raised its desired capacity from 2 to 4 after just under four to a little over four and a half minutes and launched both instances at once. `AlarmHigh` needs three minutes with more than 50 % CPU, and CloudWatch knows the value of a minute only after that minute has ended. Four instances answered after five to six minutes, because a new instance needs about a minute and a half to start. With the load generator in us-east-1, the median dropped from a little over 170 to 128 milliseconds, and p95 from between 250 and 290 to about 195 milliseconds. At the same time, the number of requests rose from 110 to 146 per second, because the users send their next request sooner.
:::
::::

::::exercise[Failure test]
Stop the portal on one instance and measure when the target becomes unhealthy, when the e-mail arrives and when the replacement is healthy. How many requests failed? Why does the group replace the instance although it is still running?

:::solution
In the tests, the target counted as unhealthy after 17 to 37 seconds, the replacement was healthy after 2.6 to 2.8 minutes, and the alarm went off after 2.6 to 3.5 minutes. SNS passed the notification on in the same second. Only requests in the first half minute failed, because the load balancer kept sending requests to the instance until its second failed health check. In the first test, that was 6.8 percent of the first minute, in the second 16 of 4,373 requests. The group replaces the running instance because with the health check type `ELB` it also follows the verdict of the target group. EC2 reports the instance as running, the target group reports it as unhealthy, and after the grace period the verdict of the target group counts. Your times will differ a little, depending on when the health checks and the evaluation of the alarm fall.
:::
::::
