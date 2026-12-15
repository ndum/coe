---
title: Briefing for the board (Assignment 1)
description: Assignment 1 completes part 1. You estimate the cost of the web shop in two regions and decide for the bicycle shop and the practice whether their data may go to AWS.
sidebar:
  label: Assignment 1
  order: 6
---

:::message[Beat Kläy]
"At its next meeting, the board decides whether the bicycle shop moves to AWS as our first member. I need a briefing that makes sense to people who never studied computer science. What does it cost? May the shop's data go to AWS at all? The Rosenweg practice also wants to know whether the Zurich region would be enough for it."
:::

Assignment 1 completes part 1. You bring together the costs from [chapter 1.3](../costs/) and the law from [chapter 1.5](../data-protection/) in a short briefing. You solve the assignment on your own. You may talk with others about errors and ways to solve them.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive. Part 1 follows [part 0](../../start/assignment/#path-through-the-core) in the same session. [Chapter 1.4](../well-architected/) is a deep dive as a whole.

1. Read what regions and Availability Zones are and how you choose a region ([1.1 Regions and zones](../regions/), [1.1 Choosing a region](../regions/#choosing-a-region)).
2. Read [chapter 1.2](../security/) except the section on security services and do the exercise "Least privilege" ([1.2 Shared responsibility](../security/#shared-responsibility), [1.2 IAM](../security/#iam), [1.2 Least privilege](../security/#least-privilege), [1.2 LabRole as an example](../security/#labrole-as-an-example)).
3. Read [chapter 1.3](../costs/) from the pricing models to the Pricing Calculator ([1.3 Pricing models](../costs/#pricing-models), [1.3 Cost drivers](../costs/#cost-drivers), [1.3 The Free Tier and the Learner Lab](../costs/#the-free-tier-and-the-learner-lab), [1.3 The Pricing Calculator](../costs/#the-pricing-calculator)).
4. Create the estimate from the load profile with one group per region, then share and export it. You may finish the estimate at home ([The load profile of the web shop](#the-load-profile-of-the-web-shop)).
5. Upload the export to CloudShell and run the check ([Check](#check)).
6. Read [chapter 1.5](../data-protection/). For the briefing you mostly need the CLOUD Act, professional secrecy and the procedure for the decision per member ([1.5 The CLOUD Act](../data-protection/#the-cloud-act), [1.5 Professional and official secrecy](../data-protection/#professional-and-official-secrecy), [1.5 A decision per member](../data-protection/#a-decision-per-member)).
7. Write the briefing for the board, answer the question and hand in the assignment ([Question](#question), [Hand-in](#hand-in)).

## The load profile of the web shop

Veloatelier Matte wants to run its web shop like this. For any field the table does not mention, keep the defaults of the Pricing Calculator.

| Service | Assumption |
|---|---|
| Amazon EC2 | Two t3.small instances with Linux, On-Demand, running all month, each with a gp3 volume of 8 GB |
| Elastic Load Balancing | One Application Load Balancer that forwards 50 GB a month to the instances, with the unit "GB per month" |
| Amazon RDS for PostgreSQL | One db.t4g.micro instance, Single-AZ, On-Demand, running all month, 20 GB of gp3 storage, without RDS Proxy and without Database Insights |

:::assignment
Your briefing meets these requirements:

1. The Pricing Calculator holds the estimate `coe-abc-shop` with your code. It contains the load profile twice, in one group for us-east-1 and in one group for the region Europe (Zurich).
2. The export of the estimate as JSON or CSV is in the folder `~/coe-part1/` in CloudShell.
3. The file `briefing.md` sums up for the board, in about half a page, what the shop costs per month in both regions and whether the data of the bicycle shop and of the Rosenweg practice may go to AWS. Each of the two decisions gives a reason that rests on an article of law or a source from [chapter 1.5](../data-protection/). For the practice, the briefing also explains why the Zurich region alone is not enough.
:::

## Check

Upload the export in CloudShell with "Actions" › "Upload file". CloudShell puts the file into your home folder. The following commands move the newest JSON file from there into `~/coe-part1/`. For a CSV export, replace `json` with `csv`.

```bash
mkdir -p ~/coe-part1
mv "$(ls -t ~/*.json | head -1)" ~/coe-part1/
```

The check `part1` covers requirement 2. It looks for the three services in both regions in the export and writes the costs it finds there into the report.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part1
```

Each line with `[x]` is met, and a line with `[ ]` says below it what is missing. If you upload an improved export, the check reads the newest file in the folder. You may repeat the check as often as you like. You hand in a report in which every line is met. Your teacher reads requirements 1 and 3 in your repo.

## Question

Answer this question in your own words, in a few sentences.

With RDS, AWS updates the operating system and the database software, while with PostgreSQL on an instance of your own you do that yourself. Which three tasks stay with you even with RDS? Why can AWS not take them over?

## Hand-in

Create the folder `part1/` in your hand-in repo. It holds the report of the check, the export of the estimate, `briefing.md` and your answer in `answers.md`. The public link to your estimate goes at the top of `briefing.md`. If AI tools helped you, say what for at the end of `answers.md`. Then set the tag `part1` and push it:

```bash
cd ~/coe-abc
git add part1
git commit -m "Assignment 1"
git tag part1
git push origin main part1
```

If you improve the assignment before your teacher's deadline, set another tag `part1-2`. The newest tag counts.

## Costs and cleanup

The assignment costs nothing. The Pricing Calculator is free, and you create no resources that cost money by the hour. You will need the link to the estimate again in [chapter 7.4](../../operations/costs/), when you compare it with your actual costs.
