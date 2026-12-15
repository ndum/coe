---
title: VPC and subnets
description: A VPC of your own for the member portal with public and private subnets in two Availability Zones, route tables, an internet gateway, NAT gateways and gateway endpoints.
sidebar:
  order: 1
---

:::message[Simone Wyss]
"Before the board decides on the first members, it wants to see our member portal running on AWS. Start small, with one server in a network of our own. But plan the network so that a database and a second zone will fit into it later without a rebuild."
:::

:::goals
After this chapter you can:

- Design a VPC with an address plan across two Availability Zones
- Tell public from private subnets by their routes
- Explain what internet gateways, NAT gateways and gateway endpoints are for and what they cost
- Create a VPC in the console and read it with the AWS CLI
:::

## The VPC

A virtual private cloud (VPC) is a logically isolated network in one region. It belongs to your AWS account, and no other account sees its traffic. A VPC spans every Availability Zone of its region, while each of its subnets lives in exactly one zone. An application that runs in two zones therefore needs at least two subnets.

Every region comes with a default VPC that has the range 172.31.0.0/16 and one public subnet per zone. It is handy for quick tests, because every new instance in it gets a public address right away. The portal gets a VPC of its own instead. There you decide which subnets reach the internet, and the portal stays apart from everything else you try out.

![The VPC coe-abc-vpc with the range 10.0.0.0/16 in the region us-east-1. The zone us-east-1a is on the left, us-east-1b on the right, each with a public subnet at the top and a private subnet below. At the top the internet gateway connects the public subnets to the internet, because their route table sends 0.0.0.0/0 to the gateway. The private subnets have only the route local. The portal runs in the public subnet of us-east-1a, and the private subnets leave room for the database from part 3. The dashed arrow leads from the private subnet to a NAT gateway that exists only during the exercise in chapter 2.4. Notice that the routes alone make a subnet public or private.](../../../../assets/figures/en/p2c1-vpc.svg)

## Address plan

A VPC gets an IPv4 range in CIDR notation, from a /28 with 16 addresses up to a /16 with 65,536. The range cannot grow later. You can only add more ranges to the VPC, so plan generously. Most VPCs use a private range from [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918) such as 10.0.0.0/16. If the VPC is ever connected to the cooperative's own network over a VPN, the ranges of the two networks must not overlap.

The subnets divide up the range of the VPC. AWS reserves five addresses in every subnet: the network address, the next three for the VPC router, the DNS server and future use, and the last address of the range. That leaves 4,091 usable addresses in a /20 and 251 in a /24. For the portal, the wizard in the console proposes this plan:

| Subnet | Zone | Range | Purpose |
|---|---|---|---|
| public1 | us-east-1a | 10.0.0.0/20 | the portal, later the load balancer and NAT gateways |
| public2 | us-east-1b | 10.0.16.0/20 | the second zone for load balancing and Auto Scaling from part 4 on |
| private1 | us-east-1a | 10.0.128.0/20 | the database from part 3 on |
| private2 | us-east-1b | 10.0.144.0/20 | the database's second zone |

Everything from 10.0.32.0 to 10.0.127.255 stays free for more subnets.

## Public and private subnets

The route table of a subnet decides whether it is public. Every route table contains the route `local` for the range of the VPC, so all subnets can reach each other. A table that also sends 0.0.0.0/0 to an internet gateway makes its subnets public, and without that route they are private. Each subnet is associated with exactly one route table. A subnet without an association of its own uses the main route table of the VPC.

The internet gateway connects the VPC to the internet. AWS runs it redundantly and without a bandwidth limit, and the gateway itself is free. It translates the private address of an instance to the instance's public IPv4 address and back, so an instance in a public subnet reaches the internet only if it has a public address. Since February 2024, AWS charges for every public IPv4 address by the hour, whether it carries traffic or not.

Nobody on the internet can reach an instance in a private subnet, which is why the database moves there in part 3. Now and then a private instance needs to reach the internet itself, though, for updates or to call an AWS service.

## NAT gateways

A NAT gateway sits in a public subnet and has a fixed public address, an Elastic IP address. The route table of the private subnets sends 0.0.0.0/0 to it. The NAT gateway replaces the source address of outgoing packets with its own, and the replies come back over the same connection. Connections that start on the internet still cannot reach the private instances. Such a NAT gateway in zonal mode lives in a single zone. If that zone fails, the private subnets in the other zone lose their way out as well, so production networks run one NAT gateway per zone. In regional mode, AWS spreads a NAT gateway across all zones with instances and bills it per zone.

