---
title: State
description: What the state records, why it stays out of the Git repo, the bucket for the state with versions and a lock, the move with tofu init, taking over the table of part 3 with import, and drift.
sidebar:
  order: 2
---

:::message[Simone Wyss]
"What happens if your laptop breaks? Could anyone else still tell what belongs to the portal, or would we end up building everything twice?"
:::

:::goals
After this chapter, you can:

- Explain what the state records and why it stays out of the Git repo
- Move the state into a bucket with versions and a lock
- Take over an existing resource with `import`
- Spot drift and fix it
:::

## The content of the state

Without a backend, `tofu apply` writes the state into the file `terraform.tfstate` in the folder `tofu/`. It is JSON and records, for every resource, its address in the code and its ID at AWS, along with every attribute AWS reported the last time OpenTofu read it. That is how OpenTofu knows that `aws_vpc.main` in the module `network` is the VPC `vpc-0…` and not some other VPC in your account. After the build in [chapter 5.3](../modules/), this command shows you its entry.

```bash
tofu state show module.network.aws_vpc.main
```

Before every plan, OpenTofu reads the state, asks AWS for the actual state of every resource and compares both with the code. Without the state, OpenTofu no longer knows a single resource and plans to create everything a second time. For a database or a load balancer, that fails on names that are already taken. A VPC, however, quietly appears a second time, because its name is only a tag.

The state holds everything AWS reports about a resource, and for some resources that includes passwords and keys in plain text. So it never goes into the Git repo. Add these lines to the file `.gitignore` of your hand-in repo.

```text
.terraform/
*.tfstate
*.tfstate.*
*.tfplan
```

The file `.terraform.lock.hcl`, on the other hand, belongs in the repo, since it only records the versions of the providers.

## The state belongs in a bucket

A state on the laptop has three weaknesses. If the laptop gets lost, the state is gone. On a second computer, OpenTofu knows nothing. If two commands run at the same time, one overwrites the changes of the other. A bucket in S3 fixes all three. It lives at AWS, versioning keeps every earlier state, and a lock prevents two runs at once.

![On the left is the code, the files ending in .tf in the hand-in repo. It describes the desired state. In the middle, OpenTofu on the laptop reads the code and plans with plan what to do. On the right are the resources in us-east-1. OpenTofu calls the APIs of AWS there and reads the actual state back. Below OpenTofu is the bucket coe-abc-tfstate with your account ID. It holds the state with all its versions, OpenTofu reads it before every run and writes it again afterwards. During a run, the file .tflock locks the state against other runs. A dashed line connects the state with the resources, because it knows the ID at AWS for every address in the code. Notice that the state lives in the bucket, not in the Git repo.](../../../../assets/figures/en/p5c2-state.svg)

You create the bucket with the CLI, because OpenTofu cannot create buckets in the Learner Lab. As in part 3, its name ends with your account ID.

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api create-bucket --bucket coe-abc-tfstate-$ACCOUNT
aws s3api put-bucket-versioning --bucket coe-abc-tfstate-$ACCOUNT --versioning-configuration Status=Enabled
aws s3api put-bucket-tagging --bucket coe-abc-tfstate-$ACCOUNT \
  --tagging 'TagSet=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=5}]'
