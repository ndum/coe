---
title: The Learner Lab
description: Your AWS account in the Learner Lab with sessions and their timer, the budget and its delay, what keeps running after a session, the restrictions of the lab, the reset and the console.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"AWS Academy gives you an account of your own. It has a fixed budget and rules that an ordinary account doesn't have. Learn them before you build anything in it. One mistake there can cost you the whole account."
:::

:::goals
After this chapter you can:

- Start, extend and end a session in the Learner Lab
- Explain what stops at the end of a session and what keeps running
- Read the budget and its delay correctly
- Name the main restrictions of the lab
- Open the console in the right region and find services
:::

## The account in the Learner Lab

The AWS Academy Learner Lab gives you a real AWS account for the length of your class. Your teacher enrolls you in a class on AWS Academy, and the invitation arrives by email. You find the course in AWS Academy on the left under "Courses". In the Learner Lab course, open the item "Launch AWS Academy Learner Lab" under "Modules". The lab's Readme is on the right, a terminal on the left, and above them are the buttons that control the lab.

Whatever you create in the account stays between sessions until your teacher ends the class. You can build a network one day and keep working in it the next.

## Sessions and the timer

"Start Lab" begins a session. As soon as the dot next to "AWS" turns green, your account is ready. A timer shows how much time the session has left, four hours at the start. If you click "Start Lab" again before it runs out, the timer goes back to four hours. "End Lab" ends the session right away.

When a session ends, the lab stops your running EC2 instances. At the start of the next session it starts them again, including the ones you stopped yourself, and from then on they cost compute time again. Terminate an instance you no longer need.

Everything else keeps running and keeps costing money, with or without a session. That includes NAT gateways, Elastic IPs, load balancers and RDS databases. If you stop a database, AWS starts it again on its own after seven days. [Chapter 0.4](../tags/) shows how AWS bills each of these while idle.

## The budget

Your account has a budget for the whole class. During a session the lab shows at the top how much of it you have used. The number comes from AWS Budgets and is usually updated only every eight to twelve hours. Something you created this afternoon may show up there tomorrow.

If you go over the budget, AWS Academy deactivates your account and everything in it is lost. Whatever is in your hand-in repo stays. Your teacher can enroll you in a second class once, but you are not entitled to it.

So plan ahead what a piece of work will cost. Every assignment names its cost drivers, and the checks warn you about anything that costs money by the hour.

## Restrictions

The lab allows only part of AWS. The rules are in the Readme, which you open with "Readme" in the lab. These are the ones that matter most for the course.

| Area | Rule in the Learner Lab |
|---|---|
| Regions | Only us-east-1 and us-west-2. The course works in us-east-1. |
| IAM | No users, groups or roles of your own. For services there is the role `LabRole` with the instance profile `LabInstanceProfile`. |
| EC2 | Instance sizes from nano to large. At most nine instances with 32 vCPUs in total run per region, the lab terminates any more right away. With 20 or more instances running at once, it deactivates your account and deletes everything in it. |
| EBS | Volumes up to 100 GB of type gp2, gp3, sc1 or standard. |
| Other services | Only the services in the Readme, each with its own limits. Going over a limit can get the account deactivated on the spot. |

In the lab you work with the role `voclabs`. It applies in the console, in CloudShell and to the AWS CLI credentials alike, and whatever it may not do, you may not do either. When AWS reports "AccessDenied" or "not authorized", the lab usually blocks that service or action.

## Reset

"Reset" puts your account back into its initial state. Everything you created is deleted for good. The reset does not restore the budget, so money you spent stays spent. Use it only if you cannot clean up your account any other way.

## The console

The "AWS" link at the top of the lab opens the AWS Management Console in a new tab. If your browser blocks the window, allow pop-ups for the lab's site. At the top right, choose the region "US East (N. Virginia)", which is us-east-1. Some services such as IAM are global and show no region. For all others, check the region before you create anything, because no check finds a resource in the wrong region.

You find services with the search field at the top, also with the shortcut Alt+S. The course pages use the labels of the English console. If your console is set to another language, switch it to English in the console settings. The account menu at the top right shows your 12-digit account ID.

::::exercise[Starting the lab]
Start your Learner Lab, open the console and set the region to us-east-1. Look up the role `LabRole` in IAM. Which services may assume it? Write down the account ID of your lab.

:::solution
In IAM you find `LabRole` under "Roles". The "Trust relationships" tab lists the services that may assume the role, among them `ec2.amazonaws.com`, `lambda.amazonaws.com` and `ecs-tasks.amazonaws.com`. In part 2 you give it to an instance through an instance profile, in part 6 to a Lambda function. You may not create roles of your own in the lab. The account ID is in the account menu at the top right.
:::
::::
