---
title: The online general assembly (assignment 4)
description: Assignment 4 closes part 4. The portal runs with the restored database in an Auto Scaling group behind a load balancer, an alarm reports unhealthy targets by e-mail, and a load test and a failure test show that it survives an evening with all members.
sidebar:
  label: Assignment 4
  order: 5
---

:::message[Simone Wyss]
"Before we send out the invitation to the general assembly, the board wants to see that the portal survives the evening. Show them what happens when everyone votes at the same time and a server fails in the middle of it."
:::

Assignment 4 closes part 4. You combine the exercises of [chapters 4.1](../load-balancer/) to 4.4 into one whole. You solve the assignment on your own. You may talk with others about errors and ways to a solution.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive.

1. Create the topic first and subscribe your e-mail address to it, so the confirmation e-mail arrives in time. Confirm its link as soon as it is there ([4.3 Notification with SNS](../alarms/#notification-with-sns)).
2. Start restoring the database from the snapshot, since that takes the longest ([4.1 Getting the database back](../load-balancer/#getting-the-database-back)).
3. While RDS restores, read which load balancers exist and how listener, target group and health check work together ([4.1 Load balancing at AWS](../load-balancer/#load-balancing-at-aws), [4.1 Listener, target group and health check](../load-balancer/#listener-target-group-and-health-check)).
4. Create the group `alb` with its rules, then the target group, the load balancer and the listener ([4.1 The groups for the load balancer and the instances](../load-balancer/#the-groups-for-the-load-balancer-and-the-instances), [4.1 Creating the load balancer](../load-balancer/#creating-the-load-balancer)).
5. As soon as the database is available, hand its password back to RDS, which solves the exercise "Database from the snapshot" ([4.1 Getting the database back](../load-balancer/#getting-the-database-back)).
6. Only once the new secret is ready, create the launch template with the settings of the portal. Then read what a load balancer costs ([4.1 The launch template](../load-balancer/#the-launch-template), [4.1 Cost](../load-balancer/#cost)).
7. Read how an Auto Scaling group keeps its instances and when it trusts the health check of the load balancer ([4.2 The Auto Scaling group](../auto-scaling/#the-auto-scaling-group), [4.2 Health checks and grace period](../auto-scaling/#health-checks-and-grace-period)).
8. Create the group with its policy and do the exercise "Group with the portal" ([4.2 Creating the group](../auto-scaling/#creating-the-group), [4.2 Target tracking](../auto-scaling/#target-tracking)).
9. Read what happens to the group, the load balancer and the database at the end of a session ([4.2 In the Learner Lab](../auto-scaling/#in-the-learner-lab)).
10. Read how CloudWatch describes metrics and alarms ([4.3 Metrics in CloudWatch](../alarms/#metrics-in-cloudwatch), [4.3 Alarms](../alarms/#alarms)).
11. Create the alarm for unhealthy targets and do the exercise "Alarm by e-mail" ([4.3 The alarm of the portal](../alarms/#the-alarm-of-the-portal)).
12. Create the table for your tests in `tests.md`. Start the load test and do the exercise "Load test" ([4.4 Planning a test](../tests/#planning-a-test), [4.4 The load test](../tests/#the-load-test)).
13. Once the load test has run as long as the section on the failure test requires, stop the portal on one instance and do the exercise "Failure test". While the tests run, read what they do not show ([4.4 The failure test](../tests/#the-failure-test), [4.4 Limits of the tests](../tests/#limits-of-the-tests)).
14. Run the check `part4` ([Check](#check)).
15. Answer questions 1 and 2 and hand in the assignment ([Questions](#questions), [Hand-in](#hand-in)).
16. After the hand-in, take part 4 down and delete the database with a final snapshot. The VPC, the security groups, the subnet group, the bucket and the table stay for part 5 ([Cost and cleanup](#cost-and-cleanup)).

![At the top, members open the portal over HTTP on port 80. In the VPC coe-abc-vpc, the Application Load Balancer coe-abc-alb in the group alb takes the requests, and its listener forwards them to the target group coe-abc-portal. Below are the zones us-east-1a on the left and us-east-1b on the right. Each public subnet runs an instance with the portal in the group web, which accepts port 80 only from the group alb. The load balancer asks both for /healthz. Both instances connect to the database coe-abc-db in the private subnet of us-east-1a, restored from the snapshot of part 3. The private subnet of us-east-1b stays empty, a copy would exist only with Multi-AZ. A band at the bottom names the Auto Scaling group coe-abc-portal, which launches two to four instances in both public subnets. Notice that the instances in both zones use the same database.](../../../../assets/figures/en/p4c1-load-balancer.svg)

:::assignment
The portal runs fault-tolerant and meets these requirements:

1. The database `coe-abc-db` was restored from the snapshot of part 3 and is available. RDS manages its password in Secrets Manager again.
2. The Application Load Balancer `coe-abc-alb` accepts requests on port 80 in two zones and forwards them to the target group `coe-abc-portal`, which checks `/healthz`. The instances accept port 80 only from the load balancer. The load balancer has the tags `course`, `owner` and `part`.
3. The Auto Scaling group `coe-abc-portal` launches the portal from a launch template that holds the settings of part 3. It keeps at least two and at most four instances in two zones, replaces instances after the health check of the load balancer and grows with target tracking on the CPU. It has the tags.
4. The alarm `coe-abc-unhealthy` reports unhealthy targets to the topic `coe-abc-alerts`, which your confirmed e-mail address subscribes to.
5. A load test made the group grow, and a failure test triggered the alarm and had an instance replaced. The results are in `tests.md`.
:::

## Check

The check `part4` tests all five requirements. It reads the database and its events, the load balancer, listener and target group, the group with its policy and history, the security groups of the instances, the alarm with its history and the subscription. Finally it requests `/status` six times through the load balancer.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part4
```

Every line with `[x]` is met, and a line with `[ ]` says below it what is missing. The history of a group reaches back six weeks, the events of RDS 14 days. If your database is older, the check writes its restore into the report as a note only. It counts the alarm only if a real value triggered it, a test with `set-alarm-state` is not enough. After a new session, create the load balancer and the alarm again before you run the check. The check does not look at the dashboard from the deep dive.

## Questions

Answer these questions in your own words, each in a few sentences. The question marked as a deep dive is optional:

1. On most days, one instance would carry the load of the portal. Why does the assignment still require at least two instances in two zones?
2. What exactly does your alarm measure? Do the members notice anything when it goes off? Which alarm would report what the members actually feel?
3. What happens when the grace period of the group is shorter than the time a new instance needs until the portal answers for the first time? How did you choose your value? (deep dive)

## Hand-in

Your hand-in repo has the folder `part4/` with the user data and the launch template from [chapter 4.1](../load-balancer/). Add the report of the check, your answers in `answers.md` and the table of your tests in `tests.md`. Download the report in CloudShell with "Actions" › "Download file", its path is at the end of the check's output. If AI tools helped you, say what for at the end of `answers.md`. Then set the tag `part4` and push it:

```bash
cd ~/coe-abc
git add part4
git commit -m "Assignment 4"
git tag part4
git push origin main part4
```

If you improve the assignment before your teacher's deadline, set another tag `part4-2`. The newest one counts.

## Cost and cleanup

The assignment stays cheap if you finish it in one session and end the session as in [chapter 4.2](../auto-scaling/). While you work, AWS bills the load balancer, two instances, their public addresses and the running database by the hour. On top of that, the storage of the database and its secret cost money every day, even while the database is stopped. If you forget the load balancer at the end, it keeps costing money every hour, even without a single request.

After the hand-in you take part 4 down. You delete the alarm, the dashboard, the group, the launch template, the load balancer, the target group and the topic. `--force-delete` terminates the instances of the group along with it. You delete the database again with a final snapshot. Because the snapshot from part 3 carries the same name, you delete it first. The new snapshot holds the data of part 4.

```bash
aws cloudwatch delete-alarms --alarm-names coe-abc-unhealthy
aws cloudwatch delete-dashboards --dashboard-names coe-abc-portal
aws autoscaling delete-auto-scaling-group --auto-scaling-group-name coe-abc-portal --force-delete
aws ec2 delete-launch-template --launch-template-name coe-abc-portal
ALB=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 delete-load-balancer --load-balancer-arn $ALB
aws elbv2 wait load-balancers-deleted --load-balancer-arns $ALB
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
until aws elbv2 delete-target-group --target-group-arn $TG; do sleep 10; done
aws sns delete-topic --topic-arn $(aws sns create-topic --name coe-abc-alerts --query TopicArn --output text)
aws rds delete-db-snapshot --db-snapshot-identifier coe-abc-db-final
aws rds wait db-snapshot-deleted --db-snapshot-identifier coe-abc-db-final
aws rds delete-db-instance --db-instance-identifier coe-abc-db --final-db-snapshot-identifier coe-abc-db-final
python3 ~/coe/tools/cleanup.py
```

If you created no dashboard, `delete-dashboards` reports an error or nothing at all, depending on the version of the CLI. The other commands run in either case. Right after the load balancer, the target group still counts as in use for a few seconds, and in the test `delete-target-group` reported the error `ResourceInUse`. So the loop tries again every ten seconds until it works. Run the cleanup script without `--delete`, just to see what still costs money by the hour. The VPC, the security groups, the subnet group, the bucket and the table stay for part 5.
