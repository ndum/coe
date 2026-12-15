---
title: Portal in a network of its own (Assignment 2)
description: Assignment 2 completes part 2. The member portal runs on EC2 in a VPC of its own across two zones, reachable over HTTP and through Session Manager, without an open admin port and without a NAT gateway.
sidebar:
  label: Assignment 2
  order: 5
---

:::message[Simone Wyss]
"The board meets next week. Show them the portal in our own network on AWS. Members should reach it from anywhere, but nobody who has no business there should get onto the servers. And nothing should cost money overnight for no reason."
:::

Assignment 2 completes part 2. You bring the exercises of [chapters 2.1](../vpc/) to 2.4 together into one whole and decide for yourself wherever the chapters leave you a choice. You solve the assignment on your own, though you may talk about errors and approaches with others.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive.

1. Read how the VPC is built from its address plan and its public and private subnets and what a NAT gateway costs ([2.1 The VPC](../vpc/#the-vpc), [2.1 Address plan](../vpc/#address-plan), [2.1 Public and private subnets](../vpc/#public-and-private-subnets), [2.1 NAT gateways](../vpc/#nat-gateways)).
2. Create the VPC with the wizard, set its tags with the CLI and do the exercise "Console and CLI" ([2.1 The VPC in the console](../vpc/#the-vpc-in-the-console), [2.1 Reading the VPC with the CLI](../vpc/#reading-the-vpc-with-the-cli)).
3. Create the groups `web` and `db`, read their rules with the CLI and do the exercise "Console" ([2.2 Security groups](../security-groups/#security-groups), [2.2 The groups web and db](../security-groups/#the-groups-web-and-db)).
4. Read why no admin port should be open to the internet and what a network ACL does differently ([2.2 No admin ports from the internet](../security-groups/#no-admin-ports-from-the-internet), [2.2 Network ACLs](../security-groups/#network-acls)).
5. Launch the portal with user data and `LabInstanceProfile` and do the exercise "Portal" ([2.3 User data](../ec2/#user-data), [2.3 Instance profile and IMDSv2](../ec2/#instance-profile-and-imdsv2), [2.3 Launching the portal](../ec2/#launching-the-portal)).
6. Read what volumes cost and how stopping an instance differs from terminating it ([2.3 EBS volumes and snapshots](../ec2/#ebs-volumes-and-snapshots), [2.3 Stopping and terminating](../ec2/#stopping-and-terminating)).
7. Read how Session Manager reaches the instance without an open port ([2.4 Access without an open port](../session-manager/#access-without-an-open-port), [2.4 The path to AWS](../session-manager/#the-path-to-aws)).
8. Open a shell in the console and from your laptop, with the exercises "Shell" and "Port forwarding" ([2.4 A shell in the console](../session-manager/#a-shell-in-the-console), [2.4 From your laptop](../session-manager/#from-your-laptop)).
9. Watch your teacher demonstrate the exercise "Private instance" with a NAT gateway. For the assignment you create no NAT gateway yourself.
10. Run the check `part2` ([Check](#check)).
11. Answer questions 1 and 2 and hand in the assignment ([Questions](#questions), [Hand-in](#hand-in)).
12. After the hand-in, terminate the instance. The VPC, its subnets and the groups stay for part 3 ([Cost and cleanup](#cost-and-cleanup)).

:::assignment
The member portal runs in your VPC on AWS and meets these requirements:

1. The VPC `coe-abc-vpc` with your code has one public and one private subnet in each of us-east-1a and us-east-1b. Only the public subnets have a route to the internet gateway. The VPC has the tags `course` and `owner`.
2. The security group `web` admits HTTP on port 80 from the internet, and the group `db` admits PostgreSQL on port 5432 only from the group `web`. No group in the VPC opens an admin port to the internet.
3. The portal runs on an instance in a public subnet with `LabInstanceProfile`, IMDSv2 and the tags `course` and `owner`. It answers over HTTP and shows your code.
4. Session Manager reaches the instance.
5. No NAT gateway is left.
:::

## Check

The check `part2` tests all five requirements. It runs in CloudShell and only reads:

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part2
```

A line with `[x]` is met, and a line with `[ ]` says underneath what is missing. Under "Costs", the report lists everything in your account that is billed by the hour. That does not count toward the assignment but reminds you to clean up. Run the check as often as you like. You hand in a report in which every line is met.

## Questions

Answer these questions in your own words, each in a few sentences. The question marked as a deep dive is optional:

1. The group `db` admits connections only from the group `web`. Why does the database still belong in a private subnet?
2. An instance of Treuhand Aaregg sits in a private subnet and needs updates from the internet for half an hour every night. Compare the cost of a NAT gateway that runs all month with one that you create only for the updates. Which solution do you recommend? What speaks against it?
3. What does a security group check, and what does a network ACL check? Name a case in which you would add a network ACL. (deep dive)

## Hand-in

Create the folder `part2/` in your hand-in repo. It holds the report of the check and your answers in `answers.md`. You download the report in CloudShell with "Actions" › "Download file", and the check prints its path at the end of its output. Then set the tag `part2` and push it:

```bash
git add part2
git commit -m "Assignment 2"
git tag part2
git push origin main part2
```

If you improve the assignment before your teacher's deadline, set another tag `part2-2`. The newest tag counts.

## Cost and cleanup

Most of what the assignment costs goes to the instance with its public address. If you do the deep-dive exercise "Private instance", its NAT gateway comes on top for the few minutes it runs. After handing in, terminate the portal's instance, or the Learner Lab will start it again in every new session. The VPC, its subnets and the security groups cost nothing and stay for part 3. The cleanup script shows you what still costs money and deletes it once you confirm:

```bash
python3 ~/coe/tools/cleanup.py
python3 ~/coe/tools/cleanup.py --delete
```
