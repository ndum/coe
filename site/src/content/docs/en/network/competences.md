---
title: Competence grid for part 2
description: What you can do after part 2 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 6
---

Use this grid to judge whether you understand networks and servers on AWS. Read each row and solve the task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. Within the Swiss framework curriculum, part 2 mainly serves the competences B7.3 (technical requirements), B9.1 (security concepts), B12.2 (network architecture) and B4.6 (development tools).

| I can … | Task | Look up |
|---|---|---|
| design an address plan for a VPC across two zones | Divide 10.20.0.0/16 into four subnets for two zones and give the number of usable addresses per subnet. | [VPC and subnets](../vpc/#address-plan) |
| tell public from private subnets | Show with the CLI which route table makes a subnet public. | [VPC and subnets](../vpc/#public-and-private-subnets) |
| estimate the cost of NAT gateways and endpoints | Explain how AWS bills a NAT gateway and how you work out the cost of one gateway per zone for a month. | [VPC and subnets](../vpc/#nat-gateways) |
| use security groups that refer to other groups | Explain why a new instance in the group `web` reaches the database right away. | [Security groups](../security-groups/#the-groups-web-and-db) |
| tell security groups from network ACLs | Name two differences and the rule that a network ACL needs for responses. | [Security groups](../security-groups/#network-acls) |
| set up an instance with user data | Explain what the portal's script does and where you find its output. | [EC2 and EBS](../ec2/#user-data) |
| explain the instance profile and IMDSv2 | Describe how the script reads the `owner` tag without a stored key. | [EC2 and EBS](../ec2/#instance-profile-and-imdsv2) |
| tell stopping from terminating | Predict what happens to the portal's address, volume and data in each case. | [EC2 and EBS](../ec2/#stopping-and-terminating) |
| reach an instance without an open port | Open a shell and a port forwarding from your laptop. | [Session Manager](../session-manager/#from-your-laptop) |
| choose the agent's path to AWS | For an instance in a private subnet, argue whether you take a NAT gateway or endpoints. | [Session Manager](../session-manager/#the-path-to-aws) |

In part 3 the portal gets a database in the private subnets and stores its files in S3.
