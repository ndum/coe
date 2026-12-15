---
title: Disaster recovery across two regions (idea D)
description: The portal runs in us-east-1 and keeps copying its data and its image to us-west-2. If us-east-1 fails, you build it there from your code and measure RTO and RPO.
sidebar:
  label: Idea D
  order: 6
---

:::message[Beat Kläy]
"The portal runs in a single AWS region. If that region fails, our members are left without a portal, and nobody can say for how long. So the board wants a plan that has been tested. After an outage, the portal has to run in another region within an hour. We can afford to lose at most the data of the last half hour. In everyday operation, though, the second region should cost next to nothing."
:::

Idea D prepares the portal from part 7 for the failure of a whole region. Operation stays in us-east-1. Copies of the files, the events, the database and the image keep arriving in us-west-2. If us-east-1 fails, you build the portal in us-west-2 from your code, and you measure how long that takes and how much data is lost.

This pattern is a lean form of pilot light. Only the pilot flame burns in the second region, meaning the copies of the data. Everything that costs by the hour, such as the load balancer, the tasks and the database, only comes into existence there in an emergency. AWS describes pilot light and three other strategies in [Disaster recovery options in the cloud](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html). There, pilot light already runs the database in the second region, for example as a read replica. The Learner Lab doesn't allow a read replica in us-west-2, so idea D restores the database from the copied backups in an emergency.

## Goal

At the end, you show the board three things. The portal runs in us-east-1 and its data keeps arriving in us-west-2. A runbook leads step by step from the declared outage to the portal in us-west-2. And a failure test proves with measured times that RTO and RPO meet the targets of the board.

## Application

You use the portal from parts 2 to 7 with the image `coe-abc-portal` from part 6. As before, it reads its settings from the variables `PORTAL_DB_HOST`, `PORTAL_DB_SECRET`, `PORTAL_BUCKET`, `PORTAL_EVENTS_TABLE` and `PORTAL_LANG`. In us-west-2 they point to the copies. The portal finds its region by itself. The footer of every page names the zone of the task that answered, such as `us-west-2a`, so the screencast shows which region answers.

The code of assignment 7 is your starting point. You don't need the own key, the trail and the vault from part 7 for idea D. The cleanup of part 7 deleted the vault and the trail bucket, and the key is waiting for its deletion. So delete the files `keys.tf`, `audit.tf` and `backup.tf` in the module `operations` and the outputs `key_arn` and `trail` in its file `outputs.tf`. Otherwise `tofu plan` looks for the deleted resources and fails. `logs.tf` with the alarm on errors stays. In `default_tags`, set `part` to `project`, as criterion 1 asks. You may keep the functions from part 6. In that case your README says whether they must come back with the portal in an emergency or can wait.

## Target architecture

![On the left is us-east-1 with the operation that runs in every session. The portal runs with two tasks on Fargate behind the load balancer coe-abc-alb. It keeps its data in the database coe-abc-db with seven days of backups, in the table coe-abc-events with PITR and in the bucket coe-abc-files-<account> with versioning. Its image lives in the repository coe-abc-portal. On the right is us-west-2, which receives copies all the time. RDS copies the backups of the database with their transaction logs and keeps the newest restorable time for one day. The table is a global table, and its replica in us-west-2 takes in every change and writes its own changes back. S3 replicates every new file into the bucket coe-abc-files-west-<account>, and ECR replicates every new image into the repository coe-abc-portal in us-west-2. At the top right, drawn dashed, are the portal and the database of the standby. They come from the copies with tofu apply, and only in an emergency. The two root modules are at the bottom. The root module primary keeps its state in the bucket coe-abc-tfstate-<account> in us-east-1, and the root module standby keeps its state in the bucket coe-abc-tfstate-west-<account> in us-west-2. Notice that the standby needs nothing from us-east-1, not even its state.](../../../../assets/figures/en/project-d-architecture.svg)

Your code consists of two root modules. The first one builds the operation in us-east-1 and sets up the copies with a second provider for us-west-2. The second one builds the portal in us-west-2 and runs only in an emergency or a test. It needs nothing from us-east-1, not even its state, which is why its state lives in a bucket in us-west-2.

```hcl
# A second provider for the region of the copies
provider "aws" {
  alias  = "west"
  region = "us-west-2"

  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "project"
    }
  }
}
```

A resource in us-west-2 gets the provider with `provider = aws.west`, and a module gets it with `providers = { aws = aws.west }`.

## Core in two sessions

