---
title: Regions and zones
description: The regions, Availability Zones and edge locations of AWS, choosing a region by latency, price, law and services, the Zurich region and the two regions of the Learner Lab.
sidebar:
  order: 1
---

:::message[Beat Kläy]
"Before any member moves, the board wants a briefing. Where would our data be, who would be responsible for what, what does it cost and what does the law allow? Start with the first question. Where are the data centers of AWS anyway?"
:::

:::goals
After this chapter you can:

- Tell regions, Availability Zones and edge locations apart
- Explain why an application is spread over at least two zones
- Choose a region by latency, price, law and services
- List regions and zones with the CLI
:::

## Regions

A region is a geographic area in which AWS runs several data centers. Each region is separate from the others. Whatever you create in a region stays there until you copy it to another region yourself. Most services, such as EC2 or RDS, work per region, while a few, such as IAM, apply to the whole account. Each region has a code such as `us-east-1` and a name such as "US East (N. Virginia)". In December 2026, AWS lists 39 regions with 124 Availability Zones. They include two regions for US government agencies, two in China and the AWS European Sovereign Cloud in Germany. A regular account can use 34 of them.

Some regions only become usable in an account after someone enables them explicitly. The Zurich region with the code `eu-central-2` is one of them. AWS opened it on November 8, 2022, and its three Availability Zones are located in the Zurich area.

## Availability Zones

An Availability Zone consists of one or more data centers with their own power, cooling and network connections. Every region has at least three zones, us-east-1 has six and us-west-2 has four. A fire or a power outage therefore hits only one zone, and an application running in two zones survives the loss of one of them. You will build the portal this way in part 4.

![The region us-east-1 in Northern Virginia with three of its six Availability Zones us-east-1a, us-east-1b and us-east-1c. Each zone consists of one or more data centers with their own power and cooling. A low-latency network connects the zones, and the data stays in the region. From part 4 on the portal runs in two zones, so it survives the loss of one zone. Notice that a zone can be more than one data center.](../../../../assets/figures/en/p1c1-regions.svg)

In older accounts, AWS maps zone names such as `us-east-1a` to physical zones separately for each account, which spreads the load across the zones. Accounts opened since November 2025 all get the same mapping. The reliable way to identify a zone across accounts is its ID, such as `use1-az1`. In the course's test account, for example, `us-east-1c` belonged to the ID `use1-az4`.

## Edge locations and Local Zones

Edge locations are data centers outside the regions. The CloudFront service uses them to deliver content such as images and videos close to the people who request it. In December 2026, AWS lists more than 750 of these locations, which are also called points of presence. Local Zones bring selected services such as EC2 closer to large cities, and each of them belongs to a region. Neither plays a role for the members of Wolkenwerk Bern in this course, but you should know both.

## Choosing a region

You choose the region for an application by four questions. The answers often pull in different directions, and then you weigh them.

| Criterion | Question | Example at Wolkenwerk Bern |
|---|---|---|
| Latency | How close are the users? | The customers of the bicycle shop are in Switzerland. Zurich answers them faster than Virginia. |
| Price | What does the same service cost in this region? | A t3.micro instance costs more per hour in Zurich than in us-east-1. |
| Law | Where may the data be stored? | The data of the Rosenweg practice should not leave Switzerland, see [chapter 1.5](../data-protection/). |
| Services | Are all required services and instance types available? | Not every region offers every service and instance type. Check this before you decide. |

The Learner Lab only offers us-east-1 and us-west-2, so the course works in Virginia, even though Wolkenwerk Bern would rather pick Zurich for production. You compare prices for Zurich without an account in the Pricing Calculator from [chapter 1.3](../costs/).

## Regions and zones with the CLI

The CLI shows you which regions exist and whether they are enabled in your account. With `--all-regions`, the regions that still need to be enabled appear as well.

```bash
aws ec2 describe-regions --all-regions --query 'Regions[].[RegionName,OptInStatus]' --output table
aws ec2 describe-availability-zones --query 'AvailabilityZones[].[ZoneName,ZoneId,State]' --output table
```

`opt-in-not-required` means the region is open in every account, `not-opted-in` means someone has to enable it first. You cannot enable regions in the Learner Lab, so AWS returns an error when you ask for the zones of Zurich there. On December 9, 2026, the first command listed 34 regions in the test account.

::::exercise[Regions and zones (deep dive)]
List the regions and their status. Then show the zones of us-east-1 and, with `--region us-west-2`, the zones of us-west-2. Compare the IDs of your zones with someone in your class. Finally, look up the price of a t3.micro instance in us-east-1 and in Zurich in the Pricing Calculator or on the EC2 pricing page.

:::solution
Zurich `eu-central-2` has the status `not-opted-in`, while us-east-1 and us-west-2 are open. us-east-1 has six zones from `us-east-1a` to `us-east-1f`, and us-west-2 has four. The same ID belongs to the same zone in every account. In accounts opened before November 2025, the same name may point to a different zone. A t3.micro instance with Linux costs more per hour in Zurich than in us-east-1. For a month, multiply the hourly price by 730 hours.
:::
::::
