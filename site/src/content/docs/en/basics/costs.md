---
title: Costs
description: The pricing models On-Demand, Savings Plans, Reserved Instances and Spot, the cost drivers, the Free Tier in the Learner Lab, the Pricing Calculator, an own cloud compared with AWS, support and billing tools.
sidebar:
  order: 3
---

:::message[Beat Kläy]
"We bought our servers once, and since then we pay for power, space and your working hours. At AWS, it seems you pay for every hour and every gigabyte. Before we quote a price to any member, I want to understand what drives the bill."
:::

:::goals
After this chapter you can:

- Tell the pricing models of AWS apart and pick the right one for a workload
- Name the cost drivers of an application
- Create, share and export an estimate in the Pricing Calculator
- Compare the cost of an own cloud with the cost of AWS
- Place the tools for support and billing
:::

## Pricing models

AWS sells the same computing power on different terms. The more you commit to, or the more interruptions you accept, the cheaper it gets.

| Model | How it works | Fits |
|---|---|---|
| On-Demand | You pay for the running time without any commitment, EC2 with Linux by the second with a one-minute minimum. | Changing load, tests and everything in the Learner Lab |
| Savings Plans | You commit to a fixed amount per hour for one or three years and get a discount in return. | A steady base load, even when the instance types change |
| Reserved Instances | You reserve an instance type for one or three years, also at a discount. | A steady load on a fixed type, also for databases in RDS |
| Spot | You use spare capacity of AWS at the steepest discount. AWS can take the instance back with a two-minute warning. | Work that tolerates an interruption, such as overnight reports |

You pay for Savings Plans and Reserved Instances all upfront, partially upfront or with no upfront payment. The Learner Lab offers On-Demand only. For the members of Wolkenwerk Bern, a Savings Plan only pays off once an application runs steadily for more than a year.

## Cost drivers

Almost every AWS bill is made of four kinds of cost.

| Cost driver | Unit | Examples |
|---|---|---|
| Running time | Hours or seconds | t3.small instance, Application Load Balancer |
| Storage | GB per month | gp3 volume, S3 Standard |
| Requests | Per request or per million | Requests to S3, invocations of Lambda |
| Data transfer | Per GB | Inbound free, billed between zones in each direction and out to the internet |

AWS gives a free monthly allowance for data transfer out to the internet, added up across all services and regions. Running time and storage are easy to predict. Requests and data transfer depend on the users and are the most likely to surprise you.

## The Free Tier and the Learner Lab

Since July 15, 2025, new AWS accounts receive credits and can earn more by taking first steps in individual services. On the free plan, you can use them for six months or until the credits run out. After that, AWS closes the account, and whoever switches to the paid plan within 90 days keeps their data. Older accounts stay in the previous Free Tier with 12-month offers and always-free allowances. Neither AWS nor the Learner Lab Readme says whether the Free Tier applies to AWS Academy accounts. Plan the course without it, so every bit of usage comes out of your budget.

## The Pricing Calculator

The [AWS Pricing Calculator](https://calculator.aws/) estimates the cost of an application before you build it. It runs in the browser and needs no sign-in. For each service, you choose the region and the values of your workload, such as the number and type of instances, gigabytes and data transfer. You can collect services in groups, for example one group per region. The calculator works out the cost per month and for twelve months.

"Share" gives you a public link that stays valid for one year. For this, AWS stores the estimate on its public servers, and anyone with the link can read it. If you change the estimate afterwards, saving it creates a new link. You can export the estimate as CSV, PDF or JSON. The JSON export names the regions as the screen does, such as "Europe (Zurich)".

An estimate is only as good as its assumptions. Write down where your values come from, for example from measurements or from the member's experience.

## Own cloud or AWS

This section is a deep dive, you don't need it for the assignment. An own cloud first needs investments in servers, network and setup, followed by operating costs for power, space, maintenance and working hours. At AWS almost all costs are operating costs, billed by usage. The two can be compared through the total cost over several years, the total cost of ownership. On both sides it includes the working hours of the platform team.

AWS pays off where the load changes a lot or is only needed for a short time, such as the spring Saturdays of the bicycle shop. A steady, well-used base load is often cheaper in an own cloud, especially when the servers are already paid for, which is why many organizations combine the two. AWS also adds items that an own cloud covers differently, such as data transfer out to the internet, which AWS bills per GB, and support.

:::cc
In CC you split the cost of the own cloud into investments and operating costs and met showback, see [Sovereignty, law and cost](https://cc.ndum.ch/en/basics/sovereignty/#cost). You need exactly this split to compare it with AWS.
:::

## Support and billing

This section is a deep dive, you don't need it for the assignment. AWS offers support in tiers whose price depends on usage. Since December 2025, they are called Basic, Business Support+, Enterprise Support and Unified Operations. The earlier plans Developer, Business and Enterprise On-Ramp end on January 1, 2027. Basic comes with every account. For the other tiers you pay the higher of two amounts, a minimum fee per month or a share of your monthly AWS charges. AWS bills Business Support+ per account. If a member has only small AWS charges, the share comes to less than the minimum fee, so the member pays the minimum.

AWS offers several tools for billing. Cost Explorer shows the costs of past months by service, region or tag and forecasts the coming ones. AWS Budgets sends an email when costs reach a threshold or are forecast to reach it. Cost Anomaly Detection reports unusual spikes. To split costs by member, someone activates tags such as `owner` as cost allocation tags. In the Learner Lab you see your budget at the top of the lab, with the delay from [chapter 0.2](../../start/lab/).

::::exercise[Estimate for a small web application (deep dive)]
Create an estimate in the Pricing Calculator for the member portal as it runs in part 2. In us-east-1 it needs a t3.micro instance with Linux running all month, a gp3 volume with 8 GB and a public IPv4 address. What does the portal cost per month? Which item surprises you?

:::solution
The instance costs 730 hours times its price per hour, and so does the public IPv4 address. The volume costs 8 GB times the price per GB per month. The calculator adds up the three items. The address usually surprises people, because AWS bills it by the hour, separately from the instance. In the calculator you find it under Amazon VPC, not under EC2.
:::
::::

::::exercise[Choosing a pricing model (deep dive)]
Which pricing model fits each of these workloads? The member portal has been running day and night for a year. At the end of each month, Treuhand Aaregg runs reports for a few hours that can be restarted. On spring Saturdays, the bicycle shop's web shop needs three times as many servers as usual.

:::solution
A Savings Plan or a Reserved Instance for one year fits the portal, because its load is steady and known. The reports of the Treuhand tolerate interruptions and suit Spot. You cover the peaks of the bicycle shop with On-Demand and Auto Scaling, while a Savings Plan could carry the shop's base load.
:::
::::
