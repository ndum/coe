---
title: OpenTofu with AWS
description: The AWS provider with your profile, tags on every resource with default_tags, data sources for zones, LabRole, LabInstanceProfile and the current AMI, the limits of the Learner Lab and the network of part 2 as code.
sidebar:
  order: 1
---

:::message[Simone Wyss]
"Every session, you type a dozen commands until the portal runs again, and as many in the evening so it costs nothing overnight. One forgotten step costs us money or the portal. I want the portal to come up with one command in the morning and disappear with one command in the evening. The members' data has to survive that."
:::

:::goals
After this chapter, you can:

- Set up OpenTofu with the AWS provider and your profile `coe`
- Tag every resource with `default_tags`
- Read what already exists in the account with data sources
- Work around the limits the Learner Lab puts on OpenTofu
- Describe, plan and build the network of part 2 as code
:::

## Code instead of commands

In parts 2 to 4, you built the portal piece by piece with the console and the CLI. Each command changes something, and the order is right only because you know it. With infrastructure as code, you describe the result instead. OpenTofu compares that description with what exists at AWS and works out the steps on its own. The code lives in a Git repo, where you can read it, compare it with an older version and apply it as often as you like.

OpenTofu is a fork of Terraform under the Linux Foundation with the open source license MPL 2.0. The language and the providers are the same, so a guide written for Terraform usually helps with OpenTofu as well. You installed OpenTofu in [chapter 0.3](../../start/tools/). Part 5 needs version 1.10 or later, and the test ran 1.12.0.

```bash
tofu version
```