A NAT gateway is billed by the hour, plus for every GB it processes. A forgotten NAT gateway therefore costs money every hour, even without any data, and its Elastic IP address comes on top. Unlike an EC2 instance, it keeps running after your Learner Lab session ends and keeps spending your budget. Your VPC therefore has no NAT gateway. Only the deep-dive exercise "Private instance" in [chapter 2.4](../session-manager/) creates one for a few minutes and deletes it right afterwards.

:::cc
In CC you built the internal network of your cloud yourself, with a gateway and source NAT on the front-end, see [Virtual networks](https://cc.ndum.ch/en/iaas/networks/). In a VPC, AWS runs these parts for you. The route `local` connects the subnets the way the bridge connected the VMs, and a NAT gateway does what the `masquerade` rule did in CC. You will not find a VXLAN overlay in a VPC, because AWS keeps the networks of different accounts apart inside its own infrastructure.
:::

## Gateway endpoints

S3 and DynamoDB offer gateway endpoints. A gateway endpoint is an entry in a route table that lets instances reach these two services without the internet and without a NAT gateway, and it costs nothing. All other services use interface endpoints. An interface endpoint places a network interface with a private address in each zone and is billed by the hour for every zone. [Chapter 2.4](../session-manager/) shows when they are still worth it.

## The VPC in the console

The wizard "VPC and more" creates the VPC, its subnets, route tables and internet gateway in one go. Its preview shows how the parts connect before anything is created. In the console, open the VPC service, choose "Create VPC" and then "VPC and more".

1. Under "Name tag auto-generation", enter `coe-` followed by your code, for example `coe-abc`. The wizard derives the names of all parts from it.
2. The IPv4 range is `10.0.0.0/16`, without IPv6.
3. Choose two Availability Zones, two public subnets and two private subnets.
4. Set "NAT gateways" to "None" and "VPC endpoints" to "None" as well.
5. Leave both DNS options turned on.

With these settings, the preview shows four subnets in two zones, three route tables and the internet gateway.

"Create VPC" builds the network. The VPC with its subnets and route tables is free, so it can stay until the end of the course.

## Reading the VPC with the CLI

The console shows each part on its own page. The AWS CLI shows in a few lines how they fit together. First look up the VPC by its name and keep its ID in a variable. Then give it the tags from [chapter 0.4](../../start/tags/), which the check uses to find it. Where the commands still say "abc", replace it with your code.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
aws ec2 create-tags --resources "$VPC" --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=2
```

This lists the subnets with their zones and ranges:

```bash
aws ec2 describe-subnets --filters Name=vpc-id,Values="$VPC" \
  --query 'Subnets[].[Tags[?Key==`Name`]|[0].Value, AvailabilityZone, CidrBlock]' --output table
```

The route tables reveal which subnets are public. Each line shows one table with its routes as destination and target:

```bash
aws ec2 describe-route-tables --filters Name=vpc-id,Values="$VPC" \
  --query 'RouteTables[].[Tags[?Key==`Name`]|[0].Value, join(`", "`, Routes[].join(`" -> "`, [DestinationCidrBlock, GatewayId || NatGatewayId]))]' \
  --output table
```

::::exercise[Console and CLI]
Create the VPC with the wizard, set its tags with the CLI and list its subnets and route tables. How can you tell the public subnets from the output? Which route table applies to a subnet that you add later without an association?

:::solution
The table `coe-abc-rtb-public` has the route `0.0.0.0/0 -> igw-…` next to `10.0.0.0/16 -> local`, while the two private tables have only `local`. The console lists the subnets of each table under "Subnet associations". The line without a name is the main route table, and every new subnet without an association uses it. The wizard leaves the main route table without a route to the internet, so a new subnet starts out private and cannot become public by accident.
:::
::::

::::exercise[Address plan (deep dive)]
The cooperative may later add applications of several members with up to 300 servers in total to the same VPC, spread across two zones. Does the plan of this chapter leave enough room? Which subnets would you add?

:::solution
There is enough room. The four /20 subnets take 16,384 of the 65,536 addresses of the VPC. The cooperative needs up to 150 addresses per zone, so a /24 with 251 usable addresses would barely do. Two private /23 subnets with 507 usable addresses each leave a reserve, for example 10.0.32.0/23 in us-east-1a and 10.0.34.0/23 in us-east-1b. The new ranges must not overlap any existing subnet.
:::
::::
