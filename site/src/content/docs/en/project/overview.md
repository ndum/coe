---
title: The project
description: How you choose your project and build, test, document and hand it in over two sessions, the seven mandatory blocks, code and tags, the check, the costs and the cleanup.
sidebar:
  label: Project
  order: 2
---

:::message[Simone Wyss]
"Three members and the cooperative itself each have a task that goes beyond the portal. Pick one of them, or bring an idea of your own that helps the cooperative. Whatever you build, the board has to be able to accept it. It has to run and be secure. And you show how you tested it and what it costs."
:::

After the assignments, you carry out a project. You pick one of the four project ideas or propose an own project. The project takes two sessions. If there is a third session, it leaves room for an extension. You don't start from scratch, because every project builds on your stack from parts 5 to 7. You work on the project alone, and you may start before all assignments have passed.

## Project ideas

| Idea | For | What it's about |
|---|---|---|
| [A Web shop for peaks](../idea-a/) | Veloatelier Matte | The web shop runs in two zones and grows on a spring Saturday. |
| [B Receipt processing with containers](../idea-b/) | Treuhand Aaregg | Receipts arrive through an API in S3, a worker in containers processes them from a queue. |
| [C Serverless registration portal](../idea-c/) | Gemeinde Hinterbüel | Registrations run through functions and DynamoDB, and a report arrives every morning. |
| [D Disaster recovery across two regions](../idea-d/) | Wolkenwerk Bern | The portal keeps running in us-west-2 after us-east-1 fails. |

The four ideas are about the same size. For A to C the course supplies a tested application, and D uses the portal. Each idea describes a core that fits into two sessions and starts from modules of parts 5 to 7. You write the whole infrastructure in OpenTofu and may extend the application. Instead of an idea, you can propose an [own project](../own-project/). It needs your teacher's approval before you start.

## Procedure

Choose your idea before the first session. A to D need no approval. You propose an own project before the last session of the parts and wait until your teacher approves it.

The first session opens with [chapter 7.4](../../operations/costs/) [Analyzing costs](../../operations/costs/). There you read in Cost Explorer what your assignments cost, and you need the same figures for the costs block of the project. Then you copy the modules your idea starts from, write your additions and build the core in small steps. By the end of the first session, this is done:

- Your code builds the core with `tofu apply` and removes it again with `tofu destroy`.
- You have confirmed the email with the link for the topic.
- The check `project` with the letter of your idea meets its lines.
- The README holds the architecture, the decisions and the security concept. You write these parts while `tofu apply` runs.
- The stack is torn down.

In the second session you build the stack again, run the test and hand in. By the end of the second session, this is done:

- The test of your idea is measured in one run.
- The alarm has gone off, and its email has reached you.
- The [screencast](../documentation/#the-screencast) is recorded while your stack was running.
- The reports of the check with and without `--final` are in `project/`.
- The [README](../documentation/#the-readme) is finished, and the tag `project` is set.
- The stack is torn down.

Whatever you don't finish in a session, you finish before the next one. If there is a third session, you build an extension in it. Every idea also names extensions of about an hour, which fit into the second session if your core is up early.

## The seven mandatory blocks

Every project meets these seven blocks. Each project idea spells them out with acceptance criteria, and for an own project you do that in the proposal.

1. The whole infrastructure comes from your code with `tofu apply` and disappears completely with `tofu destroy`. You use the console only to look. As since part 3, you create buckets with the AWS CLI. OpenTofu reads them with `data "aws_s3_bucket"` and manages their settings.
2. Every access is limited to what is needed. No port for management can be reached from the internet, and you get onto servers through Session Manager. Data stores are not public. Code and repo hold no secrets.
3. At least one managed data store such as RDS, DynamoDB or S3 has a backup or versioning.
4. At least one alarm reports to a topic with your email address, and you trigger it in the second session. The logs of the application live in CloudWatch with a retention.
5. A test in one run measures the one or two limits your idea names. The README compares the measurements with the limits in a table.
6. An estimate made with the Pricing Calculator states the monthly cost of operation. Next to it are the costs your project really caused in the lab.
7. The README documents the project on one to two pages, and a screencast of at most five minutes shows it. The page [Screencast and documentation](../documentation/) describes both.

The [rubric](../rubric/) explains what a block that is met and shown means and how the blocks determine the grade.

## Code and tags

Your code lives in your hand-in repo under `project/`, for example in `project/tofu/`. You start with the modules your idea names. Your own code is still in the repo as you handed it in with the tag of an assignment. This is how you get the state of part 6 into the folder `project/tofu/`, for example:

```bash
cd ~/coe-abc
mkdir -p project
git archive part6 tofu | tar -xf - -C project
```

If you improved an assignment, take its newest tag, such as `part6-2`. You copy the modules of the course repo from `~/coe/examples/tofu/modules`, as in part 5. You keep the state in your bucket from part 5, under a key that starts with `project/`. If you need more than one root module, each one gets its own key.

```hcl
terraform {
  backend "s3" {
    bucket       = "coe-abc-tfstate-123456789012"
    key          = "project/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
```

Every resource carries the tags `course=coe`, `owner` with your code and `part=project`. The easiest way is the `default_tags` of the provider, as in parts 5 to 7:

```hcl
provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "project"
    }
  }
}
```

## Check

The check `project` reads your account. It finds your project through the tags and the states under `project/`, and it checks what the account shows of the mandatory blocks 1 to 4. With `--idea` and the letter of your idea, it also checks the readable acceptance criteria of that idea. For an own project you leave out `--idea`.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py project --idea d
```

After the teardown, the check with `--final` confirms that your states hold no resources and that nothing that costs by the hour runs in either region. It queries Cost Explorer once, and its API bills every request. You put both reports into `project/`. They help your teacher with the grading but replace neither the README nor the screencast.

## Costs and cleanup

Your budget is meant for all assignments and the project, with part of it kept as a reserve. Every project idea states what costs money in a session with the whole stack. End every session with `tofu destroy`. Otherwise load balancers, databases and NAT gateways keep running, even after the lab ends your session.

If your budget runs out, AWS Academy deactivates your account. Everything in it is lost, but your code in the hand-in repo stays. Your teacher can enroll you once in a second class with a new budget, but you aren't entitled to it.

## Hand-in

At the end, your hand-in repo holds the folder `project/` with these files:

| File | Content |
|---|---|
| `README.md` | the documentation with the link to the screencast |
| `proposal.md` | only for an own project, the approved proposal |
| `tofu/` and other folders | your code with `.terraform.lock.hcl`, without `.terraform/` and without state |
| `project-….md` | the report of the check while the stack runs |
| `project-final-….md` | the report of the check after the teardown |

The tag `project` hands in the project:

```bash
cd ~/coe-abc
git add project
git status
git commit -m "Project"
git tag project
git push origin main project
```

Before you commit, use `git status` to make sure that neither a state nor a `.terraform/` folder is included. Until your teacher's deadline you may set further tags such as `project-2`, and the newest one counts. That is also how you hand in an extension from a third session.

## AI tools

You may use AI assistants in the project too. In the README you state what you used them for. In the screencast you explain your solution in your own words.
