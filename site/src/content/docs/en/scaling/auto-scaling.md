---
title: Auto Scaling
description: An Auto Scaling group across two zones with minimum, desired and maximum capacity, health checks of the load balancer with a grace period, target tracking on the CPU, scheduled scaling, replacing instances and how to handle sessions in the Learner Lab.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"Two servers are better than one. But who starts a new one at night when one of them fails? And on the evening of the assembly we may need four, while two are enough on all other days."
:::

:::goals
After this chapter you can:

- Create an Auto Scaling group with a launch template across two zones
- Set the minimum, desired and maximum capacity of a group
- Explain the health checks of EC2 and of the load balancer and the grace period
- Let a group grow and shrink with target tracking on the CPU
- Pause a group in the Learner Lab at the end of a session
:::

## The Auto Scaling group

An Auto Scaling group keeps a number of identical instances running. Three numbers steer it. It never goes below the minimum and never above the maximum, and in between it tries to have as many instances as desired (the desired capacity). When an instance is missing, it launches a new one from the launch template. When there is one too many, it terminates one. You set the desired capacity by hand, or a schedule or a policy that follows metrics sets it.

The group spreads its instances evenly over the subnets you give it. With `public1` and `public2`, one instance runs in us-east-1a and one in us-east-1b. If a zone fails, the group launches the replacement in the other one.

![At the top left, the instances of the group deliver their CPU to CloudWatch every minute. From it, the two alarms of the policy, AlarmHigh and AlarmLow, decide. They trigger the policy cpu-50 with target tracking and a target of 50 percent, which sets the desired capacity of the Auto Scaling group. The group in the middle launches instances from the launch template and replaces unhealthy ones, between a minimum of 2 and a maximum of 4. In the middle on the left, the target group asks the instances for /healthz and reports unhealthy instances to the group. At the bottom, the alarm coe-abc-unhealthy counts the unhealthy targets and notifies the SNS topic coe-abc-alerts, which sends you an e-mail. Notice that the group replaces unhealthy instances without the alarm, the alarm only reports that it happened.](../../../../assets/figures/en/p4c2-scaling.svg)

## Health checks and grace period

By default, the group considers an instance healthy as long as EC2 reports it as running. It would miss a portal that crashed. With the health check type `ELB`, the verdict of the target group counts as well. When the load balancer reports an instance as unhealthy, the group terminates it and launches a new one.

In the test, a new instance needed about a minute and a half until the script had installed Python and started the portal. During that time its health checks fail. The health check grace period gives it this time before the group believes the load balancer. In the console it is 300 seconds, with the CLI 0 seconds unless you set it. An instance that no longer runs is replaced at once, even during the grace period.

The default instance warmup is something else. It keeps a new instance out of the metrics until it has finished starting, so the CPU spent on installing does not make the group grow further. AWS suggests 300 seconds as a start.

## Creating the group

The group launches its own instances. If you launched two instances by hand in the deep dive of [chapter 4.1](../load-balancer/), deregister and terminate them first.

```bash
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
IDS=$(aws elbv2 describe-target-health --target-group-arn $TG --query 'TargetHealthDescriptions[].Target.Id' --output text)
aws elbv2 deregister-targets --target-group-arn $TG --targets $(for ID in $IDS; do echo Id=$ID; done)
aws ec2 terminate-instances --instance-ids $IDS --query 'TerminatingInstances[].CurrentState.Name' --output text
```

These commands create the group itself.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
PUBLIC=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*public*" \
  --query 'Subnets[].SubnetId' --output text)
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws autoscaling create-auto-scaling-group --auto-scaling-group-name coe-abc-portal \
  --launch-template 'LaunchTemplateName=coe-abc-portal,Version=$Default' \
  --min-size 2 --max-size 4 --desired-capacity 2 --vpc-zone-identifier "$(echo $PUBLIC | tr ' ' ',')" \
  --target-group-arns $TG --health-check-type ELB --health-check-grace-period 300 --default-instance-warmup 300 \
  --tags Key=course,Value=coe,PropagateAtLaunch=false Key=owner,Value=abc,PropagateAtLaunch=false \
  Key=part,Value=4,PropagateAtLaunch=false
