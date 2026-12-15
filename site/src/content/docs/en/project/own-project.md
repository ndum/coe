---
title: Own project
description: What an own project must meet to fit into two sessions, how you write and hand in the proposal and how your teacher approves it.
sidebar:
  order: 7
---

Instead of one of the four project ideas, you can carry out an own project. It must demand as much as the ideas, meet the same seven mandatory blocks and fit into two sessions like they do. That's why it needs an approval before you start building.

## Criteria

An own project meets these criteria:

1. It solves a problem of a member of Wolkenwerk Bern or of another organization that you can describe. You don't use personal data from the real world.
2. It builds on your stack from parts 5 to 7 or on the modules in `examples/tofu/modules`. The application already runs before the first session of the project, such as an application of the course, the portal or a small one of your own.
3. It uses at least five AWS services from at least three areas. The areas are compute, data, network and integration, and operations. One of the services is a managed data store such as RDS, DynamoDB or S3. At most one service is new, meaning that parts 2 to 7 didn't build it.
4. It meets the [seven mandatory blocks](../overview/#the-seven-mandatory-blocks). The proposal states for every block how you plan to solve it and names three to five acceptance criteria.
5. It runs in the Learner Lab. Every service is on the list of the lab, and everything lives in us-east-1 or us-west-2. Where a service needs a role, it uses `LabRole`, because you can't create roles of your own in the lab.
6. It fits into two sessions. `tofu apply` takes at most 15 minutes from an empty account, and no wait for AWS lasts longer than 15 minutes. The test takes at most 30 minutes and triggers an alarm. A session of three hours stays cheap.
7. It names one extension of about an hour, which takes the grade above 5.0.

Your teacher makes sure that your project demands about as much as the four ideas. A static website in S3 already fails the third criterion. A single instance with one application shows too little of what you learned in parts 2 to 7. A stack like that of idea D is too big, since building it in us-east-1 took a little over 17 minutes in the test.

## Proposal

The proposal is one page at most. The template is in the course repo at `templates/project/en/proposal.md`:

::code{file="templates/project/en/proposal.md"}

Put the proposal into your hand-in repo as `project/proposal.md`, with the architecture sketch as an image next to it. The tag `proposal` hands it in:

```bash
cd ~/coe-abc
git add project
git commit -m "Project proposal"
git tag proposal
git push origin main proposal
```

Hand in the proposal before the last session of the parts, the session of part 7. Your teacher sets the exact deadline and approves the proposal or asks for changes. If you change it, set another tag such as `proposal-2`. You start building only after the approval.

## Grading

Your teacher grades an own project with the same [rubric](../rubric/) as the project ideas. The criteria of your approved proposal take the place of the acceptance criteria of an idea. For a grade above 5.0 you build the extension from your proposal.

You run the check `project` without `--idea`. It then checks only the general part of the mandatory blocks. You show how you meet your acceptance criteria in the README and the screencast.
