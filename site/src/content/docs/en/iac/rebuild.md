---
title: Tearing down and rebuilding
description: tofu destroy at the end of every session and tofu apply at the start of the next, what the teardown deletes and what stays, the database from the snapshot or new, resources with a waiting period and the cost of a session.
sidebar:
  order: 4
---

:::message[Simone Wyss]
"Gone in the evening, back in the morning, that was the idea. Show me that it really works and that every member is still in the portal afterwards."
:::

:::goals
After this chapter, you can:

- End a session with `tofu destroy` and start the next one with `tofu apply`
- Say what the teardown deletes and what stays
- Carry the database and its data across the teardown
- Recognize resources that cannot be created again right away
- Estimate the cost of a session
:::

## A session with two commands

In part 4, you ended every session by setting the group to 0, deleting the load balancer and stopping the database, then repeated it all in reverse at the start of the next session. Now one command ends a session.

```bash
tofu destroy
```

The next morning, a second command builds everything again from the code.

```bash
tofu apply
```

Overnight, you then pay only for what survives the teardown. What survives depends on what OpenTofu manages and what it only reads.

## Torn down and kept

![On the left are the resources that tofu destroy removes at the end of a session. They are the VPC with subnets and groups, the load balancer, the Auto Scaling group and its instances, the database, the table coe-abc-events with all its items, and the alarm, topic and subscription. On the right is what stays. That is the bucket for the state with all its versions, the bucket coe-abc-files with the files of the members, the snapshots of the database and the code in the hand-in repo. An arrow leads from the database to the snapshots, because RDS takes a final snapshot with date and time in its name before the deletion. A second arrow leads back from the snapshots, because the next tofu apply starts the database from the newest one. Notice that the items of the table have no such path.](../../../../assets/figures/en/p5c4-teardown.svg)

`tofu destroy` deletes every resource in the state, in reverse order. The group, the load balancer and the database go first, the network last. Anything OpenTofu only reads through a data source stays.

| Piece | At the teardown | At the next `tofu apply` |
|---|---|---|
| network, load balancer, group, instances | deleted | new, with new IDs and a new address for the load balancer |
| database | deleted, after a final snapshot | new from the newest snapshot, with every member |
| secret of the database | deleted at once along with the database | new, under a new name that the launch template picks up on its own |
| table `coe-abc-events` | deleted, with all its items | new and empty |
| bucket `coe-abc-files-…` | stays, OpenTofu only reads it | unchanged, with all its files |
| bucket for the state | stays, it is not part of the code | the state in it knows everything anew |
| snapshots of the database | stay, one more per teardown | the newest is the starting point |

The table takes the hardest hit. Since the import, it belongs to OpenTofu, and `tofu destroy` deletes it like any other resource. A `prevent_destroy` in the code would stop the whole teardown. The portal uses the table to record when someone added an announcement, a member or a file. In the Learner Lab, you can accept losing that. Data that has to last belongs in a separate configuration with its own state that you do not tear down every evening, or in a backup as in part 7.

## Tearing down

```bash
tofu destroy
```

OpenTofu shows the plan with a `-` in front of every resource and asks for `yes`. With the alarm from assignment 5, the stack has 33 resources. In the tests, the teardown took 6 minutes 20 seconds to 6 minutes 40 seconds. The database took longest, almost five minutes, because RDS takes the final snapshot first. The group needed a minute and a half until its instances were terminated, and the internet gateway a minute until no public address was left in the network. Afterwards, the bucket held a state without resources, 349 bytes in size. The new snapshot was called `coe-abc-db-20261210-1832` and carried the tag `part=5`, like the database.

## Rebuilding

```bash
tofu apply
```

In the test on December 10, 2026, `tofu apply` created the stack again in just over 15 minutes. This time the database took 14.5 minutes. RDS had restored it from the snapshot after almost four minutes, but then took a backup before it managed the password again. During the first build in [chapter 5.3](../modules/), it took almost nine minutes. In the test on December 14, 2026, RDS took this backup in both builds, and the rebuild took a little over nine and a half minutes, no longer than the first build. Less than a minute after `tofu apply` finished, the portal answered. A member added in the test before the teardown was back in the list afterwards, and the table of events was empty.

