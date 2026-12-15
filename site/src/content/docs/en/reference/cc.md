---
title: Links to CC
description: The chapters of CoE that build on the course CC, with the matching chapter of CC and what corresponds between your own cloud and AWS.
sidebar:
  order: 5
---

CoE runs alongside the course CC. There, you build the own cloud of Wolkenwerk Bern on three servers. Here, you implement the same ideas with AWS services. Wherever a chapter builds on CC, a box "Link to CC" points to the matching chapter. The table collects all of these links in one place. Every chapter of CoE also makes sense without CC.

| Chapter in CoE | Chapter in CC | What corresponds |
|---|---|---|
| [0.1 Course overview](../../start/overview/) | [Course overview](https://cc.ndum.ch/en/start/overview/) | In CC, you build the cooperative's own cloud. In CoE, you check which parts of it could move to a public cloud. |
| [0.3 Tools and hand-in repo](../../start/tools/) | [The hand-in repo](https://cc.ndum.ch/en/start/tools/) | Next to your hand-in repo for CC, you create a second one for CoE. You work on your laptop instead of on a server. |
| [0.4 Tags and cleanup](../../start/tags/) | [Showback](https://cc.ndum.ch/en/tenants/showback/) | Tags assign resources and costs, just as showback assigned the usage to the members in CC. |
| [1.2 Security and permissions](../../basics/security/) | [Shared responsibility](https://cc.ndum.ch/en/basics/models/#shared-responsibility) | AWS applies shared responsibility to each service separately. EC2 corresponds to IaaS, while RDS and Lambda sit closer to PaaS. |
| [1.3 Costs](../../basics/costs/) | [Sovereignty, law and cost](https://cc.ndum.ch/en/basics/sovereignty/#cost) | Splitting costs into investments and running costs, as in CC, is the basis for the comparison with AWS. |
| [1.5 Data protection and data sovereignty](../../basics/data-protection/) | [Sovereignty, law and cost](https://cc.ndum.ch/en/basics/sovereignty/) | You know the data protection act, professional secrecy and the protection needs of the members from CC. The chapter asks what changes when the data lives at AWS. |
| [2.1 VPC and subnets](../../network/vpc/) | [Virtual networks](https://cc.ndum.ch/en/iaas/networks/) | The route `local` connects the subnets like the bridge of the VMs. The NAT gateway does what the rule `masquerade` did on the front-end in CC. |
| [2.3 EC2 and EBS](../../network/ec2/) | [Images, templates and context](https://cc.ndum.ch/en/iaas/images/) | User data corresponds to the context of OpenNebula. In both cases, cloud-init runs the script at the first boot. |
| [3.1 S3](../../storage/s3/) | [Datastores and images](https://cc.ndum.ch/en/iaas/images/#datastores-and-images) | A datastore holds disks and files for the VMs. S3 stores objects that programs read and write through an API. |
| [3.2 RDS](../../storage/rds/) | [RPO and RTO](https://cc.ndum.ch/en/operations/backup/#rpo-and-rto) | The automated backups of RDS keep the RPO at a few minutes. The RTO depends on how fast a new database runs from the backup. |
| [4.1 Load balancers](../../scaling/load-balancer/) | [The web shop](https://cc.ndum.ch/en/platform/gitops/#the-web-shop) | The listener of the ALB takes the role of Traefik, and its health check the role of the readiness probe. |
| [4.2 Auto Scaling](../../scaling/auto-scaling/) | [Autoscaling](https://cc.ndum.ch/en/observability/autoscaling/) | The policy calculates like the HorizontalPodAutoscaler. Here too, only one place may set the number. |
| [4.3 Alarms](../../scaling/alarms/) | [Symptoms and causes](https://cc.ndum.ch/en/observability/slo/#symptoms-and-causes) | An unhealthy target is a cause. Errors that the load balancer returns itself would be a symptom. |
| [4.4 Load and failure tests](../../scaling/tests/) | [The load test](https://cc.ndum.ch/en/observability/autoscaling/#the-load-test) | Pods start in seconds, instances take minutes. That's why scheduled scaling before a known date helps. |
| [5.1 OpenTofu with AWS](../../iac/opentofu/) | [OpenTofu with OpenNebula](https://cc.ndum.ch/en/platform/opentofu/), [Infrastructure as code](https://cc.ndum.ch/en/platform/iac/) | The language stays the same, only the provider now talks to AWS. Desired state, plan and drift work the same way. |
| [6.1 Containers and ECR](../../containers/ecr/) | [VMs and containers](https://cc.ndum.ch/en/basics/virtualization/#vms-and-containers), [The web shop](https://cc.ndum.ch/en/platform/gitops/#the-web-shop) | ECR takes the role of the registry, and ECS with Fargate the role of k3s. |
| [6.2 ECS with Fargate](../../containers/fargate/) | [Desired state and controllers](https://cc.ndum.ch/en/platform/kubernetes/#desired-state-and-controllers) | The ECS service keeps the tasks running the way a Deployment keeps the pods running. A task corresponds to a pod. |
| [7.1 Logs and audit](../../operations/logs/) | [LogQL](https://cc.ndum.ch/en/observability/logs/#logql), [Alertmanager](https://cc.ndum.ch/en/observability/slo/#alertmanager) | CloudWatch Logs collects the lines like Loki, and Logs Insights queries them. An SNS topic forwards the alarms. |
| [7.2 Encryption with KMS](../../operations/kms/) | [Secrets in Git](https://cc.ndum.ch/en/operations/security/#secrets-in-git) | In CC, the controller held the key of the Sealed Secrets. In AWS, KMS holds the keys. Whoever deletes a key loses the data it protects. |
| [7.3 Backup and restore](../../operations/backup/) | [RPO and RTO](https://cc.ndum.ch/en/operations/backup/#rpo-and-rto), [Saving the snapshots](https://cc.ndum.ch/en/operations/backup/#saving-the-snapshots) | A backup doesn't belong on the machine it protects. That's why the vault lives outside your stack. |
| [7.4 Analyzing costs](../../operations/costs/) | [Full cost](https://cc.ndum.ch/en/operations/cost/#full-cost), [Idle resources](https://cc.ndum.ch/en/operations/cost/#idle-resources) | AWS hands you the cost per service ready-made. Your own work doesn't appear on any AWS bill. |

The project ideas start from the case of CC as well. In ideas [A](../../project/idea-a/), [B](../../project/idea-b/) and [C](../../project/idea-c/), Veloatelier Matte, Treuhand Aaregg and the municipality of Hinterbüel bring their requirements. In [idea D](../../project/idea-d/), Beat Kläy asks on behalf of the cooperative itself.
