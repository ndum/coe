---
title: Backup and restore
description: RPO and RTO for the portal, the backups of RDS, PITR for the table with a tested restore, AWS Backup with a vault, a plan and an on-demand backup, and what backups cost.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"Last year, a board member accidentally deleted the member list in our old spreadsheet. The last backup was three weeks old. The board never wants to go through that again. Show me how much we could lose at worst and how long it takes until everything runs again. And show me with a restore you have actually done."
:::

:::goals
After this chapter, you can:

- Determine RPO and RTO for the data of the portal
- Explain the backups of RDS and their limits
- Turn on PITR for a DynamoDB table
- Restore a table to a given second and check the result
- Create an AWS Backup plan with a vault and a selection
- Explain why a backup has to live outside of what it protects
:::

:::cc
In CC, you learned about RPO, RTO and the 3-2-1 rule, see [RPO and RTO](https://cc.ndum.ch/en/operations/backup/#rpo-and-rto). A script copied the etcd snapshots from the server to the front-end, because a snapshot on the server doesn't help when the server itself is lost, see [Saving the snapshots](https://cc.ndum.ch/en/operations/backup/#saving-the-snapshots). For the same reason, the vault in this chapter lives outside your stack.
:::

## RPO and RTO

The **RPO** (recovery point objective) states how much data an outage may cost at most, measured as time before the outage. The **RTO** (recovery time objective) states how long it may take at most until the service runs again. If you back up only every night, you can lose a whole day of data at worst. And if you have never restored a backup, you don't know your RTO.

![At the top, a time line runs from left to right, not to scale. At 5 a.m. UTC the plan backs up the table. At 2:10 p.m. an error deletes items, at 2:40 p.m. the portal runs again. Three spans sit below the line. With the daily backup alone, the data from 5 a.m. to 2:10 p.m. is lost, so the RPO is 9 hours and 10 minutes. With PITR you restore the table to one second before the error, and the RPO shrinks to seconds. The 30 minutes from the error to normal operation are the RTO. At the bottom are two ways back. In the first, PITR keeps every change of the table coe-abc-events for 35 days, and the command restore-table-to-point-in-time creates the new table coe-abc-events-restored from it. In the second, the plan coe-abc backs up the table daily at 5 a.m. UTC into the vault coe-abc, which comes from the CLI and outlives every tofu destroy. Each recovery point stays there for seven days. Notice that every restore creates a new table and leaves the old one as it is.](../../../../assets/figures/en/p7c3-backup.svg)

The portal keeps its data in three places, and each has its own way back:

| Data | Backup | RPO | Way back |
|---|---|---|---|
| Members and announcements in RDS | Automated backups with logs every five minutes, kept for seven days, plus the final snapshot at every `tofu destroy` | about five minutes | A new database at a point in time, then switch the portal over to it |
| Files in S3 | Versioning since part 3 | zero for deleted and overwritten files | Copy the earlier version back |
| Events in DynamoDB | PITR and AWS Backup from this chapter | seconds | A new table at a point in time, then switch the portal over to it or write the missing items back |

Then there is the stack itself. Its code lives in Git, and `tofu apply` rebuilds it, in about twelve minutes in part 6. If the stack is lost, the RTO of the whole portal can't be shorter than one build.

## Backups of RDS

This section is a deep dive, you don't need it for the assignment. You know the automated backups of RDS from [chapter 3.2](../../storage/rds/). RDS backs up the database once a day and saves the logs of the changes every five minutes. Your code keeps them for seven days with `backup_retention_period = 7`. From them, you create a new database with the state of a given second:

```bash
aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].[BackupRetentionPeriod,LatestRestorableTime]' --output text
aws rds restore-db-instance-to-point-in-time --source-db-instance-identifier coe-abc-db \
  --target-db-instance-identifier coe-abc-db-restored --restore-time 2026-12-10T13:09:00Z \
  --db-subnet-group-name coe-abc-db --no-publicly-accessible
```

Don't run the second command. It creates a second database that takes more than ten minutes and costs as much as the first one. The new database gets an endpoint of its own, and the portal only uses it once you switch it over. RDS deletes the automated backups together with the database, so after every `tofu destroy` only the final snapshot that your code takes remains.

## PITR for the table

With **PITR** (point-in-time recovery), DynamoDB records every change to a table. You can then restore it to any second of the last 35 days. The latest point lies about five minutes back. In your code, PITR is one block in the table of the module `data`:

```hcl
  point_in_time_recovery {
    enabled = true
  }
```

After `tofu apply`, the CLI shows from when on the table can be restored:

```bash
aws dynamodb describe-continuous-backups --table-name coe-abc-events \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription'
```

A restore always creates a new table and leaves the old one untouched. The new table doesn't take over tags, PITR, alarms or permissions, so you set them yourself.

You can get a deleted table back, too. When you delete a table with PITR, DynamoDB creates a system backup and keeps it for 35 days at no additional cost, according to the [AWS guide to PITR](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery_Howitworks.html). The backup is named after the table with the suffix `$DeletedTableBackup`, and you can restore the table from it as it was right before the deletion. You can't delete it. In the test, `aws dynamodb delete-backup` refused with "User is not allowed to delete the system backup". That's why `aws dynamodb list-backups --backup-type SYSTEM` still lists a backup of your table after the cleanup in assignment 7.

PITR is billed per GB per month, measured by the size of the table, and a restore per GB. The table of the portal is a few KB in size, so both cost next to nothing.

::::exercise[Testing a restore]
Delete an item from the table and restore the table to the moment before. First create a few events in the portal, for example with a new member and an upload. Then note the time and delete the oldest item of today:

```bash
BEFORE=$(date -u +%Y-%m-%dT%H:%M:%SZ)
DAY=$(date -u +%Y-%m-%d)
AT=$(aws dynamodb query --table-name coe-abc-events --key-condition-expression '#d = :d' \
  --expression-attribute-names '{"#d":"day"}' --expression-attribute-values "{\":d\":{\"S\":\"$DAY\"}}" \
  --limit 1 --query 'Items[0].at.S' --output text)
aws dynamodb delete-item --table-name coe-abc-events \
  --key "{\"day\":{\"S\":\"$DAY\"},\"at\":{\"S\":\"$AT\"}}"
```

Wait five minutes until the moment can be restored. Then restore the table and measure the time:

```bash
START=$(date +%s)
aws dynamodb restore-table-to-point-in-time --source-table-name coe-abc-events \
  --target-table-name coe-abc-events-restored --restore-date-time $BEFORE \
  --query 'TableDescription.TableStatus'
aws dynamodb wait table-exists --table-name coe-abc-events-restored
echo "$(( $(date +%s) - START )) seconds"
```

Set the tags and compare the number of items in both tables. Do you find the deleted item in the new table?

```bash
ARN=$(aws dynamodb describe-table --table-name coe-abc-events-restored --query Table.TableArn --output text)
aws dynamodb tag-resource --resource-arn $ARN \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=7
for TABLE in coe-abc-events coe-abc-events-restored; do
  aws dynamodb scan --table-name $TABLE --select COUNT --query Count
done
aws dynamodb get-item --table-name coe-abc-events-restored \
  --key "{\"day\":{\"S\":\"$DAY\"},\"at\":{\"S\":\"$AT\"}}" --query 'Item.detail.S'
```

:::solution
In the test, the moment before the deletion could be restored after just over five minutes. In the tests, the restore took 193 to 207 seconds until the new table was ready. It held one item more than the old one after the deletion, and `get-item` found the deleted item again. The new table had neither tags nor PITR. If `wait` reports "Max attempts exceeded" after just over eight minutes, the table isn't ready yet. Run the command again and add the time.
:::
::::

## AWS Backup

PITR belongs to the table. Delete the table, and its recovery points go with it. **AWS Backup** backs up resources of many services into a **vault**, a separate store for backups, following a plan. A plan holds rules with a schedule and a retention. A selection decides which resources the plan backs up, by their address or by tags.

Create the vault with the CLI, like the key, because the backups in it have to survive every `tofu destroy`. A vault in the stack would disappear at the teardown together with all its backups and the table they are meant to protect.

```bash
aws backup create-backup-vault --backup-vault-name coe-abc \
  --backup-vault-tags course=coe,owner=abc,part=7
```

The plan and the selection live in the file `backup.tf` of the module `operations`:

::code{file="examples/tofu/modules/operations/backup.tf"}

The rule `daily` backs up the table every day at 5 a.m. UTC and deletes each backup after seven days. AWS Backup uses `LabRole` for this, just like the tasks and the functions. The selection names the table by its address, which the module builds from the name. That way OpenTofu knows the address before the table exists on the first build.

Your stack rarely runs at 5 a.m. UTC, so start a backup on demand:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
JOB=$(aws backup start-backup-job --backup-vault-name coe-abc \
  --resource-arn arn:aws:dynamodb:us-east-1:$ACCOUNT:table/coe-abc-events \
  --iam-role-arn arn:aws:iam::$ACCOUNT:role/LabRole --query BackupJobId --output text)
aws backup describe-backup-job --backup-job-id $JOB --query '[State,PercentDone,BackupSizeInBytes]'
aws backup list-recovery-points-by-backup-vault --backup-vault-name coe-abc \
  --query 'RecoveryPoints[].[CreationDate,Status,BackupSizeInBytes]' --output table
```

In the test, the backup reported `COMPLETED` after about four minutes, and AWS Backup showed a size of 0 bytes, that's how small the table is. `aws backup start-restore-job` restores the table from a recovery point, again as a new table. You test the restore with PITR, and the way through the vault works the same.

Backed-up tables are billed per GB per month in the vault, and a restore per GB. The vault itself is free. In an operation with real data, a plan also copies the backups into a second region or a second account. Then a backup even survives the loss of the whole account.