aws autoscaling enable-metrics-collection --auto-scaling-group-name coe-abc-portal --granularity 1Minute
```

`$Default` stands in single quotes because it is no shell variable but means the default version of the template. The tags of the group apply to the group only, its instances get their tags from the template. `enable-metrics-collection` makes the group report every minute how many instances it has and wants. These metrics are free. You read the state of the group like this:

```bash
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names coe-abc-portal \
  --query 'AutoScalingGroups[0].Instances[].[InstanceId, AvailabilityZone, LifecycleState, HealthStatus]' --output table
```

In the test, both instances were healthy targets after about a minute and a half. The history of the group says what it does and why:

```bash
aws autoscaling describe-scaling-activities --auto-scaling-group-name coe-abc-portal --max-items 5 \
  --query 'Activities[].[StartTime, StatusCode, Description]' --output table
```

## Target tracking

A target tracking policy keeps a metric close to a target. For the portal, the metric is the average CPU of all instances in the group, and the target is 50 %. When the CPU is above it, the policy grows the group in proportion, and when it stays below for a long time, the policy shrinks the group.

```text
desired instances = round up(current instances × current CPU / target)
```

Two instances at 100 % CPU and a target of 50 % give four instances. It never becomes more than the maximum.

```bash
aws autoscaling put-scaling-policy --auto-scaling-group-name coe-abc-portal --policy-name cpu-50 \
  --policy-type TargetTrackingScaling \
  --target-tracking-configuration 'PredefinedMetricSpecification={PredefinedMetricType=ASGAverageCPUUtilization},TargetValue=50'
```

For the policy, AWS creates two alarms in CloudWatch. `AlarmHigh` goes off when the average CPU stays above 50 % for three minutes, `AlarmLow` when it stays below 45 % for 15 minutes. The policy manages these alarms itself, so you neither change nor delete them. The group grows fast and shrinks carefully, so it does not keep launching and terminating instances under a load that swings. With values five minutes apart it would react much more slowly. That is why the launch template turns on detailed monitoring, as AWS recommends for target tracking on the CPU.

Other policies count, for example, the requests per target at the load balancer (`ALBRequestCountPerTarget`) or scale in steps after an alarm of your own. The CPU suits the portal because every page computes something, and the load test in [chapter 4.4](../tests/) does exactly that.

:::cc
In CC, the HorizontalPodAutoscaler set the number of pods with the same formula, see [Autoscaling](https://cc.ndum.ch/en/observability/autoscaling/). The same rule applies here, only one place may decide the number. If you set the desired capacity by hand, the policy overwrites it with its next measurement. That is why OpenTofu will not manage the number of instances in part 5.
:::

## Scheduled scaling

This section is a deep dive, you don't need it for the assignment. The general assembly is a fixed date. Instead of waiting for the load, the group can grow beforehand. A scheduled action sets the minimum, desired or maximum capacity at a given time. Say the assembly starts on May 21, 2027, at 7 p.m. Times in the CLI are in UTC, and in May Switzerland is two hours ahead:

```bash
aws autoscaling put-scheduled-update-group-action --auto-scaling-group-name coe-abc-portal \
  --scheduled-action-name gv-start --start-time 2027-05-21T16:30:00Z --min-size 4 --desired-capacity 4
aws autoscaling put-scheduled-update-group-action --auto-scaling-group-name coe-abc-portal \
  --scheduled-action-name gv-end --start-time 2027-05-21T21:00:00Z --min-size 2 --desired-capacity 2
aws autoscaling describe-scheduled-actions --auto-scaling-group-name coe-abc-portal \
  --query 'ScheduledUpdateGroupActions[].[ScheduledActionName, StartTime, MinSize, DesiredCapacity]' --output table
