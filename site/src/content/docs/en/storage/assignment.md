---
title: The portal's data (assignment 3)
description: Assignment 3 concludes part 3. The portal keeps its files in S3, its data in PostgreSQL on RDS with the password from Secrets Manager, and its events in DynamoDB.
sidebar:
  label: Assignment 3
  order: 5
---

:::message[Simone Wyss]
"The board wants to know whether the portal keeps our members' data safe. Show them where which data lives, who can get at it, and how we get it back if something goes wrong."
:::

Assignment 3 concludes part 3. You combine the exercises of [chapters 3.1](../s3/) to 3.4 into a whole. You work on the assignment on your own, but you may talk with others about errors and approaches.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive.

1. Read what RDS takes off your hands and what the Learner Lab allows for databases ([3.2 A managed database](../rds/#a-managed-database), [3.2 In the Learner Lab](../rds/#in-the-learner-lab)).
2. Create the subnet group and the database first, because RDS takes the longest. This starts the exercise "Creating the database" ([3.2 The subnet group](../rds/#the-subnet-group), [3.2 Creating the database](../rds/#creating-the-database)).
3. While `aws rds wait` waits for the database, create the bucket with its tags in a second terminal. Turn on its versioning, check Block Public Access and set the bucket policy and the lifecycle rule ([3.1 Buckets and objects](../s3/#buckets-and-objects), [3.1 Versioning](../s3/#versioning), [3.1 Public access](../s3/#public-access), [3.1 Lifecycle rules](../s3/#lifecycle-rules)).
4. Read which storage class suits which data and how a presigned URL shares a file ([3.1 Storage classes](../s3/#storage-classes), [3.1 Presigned URLs](../s3/#presigned-urls)).
5. Launch the portal again, add the bucket and do the exercise "Portal with S3" ([3.1 The portal stores files in S3](../s3/#the-portal-stores-files-in-s3)).
6. Read how backups and Multi-AZ protect the database and how you reach it despite its private address ([3.2 Backups and snapshots](../rds/#backups-and-snapshots), [3.2 Multi-AZ](../rds/#multi-az), [3.2 The way to the database](../rds/#the-way-to-the-database)).
7. As soon as the database is running, read its status, endpoint, public accessibility and backup retention to finish the exercise "Creating the database" ([3.2 Creating the database](../rds/#creating-the-database)).
8. Read how RDS keeps the password in Secrets Manager, who may read it and what a rotation does ([3.3 The password from RDS](../secrets/#the-password-from-rds), [3.3 Permission to read](../secrets/#permission-to-read), [3.3 Rotation](../secrets/#rotation), [3.3 Secrets outside the code](../secrets/#secrets-outside-the-code)).
9. Add the endpoint and the secret to the portal and do the exercise "Portal with a database" ([3.3 The portal with RDS](../secrets/#the-portal-with-rds)).
10. Read how DynamoDB stores items by their keys and how it bills them ([3.4 Tables and items](../dynamodb/#tables-and-items), [3.4 Keys](../dynamodb/#keys), [3.4 Capacity and cost](../dynamodb/#capacity-and-cost)).
11. Create the table, add it to the portal and do the exercise "The portal's events" ([3.4 The portal's table](../dynamodb/#the-portals-table)).
12. Read when RDS fits and when DynamoDB does ([3.4 RDS or DynamoDB](../dynamodb/#rds-or-dynamodb)).
13. Run the check `part3` ([Check](#check)).
14. Answer questions 1 and 2 and hand in the assignment ([Questions](#questions), [Hand-in](#hand-in)).
15. After the hand-in, delete the database with a final snapshot and terminate the instance. The bucket, the table, the subnet group and the VPC stay for part 4 ([Cost and cleanup](#cost-and-cleanup)).

![The portal in the middle runs on EC2 and reads its settings from /etc/portal.env. At the top, members open it in the browser over HTTP. On the left, it fetches the password from Secrets Manager with PORTAL_DB_SECRET and connects with PORTAL_DB_HOST to the database on RDS, which holds members and announcements. On the right, it stores files under uploads/ in S3 with PORTAL_BUCKET and writes events into DynamoDB with PORTAL_EVENTS_TABLE. A dashed arrow shows the browser fetching a file straight from S3 with a presigned URL. Notice that the settings hold only names and addresses, the password stays in Secrets Manager.](../../../../assets/figures/en/p3c5-portal-data.svg)

:::assignment
The portal keeps its data in AWS services and meets these requirements:

1. The bucket `coe-abc-files-` followed by your account ID carries the tags `course`, `owner` and `part`. Its versioning is on, and so are all four settings of Block Public Access. A lifecycle rule deletes noncurrent versions. At least one file that you uploaded in the portal lies under `uploads/`.
2. The database `coe-abc-db` with PostgreSQL sits in a subnet group of private subnets, is not publicly accessible, and can be reached only from the group `web`. Its automated backups are kept for at least seven days, and RDS manages its password in Secrets Manager. It carries the tags.
3. The table `coe-abc-events` has the partition key `day` and the sort key `at`, is billed per request, carries the tags and holds events of the portal.
4. The portal runs on an instance with your tags and uses PostgreSQL with a verified certificate, S3 and DynamoDB. `/status` reports `ok`.
:::

## Check

The check `part3` tests all four requirements. It reads the bucket, the database with its subnet group and security groups, the table, and the portal's answer at `/status`.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part3
```

A line with `[x]` is met, and a line with `[ ]` says underneath what is missing. Under "Costs", the report lists the running database and the instance. Run the check as often as you like. You hand in a report in which every line is met.

## Questions

Answer these questions in your own words, each in a few sentences. The question marked as a deep dive is optional:

1. A colleague wants to make the database publicly accessible to work on it from their laptop with a client. What speaks against it? How can they reach the database instead?
2. Veloatelier Matte wants to manage its stock of articles, suppliers and orders. The municipality wants to count how often each page of its website is visited per day. Which database do you recommend for each, RDS or DynamoDB? Justify both decisions.
3. Does the bucket's versioning replace a backup? Name a case it protects against. Which case does it not protect against? (deep dive)

## Hand-in

Create the folder `part3/` in your hand-in repo. It holds the report of the check and your answers in `answers.md`. You download the report in CloudShell with "Actions" › "Download file", and the check prints its path at the end of its output. If AI tools helped you, state at the end of `answers.md` what you used them for. Then set the tag `part3` and push it:

```bash
git add part3
git commit -m "Assignment 3"
git tag part3
git push origin main part3
```

If you improve the assignment before your teacher's deadline, set another tag `part3-2`. The newest tag counts.

## Cost and cleanup

The assignment stays cheap if you finish it in one session and clean up as described below. The database is billed by the hour, and so are the instance and its public address. The 20 GB of database storage are billed per month, even while the database is stopped. If you leave the database running, it keeps costing money around the clock.

After handing in, delete the database with a final snapshot, from which you restore it in part 4. RDS deletes the database's secret along with it. Terminate the instance as after assignment 2. The bucket, the table, the subnet group and the VPC stay for part 4.

```bash
aws rds delete-db-instance --db-instance-identifier coe-abc-db --final-db-snapshot-identifier coe-abc-db-final
aws ec2 terminate-instances --instance-ids i-0123456789abcdef0
python3 ~/coe/tools/cleanup.py
```

This time, run the cleanup script without `--delete`, only to see what still costs money by the hour. With `--delete`, it would also delete the bucket with the tag `course=coe`, which you need again in part 4.
