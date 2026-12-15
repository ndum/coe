---
title: The portal as code (assignment 5)
description: Assignment 5 closes part 5. The whole portal of parts 2 to 4 comes from OpenTofu code with modules, the state in a bucket and tags on every resource. A teardown and a rebuild show that the members' data survives the evening.
sidebar:
  label: Assignment 5
  order: 5
---

:::message[Simone Wyss]
"If the portal is allowed to disappear in the evening, I don't want to guess in the morning whether it looks the way it did yesterday. Show me that one command builds it and that nobody has to fix anything by hand afterwards."
:::

Assignment 5 closes part 5. You combine the exercises of [chapters 5.1](../opentofu/) to 5.4 into one whole and add what the chapters leave open. You solve the assignment on your own. You may talk with others about errors and ways to a solution.

## Path through the core

In the session, you go through these steps in order. Skip whatever belongs to the deep dive.

1. Read what infrastructure as code is about, how the provider gets its keys and tags, what data sources read and which limits the Learner Lab sets ([5.1 Code instead of commands](../opentofu/#code-instead-of-commands), [5.1 The provider](../opentofu/#the-provider), [5.1 Tags on everything](../opentofu/#tags-on-everything), [5.1 Data sources](../opentofu/#data-sources), [5.1 Limits of the Learner Lab](../opentofu/#limits-of-the-learner-lab)).
2. Create the folder `tofu/` and in it `terraform.tfvars` with your code and `lang = "en"` ([5.1 The folder for the code](../opentofu/#the-folder-for-the-code), [5.1 Tags on everything](../opentofu/#tags-on-everything)).
3. Delete the subnet group and the old network of part 2 ([5.1 Taking down the old network](../opentofu/#taking-down-the-old-network)).
4. Read what the state records. Then add the lines to `.gitignore` in your hand-in repo ([5.2 The content of the state](../state/#the-content-of-the-state)).
5. Create the bucket for the state and write `versions.tf` with the `backend` block ([5.2 The state belongs in a bucket](../state/#the-state-belongs-in-a-bucket), [5.2 The backend](../state/#the-backend)).
6. Copy the modules and the files of the root module from the course repo and read how the modules work together ([5.3 Modules](../modules/#modules), [5.3 Variables, outputs and locals](../modules/#variables-outputs-and-locals), [5.3 The root module](../modules/#the-root-module), [5.3 The module data](../modules/#the-module-data), [5.3 The module app](../modules/#the-module-app)).
7. Run `tofu init`, `tofu fmt` and `tofu validate` ([5.3 Formatting and validating](../modules/#formatting-and-validating)).
8. Take over the table with `tofu import` into the module `data` and do the exercise "Import" ([5.2 Taking over existing resources](../state/#taking-over-existing-resources)).
9. Read the plan and start `tofu apply` for the whole stack ([5.3 The whole stack](../modules/#the-whole-stack)).
10. While AWS builds, write the alarm with its topic, its subscription and the variable `email`, as the notes below the requirements describe. Also read how a session with two commands works and what the teardown deletes ([5.4 A session with two commands](../rebuild/#a-session-with-two-commands), [5.4 Torn down and kept](../rebuild/#torn-down-and-kept)).
11. Once the build is done, do the exercise "The whole stack". A second `tofu apply` creates the alarm. Then confirm the link in the e-mail from AWS ([5.3 The whole stack](../modules/#the-whole-stack)).
12. Add a member of your own in the portal. Then tear the stack down with `tofu destroy`, build it again with `tofu apply` and do the exercise "Teardown and rebuild". While AWS works, read the rest of [chapter 5.4](../rebuild/). Afterwards, confirm the new subscription ([5.4 Tearing down](../rebuild/#tearing-down), [5.4 Rebuilding](../rebuild/#rebuilding), [5.4 Database from the snapshot or new](../rebuild/#database-from-the-snapshot-or-new), [5.4 Resources with a waiting period](../rebuild/#resources-with-a-waiting-period), [5.4 Cost of a session](../rebuild/#cost-of-a-session)).
13. Answer questions 1 and 2 while CloudTrail catches up with the calls of OpenTofu ([Questions](#questions)).
14. Run the check `part5` and hand in the assignment with `plan.txt` ([Check](#check), [Hand-in](#hand-in)).
15. After the hand-in, tear the stack down with `tofu destroy`. The code, both buckets and the two newest snapshots stay for part 6 ([Cost and cleanup](#cost-and-cleanup)).

:::assignment
The portal comes entirely from code and meets these requirements:

1. The folder `tofu/` of your hand-in repo describes the portal of parts 2 to 4 with the modules `network`, `data` and `app` from `examples/tofu` in the course repo. The state lives in the bucket `coe-abc-tfstate-` followed by your account ID, with versioning and a lock.
2. Every resource carries the tags `course=coe`, `owner` and `part=5`, including the Auto Scaling group, its instances and their volumes.
3. The database `coe-abc-db` starts from the newest snapshot, RDS manages its password, and a final snapshot saves it at the teardown. You took over the table `coe-abc-events` into the module `data` with `tofu import`.
4. The alarm `coe-abc-unhealthy` from part 4 is code as well, with the topic `coe-abc-alerts` and your confirmed e-mail address.
5. You tore the stack down once with `tofu destroy` and built it again with `tofu apply`. Afterwards, `tofu plan` shows no changes.
:::

The chapters give you no finished code for requirement 4. The module `app` already brings the tags for requirement 2, and [chapter 5.3](../modules/) explains its blocks. Write the alarm into a file of its own, `alarm.tf`, in the module `app`, since that is where the load balancer and the target group are created. For it, you translate the commands from [chapter 4.3](../../scaling/alarms/) into the resources `aws_sns_topic`, `aws_sns_topic_subscription` and `aws_cloudwatch_metric_alarm`. The attributes `arn_suffix` of the load balancer and the target group supply the dimensions of the alarm. Your e-mail address goes into no module. It comes as the variable `email` from `terraform.tfvars` and reaches the module `app` through the root module.

## Check

The check `part5` tests all five requirements. It reads the bucket and the newest state in it, including earlier versions. From those it recognizes the teardown and the rebuild, and it checks the tags of every resource in the state. It also checks the network, the table, the database, the load balancer, the group with its instances and volumes, the alarm and the subscription, and it asks CloudTrail whether the VPC, the load balancer and the database came from OpenTofu. Finally it requests `/status` six times through the load balancer.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part5
```

Every line with `[x]` is met, and a line with `[ ]` says below it what is missing. CloudTrail shows an event up to 15 minutes after the call. After a rebuild, run the check only once the portal has been running for a while. The check reads the state as JSON, so do not encrypt it with OpenTofu on top.

## Questions

Answer these questions in your own words, each in a few sentences. The question marked as a deep dive is optional:

1. What is in the state, and why does it live in a bucket instead of your Git repo?
2. What happens at `tofu destroy` to the members in the database, the files in the bucket and the events in the table? How would you keep the events?
3. Which resources does `default_tags` not reach, and how does the module `app` tag them anyway? (deep dive)

## Hand-in

Your hand-in repo has the folder `tofu/` with your code and the file `.terraform.lock.hcl`, without `.terraform/` and without the state. The folder `part5/` holds the report of the check, your answers in `answers.md` and the output of `tofu plan` after the rebuild in `plan.txt`. Download the report in CloudShell with "Actions" › "Download file", its path is at the end of the check's output. If AI tools helped you, say what for at the end of `answers.md`.

```bash
cd ~/coe-abc/tofu
mkdir -p ../part5
tofu plan -no-color > ../part5/plan.txt
cd ~/coe-abc
git add .gitignore tofu part5
git status
git commit -m "Assignment 5"
git tag part5
git push origin main part5
```

Before the commit, make sure with `git status` that neither `terraform.tfstate` nor the folder `.terraform/` is included. If you improve the assignment before your teacher's deadline, set another tag `part5-2`. The newest one counts.

## Cost and cleanup

The assignment stays cheap if you finish it in one session and end it with `tofu destroy`. An hour with the whole stack costs as much as in part 4. Teardown and rebuild take 15 to 25 minutes together. Overnight, you pay only for snapshots and buckets, as long as you delete older snapshots.

After the hand-in, tear the stack down with `tofu destroy`. The code, the bucket with the state, the bucket with the files and the two newest snapshots stay for part 6, which builds on this code. Delete older snapshots as in [chapter 5.4](../rebuild/) and run the cleanup script without `--delete` to see what still costs money by the hour.

```bash
cd ~/coe-abc/tofu
tofu destroy
python3 ~/coe/tools/cleanup.py
```