The core of idea D is the whole idea without its extensions. It starts from your code of assignment 7 without the key, the trail and the vault, as [Application](#application) explains, and turns it into the two root modules for us-east-1 and us-west-2.

Your project is done when it meets these acceptance criteria:

1. The portal runs in us-east-1 as in assignment 7, behind the load balancer, with the database, the bucket of the files and the table of the events. Everything comes from your code, and every resource carries `part=project`.
2. Every new file arrives in the bucket `coe-abc-files-west-<account>` in us-west-2 within 15 minutes. The bucket has versioning.
3. The table `coe-abc-events` is a global table with an active replica in us-west-2.
4. The database can be restored in us-west-2. Its newest restorable time there is at most 30 minutes old.
5. The image the portal runs with in us-east-1 also lives in the repository `coe-abc-portal` in us-west-2.
6. A second root module builds the portal in us-west-2 from the copies. Its state lives in a bucket in us-west-2.
7. The runbook in your README leads from the declared outage to the portal in us-west-2, whose `/status` answers `ok`. You measure RTO and RPO in the failure test. The RTO is at most 60 minutes, the RPO at most 30 minutes.

The check with `--idea d` tests criteria 2 to 6. Criterion 7 is your test, the [failure test](#the-failure-test) with two limits, the RTO and the RPO. The runbook and the measurements go into your README. In the second session you also trigger the alarm and show its email in the screencast.

By the end of the first session, the operation runs in us-east-1 and the copies arrive in us-west-2. As soon as they have arrived, the check with `--idea d` meets every line except the one on the state in us-west-2. That state only appears with the first `tofu apply` of the second root module, which means in the failure test. Idea D has the longest waits in the second session, so start `tofu apply` right at the beginning.

## Mandatory blocks

| Block | For idea D |
|---|---|
| 1 Everything in OpenTofu | Two root modules, one for the operation in us-east-1 and one for the portal in us-west-2. You create the buckets and the repository in us-west-2 with the CLI. |
| 2 Access | As in assignment 7, in both regions. The database lives in private subnets, and Secrets Manager manages its password in the region where it runs. |
| 3 Data store with backup | Backups of the database with their copy in us-west-2, PITR on the table and its replica, versioning in both buckets of the files. |
| 4 Alarm and logs | An alarm on the 5xx answers of the load balancer reports to a topic in both regions. In each region, the logs of the tasks live in a log group with a retention. |
| 5 Test | The failure test below with measured RTO and RPO. |
| 6 Costs | The estimate states the operation in us-east-1 and the copies in us-west-2 per month. Next to it are the measured costs in the lab, including those of the test. |
| 7 Documentation and screencast | The README holds the runbook and the measurements of the test. The screencast shows the result of the failure test and the email of the alarm. |

## The copies

Each data store copies itself in its own way and with its own delay, and your RPO depends on that.

| Data | Copy to us-west-2 | What you need for it |
|---|---|---|
| Files in S3 | S3 replication copies every new version | versioning in both buckets, a rule with `aws_s3_bucket_replication_configuration` and `LabRole` as the role |
| Events in DynamoDB | The global table writes every change into the replica as well, and the other way round | a `replica` block in the table and the stream with `NEW_AND_OLD_IMAGES` |
| Database in RDS | RDS copies the automated backups with the transaction logs | `aws_db_instance_automated_backups_replication` with the key `alias/aws/rds` from us-west-2 |
| Image in ECR | ECR replication copies every new image | a rule with `aws_ecr_replication_configuration` |

Instead of the backups of the database, you can copy snapshots to us-west-2. To keep the RPO below 30 minutes, you then need a new snapshot about every 20 minutes, for example from a function that EventBridge Scheduler starts. Instead of ECR replication, you can push the image to both regions with every version. Both variants are allowed, and you justify your choice in the README.

S3 and ECR only copy what arrives after the rule is in place. You copy older files and the image from part 6 once with the CLI.

## The failure test

You can't switch off an AWS region, so you declare the outage yourself. From that moment on, you use nothing from us-east-1.

Only an alarm on the 5xx answers of the load balancer reports the failure of the whole portal. Without tasks there are no unhealthy targets, and stopped tasks write no logs. The alarm counts `HTTPCode_ELB_5XX_Count` with the dimension `LoadBalancer` as a sum per minute, goes off from one answer on and treats missing data as OK. In the test on December 14, 2026, it went off 2.4 to 3.1 minutes after the outage, even for an outage of 37 seconds. About 9 minutes after the outage ended, it was back to OK. For this, requests must arrive during the outage, for example the markers below or a reload in the browser. Right after the build it goes off once, because the load balancer answers 503 until the first task is healthy.

1. For a few minutes, write a marker into the portal in us-east-1 every minute. A marker consists of an announcement and a small file. The announcement ends up in the database and as an event in the table. Note the time of every marker.
2. Declare the outage. Stop the markers and note the time. The clock for the RTO starts here.
3. Follow your runbook. Look up the copied backups of the database in us-west-2 and build the portal there with your second root module.
4. As soon as `/status` in us-west-2 answers `ok`, you stop the clock. The time since the outage is your RTO.
5. Look for the newest marker of each data store in the portal in us-west-2. The gap to the last marker before the outage is the RPO of that data store. The RPO of the portal is the largest of the three.

This is how you find the copied backups:

```bash
aws rds describe-db-instance-automated-backups --region us-west-2 \
  --db-instance-identifier coe-abc-db \
  --query 'DBInstanceAutomatedBackups[].[Status,RestoreWindow.LatestTime,DBInstanceAutomatedBackupsArn]' \
  --output table
```

`RestoreWindow.LatestTime` is the newest time you can restore in us-west-2. You pass the ARN to your second root module, for example as a variable for the `restore_to_point_in_time` block of the database.

In the test of December 11, 2026, the portal in us-west-2 answered `ok` a little over 13 minutes after the declared outage. The database took most of that time. RDS restored it, backed it up and only then handed the password to Secrets Manager. The table and the bucket had the last marker before the outage, while the database only had the marker from 13 minutes earlier. In us-east-1 a new restorable time appears every five minutes, and RDS copied each one to us-west-2 about eleven minutes later. So the copy lagged 12 to 17 minutes behind the clock. The target of 30 minutes for the RPO leaves enough margin for that.

## Extensions

For a grade above 5.0 you build one of these extensions. All three need a third session, because the failure test already fills the second one:

- Pilot light with prepared infrastructure. The network, the load balancer and the service without tasks run in us-west-2 all the time. In an emergency you only restore the database and start the tasks. You measure how much the RTO drops compared with the lean variant and weigh the gain against the extra cost per day, mostly that of the load balancer.
- AWS Backup with copies to us-west-2. A plan backs up the database and the table and copies every recovery point into a vault in us-west-2. In the test, you restore the database from such a copy.
- Failback with measured times. After the test, you bring the operation back from us-west-2 to us-east-1 with all its data, including the markers written in us-west-2. You measure how long that takes and whether any data is lost.

## Notes on the Learner Lab

- The lab allows us-east-1 and us-west-2. You can't use other regions.
- You can't register domains in the lab, so a failover with Route 53 is not an option. After the failover the portal has a new address, the name of the load balancer in us-west-2. Your runbook says how the members learn about it.
- You create buckets and repositories in both regions with the CLI. A bucket in us-west-2 needs the option `--create-bucket-configuration LocationConstraint=us-west-2` with `create-bucket`.
- For PostgreSQL, RDS can't hand the password to Secrets Manager during a restore. With `manage_master_user_password = true`, the provider restores the database first and modifies it afterwards, which takes a few more minutes.
- In the tests, building the operation in us-east-1 took a little over 17 minutes. The database took just under 10 to a little over 11.5 minutes from the snapshot, and then it took another 5 to 7 minutes until its backups could be restored in us-west-2.
- A restored database takes over the retention of the copies, which is one day. That's why `tofu plan` shows a change to `backup_retention_period` after the failover. A second `tofu apply` sets the retention from your code, which took a minute and a half in the test.
- When you stop the replication of the backups, the copies in us-west-2 stay restorable until their retention ends.
- As in part 7, AWS Backup works with `LabRole`, also for copies to the other region and for restores. In the test, backing up and copying the database took 7 to 8 minutes together, and the restore with `aws backup start-restore-job` took just under 9 minutes.
- The values for `start-restore-job` come from `aws backup get-recovery-point-restore-metadata`. For a copied recovery point, they name the zone, the subnet group and the security group of the region where the backup was taken. When you restore in the other region, you replace these three values. `VpcSecurityGroupIds` is a list inside a string, such as `"[\"sg-0123abcd\"]"`.
- A database from `start-restore-job` has neither tags nor a secret in Secrets Manager. That's why `tofu import` fails with `Invalid index` when an output reads `master_user_secret[0]`, as the module `data` from part 5 does. Before the import, hand the password to Secrets Manager with `aws rds modify-db-instance --manage-master-user-password --apply-immediately` and wait until the secret is active. In the test, that took a little over a minute.
- After the import, the state lacks the name of the final snapshot. The next `tofu apply` sets the tags and fills in the name, which the module `data` from part 5 builds with `terraform_data`. So run `tofu destroy` only after that apply. If your code holds the name with `ignore_changes`, it stays empty, and `tofu destroy` then fails with `final_snapshot_identifier is required when skip_final_snapshot is false`.
- The lab denies a read replica of the database in us-west-2. In us-east-1, too, RDS doesn't create a read replica of a PostgreSQL database whose password Secrets Manager manages.

## Costs per session

As in part 7, the operation in us-east-1 costs money by the hour. With the small amounts of data of the portal, the copies cost little, mostly for transferring the backups between the regions. For the failure test, the portal runs for about one more hour in us-west-2, where it is billed by the hour as well. End every session with `tofu destroy`, first in us-west-2 and then in us-east-1.
