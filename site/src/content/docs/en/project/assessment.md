---
title: Assessment
description: When you have completed the Praktikum, how the eight assignments count and how your project gets its grade.
sidebar:
  order: 1
---

The Praktikum ends with the result "besucht" (completed) or "nicht besucht" (not completed). You complete it when all eight assignments have passed and your project reaches a grade of at least 4.0. Only the project gets a grade. The assignments pass or fail.

| Part | What counts | Result |
|---|---|---|
| Assignments 0 to 7 | report of the check and answers to the questions | pass or fail |
| Project | mandatory blocks, quality and extension according to the [rubric](../rubric/) | grade from 1 to 6 |
| Praktikum | all assignments passed and a project grade of at least 4.0 | completed or not completed |

You work on the assignments and the project on your own. Learning together and hunting bugs together is welcome, but you write your own code and your own answers.

## Assignments

Every assignment lists its requirements, a check and two or three questions. It passes when the report of the check meets every line and your answers get the questions right in your own words. You put the report and the answers into the folder of the part in your hand-in repo, for example `part3/`. A Git tag such as `part3` hands the assignment in.

If something is missing, your teacher tells you what. You improve the assignment and set another tag such as `part3-2`, and the newest one counts. Your teacher sets the deadlines. All assignments must pass by the time you hand in the project at the latest, but you may start the project earlier.

## Project

Your teacher grades the project with the [rubric](../rubric/) in three stages:

1. The seven mandatory blocks from [The project](../overview/#the-seven-mandatory-blocks) are the base. If all of them are met and shown, your grade is 4.0.
2. Seven quality criteria give 0 to 3 points each, 21 at most. They raise the grade up to 5.0.
3. One extension from the list of your project idea gives 0 to 3 points. Only the extension takes the grade above 5.0.

The grade is 4 + quality points / 21 + extension points / 3, rounded to one decimal. With 14 quality points and 2 points for the extension, you get 4 + 0.67 + 0.67 = 5.3.

If a mandatory block is missing, the grade is below 4.0. Then only the blocks count, quality and extension don't. The grade is 1 + 3 × blocks / 7. A block counts 1 if it is met and shown, 0.5 if it is incomplete or not shown, and 0 if it is missing entirely. One missing block thus gives a grade of 3.6. Your school's rules decide what a project grade below 4.0 means.

The check `project` tests the readable acceptance criteria of your project idea and what your account shows of the mandatory blocks. Its report helps your teacher with the grading. The grade itself comes from your documentation, your screencast and your code.

## Hand-in

Everything you hand in lives in your private hand-in repo `coe-abc`, which you created in [part 0](../../start/tools/#the-hand-in-repo). Your teacher can read it.

| Hand-in | Folder | Tag |
|---|---|---|
| Assignments 0 to 7 | `part0/` to `part7/` | `part0` to `part7` |
| Proposal for an own project | `project/` | `proposal` |
| Project | `project/` | `project` |

A tag records what was in the repo at that moment. If you set another tag such as `project-2` before the deadline, the newest one counts. Anything you commit after the deadline doesn't count.

## AI tools

You may use AI assistants for the assignments and the project. State what you used them for, at the end of `answers.md` for an assignment and in the README for the project. Only hand in what you can explain yourself. The rules are in the [course overview](../../start/overview/#ai-tools).