A new load balancer gets a new address, which `tofu output url` shows you. The subscription for the alarm e-mails from assignment 5 is created anew as well, so after every rebuild AWS sends you another e-mail with a link to confirm.

After the rebuild, a plan must be empty. Code, state and AWS then agree, and the code describes the portal completely.

```bash
tofu plan
```

```text
No changes. Your infrastructure matches the configuration.
```

If the plan still shows changes, something in the code comes out differently on every run. Typical causes are a timestamp without `ignore_changes`, a setting AWS makes on its own, such as the encryption of a database restored from an encrypted snapshot, the AMI from a data source in the launch template, or a `desired_capacity` in the group that target tracking has changed. If the plan says `must be replaced` for the database, do not run `tofu apply`. The line marked `# forces replacement` names the setting that is missing from the code.

## Database from the snapshot or new

The code starts the database from the newest snapshot. In the test, the restore took 9 to 15 minutes, and the members' data was still there. An empty new database would hardly have been faster, since in part 3 it was ready after 10.5 minutes. The portal creates its tables on its first start, so an empty database would only hold the four members from the case.

Every teardown adds one more snapshot. Snapshots count as backup storage, which RDS bills per gigabyte and month. Keep the two newest and delete older ones once the new build has worked.

```bash
aws rds describe-db-snapshots --db-instance-identifier coe-abc-db --snapshot-type manual \
  --query 'DBSnapshots[].[SnapshotCreateTime,DBSnapshotIdentifier]' --output text | sort
aws rds delete-db-snapshot --db-snapshot-identifier coe-abc-db-final
```

## Resources with a waiting period

Some resources do not disappear from AWS right away. When you create them again, OpenTofu runs into what is left of them.

| Resource | On deletion | In the code |
|---|---|---|
| secret in Secrets Manager | waits 7 to 30 days, 30 by default, and its name stays taken until then | `recovery_window_in_days = 0` deletes it at once, or use a name that changes |
| key in KMS | waits 7 to 30 days before it is gone | `deletion_window_in_days = 7`, and the alias is free again at once |
| bucket with objects | S3 deletes only empty buckets | buckets come from the CLI in the lab and stay, and the cleanup script empties and deletes them at the end |
| database | waits for the final snapshot, almost five minutes in the test | a new name for every final snapshot |

The database secret has no waiting period. RDS deletes it along with the database without a recovery window, and in the test Secrets Manager did not list it among the secrets scheduled for deletion either. Every new secret gets a new name starting with `rds!db-`.

## Cost of a session

While you work, the stack costs as much as the portal in part 4. The load balancer, two instances, their public addresses and the database are billed for every hour they run. Teardown and rebuild add about 20 minutes to every session. Overnight, you pay only for the snapshots and the two buckets. The storage of a stopped database, which you paid for in part 4, is gone from the bill.

If you forget `tofu destroy`, the stack keeps running. The lab does stop the instances at the end of the session, but the group replaces them with new ones right away, and the load balancer and the database run on. The whole stack then keeps costing money every hour, overnight too. The cleanup script from part 0 shows you what is still running.

::::exercise[Teardown and rebuild]
Add a member with your first name under "Members" in the portal. Then tear the stack down with `tofu destroy`. What is still in your account afterwards? Check the snapshots, the table and the two buckets with the CLI. Then build it again with `tofu apply` and time it. Is your member back in the list? What does `tofu plan` show afterwards?

:::solution
After the teardown, the bucket for the state, the bucket with the files and the snapshots of the database remain, one more snapshot than before. The table is gone, and `aws dynamodb describe-table` reports `ResourceNotFoundException`. In the tests, the rebuild took a little over nine and a half to just over 15 minutes, depending on the database. Your member is back in the list, together with the members from part 4. A new empty database would show only the four members of the case. The events are missing. Afterwards, `tofu plan` reports `No changes. Your infrastructure matches the configuration.`
:::
::::
