---
title: Rubric
description: The seven mandatory blocks as the base of the grade 4.0, seven quality criteria with 0 to 3 points, the extension, the formula of the grade and the grade below 4.0.
sidebar:
  order: 8
---

Your teacher grades your project in three stages. The mandatory blocks decide whether you reach a grade of 4.0. The quality criteria raise the grade up to 5.0, and the extension up to 6.0. The criteria don't depend on the architecture, so a project built on functions can earn as many points as one built on servers.

## Mandatory blocks

A block is met when your project meets the acceptance criteria of your idea for that block, or the criteria of your proposal for an own project. It is shown when you prove it in the screencast, the README or the reports of the check the way the table says.

| Block | Met when | Shown with |
|---|---|---|
| 1 Everything in OpenTofu | `tofu apply` builds the whole stack from the code in the repo, and `tofu destroy` removes it except for the buckets, repositories and certificates from the CLI. | reports of the check with and without `--final` |
| 2 Access | No port for management is open to the internet, data stores are private, and secrets live in Secrets Manager or SSM. | security concept in the README, report of the check |
| 3 Data store with backup | A managed data store has a backup or versioning. | report of the check, README |
| 4 Alarm and logs | An alarm reports to a topic, and the logs live in CloudWatch with a retention. | email of the triggered alarm in the screencast, report of the check |
| 5 Test | The test of your idea delivers measurements for its one or two limits in one run. | result in the screencast, table of the tests in the README |
| 6 Costs | The estimate from the Pricing Calculator and the measured costs in the lab stand side by side. | table of the costs in the README |
| 7 Documentation and screencast | README of one to two pages after the template, screencast of at most five minutes with its four parts. | README and link to the screencast |

## Quality criteria

Each criterion gives 0 to 3 points. A higher score requires everything the lower ones ask for.

| Criterion | 0 points | 1 point | 2 points | 3 points |
|---|---|---|---|---|
| Reasoning of the decisions | Decisions are missing or only named. | At least two decisions with reasons, but without alternatives. | At least two decisions with alternatives and reasons that fit the case. | Numbers back the reasons, such as costs, measurements or limits of the lab. |
| Security | Block 2 is barely met, and the README justifies nothing. | Security groups and permissions are tight and described. | The data stores are encrypted, and the README justifies what can be reached from the internet and what can't. | The security concept names the risks of the case, how the solution handles them and which ones remain open. |
| OpenTofu code | The code only runs with manual steps. | The code runs with `tofu apply` but is hard to read. | The modules from parts 5 to 7 are cleanly extended, with variables and outputs and no hard-coded values such as the account or the code. | `tofu plan` shows no changes after the build, and the code is formatted, validated and commented wherever a decision isn't obvious. |
| Test | The test is missing or has no result. | The test ran, but its result has no numbers. | The measurements stand next to the limits in the table and are compared with them. | The method of measurement is described, and deviations from the expectation or from the values of the idea are explained. |
| Operations | The alarm of block 4 is not explained. | The README explains what the alarm watches and why its threshold fits. The logs have a fitting retention. | In addition, a short runbook for the failure the alarm reports. | The measured costs per hour are compared with the estimate, and the README states what operations should keep watching. |
| Documentation | Parts of the template are missing. | All parts are there, but brief or imprecise. | Complete on one to two pages, the architecture diagram matches the code, and the lessons learned are specific. | The README names every step outside OpenTofu, so a professional could rebuild the solution. The sources are given. |
| Screencast | Parts are missing from the first five minutes. | All four parts are visible but hardly explained. | All four parts are shown and explained in your own words. | Clearly structured, with live results and a convincingly justified decision. |

## Extension

For a grade above 5.0 you build an extension from the list of your project idea, or the one from your proposal for an own project. Every idea sorts its extensions into two groups. The extensions of about an hour fit into the second session, and the longer ones need a third. The extension gives 0 to 3 points.

| Points | The extension |
|---|---|
| 0 | is missing or doesn't work |
| 1 | is built but not shown, or works only partly |
| 2 | works and is shown in the screencast |
| 3 | is also justified in the README and backed by a measurement |

One extension counts. If you build two, the better one counts.

## Grade

If all seven mandatory blocks are met and shown, the grade is 4 + quality points / 21 + extension points / 3, rounded to one decimal. With all points, that makes exactly 6.0.

| Quality points | Extension | Calculation | Grade |
|---|---|---|---|
| 14 | none | 4 + 14/21 + 0/3 | 4.7 |
| 14 | 2 points | 4 + 14/21 + 2/3 | 5.3 |
| 21 | 3 points | 4 + 21/21 + 3/3 | 6.0 |

If a mandatory block is missing, quality and extension don't count. The grade is then 1 + 3 × blocks / 7, rounded to one decimal. A block counts 1 if it is met and shown, 0.5 if it is incomplete or not shown, and 0 if it is missing entirely.

| Blocks | Calculation | Grade |
|---|---|---|
| 6.5 | 1 + 3 × 6.5/7 | 3.8 |
| 6 | 1 + 3 × 6/7 | 3.6 |
| 5 | 1 + 3 × 5/7 | 3.1 |

Your school's rules decide what a project grade below 4.0 means.
