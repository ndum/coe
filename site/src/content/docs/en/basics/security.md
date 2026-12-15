---
title: Security and permissions
description: The shared responsibility model for EC2, RDS and Lambda, IAM with the root user, users, groups, roles and policies, least privilege, LabRole as an example and the security services of AWS.
sidebar:
  order: 2
---

:::message[Beat Kläy]
"When something breaks here, I know whom to call. Who is in charge of what at AWS? And who may do anything at all in our account?"
:::

:::goals
After this chapter you can:

- Explain what AWS is responsible for and what you are responsible for with EC2, RDS and Lambda
- Tell the root user, users, groups, roles and policies of IAM apart
- Write a least-privilege policy and test it with the CLI
- Explain why LabRole is no model for an account of your own
- Place the main security services of AWS
:::

## Shared responsibility

AWS shares the responsibility for security with its customers. AWS is responsible for the security **of** the cloud, which means the data centers, the hardware, the network between them and the virtualization. You are responsible for security **in** the cloud, which means your data, the permissions in your account and everything you set up yourself. Where the line runs depends on the service.

![The shared responsibility for three services in six layers, from the data at the top to the data centers at the bottom. With EC2 you are responsible for data and access, the code of the application, the installed software and the operating system, AWS for virtualization and data centers. With RDS you are responsible for data and access and for tables and queries, AWS updates the database software in the maintenance window you choose and takes care of everything below. With Lambda you are responsible for data and access and the code of the function, AWS for runtime, operating system, virtualization and data centers. Notice that data and access stay with you for every service.](../../../../assets/figures/en/p1c2-responsibility.svg)

The more a service manages for you, the less you maintain yourself. On EC2 you patch the operating system, on RDS you only pick the maintenance window in which AWS applies the updates. With all three services, the permissions in IAM and the encryption of your data stay with you. Once a service runs in your VPC, its network rules such as security groups are yours as well. RDS offers automated backups, but you decide how long they are kept.

:::cc
In CC you met the shared responsibility for the service models IaaS, PaaS and SaaS, see [Shared responsibility](https://cc.ndum.ch/en/basics/models/#shared-responsibility). AWS applies the same model to each service on its own. EC2 corresponds to IaaS, while RDS and Lambda are closer to PaaS. In both courses, data and access stay with you.
:::

## IAM

AWS Identity and Access Management (IAM) controls who may do what in an account. IAM checks every request to AWS before it runs.

The **root user** comes with the account and signs in with the email address and password used to open the account. It may do anything, including closing the account. You therefore protect it with multi-factor authentication (MFA), which AWS now requires for every account, give it no access keys and use it only for the few tasks that only the root user can do. In the Learner Lab you have no access to the root user.

An **IAM user** stands for a person or an application with long-term credentials, that is a password or access keys. You collect users in **groups** and give the permissions to the group. A **role** has no long-term credentials. Whoever assumes it receives keys that expire after a short time. You know this from part 0 already, since the keys from "AWS Details" belong to the role `voclabs` and are valid for one session only. AWS recommends roles over users for people and services alike, because short-lived keys do less harm when they fall into the wrong hands.

The permissions themselves are written in **policies**, JSON documents made of statements. Each statement names an effect (`Allow` or `Deny`), actions such as `s3:GetObject` and the resources it applies to. IAM evaluates them by a simple rule. Anything no policy allows is denied, and an explicit `Deny` always wins, even if another policy allows the same action.

## Least privilege

The principle of least privilege gives every identity only the actions on the resources it needs for its job. The member portal, for example, has to read and write files in the folder `uploads/` of its bucket. It never needs to delete them, and other buckets are none of its business.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "UploadsOfThePortal",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::coe-abc-files-*/uploads/*"
    }
  ]
}
```

A policy takes effect only once it is attached to a user, a group or a role, and the Learner Lab does not let you create any of these. IAM can still simulate a policy without storing it. Save the policy as `policy.json` and pass its text directly. With `file://` this command reads the file the wrong way, and IAM rejects the policy.

```bash
aws iam simulate-custom-policy --policy-input-list "$(cat policy.json)" \
  --action-names s3:GetObject s3:PutObject s3:DeleteObject \
  --resource-arns arn:aws:s3:::coe-abc-files-123456789012/uploads/invoice.pdf \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output table
```

`allowed` means the action is permitted. `implicitDeny` means that no statement allows the action, so it is denied.

## LabRole as an example

The Learner Lab shows you the opposite. Since you cannot create roles, all services assume the same role `LabRole`. According to the Readme, its permissions are close to the ones you have in the console. An instance of the portal with this role could therefore also delete databases or empty buckets. That is convenient for a course. In an account of your own, every service would get a role of its own with exactly the permissions it needs.

```bash
aws iam get-role --role-name LabRole --query 'Role.AssumeRolePolicyDocument.Statement[].Principal.Service[]'
aws iam list-attached-role-policies --role-name LabRole --query 'AttachedPolicies[].PolicyName' --output table
```

The first command shows which services may assume the role, the second which policies are attached to it.

## Security services

This section is a deep dive, you don't need it for the assignment. AWS offers a range of services around security. You use some of them in the course, the others you should know about.

| Service | Purpose | In the course |
|---|---|---|
| IAM | Identities, roles and permissions | Everywhere |
| AWS IAM Identity Center | Sign-in of people across several accounts | Only in this overview |
| AWS KMS | Keys for encryption | Part 7 |
| AWS Secrets Manager | Passwords and keys of applications | Part 3 |
| AWS CloudTrail | Record of every call to AWS | Parts 0 and 7 |
| Amazon GuardDuty | Detects suspicious behavior in the account and the network | Briefly in part 7 |
| AWS Security Hub | Collects findings and checks the account against standards | Briefly in part 7 |
| AWS Config | Records configurations and checks them against rules | Only in this overview |
| Amazon Inspector | Looks for vulnerabilities in instances, container images and functions | Only in this overview |
| Amazon Macie | Finds sensitive data in S3 | Only in this overview |
| AWS WAF | Filters requests to web applications | Only in this overview |
| AWS Shield | Protects against DDoS attacks, the Standard tier at no extra charge | Only in this overview |

::::exercise[Reading LabRole (deep dive)]
Use the two commands above to read the trust relationship and the policies of `LabRole`. How many services may assume the role? Why does the role contradict the principle of least privilege?

:::solution
In the course's test account on December 9, 2026, 52 services were allowed to assume `LabRole`, among them EC2, Lambda and ECS. Seven policies were attached to the role, four managed by AWS and three of the lab. Together they allow nearly everything you may do in the console, so every service with this role gets far more permissions than it needs. Anyone who exploits a flaw in the portal gains access to almost the whole account through the role. Under least privilege, every service would get a role of its own.
:::
::::

::::exercise[Least privilege]
Test the portal's policy with `simulate-custom-policy` for `s3:GetObject`, `s3:PutObject` and `s3:DeleteObject`. Then test `s3:GetObject` for a file outside `uploads/`. What changes when you add a statement with `"Effect": "Deny"` for `s3:PutObject` to the policy?

:::solution
Reading and writing in `uploads/` are `allowed`, deleting is `implicitDeny` because no statement allows it. A file outside `uploads/` does not match the resource of the statement, so the result there is `implicitDeny` as well. With the additional statement, `s3:PutObject` becomes `explicitDeny`. An explicit deny always wins, even if another statement allows the same action.
:::
::::
