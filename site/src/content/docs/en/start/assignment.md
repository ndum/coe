---
title: Setting up the workplace (Assignment 0)
description: Assignment 0 completes part 0. A bucket with the course tags created with the AWS CLI on your laptop, a passing check in CloudShell and your first hand-in in your hand-in repo.
sidebar:
  label: Assignment 0
  order: 5
---

:::message[Simone Wyss]
"Before you work on the portal, I want to be sure your workplace is ready. Show me that you work in your account from your laptop and that I can find your work in your repo."
:::

Assignment 0 completes part 0. You finish setting up your workplace and hand in work for the first time. You solve the assignment on your own. You may talk with others about errors and ways to solve them.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive. The first session covers part 0 and then part 1, whose steps are listed under [Assignment 1](../../basics/assignment/#path-through-the-core).

1. Read how the Praktikum works, what the case is about and which rules apply to AI tools ([0.1 Course overview](../overview/), [0.1 The case](../overview/#the-case), [0.1 AI tools](../overview/#ai-tools)).
2. Accept the invitation from AWS Academy and start your Learner Lab for the first time ([0.2 The account in the Learner Lab](../lab/#the-account-in-the-learner-lab)).
3. Read the sections on sessions, the budget and the restrictions of the lab and do the exercise "Starting the lab" ([0.2 Sessions and the timer](../lab/#sessions-and-the-timer), [0.2 The budget](../lab/#the-budget), [0.2 Restrictions](../lab/#restrictions)).
4. Install the tools on your laptop and, on Windows, set up Git Bash ([0.3 Tools on your laptop](../tools/#tools-on-your-laptop), [0.3 Git Bash on Windows](../tools/#git-bash-on-windows)).
5. Get the course repo onto your laptop and write the keys of the session into the profile `coe` with `coe-creds.py` ([0.3 The profile coe](../tools/#the-profile-coe)).
6. Set up CloudShell with the course repo and your code, then run the check `start` ([0.3 CloudShell](../tools/#cloudshell)).
7. Create your hand-in repo, give your teacher access, clone it to your laptop and do the exercise "Workplace" ([0.3 The hand-in repo](../tools/#the-hand-in-repo)).
8. Create the bucket with the three tags from your laptop and find it by its tags ([0.4 A bucket with tags](../tags/#a-bucket-with-tags), [0.4 Finding resources by tag](../tags/#finding-resources-by-tag)).
9. Read what costs money while idle, then run the dry run of the cleanup script in CloudShell, which completes the exercise "A bucket with tags". Keep the bucket for the assignment ([0.4 Costs while idle](../tags/#costs-while-idle), [0.4 Cleaning up with the script](../tags/#cleaning-up-with-the-script)).
10. Run the check `part0` in CloudShell. If CloudTrail doesn't know the bucket yet, carry on with part 1 and run the check again later ([Check](#check)).
11. Answer the question and hand in the assignment ([Question](#question), [Hand-in](#hand-in)).
12. After the hand-in, delete the bucket with the cleanup script ([Costs and cleanup](#costs-and-cleanup)).
13. Whatever you don't finish in class, you finish at home. Part 2 builds on your workplace.

:::assignment
Your workplace meets these requirements:

1. On your laptop, the AWS CLI works in your Learner Lab with the profile `coe`.
2. A bucket in us-east-1 has a name that starts with `coe-` plus your code.
3. The bucket has the tags `course=coe`, `owner` with your code and `part=0`.
4. You created the bucket with the AWS CLI on your laptop, not in the console and not in CloudShell.
5. CloudShell holds the course repo, and `COE_CODE` contains your code.
6. Your hand-in repo `coe-` plus your code is private, and your teacher can read it.
:::

## Check

Run the check in CloudShell. It looks at your role, the region, the bucket and its tags. For the last line it asks CloudTrail who created the bucket. CloudTrail records every call to AWS with its time, its role and the tool that sent it. The AWS CLI names itself there and even reveals whether it ran in CloudShell.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part0
```

Each line with `[x]` is met, and a line with `[ ]` says below it what is missing. CloudTrail shows a new event only after a few minutes. If the last line reports that CloudTrail doesn't know the bucket yet, wait a moment and run the check again. You may repeat the check as often as you like. You hand in a report in which every line is met.

## Question

Answer this question in your own words, in a few sentences.

Your session ends while an instance, a NAT gateway and an RDS database are running in your account. What happens to each of the three until the next session? What does that mean for your budget?

## Hand-in

Create the folder `part0/` in your hand-in repo. It holds the report of the check and your answer in `answers.md`. You download the report in CloudShell with "Actions" › "Download file", and the check prints its path at the end of its output. If AI tools helped you, say what for at the end of `answers.md`. Then set the tag `part0` and push it:

```bash
cd ~/coe-abc
git add part0
git commit -m "Assignment 0"
git tag part0
git push origin main part0
```

If you improve the assignment before your teacher's deadline, set another tag `part0-2`. The newest tag counts.

## Costs and cleanup

The assignment costs next to nothing. An empty bucket has no storage costs, and S3 only bills the few requests. After the hand-in, delete the bucket with the cleanup script, first with the dry run and then with `--delete`.

```bash
python3 ~/coe/tools/cleanup.py
python3 ~/coe/tools/cleanup.py --delete
```
