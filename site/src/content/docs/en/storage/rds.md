---
title: RDS
description: PostgreSQL as a managed database on RDS, the subnet group in the private subnets, access only from the group web, the instance classes and storage of the Learner Lab, backups, Multi-AZ and the way to the database through Session Manager.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"Our members and announcements sit in a file on the portal's server. I want a proper database, with someone taking care of its updates and backups. And nobody on the internet should be able to reach it."
:::

:::goals
After this chapter you can:

- Explain what RDS takes off your hands and what remains your job
- Create a database in the private subnets of your VPC
- Choose the instance class, storage and backups within the limits of the Learner Lab
- Explain Multi-AZ as protection against the failure of a zone
- Reach a private database through Session Manager
:::

## A managed database

RDS runs a database engine such as PostgreSQL, MySQL, MariaDB, Oracle or SQL Server on an instance that AWS manages for you. AWS installs the engine, applies operating system and engine updates during the maintenance window, backs up the database and, with Multi-AZ, fails over to a copy when something breaks. You get an endpoint made of a DNS name and a port, but no shell on the server. The data, the users and permissions inside the database, the tables, the queries and the settings stay your responsibility, as the figure on [shared responsibility](../../basics/security/#shared-responsibility) in [chapter 1.2](../../basics/security/) shows.

## In the Learner Lab

For RDS, the Learner Lab allows only instance classes of the T family in the sizes nano to medium, gp2 storage of up to 100 GB, and On-Demand only. Enhanced Monitoring needs a role that you cannot create in the lab, so turn it off in the console. The CLI leaves it out anyway. For the portal, `db.t4g.micro` with two vCPUs on a Graviton processor and 1 GiB of memory is enough. The class is billed by the hour and the storage per GB and month.

When a session ends, the Learner Lab stops your EC2 instances but may leave a database running, and a running database keeps costing money. That is why you delete it with a final snapshot after the hand-in, as assignment 3 shows. If the assignment stays open past the end of a session, stop the database as in the next section.

## Stopping and starting the database

This section is a deep dive, you don't need it for the assignment. If you spread the work over several sessions, stop the database yourself at the end of every session and start it again at the beginning of the next one. In the test on December 9, 2026, stopping took about four and a half minutes and starting about three and a half. While the database is stopped, the portal reports `degraded` at `/status`. A stopped database costs only its storage, but AWS starts it again on its own after seven days.

```bash
aws rds stop-db-instance --db-instance-identifier coe-abc-db
aws rds start-db-instance --db-instance-identifier coe-abc-db
```

## The subnet group

RDS places a database in the subnets of a subnet group. The group needs subnets in at least two zones, even if the database runs in only one of them. To keep the database out of reach from the internet, the group contains only the private subnets from part 2. The first two commands look up your VPC and its private subnets by the names that the wizard assigned in [chapter 2.1](../../network/vpc/).

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
PRIVATE=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*private*" \
  --query 'Subnets[].SubnetId' --output text)
aws rds create-db-subnet-group --db-subnet-group-name coe-abc-db \
  --db-subnet-group-description "Private subnets of coe-abc-vpc" --subnet-ids $PRIVATE \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=3
```

## Creating the database

The console offers the same settings under "Create database" on one long page. With the CLI, you see every choice on a line of its own. The command uses the security group `db` from [chapter 2.2](../../network/security-groups/), which allows port 5432 only from the group `web`.

```bash
DB_GROUP=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=db \
  --query 'SecurityGroups[0].GroupId' --output text)
aws rds create-db-instance --db-instance-identifier coe-abc-db \
  --engine postgres --db-instance-class db.t4g.micro --allocated-storage 20 --storage-type gp2 \
  --master-username postgres --manage-master-user-password \
  --db-subnet-group-name coe-abc-db --vpc-security-group-ids $DB_GROUP --no-publicly-accessible \
  --no-multi-az --backup-retention-period 7 --storage-encrypted \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=3
