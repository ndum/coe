---
title: Competence grid for part 4
description: What you can do after part 4 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 6
---

Use this grid to judge whether you run applications on AWS in a scalable and fault-tolerant way. Read each row and solve the task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. In the framework curriculum, part 4 mainly serves the competences B7.1 (assessing the ICT architecture), B13.4 (requirements of service management) and B14.4 (operational risks).

| I can … | Task | Look it up |
|---|---|---|
| restore a database from a snapshot | Name the two steps after which the portal can use the restored database again. | [Load balancers](../load-balancer/#getting-the-database-back) |
| choose the right load balancer | Justify which type you choose for a game server with UDP and which for a website. | [Load balancers](../load-balancer/#load-balancing-at-aws) |
| define a health check | Explain why the health check asks for `/healthz` and not for `/status`. | [Load balancers](../load-balancer/#listener-target-group-and-health-check) |
| make instances reachable only through the load balancer | Describe the rules of the groups `alb` and `web`. | [Load balancers](../load-balancer/#the-groups-for-the-load-balancer-and-the-instances) |
| launch identical instances from a template | Name four settings of a launch template and explain how the settings of the portal get into it. | [Load balancers](../load-balancer/#the-launch-template) |
| create an Auto Scaling group | Explain minimum, desired and maximum capacity using the group of the portal. | [Auto Scaling](../auto-scaling/#the-auto-scaling-group) |
| set health checks and the grace period | Explain what happens to a new instance when the grace period is 0 seconds. | [Auto Scaling](../auto-scaling/#health-checks-and-grace-period) |
| scale a group with the load | Work out how many instances target tracking wants with three instances at 80 % CPU and a target of 50 %. | [Auto Scaling](../auto-scaling/#target-tracking) |
| pause a group safely in the Learner Lab | Describe what happens at the end of a session to a group that you do not set to 0. | [Auto Scaling](../auto-scaling/#in-the-learner-lab) |
| describe a metric precisely | Name the namespace, metric, dimensions and statistic of the alarm for unhealthy targets. | [Alarms](../alarms/#metrics-in-cloudwatch) |
| create an alarm with a notification | Explain why a new e-mail subscription does not deliver alarms yet. | [Alarms](../alarms/#notification-with-sns) |
| tell causes and symptoms apart | Name a metric that shows what the members notice. | [Alarms](../alarms/#the-alarm-of-the-portal) |
| run a load and failure test | Describe your expectation, your measurement and your result for the failure of an instance. | [Load and failure tests](../tests/#the-failure-test) |
| spot single points of failure | Name the part of the portal that the group does not replace when it fails. Which measure helps against it? | [Load and failure tests](../tests/#limits-of-the-tests) |

In part 5, everything you have built with the console and the CLI so far turns into code with OpenTofu and comes back with a single command.
