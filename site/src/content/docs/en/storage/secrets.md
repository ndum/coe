---
title: Secrets Manager
description: The database password that RDS manages in Secrets Manager, reading it with the permissions of LabRole, rotation, keeping secrets out of code and user data, and the portal with PostgreSQL on RDS.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"The database password must not appear in the code or in an e-mail. Whoever needs it should be able to fetch it. And it should change regularly without taking the portal down."
:::

:::goals
After this chapter you can:

- Explain why passwords do not belong in code, user data or a repo
- Read a secret with the CLI and name the permissions it takes
- Trigger the rotation of a password and assess its effects
- Connect the portal to the database on RDS
:::

## The password from RDS

With `--manage-master-user-password`, RDS generated a random password for the user `postgres` in [chapter 3.2](../rds/) and stored it as a secret in Secrets Manager. Nobody has ever seen or typed it. The secret is named `rds!db-` followed by an identifier, belongs to RDS and holds the user name and password as JSON. Secrets Manager encrypts it with the KMS key `aws/secretsmanager`.

```bash
SECRET=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
aws secretsmanager describe-secret --secret-id $SECRET \
  --query '[Name,RotationEnabled,RotationRules.AutomaticallyAfterDays]' --output text
aws secretsmanager get-secret-value --secret-id $SECRET --query SecretString --output text
```

The last command prints the password in plain text. Run it only in your own shell and don't paste its output anywhere.

## Permission to read

To read a secret, you need the permission `secretsmanager:GetSecretValue` for that secret. If it is encrypted with a KMS key of your own, you also need `kms:Decrypt` for that key. In the Learner Lab, `LabRole` may read the secrets of the account, so every instance with `LabInstanceProfile` can get at every password in Secrets Manager. In an account of your own, the portal would get a role that may read this one secret and nothing else, following the principle of [least privilege](../../basics/security/#least-privilege) from [chapter 1.2](../../basics/security/). CloudTrail also records every access in its event history.

## Rotation

RDS changes the password of a managed secret by itself, every seven days by default. After that, only the new password works. An application that reads the password once at startup and keeps it can no longer open new connections after a rotation. That is why the portal reads the secret on its first connection and once more whenever a login fails, which lets it survive a rotation without a restart. You can also trigger a rotation right away. In the test on December 9, 2026, it took a little over a minute, after which `describe-secret` showed the new time under `LastRotatedDate`.

```bash
aws secretsmanager rotate-secret --secret-id $SECRET
aws secretsmanager describe-secret --secret-id $SECRET --query LastRotatedDate --output text
```

## Secrets outside the code

Passwords, keys and tokens do not belong in code, in a repo or in user data. A repo forgets nothing, and a password stays in its history even if you delete it in the next commit. Anyone with read access to the instance in the console can read its user data, and so can every program on the instance through the metadata service. That is why `/etc/portal.env` holds only the ARN of the secret and never the password. Settings without secrets, such as the name of the bucket, may go in that file.

AWS bills a secret per month, prorated by the hour. For settings that are not secret, the Parameter Store of Systems Manager offers standard parameters at no charge.

## The portal with RDS

With `PORTAL_DB_HOST` and `PORTAL_DB_SECRET`, the portal keeps its data in PostgreSQL instead of SQLite. On its first start, it creates its database `portal` with the tables and the four members of the case. It connects over TLS and verifies the database's certificate against the RDS certificates that the user data script downloaded in [chapter 2.3](../../network/ec2/). Add both settings in the Session Manager shell on the instance.

```bash
DB=coe-abc-db
HOST=$(aws rds describe-db-instances --db-instance-identifier $DB --query 'DBInstances[0].Endpoint.Address' --output text)
SECRET=$(aws rds describe-db-instances --db-instance-identifier $DB --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
printf 'PORTAL_DB_HOST=%s\nPORTAL_DB_SECRET=%s\n' $HOST $SECRET | sudo tee -a /etc/portal.env
sudo systemctl restart portal
curl -s localhost/status
```

## The client psql

This section is a deep dive, you don't need it for the assignment. The client `psql` lets you look into the database. Python takes the password from the secret's JSON and puts it into the variable `PGPASSWORD`, which `psql` reads.

```bash
sudo dnf install -y postgresql18
export PGPASSWORD=$(aws secretsmanager get-secret-value --secret-id $SECRET --query SecretString --output text \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["password"])')
psql "host=$HOST dbname=portal user=postgres sslmode=verify-full sslrootcert=/opt/portal/rds-ca.pem" \
  -c 'SELECT name, sector FROM members'
```

::::exercise[Portal with a database]
Add the endpoint and the secret to `/etc/portal.env` and restart the portal. What does `/status` report for the database? Add a new member under "Members" in the portal. What happens to the announcements you wrote in the portal before the switch?

:::solution
For `database`, `/status` reports the kind `postgresql`, `ok`, and `verified` for TLS. The new member shows up under "Members" next to the four members of the case. The portal no longer shows the earlier announcements. They remain in the SQLite file on the instance's volume, while the portal starts over in PostgreSQL with the four members and the first announcement of the case. If you want to keep old data, you have to move it yourself.
:::
::::

::::exercise[Members in PostgreSQL (deep dive)]
Install `psql` on the instance as in "The client psql" and look up the member you added in the exercise "Portal with a database". Which table holds it?

:::solution
The new member sits with its name and sector in the table `members` of the database `portal`, next to the four members of the case. On the instance, `psql` with `sslmode=verify-full` also checks the name in the database's certificate.
:::
::::

::::exercise[Rotation (deep dive)]
Trigger a rotation and wait until `LastRotatedDate` shows the new time. Then add another member in the portal. Does that work? What does `sudo journalctl -u portal -n 20` show? What happens to `psql` and the password that is still in `PGPASSWORD`?

:::solution
The new member appears as before. The log contains the line `login failed, reading the password again from Secrets Manager`. The first login with the old password failed, so the portal fetched the new password and logged in with it. `psql`, on the other hand, reports `password authentication failed for user "postgres"`, because the old password in `PGPASSWORD` is no longer valid. Read it again from Secrets Manager with the command above.
:::
::::