:::cc
In CC, you created two VMs on OpenNebula with OpenTofu, see [OpenTofu with OpenNebula](https://cc.ndum.ch/en/platform/opentofu/). The language stays the same, only the provider now talks to AWS. Desired state, plan and drift from [Infrastructure as code](https://cc.ndum.ch/en/platform/iac/) apply here just the same.
:::

## The folder for the code

The code lives in your hand-in repo in the folder `tofu/`. It keeps growing in parts 6 and 7, while report and answers go into the folder `part5/` as before. OpenTofu reads all files ending in `.tf` in a folder together, so splitting the code into files only helps you find things.

```bash
cd ~/coe-abc
mkdir tofu
cd tofu
```

| File | Content |
|---|---|
| `versions.tf` | the version of OpenTofu and the provider |
| `variables.tf` | the variables with description and validation |
| `terraform.tfvars` | your values for the variables |
| `main.tf` | provider, data sources and resources |

## The provider

A provider translates the blocks in the code into calls to an API. Version 6.75.0 of the provider `hashicorp/aws` knows exactly 1,775 types of resources and 690 data sources. Create `versions.tf`.

```hcl
terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
```

`~> 6.0` allows any version 6 but no version 7. The version `tofu init` actually fetches goes into the file `.terraform.lock.hcl`. Commit that file, so every run works with the same version. In the test on December 10, 2026, it was 6.75.0.

Keys never go into the code. Like the AWS CLI, the provider reads them from the profile that `AWS_PROFILE` names. Since [chapter 0.3](../../start/tools/) that is `coe`, and `coe-creds.py` writes the keys of each session into it. When the session expires, OpenTofu stops with `ExpiredToken`. Start the lab again, fetch the new keys with `coe-creds.py` and run the same command once more.

## Tags on everything

The `provider` block sets the region and the tags every resource should carry. `default_tags` attaches them to everything that supports tags, so they can no longer go missing the way they easily did with the CLI.

```hcl
provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "5"
    }
  }
}
```

`var.code` is a variable. You declare it in `variables.tf`, and the validation rejects a typo before it ends up in a name.

::code{file="examples/tofu/variables.tf" lines="1-9"}

Your value goes into `terraform.tfvars`, which OpenTofu reads on its own.

```hcl
code = "abc"
```

A few resources are out of reach for `default_tags`. An Auto Scaling group has its own `tag` blocks, and the instances and volumes it launches get their tags from the launch template. That is why the module `app` in [chapter 5.3](../modules/) passes the provider's tags on to them itself.

## Data sources

A data source reads something that already exists. OpenTofu never creates it and never deletes it. The course needs four data sources again and again. In the exercise "Data sources", you put them into `main.tf` below the provider and read them with `tofu apply`.

```hcl
data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_iam_role" "lab" {
  name = "LabRole"
}

data "aws_iam_instance_profile" "lab" {
  name = "LabInstanceProfile"
}

data "aws_ssm_parameter" "al2023" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

output "zones" {
  value = data.aws_availability_zones.available.names
}

output "lab_role" {
  value = data.aws_iam_role.lab.arn
}

output "instance_profile" {
  value = data.aws_iam_instance_profile.lab.role_name
}

output "ami" {
  value = data.aws_ssm_parameter.al2023.insecure_value
}
```

OpenTofu treats the value of a parameter as sensitive and hides it in its output. The AMI is public, so `insecure_value` shows it anyway. `tofu init` downloads the provider, and thanks to the cache from [chapter 0.3](../../start/tools/) only the first time. `tofu apply` reads the data sources and prints the outputs.

```bash
tofu init
tofu apply
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Outputs:

ami = "ami-0f9601fd6d013c5fe"
instance_profile = "LabRole"
lab_role = "arn:aws:iam::123456789012:role/LabRole"
zones = tolist([
  "us-east-1a",
  "us-east-1b",
  "us-east-1c",
  "us-east-1d",
  "us-east-1e",
  "us-east-1f",
])
```

`123456789012` stands in for your account ID. `tofu apply` created nothing, because the code holds no resource yet. Reading is free.

## Limits of the Learner Lab

The Learner Lab forbids some things that OpenTofu would normally create without a second thought. Each has a way around it.

| Plan | In the Learner Lab | Way around |
|---|---|---|
| bucket with `aws_s3_bucket` | fails, because the provider reads the Object Lock setting after creating the bucket and the lab denies that | create the bucket with the CLI, read it with `data "aws_s3_bucket"`, versioning and rules as resources of their own |
| your own IAM roles and users | denied | read `LabRole` and `LabInstanceProfile` with data sources |
| instance refresh of a group | denied, see [chapter 4.2](../../scaling/auto-scaling/) | no `instance_refresh` block, replace instances by hand |
| work after the session ends | the keys expire | restart the lab, run `coe-creds.py`, repeat the command |
| OpenTofu in CloudShell | 1 GB is not enough for the provider | OpenTofu on the laptop |

## Taking down the old network

You built the network of part 2 in the console. From now on it comes from code, so the old one goes. The bucket, the table and the snapshot of parts 3 and 4 stay. The subnet group of the database goes first, because RDS does not delete it along with the VPC.

```bash
aws rds delete-db-subnet-group --db-subnet-group-name coe-abc-db
```

Delete the VPC in the console under VPC › Your VPCs. Select `coe-abc-vpc`, choose Actions › Delete VPC and confirm with `delete`. The console deletes the subnets, route tables, internet gateway, network ACLs and security groups along with it. With the CLI, this would take a dozen commands in the right order.

## The network as code

This section is a deep dive, you don't need it for the assignment. On the path through the core, the network only comes into being in [chapter 5.3](../modules/), from the module `network`. Here you build it in the root module first. Append it to `main.tf`. You already have the data source for the zones from the exercise "Data sources", so the code starts at `locals`.

::code{file="examples/tofu/modules/network/main.tf" lines="6-140"}

An expression like `aws_vpc.main.id` refers to another resource. From it, OpenTofu learns that the VPC must exist before the subnets. `count = 2` creates two subnets, and `count.index` is 0 and 1. `cidrsubnet()` computes the ranges, `10.0.0.0/20` and `10.0.16.0/20` for the public subnets and `10.0.128.0/20` and `10.0.144.0/20` for the private ones, as in part 2. You know the groups `alb`, `web` and `db` from part 4, and their rules are resources of their own.

One quirk of the provider concerns the rules for outbound traffic. AWS gives every new group a rule that allows all outbound traffic. The provider removes it, because everything should be in the code. The groups `alb` and `web` therefore need an `egress` rule of their own. Without it, the load balancer could not reach the instances and the instances could not reach the internet. The group `db` sends nothing on its own and needs none.

```bash
tofu plan
tofu apply
```

`tofu plan` lists each resource with `+` and ends with `Plan: 20 to add, 0 to change, 0 to destroy.` `tofu apply` shows the same plan and asks whether to carry it out. Only after `yes` does it create anything, which took 22 seconds in the test. Afterwards, `tofu state list` shows every resource OpenTofu now manages.

```bash
tofu state list
```

::::exercise[Data sources (deep dive)]
Read the four data sources with `tofu apply`. Which role is inside `LabInstanceProfile`? Why does `tofu apply` create nothing? What happens to the output `ami` when AWS publishes a new Amazon Linux?

:::solution
`LabInstanceProfile` holds the role `LabRole`, so instances get the same permissions as Lambda or ECS with `LabRole`. `tofu apply` creates nothing because the code contains only data sources and outputs. OpenTofu reads data sources again on every run, so after AWS publishes a new AMI, the next run shows its ID.
:::
::::

::::exercise[Network as code (deep dive)]
After deleting the old network, build the new one in the root module with OpenTofu. How long does `tofu apply` take? Run `tofu plan` once more afterwards. What does it report, and why? Compare the new VPC in the console with the old one from part 2.

:::solution
In the test, the network was ready after 22 seconds. The second plan reports `No changes. Your infrastructure matches the configuration.` Code, state and AWS agree, so OpenTofu has nothing to do. The new VPC has the same ranges and names as the old one. Instead of one route table per private subnet as in the wizard, both private subnets share one. Every resource carries the tags `course`, `owner` and `part`, even route tables and rules you never tagged in part 2.
:::
::::
