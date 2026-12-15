---
title: Well-Architected
description: The AWS Well-Architected Framework with its six pillars and design principles, and the Well-Architected Tool, in which you review the member portal as a workload.
sidebar:
  order: 4
---

:::message[Simone Wyss]
"In part 2 we build the portal on AWS. Before we get there, I want to know where its weak spots are. AWS has a set of questions for exactly this. Take the portal through them the way we plan to run it, and show me the biggest risks."
:::

This chapter is a deep dive, you don't need it for the assignment.

:::goals
After this chapter you can:

- Name the six pillars of the Well-Architected Framework and explain one design principle of each
- Create a workload in the Well-Architected Tool and answer its questions
- Read high and medium risks and derive measures from them
- Record the state of a review as a milestone
:::

## The framework

In the AWS Well-Architected Framework, AWS has collected how to run applications in the cloud securely, reliably, efficiently and at a reasonable cost. It is organized in six pillars. Each pillar has design principles that set the direction, and best practices with questions against which you measure an application. The documents are public and free.

| Pillar | What it covers | One design principle | Questions in the tool |
|---|---|---|---|
| Operational Excellence | Running, monitoring and steadily improving | Make frequent, small, reversible changes | 11 |
| Security | Protecting data, systems and accounts | Implement a strong identity foundation | 11 |
| Reliability | Working as expected and recovering from failures | Automatically recover from failure | 13 |
| Performance Efficiency | Choosing resources that match the load | Experiment more often | 5 |
| Cost Optimization | Paying only for what delivers value | Adopt a consumption model | 11 |
| Sustainability | Using energy and hardware sparingly | Maximize utilization | 6 |

On November 16, 2026, AWS reorganized the framework into Cloud Foundations with 45 and Cloud Workloads with 216 best practices. The six pillars belong to Cloud Workloads, and some of their design principles were renamed in the process. The table uses the new names. In December 2026 the tool still asked the questions of the edition of February 25, 2025, which is where the 57 questions in the last column come from.

## The Well-Architected Tool

The Well-Architected Tool in the console walks you through the questions. It costs nothing, you only pay for the services your workload itself uses. It works with these terms.

| Term | Meaning |
|---|---|
| Workload | An application with everything that belongs to it, such as servers, databases, network and procedures |
| Lens | A set of questions. The lens AWS Well-Architected Framework is always included, and others exist for serverless or SaaS, among others. |
| Risk | A high risk issue (HRI) is a choice that, in the experience of AWS, can do an organization significant harm, while a medium risk issue (MRI) does less harm. The tool derives both from the practices you leave unselected in a question. |
| Improvement plan | The list of missing practices, sorted by risk and with links to guidance |
| Milestone | A saved state of the review that you can compare against later |

A risk is not a grade. For a prototype, a team may accept a high risk on purpose, such as a single server without a spare, as long as it knows about the decision and records it. That is why you write a short note in each question on why you answered the way you did.

## The portal as a workload

You review the member portal as it runs at the end of part 2. A t3.micro instance sits in a public subnet in us-east-1 and answers requests over HTTP on port 80, without TLS. The data lives in SQLite on the instance's volume, and the files in a folder next to it. The platform team connects through Session Manager, and there are no backups or monitoring yet. The later parts close these gaps one by one.

You create the workload with the CLI, so its name and tags come out exactly right.

```bash
aws wellarchitected create-workload --workload-name coe-abc-portal \
  --description "Member portal of Wolkenwerk Bern" --environment PREPRODUCTION \
  --review-owner "Platform team Wolkenwerk" --aws-regions us-east-1 \
  --lenses wellarchitected --tags course=coe,owner=abc,part=1
```

`PREPRODUCTION` says that the portal does not serve the members yet. You answer the questions in the console, which explains every question and every choice. Open the Well-Architected Tool service, pick `coe-abc-portal` from the workloads and start the review with the lens AWS Well-Architected Framework. You can work through the pillars in any order and stop at any time.

You read the state with the CLI. The first line looks up the ID of your workload, the second counts the open questions and the risks per pillar.

```bash
WORKLOAD=$(aws wellarchitected list-workloads --workload-name-prefix coe-abc-portal \
  --query 'WorkloadSummaries[0].WorkloadId' --output text)
aws wellarchitected get-lens-review --workload-id "$WORKLOAD" --lens-alias wellarchitected \
  --query 'LensReview.PillarReviewSummaries[].[PillarName,RiskCounts.UNANSWERED,RiskCounts.HIGH,RiskCounts.MEDIUM]' \
  --output table
```

The columns show the open questions, the high risks and the medium risks. Once you finish a pillar, you record the state as a milestone, in the console or with the CLI.

```bash
aws wellarchitected create-milestone --workload-id "$WORKLOAD" --milestone-name "Part 1"
```

If AWS reports a conflict, the tool is still processing your last answers. Wait a few seconds and try again.

::::exercise[The portal as a workload (deep dive)]
Create the workload `coe-abc-portal` with your code. Answer the five questions of the Performance Efficiency pillar for the portal as it runs at the end of part 2, and write a note for each question. How many high and medium risks does the tool show? Which risk would you tackle first, and in which part of the course does that happen?

:::solution
The number of risks depends on your answers. Honest answers give the planned portal several high risks. The t3.micro instance type is a guess rather than a measurement, there are no performance metrics and nobody reviews them regularly. Measurements pay off first, since without them no other question can be answered well. Part 4 measures the load with a load test and scales the portal accordingly, and part 7 monitors it with CloudWatch.
:::
::::

::::exercise[Matching design principles (deep dive)]
Assign each statement from the platform team to a pillar and give a short reason.

1. "Once a quarter, we restore the database from the backup into an empty environment."
2. "Every instance has only the permissions its application needs."
3. "We shut down the test environment every evening."
4. "We roll out changes to the portal in small steps that we can undo."
5. "For a new service, we pick the allowed region with the smallest carbon footprint."

:::solution
1. Reliability, a restore only counts as safe once it has been practiced.
2. Security, this is the principle of least privilege from [chapter 1.2](../security/).
3. Cost Optimization, an environment only costs money while it runs. Since stopped servers use no energy either, the statement fits Sustainability as well.
4. Operational Excellence, small steps make failures rare and easy to undo.
5. Sustainability, the question of choosing a region belongs to this pillar. Which regions are allowed, however, is decided by the law first, see [chapter 1.5](../data-protection/).
:::
::::
