---
title: Alarms
description: Metrics in CloudWatch with namespace, dimensions, statistic and period, alarms and their states, notifications by e-mail through an SNS topic, an alarm for unhealthy targets and a dashboard for the tests.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"If something gets stuck on the evening of the assembly, I want to hear it from you and not from the members. And I would like to see how the portal is doing without having to call anyone."
:::

:::goals
After this chapter you can:

- Describe a metric in CloudWatch with namespace, dimensions, statistic and period
- Create an alarm with a threshold, periods and a choice for missing data
- Set up a notification by e-mail through an SNS topic
- Build a dashboard with the most important metrics of the portal
- Tell causes and symptoms apart in alarms
:::

## Metrics in CloudWatch

The services of AWS deliver their measurements to CloudWatch as metrics. A metric has a namespace such as `AWS/EC2` or `AWS/ApplicationELB`, a name such as `CPUUtilization`, and dimensions that say where the value comes from. The same metric `CPUUtilization` exists per instance with the dimension `InstanceId` and for a whole group with `AutoScalingGroupName`. When you read it, you choose a period such as 60 seconds and a statistic such as average, minimum, maximum, sum or a percentile like p95.

These metrics matter most for the portal:

| Namespace | Metric | Dimensions | Tells |
|---|---|---|---|
| `AWS/EC2` | `CPUUtilization` | `AutoScalingGroupName` | how hard the instances compute |
| `AWS/ApplicationELB` | `RequestCount` | `LoadBalancer` | how many requests arrive |
| `AWS/ApplicationELB` | `TargetResponseTime` | `LoadBalancer` | how long the instances take to answer |
| `AWS/ApplicationELB` | `HTTPCode_ELB_5XX_Count` | `LoadBalancer` | how often the load balancer itself returns an error |
| `AWS/ApplicationELB` | `HealthyHostCount`, `UnHealthyHostCount` | `LoadBalancer`, `TargetGroup` | how many targets are healthy or unhealthy |
| `AWS/AutoScaling` | `GroupInServiceInstances` | `AutoScalingGroupName` | how many instances the group has in service |

Without extra charge, EC2 delivers a value every five minutes, with detailed monitoring every minute. The load balancer delivers every minute. With the CLI you read the values of a metric like this:

```bash
aws cloudwatch get-metric-statistics --namespace AWS/EC2 --metric-name CPUUtilization \
  --dimensions Name=AutoScalingGroupName,Value=coe-abc-portal --statistics Average --period 60 \
  --start-time $(date -u -d '-15 minutes' +%Y-%m-%dT%H:%M:%SZ) --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
  --query 'sort_by(Datapoints, &Timestamp)[].[Timestamp, Average]' --output text
```

On macOS, `date` does not know the option `-d`. There you write `-v-15M` for the time 15 minutes ago.

## Alarms

An alarm watches a metric and compares it with a threshold. It knows three states, `OK`, `ALARM` and `INSUFFICIENT_DATA` for missing values. The period and the number of periods decide how fast it switches. An alarm with a period of 60 seconds that needs three out of three periods above the threshold speaks up after three minutes and ignores a short spike. When values are missing, for example because the load balancer does not exist at the moment, `--treat-missing-data` decides whether that counts as good, bad or unknown.

When an alarm changes its state, it triggers actions. That can be a policy of an Auto Scaling group, as with the alarms of target tracking, an action for an instance, or a message to a topic of Simple Notification Service (SNS).

## Notification with SNS

An SNS topic delivers every message to all of its subscribers, for example to e-mail addresses, SQS queues or Lambda functions. An e-mail subscription only counts once the recipient has confirmed the link in the e-mail from AWS. Until then it shows `PendingConfirmation`.

```bash
TOPIC=$(aws sns create-topic --name coe-abc-alerts \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 --query TopicArn --output text)
aws sns subscribe --topic-arn $TOPIC --protocol email --notification-endpoint first.last@example.org
```

Use your own address and confirm the link in the e-mail. Every e-mail from SNS also contains a link to unsubscribe. If you click it, the subscription ends and you have to create it again. This list shows whether the confirmation arrived:

```bash
aws sns list-subscriptions-by-topic --topic-arn $TOPIC --query 'Subscriptions[].[Protocol, Endpoint, SubscriptionArn]' --output text
```

## The alarm of the portal

The alarm speaks up when a target of the load balancer is unhealthy. It names the load balancer and the target group by the end of their ARNs. AWS recommends the statistic Minimum for this metric, because every node of the load balancer checks its targets on its own. The minimum is 1 only when all nodes consider the target unhealthy.

```bash
ALB=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
TOPIC=$(aws sns create-topic --name coe-abc-alerts --query TopicArn --output text)
aws cloudwatch put-metric-alarm --alarm-name coe-abc-unhealthy \
  --alarm-description "A target of coe-abc-alb fails its health check" \
  --namespace AWS/ApplicationELB --metric-name UnHealthyHostCount \
  --dimensions Name=TargetGroup,Value=${TG##*:} Name=LoadBalancer,Value=${ALB#*:loadbalancer/} \
  --statistic Minimum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching \
  --alarm-actions $TOPIC --ok-actions $TOPIC --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4
```

