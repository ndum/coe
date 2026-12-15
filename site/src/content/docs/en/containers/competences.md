---
title: Competence grid for part 6
description: What you can do after part 6 and how to check it yourself.
sidebar:
  label: Competence grid
  order: 6
---

Use this grid to judge whether you can run an application in containers and functions on AWS. Read each row and solve the check task next to it without looking anything up. If it comes easily, you have reached the goal. If not, the link in the last column takes you to the right place. In the framework curriculum, part 6 mainly serves the competences B4.2 (applying current technologies), B7.1 (assessing the ICT architecture) and B4.6 (development tools).

| I can … | Check task | Look it up |
|---|---|---|
| build an image | Explain why the packages come before the code in the Dockerfile of the portal. | [Containers and ECR](../ecr/#the-dockerfile-of-the-portal) |
| manage images in ECR | Explain why the repository isn't part of the OpenTofu code and what immutable tags are good for. | [Containers and ECR](../ecr/#the-repository-in-ecr) |
| push an image | List the steps from `docker build` to the image in ECR. | [Containers and ECR](../ecr/#logging-in-and-pushing) |
| assess the findings of a scan | Describe how you decide whether a finding with the severity `HIGH` affects the portal. | [Containers and ECR](../ecr/#the-scan) |
| tell the building blocks of ECS apart | Explain the difference between a task definition, a task and a service. | [ECS with Fargate](../fargate/#ecs-and-fargate) |
| use the roles of a task | Name what ECS needs the execution role for and what the portal needs the task role for. | [ECS with Fargate](../fargate/#labrole-as-the-role-of-the-tasks) |
| put tasks behind a load balancer | Explain why the target group has the type `ip` and why the tasks get a public address. | [ECS with Fargate](../fargate/#load-balancer-and-target-group) |
| roll out new versions safely | Describe what ECS does when the tasks of a new version don't start. | [ECS with Fargate](../fargate/#the-circuit-breaker) |
| control the number of tasks (deep dive) | Explain why the service needs `ignore_changes` for `desired_count`. | [ECS with Fargate](../fargate/#service-autoscaling) |
| deploy a function | Explain when OpenTofu uploads a new version of the function. | [Lambda and events](../lambda/#packaging-with-opentofu) |
| recognize cold starts | Name how you spot a cold start in the log and which code runs during it. | [Lambda and events](../lambda/#handler-and-execution-environment) |
| connect a function to events | Name the two resources that connect a file in S3 to the function. | [Lambda and events](../lambda/#the-s3-trigger) |
| stay within the limits of the lab | Work out how many environments your functions occupy at most. | [Lambda and events](../lambda/#concurrent-executions-in-the-lab) |
| build an HTTP API | List the four parts of an HTTP API and what each one does. | [API Gateway](../api/#http-api) |
| set up CORS | Explain why `curl` gets the answer from any origin, while a browser on another page doesn't. | [API Gateway](../api/#cors) |
| protect an API from load | Describe what happens with more than ten requests at once. | [API Gateway](../api/#throttling) |

In part 7, you operate the portal. You monitor it, back up its data and keep an eye on the cost.
