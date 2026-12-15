---
title: Competence grid for part 7
description: What you can do after part 7 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 6
---

Use this grid to judge whether you can run an application on AWS so that you notice errors, protect and restore its data and know what it costs. Read each row and solve the check task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. In the framework curriculum, part 7 mainly serves the competences B9.1 (security concepts), B14.4 (operational risks) and B13.4 (requirements of service management).

| I can … | Check task | Look it up |
|---|---|---|
| find the logs of an application | Name where the logs of the portal and its functions live and why your code creates their log groups itself. | [Logs and audit](../logs/#retention) |
| query logs | Write a Logs Insights query that counts the requests per status. | [Logs and audit](../logs/#queries-with-logs-insights) |
| turn logs into an alarm | Explain why the metric filter doesn't count the portal's own lines. | [Logs and audit](../logs/#metric-filter-and-alarm) |
| trace changes in the account | Name the fields of a CloudTrail event that show who changed what with which program. | [Logs and audit](../logs/#cloudtrail) |
| set up a trail | Explain what a trail is needed for next to the event history. | [Logs and audit](../logs/#a-trail) |
| classify keys | Explain what a key of your own adds compared with SSE-S3 and what it costs. | [Encryption with KMS](../kms/#keys-in-aws) |
| explain envelope encryption | Describe what S3 gets from KMS when it uploads a file with SSE-KMS and what it stores. | [Encryption with KMS](../kms/#data-keys) |
| write a key policy | Explain why the key policy needs a statement for the account. | [Encryption with KMS](../kms/#your-own-key) |
| protect data with a key of your own | Name what happens to the existing files when you change the encryption of the bucket. | [Encryption with KMS](../kms/#encrypting-the-files) |
| delete a key safely | Describe what happens during the waiting period and what happens to the data afterwards. | [Encryption with KMS](../kms/#disabling-and-deleting) |
| determine RPO and RTO | Determine the RPO of the events with the daily backup and with PITR. | [Backup and restore](../backup/#rpo-and-rto) |
| restore a table | Name what a restored table doesn't take over from the old one. | [Backup and restore](../backup/#pitr-for-the-table) |
| plan backups | Explain why the vault isn't part of the stack. | [Backup and restore](../backup/#aws-backup) |
| break down costs | Explain why you assign the costs to the parts by date rather than by tag in the lab. | [Analyzing costs](../costs/#tags-for-cost-allocation) |
| check an estimate | Name two reasons why the real costs differ from an estimate. | [Analyzing costs](../costs/#estimate-and-reality) |

The project follows part 7. You pick one of the four ideas or a project of your own and build it with everything you learned in parts 2 to 7.
