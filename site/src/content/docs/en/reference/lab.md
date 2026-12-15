---
title: Learner Lab at a glance
description: The rules of the Learner Lab in tables, what keeps running after a session ends, the limits of the services and what the course found in its tests in the lab.
sidebar:
  order: 1
---

This page sums up the rules of your Learner Lab. They come from the lab's Readme as of June 24, 2025, which you open in the lab with "Readme". On top of that, it lists what the course found out in its own tests in the lab in December 2026. [Chapter 0.2](../../start/lab/) explains the basics of sessions, budget and console. AWS Academy can change the rules at any time. If the Readme of your lab says something different, the Readme wins.

## Account and sessions

| Topic | In the Learner Lab |
|---|---|
| Account | Your own AWS account for as long as your class runs. What you create stays between sessions. |
| Session | "Start Lab" begins a four-hour session. Another click resets the timer to four hours, and "End Lab" ends the session right away. |
| Credentials | The keys under "AWS Details" are valid until the session ends. In each new session, you write them into the profile `coe` again with `coe-creds.py`. |
| Budget | A budget for the whole class. The display in the lab is usually updated only every eight to twelve hours. |
| Budget exceeded | AWS Academy deactivates the account, and everything in it is lost. Your teacher can enroll you in a second class once, but you aren't entitled to it. |
| Reset | Deletes everything in the account. Money already spent stays spent. |
| Regions | Only us-east-1 and us-west-2. The course works in us-east-1, and idea D also uses us-west-2. |
| Permissions | You work with the role `voclabs`. You can't create your own users, groups or roles, only service-linked roles that a service needs for itself. |
| Role for services | The role `LabRole` and the instance profile `LabInstanceProfile` already exist. Instances, functions, tasks and other services work with them. |

## After a session ends

At the end of a session, the lab stops only your EC2 instances. In the course's test on December 13, 2026, it only looked for EC2 and SageMaker instances. Everything else keeps running and keeps costing money.

| Resource | After a session ends |
|---|---|
| EC2 instance | The lab stops it and removes any stop protection. At the start of your next session, it starts the instance again, even one you stopped yourself. Without an Elastic IP, the instance then gets a new public address. |
| Instance in an Auto Scaling group | The group considers the stopped instance unhealthy and immediately launches a new one, which runs until the end of your next session. [Chapter 4.2](../../scaling/auto-scaling/#in-the-learner-lab) shows how to pause a group. |
| RDS database | Keeps running. AWS starts a stopped database again on its own after seven days. |
| Fargate task | Keeps running until you stop it or delete its service. |
| NAT gateway, load balancer, interface endpoint, Elastic IP | Keep running and cost money every hour. |
| Site-to-Site VPN connection | Keeps running and costs money every hour. |
| Data in S3, DynamoDB, ECR and Secrets Manager | Stays and costs money by the amount. |

[Chapter 0.4](../../start/tags/) shows how to find forgotten resources.

## Limits of the services

The lab allows only the services listed in the Readme, each with its own limits. If you exceed a limit, AWS may deactivate the account immediately and delete everything in it. These rules apply to the services of the course.

| Service | Rule in the Learner Lab | Chapter |
|---|---|---|
| EC2 | Sizes nano to large, On-Demand only. Each region runs at most nine instances with 32 vCPUs in total, and the lab terminates any more right away. At 20 instances running at the same time, it deactivates the account and deletes everything in it. No images from the AWS Marketplace and no EC2 Fleet. The key pair `vockey` exists only in us-east-1. | [2.3](../../network/ec2/) |
| EBS | Volumes up to 100 GB of type gp2, gp3, sc1 or standard, without Provisioned IOPS. | [2.3](../../network/ec2/) |
| RDS | Classes nano to medium, On-Demand only. gp2 storage up to 100 GB, without Provisioned IOPS and without Enhanced Monitoring. | [3.2](../../storage/rds/#in-the-learner-lab) |
| Auto Scaling | Sizes nano to large. The EC2 limits also count for the instances of a group. | [4.2](../../scaling/auto-scaling/) |
| ECR | `LabRole` can only read images. You can push them yourself. | [6.1](../../containers/ecr/) |
| ECS and Fargate | A task definition needs `LabRole` as the task role and the task execution role. | [6.2](../../containers/fargate/#labrole-as-the-role-of-the-tasks) |
| Lambda | At most ten execution environments run at the same time. | [6.3](../../containers/lambda/) |
| CloudTrail | A trail is allowed, but not sending it to CloudWatch Logs. | [7.1](../../operations/logs/) |
| Route 53 | You can't register domains. | |
| S3 Glacier | You can't create a vault lock. | |

## Findings from the course's tests

In its tests in December 2026, the course ran into more limits that the Readme doesn't mention. Each chapter shows a way that works in the lab.

| Plan | In the Learner Lab | Chapter |
|---|---|---|
| Bucket with the OpenTofu resource `aws_s3_bucket` | Fails, because the lab doesn't allow reading the Object Lock setting. You create buckets with the CLI and read them with a data source. | [5.1](../../iac/opentofu/#limits-of-the-learner-lab) |
| Instance refresh of an Auto Scaling group | Not allowed. You replace the instances by hand. | [4.2](../../scaling/auto-scaling/) |
| Searching resources in the Tag Editor or Resource Explorer | Not allowed. The Resource Groups Tagging API works. | [0.4](../../start/tags/#finding-resources-by-tag) |
| Splitting costs by tags | Cost allocation tags need the management account of the organization, which a lab account can't reach. | [7.4](../../operations/costs/#tags-for-cost-allocation) |
| Trusted Advisor checks | The console shows no check, and the lab denies the API too. | [7.4](../../operations/costs/#budget-and-trusted-advisor) |
| Read replica of a database | Not allowed in us-west-2. In us-east-1, RDS creates no read replica as long as RDS manages the password in Secrets Manager itself. | [Idea A](../../project/idea-a/#notes-on-the-learner-lab) |
| Simulating a zone outage with zonal shift or the Fault Injection Service | Both not allowed. A network ACL without rules simulates the outage. | [Idea A](../../project/idea-a/#outage-of-a-zone) |
| AWS WAF web ACL on a load balancer | Can't be associated. | |
| AWS Backup with copies to the second region | Works with `LabRole`, restores included. | [Idea D](../../project/idea-d/#notes-on-the-learner-lab) |
| Fargate tasks at the end of a session | Keep running. End every session with `tofu destroy`. | [6.2](../../containers/fargate/) |