For an existing topic, `create-topic` returns its ARN, so the block also works in a new session. `${TG##*:}` cuts everything up to the last colon from the ARN of the target group, and `${ALB#*:loadbalancer/}` everything up to `loadbalancer/`. Missing values count as good, so the alarm stays quiet after the end of a session without a load balancer. Because it also sends an e-mail on `OK`, you learn when the outage is over.

In the test, CloudWatch evaluated the values of a minute two to three minutes after that minute ended. So the alarm reported an unhealthy target only after three and a half minutes. It also went off every time the group started new instances behind the running load balancer, for example when it grew, because a new target counts as unhealthy until its portal runs. At the start of a session it stayed quiet, because the new load balancer became active only when the portal was already running. For new instances, the value stayed at 1 or 2 for one minute, for the failure in [chapter 4.4](../tests/) it stayed at 1 for two minutes. With `--evaluation-periods 2`, the alarm would have reported only the failure in the test, one minute later. Whether a failure hits one minute or two depends on when it begins, though, so an alarm over two periods can miss it. This chapter stays with one period and accepts the extra e-mails.

You can check that the e-mail arrives without breaking anything. `set-alarm-state` sets the state by hand until the next evaluation:

```bash
aws cloudwatch set-alarm-state --alarm-name coe-abc-unhealthy --state-value ALARM --state-reason "Test of the notification"
```

In the test, the alarm switched a few seconds after the command, and SNS passed the message on in the same second. With the next evaluation, the alarm returned to `OK` and sent a second e-mail. In the tests, this took between twelve seconds and two and a half minutes. If the alarm is already in `ALARM`, for example right after new instances started, the command changes nothing and no e-mail goes out. Wait until it shows `OK` again. AWS charges a monthly fee for every alarm.

:::cc
In CC you sorted alerts into symptoms and causes, see [Symptoms and causes](https://cc.ndum.ch/en/observability/slo/#symptoms-and-causes). An unhealthy target is a cause. As long as another target is healthy, the members notice nothing. A symptom would be errors that the load balancer itself returns, or response times that rise.
:::

## A dashboard

This section is a deep dive, you don't need it for the assignment. A dashboard shows several metrics on one page of the CloudWatch console. For the tests in [chapter 4.4](../tests/) you create one with four widgets, for requests, response time, CPU and the number of instances and targets:

```bash
LB=${ALB#*:loadbalancer/}
cat > dashboard.json <<EOF
{"widgets": [
  {"type": "metric", "x": 0, "y": 0, "width": 12, "height": 6, "properties": {"title": "Requests per minute",
    "region": "us-east-1", "stat": "Sum", "period": 60,
    "metrics": [["AWS/ApplicationELB", "RequestCount", "LoadBalancer", "$LB"]]}},
  {"type": "metric", "x": 12, "y": 0, "width": 12, "height": 6, "properties": {"title": "Response time p95 in seconds",
    "region": "us-east-1", "stat": "p95", "period": 60,
    "metrics": [["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", "$LB"]]}},
  {"type": "metric", "x": 0, "y": 6, "width": 12, "height": 6, "properties": {"title": "CPU of the group in percent",
    "region": "us-east-1", "stat": "Average", "period": 60,
    "metrics": [["AWS/EC2", "CPUUtilization", "AutoScalingGroupName", "coe-abc-portal"]]}},
  {"type": "metric", "x": 12, "y": 6, "width": 12, "height": 6, "properties": {"title": "Instances and targets",
    "region": "us-east-1", "stat": "Minimum", "period": 60,
    "metrics": [["AWS/AutoScaling", "GroupInServiceInstances", "AutoScalingGroupName", "coe-abc-portal"],
                ["AWS/ApplicationELB", "HealthyHostCount", "TargetGroup", "${TG##*:}", "LoadBalancer", "$LB"],
                [".", "UnHealthyHostCount", ".", ".", ".", "."]]}}
]}
EOF
aws cloudwatch put-dashboard --dashboard-name coe-abc-portal --dashboard-body file://dashboard.json
```

A dot in a row of metrics takes the value above it. In the console you find the dashboard under CloudWatch › "Dashboards". The free tier of CloudWatch includes only a few dashboards, and AWS charges a monthly fee for every further one.

::::exercise[Alarm by e-mail]
Create the topic, subscribe your address and confirm the link. Create the alarm and test the notification with `set-alarm-state`. How many e-mails do you get, and why? What does `aws cloudwatch describe-alarm-history --alarm-name coe-abc-unhealthy --history-item-type StateUpdate --query 'AlarmHistoryItems[].HistorySummary'` show?

:::solution
You get two e-mails, one for the change to `ALARM` and one for the return to `OK`, because the alarm notifies the topic in both states. The return comes with the next evaluation, because no target is unhealthy. The history shows `Alarm updated from OK to ALARM` and `Alarm updated from ALARM to OK`, and before that the change from `INSUFFICIENT_DATA` to `OK` after you created it. The reason "Test of the notification" appears in the details of the entry. This test does not count for the assignment, where a real value has to trigger the alarm.
:::
::::

::::exercise[Dashboard (deep dive)]
Create the dashboard and open it in the console. Which widgets already show values, and which do not? Open the portal a few times through the load balancer and reload the dashboard after a minute.

:::solution
CPU and instances already show values, because the instances run and the group reports its metrics. Requests and response time stay empty until requests pass through the load balancer, because the load balancer reports these metrics only when there is something to count. Health checks do not count as requests. After a few requests, both widgets show values with the next minute.
:::
::::