aws rds wait db-instance-available --db-instance-identifier coe-abc-db
```

| Setting | Meaning |
|---|---|
| `--engine postgres` | PostgreSQL in the version that RDS suggests, 18.3 on December 9, 2026 |
| `--db-instance-class db.t4g.micro` | The smallest class that is enough for the portal |
| `--allocated-storage 20 --storage-type gp2` | 20 GB of the only storage type the lab allows |
| `--manage-master-user-password` | RDS generates the password and stores it in Secrets Manager, see [chapter 3.3](../secrets/) |
| `--no-publicly-accessible` | The database gets no public address |
| `--no-multi-az` | A single instance without a standby in a second zone |
| `--backup-retention-period 7` | Automated backups are kept for seven days |
| `--storage-encrypted` | The storage is encrypted with the key `aws/rds` |

This command shows the state. The endpoint appears as soon as the database is running.

```bash
aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].[DBInstanceStatus,Endpoint.Address,PubliclyAccessible,BackupRetentionPeriod]' --output text
```

![The VPC coe-abc-vpc with the zone us-east-1a on the left and us-east-1b on the right. At the top, requests from the internet over HTTP and from the laptop through Session Manager reach the portal in the public subnet of us-east-1a, which belongs to the group web. Below it, in the private subnet of the same zone, lies the database coe-abc-db with PostgreSQL in the group db, which accepts port 5432 only from the group web. The private subnet of us-east-1b holds the copy that RDS runs only with Multi-AZ. A band at the bottom shows the subnet group coe-abc-db made of the two private subnets. Notice that no arrow leads from the internet straight to the database.](../../../../assets/figures/en/p3c2-database.svg)

## Backups and snapshots

With backups turned on, RDS takes a snapshot of the database once a day and records the changes in between in logs that it saves every five minutes. Within the retention period of 1 to 35 days, you can therefore create a new database with the state of any point in time, up to about five minutes ago. Backup storage up to the size of the database is free, and beyond that it is billed per GB-month.

Automated backups disappear with the database. A snapshot that you take yourself stays until you delete it. That is why you take a final snapshot when you delete a database. In part 4, you restore the database from the snapshot taken at the end of assignment 3.

:::cc
In CC you described with RPO and RTO how much data an outage may cost and how long it may last, see [RPO and RTO](https://cc.ndum.ch/en/operations/backup/#rpo-and-rto). With the automated backups of RDS, the RPO is a few minutes. The RTO depends on how quickly you start a new database from a backup and switch the application over to it.
:::

## Multi-AZ

With Multi-AZ, RDS runs a standby copy of the database in a second zone and writes every change to it immediately. If the first zone fails, the standby takes over, and after one to two minutes the endpoint points to it. Until then, the standby answers no queries. Multi-AZ costs more, because AWS bills the standby as well. It does not protect you from a wrong command, because the standby executes that command as well. Only backups help there. In part 3, one zone is enough for the portal.

## The way to the database

The database has only a private address in a private subnet. Its DNS name resolves on the internet too, but to that private address, which is reachable only inside the VPC. From the portal's instance you can reach the database because the instance belongs to the group `web`. In a Session Manager shell, check the port with Bash. A client like `psql` follows in [chapter 3.3](../secrets/).

```bash
HOST=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].Endpoint.Address' --output text)
getent hosts $HOST
timeout 3 bash -c "</dev/tcp/$HOST/5432" && echo "port 5432 reachable"
```

From your laptop, a Session Manager port forwarding leads through the instance to the database. The command occupies its terminal for as long as the forwarding runs. In a second terminal, programs on your laptop then reach the database at `localhost:5432`. If that port is already taken on your laptop, for instance by a local PostgreSQL, pick another one for `localPortNumber`.

```bash
HOST=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].Endpoint.Address' --output text)
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters host=$HOST,portNumber=5432,localPortNumber=5432
```

Without a database client, you can test the forwarding with Python. The eight bytes ask PostgreSQL whether it offers TLS, and PostgreSQL answers with the letter `S`.

```bash
python3 -c "import socket; s = socket.create_connection(('localhost', 5432), timeout=5); s.sendall(bytes([0, 0, 0, 8, 4, 210, 22, 47])); print(s.recv(1))"
```

Through the forwarding, a client on your laptop can only check that the database's certificate comes from RDS (`sslmode=verify-ca`). It cannot check the name, because `localhost` is not in the certificate.

::::exercise[Creating the database]
Create the subnet group and the database. How long does RDS take until the database is running? Then read the status, the endpoint, the public accessibility and the backup retention. What do you pay for if you forget the database at the end of a session and it runs for a week?

:::solution
In the test on December 9, 2026, the database was running after a little over ten minutes. The CLI reports `available`, an endpoint of the form `coe-abc-db.` followed by an identifier and `.us-east-1.rds.amazonaws.com`, `False` for public accessibility and `7` for the backups. A week has 168 hours, so you pay for 168 hours of the instance. You pay for the week's storage even while the database is stopped.

:::
::::

::::exercise[The way to the database (deep dive)]
Check port 5432 of the database in a shell on the portal's instance and then in CloudShell. What does `getent hosts` return in both places? Then open the port forwarding from your laptop and test it with Python. Why can you reach the database from the instance and through the forwarding, but not from CloudShell?

:::solution
In both places the name resolves to the same private address, which lies in 10.0.128.0/20 or 10.0.144.0/20. On the instance, Bash prints `port 5432 reachable`. In CloudShell the message does not appear, because no connection comes about. CloudShell runs outside your VPC and has no route to its private addresses. The instance is inside the VPC and in the group `web`, which the group `db` allows on port 5432. The forwarding takes exactly this path. Session Manager carries the connection to the instance, and from there it continues to the database just like the portal's connections, which is why Python prints `b'S'`.
:::
::::
