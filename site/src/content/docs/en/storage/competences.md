---
title: Competence grid for part 3
description: What you can do after part 3 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 6
---

Use this grid to judge whether you can use storage and databases on AWS with confidence. Read each row and solve the task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. Within the Swiss framework curriculum, part 3 mainly serves the competences B4.2 (applying current technologies), B7.3 (technical requirements) and B9.1 (security concepts).

| I can … | Task | Look up |
|---|---|---|
| store objects in S3 and organize them with prefixes | Upload a file to `uploads/` and list everything under that prefix. | [S3](../s3/#buckets-and-objects) |
| choose a storage class | Argue which class suits minutes that are kept for ten years and hardly ever read. | [S3](../s3/#storage-classes) |
| use versioning and lifecycle rules | Explain what a delete marker is and how you get a deleted file back. | [S3](../s3/#versioning) |
| protect a bucket from public access | Explain what Block Public Access prevents and what a bucket policy controls in addition. | [S3](../s3/#public-access) |
| share files for a limited time (deep dive) | Create a presigned URL that is valid for ten minutes. | [S3](../s3/#presigned-url-with-the-cli) |
| explain what RDS takes off my hands | Name three tasks that AWS takes on with RDS. Which three remain yours? | [RDS](../rds/#a-managed-database) |
| create a private database | Explain why the subnet group contains only private subnets and what the group `db` allows. | [RDS](../rds/#the-subnet-group) |
| tell backups from Multi-AZ | Explain what Multi-AZ protects against and what only a backup protects against. | [RDS](../rds/#multi-az) |
| reach a private database | Describe the path from your laptop to the database. | [RDS](../rds/#the-way-to-the-database) |
| read and protect a secret | Name the permissions the portal needs for its password. Explain why the password is not in the user data. | [Secrets Manager](../secrets/#permission-to-read) |
| assess the effects of a rotation | Explain why the portal survives a rotation without a restart. | [Secrets Manager](../secrets/#rotation) |
| choose keys for DynamoDB (deep dive) | Choose the keys for a table that returns all orders of a customer by date. | [DynamoDB](../dynamodb/#keys) |
| choose between RDS and DynamoDB | For two cases of the members, argue which database fits. | [DynamoDB](../dynamodb/#rds-or-dynamodb) |

In part 4 the portal runs on several instances behind a load balancer and survives the failure of a zone.
