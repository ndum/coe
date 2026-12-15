---
title: Cloud Practitioner
description: The optional offer of AWS Academy Cloud Foundations and the AWS Certified Cloud Practitioner certification, the parts of the exam with the matching chapters, and the remaining exam terms in brief.
sidebar:
  order: 4
---

CoE doesn't train you for an exam. Still, you'll know many terms of the AWS Certified Cloud Practitioner certification after the course, because the chapters introduce them through the case of Wolkenwerk Bern. If you want to take the certification on your own, this page shows which chapter covers which part of the exam and which terms the course leaves out. The exam details come from the AWS pages as of December 14, 2026.

## AWS Academy Cloud Foundations

Cloud Foundations is an introductory course of AWS Academy. It covers cloud concepts, the core AWS services, security, architecture, pricing and support. You work through it in a separate AWS Academy class, and your teacher can enroll you in one. When you complete it, you get the digital badge "AWS Academy Graduate - Cloud Foundations - Training Badge". For CoE, the course is optional. The assignments and the project build on the pages of this course.

## The exam

| Feature | As of December 14, 2026 |
|---|---|
| Exam | AWS Certified Cloud Practitioner with the code CLF-C02, since September 2023 |
| Questions | 65 questions, of which 50 count. AWS tries out the other 15 for future exams, and they aren't marked. |
| Question types | Multiple choice with one correct answer out of four, and multiple response with two or more correct answers out of five or more. A blank answer counts as wrong, and a wrong answer costs nothing extra. |
| Duration | 90 minutes |
| Passing | Scores from 100 to 1,000, with 700 to pass. Only the overall result counts. |
| Location | At a Pearson VUE test center or online with a proctor |
| Language | German only until December 31, 2026. After that, you can take it in English or French, for example. If English isn't your first language, you can request 30 extra minutes before you register. |
| Validity | Three years |

