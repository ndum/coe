---
title: Analyzing costs
description: Costs by service and day in Cost Explorer, tags for cost allocation and their limits in the lab, the budget of the lab, Trusted Advisor, the estimate of part 1 next to the real costs, and what remains after the cleanup.
sidebar:
  order: 4
---

You work through this chapter at the start of the project, in its first session. You don't need it for assignment 7.

:::message[Beat Kläy]
"In part 1, you showed the board what a web shop on AWS would cost. The portal has been running for weeks now. What did it really cost? Was the estimate right? And what will it cost us once you're done and only the data is left?"
:::

:::goals
After this chapter, you can:

- Break down the costs of your account by service and day in Cost Explorer
- Explain when tags allocate costs and why that doesn't work in the lab
- Place the budget and Trusted Advisor as further sources
- Compare an estimate with the real costs and explain the differences
- Work out what still costs money after the cleanup
:::

:::cc
In CC, you worked out a full cost calculation of what your own cluster costs per year, with hardware, power and labor, see [Full cost](https://cc.ndum.ch/en/operations/cost/#full-cost). You also hunted for resources that do nothing and still cost money, see [Idle resources](https://cc.ndum.ch/en/operations/cost/#idle-resources). AWS hands you the cost per service ready-made, but your own work doesn't appear on any AWS bill.
:::

## Cost Explorer

Cost Explorer shows the costs of your account by service, region, usage type or tag. In the console, open "Billing and Cost Management" and then Cost Explorer. Pick the weeks of the course as the time range, "Daily" as the granularity and group by "Service". The data lags by up to a day, so what you built today shows up tomorrow.

In the lab, the credit of your course pays for all usage. AWS therefore books a credit of the same amount against every charge, and without a filter Cost Explorer shows nothing but zeros. In the console, select only "Usage" under "Charge type". That filter appears only after you expand the additional filters. The CLI requests filter on `RECORD_TYPE` for the same reason.

The console is free, but the Cost Explorer API bills every request. A report from the CLI is still handy when you want to process the numbers further. This request adds up the costs per service over the whole range, and the end date is not included:

```bash
aws ce get-cost-and-usage --time-period Start=2026-10-01,End=2026-12-11 \
  --granularity MONTHLY --metrics UnblendedCost \
  --filter '{"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Usage"]}}' \
  --group-by Type=DIMENSION,Key=SERVICE \
  --query 'ResultsByTime[].Groups[].[Keys[0],Metrics.UnblendedCost.Amount]' --output text \
  | awk -F'\t' '{sum[$1] += $2} END {for (s in sum) if (sum[s] >= 0.01) printf "%8.2f  %s\n", sum[s], s}' | sort -rn
```

This request shows the total per day:

```bash
aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2026-12-11 \
  --granularity DAILY --metrics UnblendedCost \
  --filter '{"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Usage"]}}' \
  --query 'ResultsByTime[].[TimePeriod.Start,Total.UnblendedCost.Amount]' --output text
```

In the test account of the course, the two requests on December 11, 2026 showed the costs of December 9 and 10. RDS cost the most, followed by "EC2 - Other", the load balancer and CloudWatch. Behind "EC2 - Other" were mostly the hours of a NAT gateway and the CPU credits of the t3 instances in the load test, behind CloudWatch the dashboard and the metrics. December 11 didn't show up yet.

## Tags for cost allocation

Since part 0, every resource has carried the tags `course`, `owner` and `part`. In an account of your own, you would activate `part` as a **cost allocation tag** in billing, and Cost Explorer could then group the costs by part. Only the management account of an organization or an account outside any organization can activate such a tag. It takes effect after up to 24 hours and only for costs incurred from then on.

Your lab account belongs to an organization as a linked account, so even `aws ce list-cost-allocation-tags` reports "Linked account doesn't have access to cost allocation tags". You allocate your costs to the parts by date instead. The tags in your hand-in repo show when you handed in which assignment:

```bash
cd ~/coe-abc
git log --tags --simplify-by-decoration --format='%ad %D' --date=short
```

## Budget and Trusted Advisor

You know the budget at the top of the lab from [chapter 0.2](../../start/lab/). It shows how much of the whole amount is left and lags eight to twelve hours behind. It is good for keeping an eye on the total, but it doesn't show where the costs come from.

AWS Trusted Advisor checks an account against AWS recommendations, for example whether instances are barely used, whether volumes lie around without an instance or whether a quota will soon be reached. Which checks it shows depends on the support plan of the account. With Basic Support, you get the service quotas and some security checks, while the cost optimization checks belong to the higher plans. The Readme of the lab still recommends looking for savings there. In the test of December 13, 2026, though, the console showed no checks at all under "Trusted Advisor" and reported `AccessDeniedException` for `support:DescribeTrustedAdvisorChecks`. The lab denies the API as well. `aws trustedadvisor list-checks` reports that the support level isn't sufficient, and `aws support describe-trusted-advisor-checks` isn't allowed for your role.

## Estimate and reality

In assignment 1, you estimated a web shop with two t3.small instances, a load balancer and a db.t4g.micro database for a full month. The portal in parts 4 to 6 had almost the same building blocks but only ran during your sessions. To compare estimate and reality, scale the measured cost of one hour up to a month of 730 hours and compare item by item.

| Item | Estimate from part 1 | Portal in part 6 |
|---|---|---|
| Compute | two t3.small instances | two tasks with 0.25 vCPU and their public addresses |
| Load balancer | one load balancer with 50 GB | one load balancer |
| Database | db.t4g.micro with 20 GB gp3 | db.t4g.micro |

Take the amounts of the estimate from your export in `~/coe-part1/` and the measured costs of the portal from Cost Explorer. Differences usually have simple reasons. Estimates tend to miss items such as public IPv4 addresses, snapshots, logs or the KMS key. The load is an assumption, and in the lab the stack only runs a few hours a week instead of 730 hours a month.

::::exercise[Cost per part]
In Cost Explorer, group the costs of your account by service and day, from the start of the course until yesterday. Use the tags in your hand-in repo to assign the days to parts 2 to 7. Which part cost the most? Which service contributed the most?

:::solution
Filter on "Usage" as above and group by service and day. The days of part 0 and part 1 cost almost nothing. From part 3 on, the database adds its cost, and it keeps paying for its storage while it's stopped. That's why parts 3 and 4 usually lead, followed by parts 5 to 7, where every session ends with `tofu destroy`. The largest service is usually RDS, followed by the load balancer, the public IPv4 addresses and CloudWatch. In the test account of the course, RDS was the largest item. A forgotten NAT gateway or a load balancer left running overnight stands out as a single expensive day.
:::
::::

## After the cleanup

At the end of assignment 7, you tore down everything that costs money by the hour. Some things remain, though, because you need them for the project or because they are waiting for deletion. They cost according to their size:

| What remains | Cost |
|---|---|
| Buckets for the state and the files, S3 Standard | per GB per month |
| Images in the ECR repository | per GB per month |
| Snapshots of the database | per GB per month |
| KMS key while it waits for deletion | nothing |

The check `part7` with `--final` showed how large each piece is. You deleted the bucket of the trail, because nobody can read its logs once the key is deleted.
