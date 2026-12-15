---
title: Competence grid for part 5
description: What you can do after part 5 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 6
---

Use this grid to judge whether you can describe infrastructure on AWS as code, build it and tear it down again. Read each row and solve the check task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. In the framework curriculum, part 5 mainly serves the competences B4.6 (development tools), B4.2 (applying current technologies) and B14.4 (operational risks).

| I can … | Check task | Look it up |
|---|---|---|
| tell infrastructure as code apart from a sequence of commands | Explain why a second `tofu apply` changes nothing, while running your commands from part 4 a second time fails. | [OpenTofu with AWS](../opentofu/#code-instead-of-commands) |
| set up the AWS provider | Name where OpenTofu gets its keys and region and what happens after a session ends. | [OpenTofu with AWS](../opentofu/#the-provider) |
| tag every resource | Name two resources that `default_tags` does not reach. | [OpenTofu with AWS](../opentofu/#tags-on-everything) |
| read with data sources | Explain what OpenTofu does with `LabRole` and what it never does. | [OpenTofu with AWS](../opentofu/#data-sources) |
| work around the limits of the Learner Lab | Describe how a bucket gets into the code even though `aws_s3_bucket` fails. | [OpenTofu with AWS](../opentofu/#limits-of-the-learner-lab) |
| protect the state | Explain why the state stays out of the Git repo and what versioning of the bucket gives you. | [State](../state/#the-content-of-the-state) |
| move the state into a bucket | Name the settings in the `backend` block and what `use_lockfile` prevents. | [State](../state/#the-backend) |
| take over an existing resource | Describe what a plan with `-/+` means during an import. | [State](../state/#taking-over-existing-resources) |
| spot drift (deep dive) | Explain the difference between `tofu apply` and `tofu apply -refresh-only` after a change in the console. | [State](../state/#drift) |
| split code into modules | Sketch which values flow from the module `network` to the modules `data` and `app`. | [Modules and variables](../modules/#the-root-module) |
| move resources without rebuilding them (deep dive) | Explain what would have happened to the table without `moved`. | [Modules and variables](../modules/#moving-with-moved) |
| carry a database across the teardown | Name the settings in the code that start the database from the newest snapshot and take a new one at the teardown. | [Modules and variables](../modules/#the-module-data) |
| run a session with two commands | List what `tofu destroy` deletes and what stays. | [Tearing down and rebuilding](../rebuild/#torn-down-and-kept) |
| recognize resources with a waiting period | Name a resource whose name stays taken after deletion and how you work around it in the code. | [Tearing down and rebuilding](../rebuild/#resources-with-a-waiting-period) |

In part 6, the portal runs in containers and functions. You extend the code of this part for that.