The exam is meant for people with up to six months of exposure to AWS, including people in non-technical roles. According to AWS, coding, designing architectures, troubleshooting and load testing aren't part of it. You'll find the exam guide and the registration on the [certification page](https://aws.amazon.com/certification/certified-cloud-practitioner/).

## The parts of the exam

The exam has four domains with different weights.

| Domain | Weight |
|---|---|
| 1 Cloud Concepts | 24% |
| 2 Security and Compliance | 30% |
| 3 Cloud Technology and Services | 34% |
| 4 Billing, Pricing, and Support | 12% |

Each domain consists of tasks. The table lists the chapters where you'll find the content of each task.

| Task | Content | Chapters |
|---|---|---|
| 1.1 | Benefits of the cloud such as global infrastructure, availability and elasticity | [1.1](../../basics/regions/), [4.2](../../scaling/auto-scaling/) |
| 1.2 | Design principles of the Well-Architected Framework | [1.4](../../basics/well-architected/) |
| 1.3 | Migrating to the cloud and the Cloud Adoption Framework | not in the course, see below |
| 1.4 | Cloud economics | [1.3](../../basics/costs/), [7.4](../../operations/costs/) |
| 2.1 | The shared responsibility model | [1.2](../../basics/security/) |
| 2.2 | Security, governance and compliance with encryption, logs and monitoring | [1.5](../../basics/data-protection/), [7.1](../../operations/logs/), [7.2](../../operations/kms/) |
| 2.3 | Access with IAM, the root user, MFA and secrets | [1.2](../../basics/security/), [3.3](../../storage/secrets/) |
| 2.4 | Security services such as WAF, Shield, GuardDuty and Trusted Advisor | [1.2](../../basics/security/), [7.1](../../operations/logs/), [7.4](../../operations/costs/) |
| 3.1 | Deploying with the console, the CLI, SDKs and infrastructure as code | [0.3](../../start/tools/), [5.1](../../iac/opentofu/) |
| 3.2 | Regions, Availability Zones and edge locations | [1.1](../../basics/regions/) |
| 3.3 | Compute with EC2, containers, Lambda, Auto Scaling and load balancers | [2.3](../../network/ec2/), [4.1](../../scaling/load-balancer/), [4.2](../../scaling/auto-scaling/), [6.1](../../containers/ecr/) to [6.3](../../containers/lambda/) |
| 3.4 | Databases with RDS, DynamoDB and ElastiCache | [3.2](../../storage/rds/), [3.4](../../storage/dynamodb/), [Idea A](../../project/idea-a/) |
| 3.5 | Networking with VPC, security groups, network ACLs and Route 53 | [2.1](../../network/vpc/), [2.2](../../network/security-groups/), [Idea D](../../project/idea-d/) |
| 3.6 | Storage with S3 and its storage classes, EBS, lifecycles and AWS Backup | [2.3](../../network/ec2/), [3.1](../../storage/s3/), [7.3](../../operations/backup/) |
| 3.7 | Artificial intelligence, machine learning and analytics | Athena and Glue in [idea C](../../project/idea-c/), otherwise not in the course |
| 3.8 | Other services such as EventBridge, SNS, SQS and AWS Support | [1.3](../../basics/costs/), [4.3](../../scaling/alarms/), [6.3](../../containers/lambda/), [Idea B](../../project/idea-b/) |
| 4.1 | Pricing models such as On-Demand, Reserved Instances, Spot and Savings Plans, and data transfer costs | [1.3](../../basics/costs/) |
| 4.2 | Budgets, Cost Explorer, Pricing Calculator and cost allocation tags | [0.4](../../start/tags/), [1.3](../../basics/costs/), [7.4](../../operations/costs/) |
| 4.3 | Documentation, support plans and Trusted Advisor | [1.3](../../basics/costs/), [7.4](../../operations/costs/) |

## Terms outside the course

These exam terms don't appear in the course. The table explains each of them in one sentence.

| Term | Meaning |
|---|---|
| AWS Cloud Adoption Framework | AWS guidance for an organization's move to the cloud, organized into the six perspectives Business, People, Governance, Platform, Security and Operations. |
| Migration strategies | The seven Rs describe how an application gets to the cloud, with rehost, replatform, refactor, repurchase, retire, retain and relocate. |
| Rightsizing | Choosing instances and databases only as large as the measured load requires. |
| AWS Organizations | Groups several accounts under one bill. Service control policies limit the permissions of whole accounts, and your lab account belongs to such an organization too. |
| AWS IAM Identity Center | Central sign-in for several accounts and applications. |
| AWS Artifact | A portal with the audit reports and certificates of AWS, for example for ISO 27001 or SOC 2. |
| AWS Firewall Manager | Manages the rules of WAF, Shield and security groups centrally across several accounts. |
| AWS Direct Connect | A dedicated line between an organization's data center and AWS that doesn't go over the internet. |
| AWS Site-to-Site VPN | An encrypted connection over the internet between your own network and a VPC. |
| Instance store | Block storage on the host of an instance. Its data is lost when the instance stops or terminates. |
| Amazon EFS and Amazon FSx | EFS is a file system over NFS for Linux, and FSx offers other file systems such as Windows File Server or Lustre as a service. |
| AWS Storage Gateway | Connects storage in your own data center with S3 and other AWS storage. |
| Amazon Aurora | An AWS database compatible with MySQL and PostgreSQL that stores its data in six copies across three zones. |
| AWS DMS and AWS SCT | DMS moves databases to AWS with little downtime, and SCT converts the schema between different database systems. |
| Amazon Kinesis | Ingests data streams in real time, such as clicks or measurements. |
| Amazon SageMaker AI | A platform to train and run machine learning models. |
| Amazon Lex | Builds chatbots for voice and text. |
| Amazon Connect | A contact center from the cloud. |
| Amazon SES | Sends email from applications. |
| AWS CodeBuild and AWS CodePipeline | CodeBuild builds and tests code, and CodePipeline connects build, test and deployment into a pipeline. |
| AWS X-Ray | Traces requests through the services of an application and shows where time gets lost. |
| Amazon WorkSpaces and Amazon AppStream 2.0 | Virtual desktops and single applications streamed from the cloud to your own computer. |
| AWS Amplify | Builds and hosts web and mobile applications. |
| AWS IoT Core | Connects Internet of Things devices to the cloud. |
| Dedicated Hosts and Dedicated Instances | Physical servers that serve only one customer, for example for licenses tied to hardware. |
| Capacity Reservations | Reserve capacity for instances in one zone at the On-Demand price. |
| AWS Health Dashboard | Shows AWS outages and planned maintenance that affect your account. |
| AWS re:Post and AWS Knowledge Center | Questions and answers from the community, and AWS articles on common problems. |
| AWS Marketplace and AWS Partner Network | The Marketplace sells third-party software. The Partner Network includes companies that advise on AWS or build solutions on it. |
| AWS Cost and Usage Report | Delivers the costs and usage of an account in full detail as files into a bucket. |

## Badges and vouchers

AWS gives students discounted or free exam vouchers from time to time. Since August 2026, the program [Student Rewards on AWS Builder Center](https://builder.aws.com/student-rewards) has done that. If you're verified as a student there, you get twelve months of AWS Skill Builder and, after 21 badges on Builder Center, a voucher for a Foundational-level exam. Who can take part and what exactly applies is on the AWS page. The conditions may change.