```

For a date that repeats, the action takes a cron expression with five fields, such as `--recurrence "0 7 * * 1-5" --time-zone Europe/Zurich` for every working day at 7 a.m. Swiss time. For this chapter you delete both actions again with `aws autoscaling delete-scheduled-action --auto-scaling-group-name coe-abc-portal --scheduled-action-name gv-start` and the same command for `gv-end`.

## Replacing instances

This section is a deep dive, you don't need it for the assignment. The group always launches new instances from the version of the template that applies at that moment. It does not change running instances. A new version of the template, a new image of Amazon Linux or a new version of the portal, which the script downloads at startup, therefore needs new instances. AWS replaces them with an instance refresh, which the Learner Lab does not allow. You get the same result by hand. The termination policy `OldestInstance` makes the group terminate its oldest instances when it shrinks. Then you raise the minimum and the desired capacity to 4. Once four targets are healthy, you lower both back to 2:

```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --termination-policies OldestInstance
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 4 --desired-capacity 4
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 describe-target-health --target-group-arn $TG   --query 'TargetHealthDescriptions[].[Target.Id, TargetHealth.State]' --output text
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 2 --desired-capacity 2
```

The minimum of 4 keeps the policy from shrinking the group again right away while the CPU is low. Before the group terminates the old instances, it deregisters them from the load balancer, and open requests get 30 more seconds to finish. In the test, four targets were healthy after just under two minutes, and after just under two more minutes only the two new instances were running. Two users on the start page saw not a single error during the replacement.

## In the Learner Lab

The Learner Lab allows at most nine instances running at the same time in a region and terminates any beyond that at once. With 20 or more running instances, AWS Academy deactivates the account and deletes all its resources. A group that keeps launching new instances because of an error must never reach that limit, which is why its maximum stays at 4.

When a session ends, the lab stops the running instances. The group considers a stopped instance unhealthy and replaces it with a new one, which then runs until the end of the next session. In the test, the group took a stopped instance out of service after a little over 20 seconds, and its replacement was healthy after just under two minutes. The load balancer and the database keep running anyway, and in the test the database ran through the whole night after the session had ended. If you finish the assignment in one session, you take everything down as in assignment 4 afterwards. If it stays open, end every session like this:

```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 0 --desired-capacity 0
ALB=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 delete-load-balancer --load-balancer-arn $ALB
aws rds stop-db-instance --db-instance-identifier coe-abc-db --query DBInstance.DBInstanceStatus --output text
```

The launch template, the target group and the group cost nothing and stay. At the start of the next session, you start the database, create the load balancer and its listener again and give the group two instances:

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
PUBLIC=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*public*" \
  --query 'Subnets[].SubnetId' --output text)
ALB_GROUP=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=alb \
  --query 'SecurityGroups[0].GroupId' --output text)
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws rds start-db-instance --db-instance-identifier coe-abc-db --query DBInstance.DBInstanceStatus --output text
ALB=$(aws elbv2 create-load-balancer --name coe-abc-alb --subnets $PUBLIC --security-groups $ALB_GROUP \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 create-listener --load-balancer-arn $ALB --protocol HTTP --port 80 \
  --default-actions Type=forward,TargetGroupArn=$TG
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 2 --desired-capacity 2
```

In the test, the portal answered through the new load balancer a little over two and a half minutes after these commands. A stopped database took about three and a half minutes to start in part 3, and until then the portal reports `degraded`. If the database is still running, `start-db-instance` reports the error `InvalidDBInstanceState`, and the other commands run anyway.

The new load balancer has a new DNS name. Once you have created the alarm in [chapter 4.3](../alarms/), you put it again with the same command afterwards, because it recognizes the load balancer by its ID. The same goes for the dashboard if you created it in the deep dive. Part 5 does all these steps with a single command.

::::exercise[Group with the portal]
Create the group with the policy. Which zones do its instances run in? Open the portal through the load balancer until you have seen both instances. What does the history of the group say? Which alarms did AWS create for the policy?

:::solution
The group launches one instance each in us-east-1a and us-east-1b, and after about a minute and a half both are healthy targets. The footer of the portal names one instance or the other with its zone. The history shows two entries `Launching a new EC2 instance`, with the cause that the desired capacity rose from 0 to 2. `aws cloudwatch describe-alarms --alarm-name-prefix TargetTracking-coe-abc-portal --query 'MetricAlarms[].AlarmName'` shows one alarm with `AlarmHigh` and one with `AlarmLow` in its name.
:::
::::

::::exercise[End of the session (deep dive)]
End the session as described above and start it again. Why is it not enough to let the lab stop the instances of the group? What does a forgotten load balancer cost in a week?

:::solution
The group considers stopped instances unhealthy and launches new ones, which keep running after the session has ended until the lab stops them again at the end of the next session. With the minimum and the desired capacity at 0, it launches none. A forgotten load balancer with its two public addresses costs money for each of the 168 hours of a week, even without a single request. You work out the amount with the current hourly prices, for example in the Pricing Calculator. Two forgotten instances with their addresses would be billed for the same hours on top of that.
:::
::::