echo coe-abc-tfstate-$ACCOUNT
```

Block Public Access and encryption with SSE-S3 are already on for every new bucket, and in the test `get-public-access-block` showed all four switches as `True`. Versioning you turn on yourself. It is your safety net if a state gets damaged.

## The backend

The `backend` block in `versions.tf` names the bucket that holds the state. Enter the name from the last line above.

::code{file="examples/tofu/versions.tf"}

`key` is the path of the state inside the bucket, and `encrypt` encrypts it when it is stored. `use_lockfile` puts the file `portal/terraform.tfstate.tflock` next to the state while a run is in progress. A second run started meanwhile stops with `Error acquiring the state lock`. The lock used to need a DynamoDB table, but since version 1.10 this one setting is enough. Every `tofu apply` adds a new version of the state, and the console shows them for the object in the tab "Versions".

OpenTofu evaluates the `backend` block during `tofu init`, before it reads anything from AWS. Variables are allowed in it, but data sources such as the account ID from `aws_caller_identity` are not. That is why the account ID is spelled out in the code. It is no secret, but nothing you need to show publicly either. With the `backend` block, the state lives in the bucket from the start. You run `tofu init` in [chapter 5.3](../modules/), as soon as the modules are in your folder.

## Moving the state

This section is a deep dive, you don't need it for the assignment. If you did the exercise "Data sources" or built the network in the root module in [chapter 5.1](../opentofu/), a state already lies in the folder `tofu/`. `tofu init -migrate-state` moves it into the bucket.

```bash
tofu init -migrate-state
```

OpenTofu asks whether to copy the existing state into the new backend, and you answer `yes`. In the test, `portal/terraform.tfstate` was in the bucket afterwards. An empty `terraform.tfstate` and a copy in `terraform.tfstate.backup` stayed behind in the folder. Delete both so they cannot confuse you later.

```bash
aws s3 ls s3://coe-abc-tfstate-$ACCOUNT/portal/
rm terraform.tfstate terraform.tfstate.backup
```

## Taking over existing resources

The table `coe-abc-events` from part 3 already exists. If you describe it in the code, OpenTofu plans to create it, and AWS refuses because the name is taken. The command `tofu import` takes it into the state instead. The module `data` from [chapter 5.3](../modules/) describes the table like this.

::code{file="examples/tofu/modules/data/main.tf" lines="9-25"}

As soon as the modules are in your folder and `tofu init` has run, take over the table at its address in the module `data`. The command names the address in the code first, then the ID at AWS, which for a table is its name.

```bash
tofu import module.data.aws_dynamodb_table.events coe-abc-events
```

`tofu import` only records the table in the state and changes nothing at AWS. The next plan shows one change to it. The table has carried the tag `part=3` since part 3, and `default_tags` sets it to `5`. If your description differs from the real table, for example in a key, the plan shows a replacement with `-/+` instead of a change. Then adjust the code until only harmless changes remain, because a replacement deletes the table with all its items.

## The import block

This section is a deep dive, you don't need it for the assignment. Instead of the command, an `import` block can take over a resource as well. It acts only with the next `tofu apply`. If you built the network in the root module in [chapter 5.1](../opentofu/), this is how you take the table into the root module first. Append the block to `main.tf` together with the description of the table from above.

```hcl
import {
  to = aws_dynamodb_table.events
  id = "coe-${var.code}-events"
}
```

`to` names the address in the code and `id` the ID at AWS. The plan shows the import and the same change to the tags.

```bash
tofu plan
tofu apply
```

```text
Apply complete! Resources: 1 imported, 0 added, 1 changed, 0 destroyed.
```

The `import` block has done its job, so delete it from `main.tf` again. In [chapter 5.3](../modules/), a `moved` block then takes the table into the module `data`. For larger takeovers, `tofu plan -generate-config-out=generated.tf` writes the code of the imported resources for you.

## Drift

This section is a deep dive, you don't need it for the assignment. When someone changes a resource outside of OpenTofu, it no longer matches the code. That difference is called drift. You need a network from OpenTofu for this, from "The network as code" or from [chapter 5.3](../modules/). Set the tag `part` of the VPC to `2` with the CLI and then ask OpenTofu.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
aws ec2 create-tags --resources $VPC --tags Key=part,Value=2
tofu plan
```

```text
  # aws_vpc.main will be updated in-place
  ~ resource "aws_vpc" "main" {
        id                                   = "vpc-0…"
      ~ tags                                 = {
            "Name" = "coe-abc-vpc"
          - "part" = "2" -> null
        }
      ~ tags_all                             = {
          ~ "part"   = "2" -> "5"
            # (3 unchanged elements hidden)
        }
        # (16 unchanged attributes hidden)
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

OpenTofu notices the change while reading. The provider counts a tag set from outside as one of the VPC's own tags and plans to remove it there. In `tags_all`, the sum of its own tags and `default_tags`, `part` goes back to `5`. `tofu apply` restores the state the code describes. If the change should stay, it belongs in the code. If it is correct and only the state is outdated, `tofu apply -refresh-only` copies the actual state into the state file without changing anything at AWS.

::::exercise[Backend (deep dive)]
Create the bucket, enter it in the `backend` block and move the state with `tofu init -migrate-state`. Open the state in the bucket in the S3 console. How many versions does "Show versions" list after the import of the table?

:::solution
After the move and the import, the bucket showed two versions of `terraform.tfstate` in the test. Every run that changes something writes the state again and with it a new version, and the move was the first. There are also many versions and delete markers of `terraform.tfstate.tflock`. Every run, `tofu plan` included, creates the lock and deletes it again afterwards.
:::
::::

::::exercise[Import]
Take over the table `coe-abc-events` with `tofu import` into the module `data` as soon as the modules are in your folder. What does `tofu plan` show for the table before the import, and what afterwards? Are the items of the table still there after the import?

:::solution
Before the import, OpenTofu plans to create the table, and a `tofu apply` would then fail with `ResourceInUseException` because the name is taken. After the import, the plan shows only a change to the tags of the table. The items from parts 3 and 4 remain. The import does not change the table, it only records it in the state.
:::
::::

::::exercise[Drift (deep dive)]
Change the tag `part` of the VPC with the CLI and run `tofu plan`. Then set it back with `tofu apply`. What would `tofu apply -refresh-only` have done instead?

:::solution
The plan shows `1 to change`, and in `tags_all` the tag `part` switches from `2` to `5`. `tofu apply` sets the tag back. `tofu apply -refresh-only` would only have updated the state to match AWS. The tag would have stayed `2`, and the next regular plan would have reported the difference again, because the code asks for `5`.
:::
::::
