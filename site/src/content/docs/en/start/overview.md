---
title: Course overview
description: How the Praktikum is built from chapters, exercises, assignments and a project, the Wolkenwerk Bern case, what besucht takes and the rules for AI tools.
sidebar:
  order: 1
---

:::message[Simone Wyss]
"Our own cloud handles the members' daily work well. On spring Saturdays, though, it can't keep up with the web shop of Veloatelier Matte. Other members ask whether their services would keep running somewhere else if something fails here. Before the board decides, we're trying AWS with our member portal. You'll get an account of your own for it."
:::

:::goals
After this chapter you can:

- Describe how the Praktikum is built from chapters, exercises, assignments and a project
- Explain why Wolkenwerk Bern is looking at AWS
- Say what you need for the result besucht
- Use AI tools the way the rules require
:::

## The Praktikum at a glance

In this Praktikum you deploy the member portal of Wolkenwerk Bern on AWS and run it. You work in your Learner Lab, which gives you an AWS account of your own with a budget. Each part adds something to the portal. You set up networks, servers and databases in the console and with the AWS CLI first, so you meet every building block once by hand. From part 5 on, you describe everything as code with OpenTofu.

| Part | What you do | Assignment |
|---|---|---|
| 0 Getting started | You get to know the Learner Lab, set up the tools on your laptop and create your hand-in repo. | Assignment 0 "Setting up the workplace" |
| 1 Fundamentals | You work out where the members' data would live, who is responsible for what, what running it costs and what the law allows. | Assignment 1 "Briefing for the board" |
| 2 Network and compute | The portal runs on one server in a VPC of its own, reachable over HTTP and through Session Manager. | Assignment 2 "Portal in a network of its own" |
| 3 Storage and databases | The portal keeps files in S3 and its data in an RDS database that nobody can reach from the internet. | Assignment 3 "The portal's data" |
| 4 Scaling and availability | Behind a load balancer the portal grows under load and survives the loss of a server. | Assignment 4 "The online general assembly" |
| 5 Infrastructure as code | You describe everything built so far in OpenTofu and tear it down and rebuild it with one command. | Assignment 5 "The portal as code" |
| 6 Containers and serverless | The portal moves into containers on ECS with Fargate, and small jobs run as Lambda functions. | Assignment 6 "The portal in containers and functions" |
| 7 Operations | Logs, an audit trail, encryption and a tested backup make the portal ready for operations. The cost analysis follows at the start of the project. | Assignment 7 "Ready for operations" |

After the assignments you build a project. You pick one of four project ideas from the case or propose a project of your own. The figure shows how the assignments and the project add up to the result.

![The way through the Praktikum in three stages. At the top is the mandatory part with eight parts from 0 Getting started to 7 Operations. Each part ends with an assignment that is passed or not passed. Below is the project with the four ideas A to D and an own project that the teacher approves. The project gets a grade. At the bottom is the result besucht, the Swiss term for completed, when all assignments are passed and the project grade is at least 4.0. Notice that only the project gets a grade.](../../../../assets/figures/en/p0c1-course.svg)

## Learning in this Praktikum

Every chapter opens with a message from the cooperative. Then come the learning goals, the explanation with figures and commands and, at the end, exercises in your Learner Lab. An exercise is short and guided, and you open its solution only after you have tried it yourself. Each part ends with an assignment. It guides you less and asks for your own decisions. Only the assignments count toward the result, the exercises prepare you for them. On the last page of every part, a competence grid lets you check what you can do.

Each part has a core that you work through in class. Near its top, the assignment page shows the path through the core, which lists the sections, exercises and steps of the assignment in the order of the session. Exercises and questions marked as a deep dive go beyond the core, and so do sections and chapters that open with a note saying so. You don't need them for the assignment. They take a topic further when you want to understand it in more depth.

Where a chapter connects to the course CC, a box "Link to CC" points to the matching chapter. There you see how AWS implements an idea that you built by hand in your own cloud. Every chapter also makes sense without CC. The page [Links to CC](../../reference/cc/) collects all of these links in one table.

The group "Reference" at the end of the navigation also holds the rules of the Learner Lab, the glossary and the optional offer for the Cloud Practitioner certification.

## Assignments and project

Every assignment lists its requirements, a check and one to three questions. The check is a Python script of the course. It runs in CloudShell, only reads your account and writes a report with your personal code and a hash. You put the report and your answers into your hand-in repo and set a Git tag, which hands the assignment in. Until your teacher's deadline you may improve it and hand it in again.

You may start the project before all assignments are passed, but they must be passed by the time you hand in the project. Instead of an interview, you present your project in a screencast of at most five minutes. [The project](../../project/overview/) describes the ideas, and [Assessment](../../project/assessment/) explains how the project is graded.

You have completed the Praktikum, besucht in Swiss terms, when all your assignments are passed and your project earns a grade of at least 4.0. You solve the assignments and the project on your own. Learning together and hunting bugs together is welcome, but the implementation and the hand-in are yours.

## The case

Wolkenwerk Bern is a young cooperative. Small organizations from the region founded it because they want a cloud that keeps their data in Switzerland and under their own control. Most requests come from the managing director, Simone Wyss, and the board's questions come from its president, Beat Kläy. The cooperative and all people in it are fictional.

The first four members have different needs. Praxis Rosenweg, a medical practice, keeps patient records and is bound by professional secrecy. Treuhand Aaregg, an accounting firm, has far more load at the end of each month and during tax season. Veloatelier Matte sells bikes through a web shop that overflows on spring Saturdays. The municipality of Hinterbüel needs reliable counter services on a fixed budget.

The cooperative runs a cloud of its own. For load peaks and a second site it is now evaluating AWS as a public cloud. The patient records of Praxis Rosenweg stay in the cooperative's cloud because of professional secrecy. For the other members, the platform team is to show what AWS can do, what it costs and where its limits are. The test object is the cooperative's member portal, a small Python web application of the course. It shows announcements, the list of members and their files. The portal starts on a single server in part 2 and runs in containers and functions by part 6.

:::cc
CoE runs in parallel with the course CC. There you build the cooperative's own cloud on three servers, see [Course overview](https://cc.ndum.ch/en/start/overview/). Here you find out what the cooperative could move from it to a public cloud.
:::

## AI tools

You may use AI assistants in the assignments and the project, for example for AWS CLI commands, OpenTofu code or debugging. State what you used them for, at the end of your answers in `answers.md` for an assignment and in the README for the project. Hand in only what you can explain yourself. In the project screencast you show and justify your solution in your own words.

Never give the credentials of your Learner Lab to an AI agent that runs commands on its own. Such an agent can create resources that use up your budget in a short time. If you go over the budget, your account is deactivated and everything in it is lost.
