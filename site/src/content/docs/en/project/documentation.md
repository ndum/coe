---
title: Screencast and documentation
description: What your screencast shows in at most five minutes, how you record and store it, and how you write the README of one to two pages after the template.
sidebar:
  order: 9
---

There is no interview about your project. Your teacher sees your project in the screencast and reads the README. Together with the reports of the check they prove the mandatory blocks and the quality.

## The screencast

The screencast lasts at most five minutes. You talk while you show your work, and the camera is optional. Anything after five minutes doesn't count. These four parts belong in it:

1. The architecture, explained with the diagram from your README.
2. The acceptance criteria of your idea, live in the browser, the CLI or the console.
3. The result of the test and the email of the alarm you triggered.
4. A decision that you justify.

Record the screencast in sections during the second session, while your stack is running, and cut out the waiting. You don't need to show `tofu apply` and `tofu destroy`, because the reports of the check prove them. Make sure no credentials appear on screen, neither the keys from "AWS Details" nor a password from Secrets Manager.

Store the video in the place your school provides for it. Give your teacher access and put the link into the README. Only the link goes into the hand-in repo, not the video.

## The README

The README documents your project on one to two pages. It lives in your hand-in repo as `project/README.md` and follows the template from the course repo at `templates/project/en/README.md`. Write briefly, but so that a professional understands your solution and finds every step outside OpenTofu.

::code{file="templates/project/en/README.md"}

Draw the architecture diagram with a tool of your choice and put it next to the README as a PNG or SVG. It shows the services, the networks and the path of the data as your code creates them.

The table of the test puts every limit of your idea next to your measurement. The table of the costs puts the monthly estimate next to the costs in the lab, which you read in Cost Explorer as in [chapter 7.4](../../operations/costs/). Cost Explorer shows the second session only on the following day. If it is still missing when you hand in, work it out from the cost per hour that you measured in the first session.

The README holds at least two decisions and two lessons learned. They make the difference between a thin README and a good one. A decision names what you could have done differently and why you did it this way. In the lessons learned you describe specific cases instead of general insights. "OpenTofu is powerful" says little. A case such as "S3 rejected the replication rule as long as the destination bucket had no versioning. I only found the reason in the error message of `tofu apply`" says much more.

The AI declaration belongs in the README even if you used no AI tools. In that case you write "none".
