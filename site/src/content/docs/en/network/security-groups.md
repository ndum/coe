---
title: Security groups
description: Security groups as the stateful firewall of an instance, the groups web and db with a rule that refers to another group, no admin ports open to the internet, and network ACLs for comparison.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"The first thing our members ask is who can get at their data. Everyone may use the portal, but only the portal may use the database. And I don't want a single server where someone on the internet can try out passwords."
:::

:::goals
After this chapter you can:

- Explain how a security group admits traffic and why it is stateful
- Create the groups `web` and `db` and let a rule refer to another group
- Explain why no admin port should be reachable from the internet
- Tell security groups from network ACLs
:::

## Security groups

A security group is a firewall that AWS puts in front of each network interface of an instance. Its rules can only allow traffic, so whatever no rule allows is dropped. A rule names a protocol, a port and a source, either an address range such as 0.0.0.0/0 or another security group. A new group admits no inbound traffic and allows all outbound traffic. Changes apply at once, to running instances as well.

Security groups are stateful. Once a rule lets a request in on port 80, the response may leave without a rule of its own, and the response to a request that the instance sent itself comes back in the same way. You therefore think in connections and only describe who may open one.

An instance can have several security groups, and the rules of all of them add up. An instance launched without a group gets the default group of its VPC. That group admits traffic from every member of the same group, so it is not meant for the portal.

![Two security groups in the VPC. On the left is the internet, from where requests to port 80 pass the group web to the instance with the portal. On the right is the group db, which accepts connections to port 5432 only from members of the group web. A request from the internet to port 5432 and a request to port 22 end at the groups. Notice that the rule of db names no address but the group web.](../../../../assets/figures/en/p2c2-groups.svg)

## The groups web and db

The portal needs two groups. The group `web` admits HTTP on port 80 from the whole internet, since members should reach the portal from anywhere. The group `db` is for the database from part 3 on and admits PostgreSQL on port 5432 only from instances in the group `web`.

That rule refers to a group instead of addresses. When you start more instances with the portal in part 4, they can reach the database right away because they belong to `web`. You never need to know their addresses or keep a list of them. An instance outside the group cannot reach the database, even from the same subnet.

In the console, you create the groups in the EC2 service under "Security Groups" with "Create security group":

1. `web` in the VPC `coe-abc-vpc` with the inbound rule "HTTP", port 80, source "Anywhere-IPv4"
2. `db` in the same VPC with the inbound rule "PostgreSQL", port 5432, source "Custom" with the group `web`

Leave the outbound rules of both groups as they are, and add the tags `course`, `owner` and `part` once more. Afterwards, the console shows the rules of a group in the tab "Inbound rules".

The CLI shows the rules of both groups. `IsEgress` is `True` for outbound rules, and the last column names the source or destination:

```bash
WEB=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values="$VPC" Name=group-name,Values=web --query 'SecurityGroups[0].GroupId' --output text)
DB=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values="$VPC" Name=group-name,Values=db --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 describe-security-group-rules --filters Name=group-id,Values="$WEB","$DB" \
  --query 'SecurityGroupRules[].[GroupId, IsEgress, IpProtocol, FromPort, ToPort, CidrIpv4 || ReferencedGroupInfo.GroupId]' --output table
```

## No admin ports from the internet

SSH on port 22 and RDP on port 3389 open a server up for administration. Scanners find a new public address within minutes and try passwords and known vulnerabilities against it. A rule for 0.0.0.0/0 on port 22 turns the server into a target, even when it accepts keys only. In this course every admin port stays closed. You reach the instance through Session Manager from [chapter 2.4](../session-manager/), which needs no open port, and the check looks for open admin ports in every group of your VPC.

If a member really needs SSH, the rule admits only the single address of their office, such as 198.51.100.17/32, and it goes away once the work is done.

## Network ACLs

On top of the security groups, every subnet can have a network ACL. It checks packets at the border of the subnet and works differently from a security group:

| | Security group | Network ACL |
|---|---|---|
| Applies to | the network interface of an instance | every packet of a subnet |
| Rules | allow only | allow and deny, evaluated in the order of their numbers |
| Responses | allowed automatically | need rules of their own |
| Default | a new group admits nothing | the default ACL lets everything through |

A network ACL keeps no state, so it needs a rule for the responses to the short-lived ports of the clients, the ephemeral ports from 1024 to 65535. Network ACLs come in handy to block whole address ranges for a subnet. In this course the default ACLs stay unchanged and the security groups do the fine-grained work.

::::exercise[Console]
Create the groups `web` and `db` and read their rules with the CLI. How many outbound rules do the two groups have, and what do they allow?

:::solution
Each group has one outbound rule with the protocol `-1` and the destination 0.0.0.0/0, which allows all outbound traffic. The portal's instance needs it to download packages and the portal itself from the internet and to reach Session Manager.
:::
::::

::::exercise[State (deep dive)]
The group `web` has no outbound rule for port 80. Why does the portal's page still reach your browser? What would you have to add if the public subnet had a network ACL of its own that admits only port 80?

:::solution
The group is stateful. It remembers the connection that came in on port 80 and lets the response to it out. A network ACL knows nothing about connections. It would need an outbound rule that allows packets to the ephemeral ports 1024 to 65535 of the clients, otherwise the responses would never arrive.
:::
::::

::::exercise[Access for the municipality (deep dive)]
The IT provider of the municipality of Hinterbüel wants to log in to one of the municipality's servers over SSH and proposes a rule for port 22 from the whole internet. What do you reply?

:::solution
Port 22 stays closed to the internet. The provider gets access through Session Manager with a permission of its own in AWS, so the server needs no open port and every session can be logged. If SSH is unavoidable, the rule admits only the provider's fixed address, such as 198.51.100.17/32. The provider then logs in with a key instead of a password, and the rule is deleted after the job.
:::
::::
