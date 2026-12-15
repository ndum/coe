---
title: Competence grid for part 1
description: What you can do after part 1 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 7
---

Use this grid to judge whether you master the AWS fundamentals for the parts ahead. Read each row and solve the task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. Within the Swiss framework curriculum, part 1 mainly serves the competences B7.1 (assessing the ICT architecture), B9.1 (security concepts) and B15.5 (sustainability and ethics).

| I can … | Task | Look it up |
|---|---|---|
| tell regions, zones and edge locations apart | Explain why the portal runs in two zones from part 4 on rather than in two regions. | [Regions and zones](../regions/#availability-zones) |
| choose a region with reasons | Give one argument each for us-east-1 and for Zurich for the bicycle shop's web shop. | [Regions and zones](../regions/#choosing-a-region) |
| explain the shared responsibility for a service | Say for EC2 and RDS who updates the operating system and who decides how long backups are kept. | [Security and permissions](../security/#shared-responsibility) |
| tell users, groups, roles and policies apart | Explain why the keys from "AWS Details" stop working after the session. | [Security and permissions](../security/#iam) |
| write and test a least-privilege policy | Write a policy that only allows reading a bucket, then simulate it with the CLI. | [Security and permissions](../security/#least-privilege) |
| pick the right pricing model for a workload | Explain whether an overnight report suits Spot. | [Costs](../costs/#pricing-models) |
| name the cost drivers of an application | Name the four kinds of cost for the portal with one example each. | [Costs](../costs/#cost-drivers) |
| create and share an estimate in the Pricing Calculator | Create an estimate for a t3.micro instance, share it and export it as JSON. | [Costs](../costs/#the-pricing-calculator) |
| name the pillars of the Well-Architected Framework (deep dive) | Name the six pillars with one design principle each. | [Well-Architected](../well-architected/#the-framework) |
| read risks in the Well-Architected Tool (deep dive) | Explain the difference between a high risk and a decision a team takes on purpose. | [Well-Architected](../well-architected/#the-well-architected-tool) |
| judge the disclosure of personal data abroad | Explain under which condition personal data may go to AWS in the USA. | [Data protection and data sovereignty](../data-protection/#data-abroad) |
| assess the effect of the CLOUD Act | Explain why the Zurich region alone does not prevent a handover. | [Data protection and data sovereignty](../data-protection/#the-cloud-act) |
| place encryption by where the key is kept | Say for SSE-S3, an own key in KMS and encryption before upload who can read the data. | [Data protection and data sovereignty](../data-protection/#encryption-and-own-keys) |

In part 2 you build the member portal in a network of its own on AWS.
