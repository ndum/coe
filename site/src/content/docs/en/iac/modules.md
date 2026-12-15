---
title: Modules and variables
description: The root module with the modules network, data and app, variables, outputs and locals, moving code with moved, the database from the newest snapshot, the launch template with templatefile, tofu fmt and tofu validate, and the whole stack with one command.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"The network comes from code now. But I want the whole portal, with database, load balancer and group. And I want it organized so I can still find my way around when something has to change a year from now."
:::

:::goals
After this chapter, you can:

- Split code into modules with variables and outputs
- Move resources into a module with `moved` without rebuilding them
- Start a database from the newest snapshot and keep it at the teardown
- Write the settings of the portal into the launch template with `templatefile`
- Check code with `tofu fmt` and `tofu validate`
- Build the whole portal with one command
:::

## Modules

A module is a folder of `.tf` files. The folder in which you run `tofu` is the root module. It calls other modules with a `module` block, hands them values through variables and receives values back through outputs. Whatever happens inside a module stays inside. Each file stays manageable, and a module can be used a second time, for example for a second environment.

The portal's stack gets three modules. `network` builds the network from [chapter 5.1](../opentofu/), `data` the database and the table, and `app` the load balancer and the group. The boundaries follow what is built together and changed together.

![At the top is the root module in the folder tofu with the provider and its default_tags, the backend and the variables code and lang. It calls three modules. On the left, the module network builds the VPC with an internet gateway, four subnets, two route tables and the groups alb, web and db. In the middle, the module data creates the subnet group and the database from the newest snapshot, manages the table coe-abc-events and reads the bucket coe-abc-files. On the right, the module app builds the load balancer, target group, listener, launch template, Auto Scaling group and policy. At the bottom, arrows connect the modules. The module network gives the private subnets and the group db to data, and the VPC, the public subnets and the groups alb and web to app. The module data gives database, secret, bucket and table to app. Notice that the outputs of one module become variables of the next.](../../../../assets/figures/en/p5c3-modules.svg)

```text
tofu/
  versions.tf  variables.tf  outputs.tf  main.tf  terraform.tfvars
  modules/
    network/  main.tf  variables.tf  outputs.tf
    data/     main.tf  variables.tf  outputs.tf
    app/      main.tf  variables.tf  outputs.tf  user-data.sh.tftpl
```

The course repo holds all files of this chapter under `examples/tofu/`. Pull the latest version and copy the three modules `network`, `data` and `app` as well as the files of the root module except `versions.tf` into your folder `tofu/`. The other modules under `examples/tofu/modules/` follow in parts 6 and 7. Your `versions.tf` with the bucket from [chapter 5.2](../state/) stays. Read every file before you use it, the explanations follow below.

```bash
git -C ~/coe pull
mkdir -p ~/coe-abc/tofu/modules
cp -r ~/coe/examples/tofu/modules/{network,data,app} ~/coe-abc/tofu/modules/
cp ~/coe/examples/tofu/{variables,main,outputs}.tf ~/coe-abc/tofu/
```

## Variables, outputs and locals

A variable is the input of a module. The module `network` needs just one, the code for the names.

::code{file="examples/tofu/modules/network/variables.tf"}

An output is its result. `aws_subnet.public[*].id` collects the IDs of all subnets that `count` created into a list.

::code{file="examples/tofu/modules/network/outputs.tf" lines="1-11"}

A local is an intermediate value inside a module, such as `local.zones` with the first two zones of the region. Variables come from outside, while a module computes its locals itself. In the root module, the variable `code` gets a companion for the language of the portal, `de` or `en`. On these English pages, put `lang = "en"` into `terraform.tfvars`.

::code{file="examples/tofu/variables.tf"}

## The root module

The root module now holds only the provider and the calls of the modules. Values flow from module to module. `module.network.private_subnet_ids` is an output of the network and becomes the variable `private_subnet_ids` of the module `data`. That is how OpenTofu learns the order, so the database waits for the subnets.

::code{file="examples/tofu/main.tf"}

At the end is a `moved` block. It only matters if you took the table into the root module with an `import` block in the deep dive of [chapter 5.2](../state/). If you import it with `tofu import` straight into the module `data`, OpenTofu finds nothing at the old address and passes over the block.

The outputs at the end give the address of the portal and the endpoint of the database.

::code{file="examples/tofu/outputs.tf"}

## Moving with moved

This section is a deep dive, you don't need it for the assignment. It applies if you created the network in [chapter 5.1](../opentofu/) and the table in [chapter 5.2](../state/) in the root module. Since the import, the table sat at the address `aws_dynamodb_table.events`, and now it lives in the module `data`. Without `moved`, OpenTofu would see one resource that disappeared and another that is new. It would want to delete the table with all its items and create an empty one. With `moved`, it understands the move and changes nothing at AWS.

The network has no such block, so the plan tears it down and builds it again inside the module. At this moment that does no harm. The network holds no data and no instances yet, and rebuilding it takes half a minute. Twenty `moved` blocks, one per resource, would have kept the network standing. Once something runs in it, that is the way to go.

With the modules from the course repo, the plan in "The whole stack" then ends with `Plan: 29 to add, 0 to change, 20 to destroy.` The 20 are the network in the root module, which comes back in the module `network`. The line about the table says `has moved to module.data.aws_dynamodb_table.events`. Make sure it shows no replacement before you run `tofu apply`.

## The module data

The database is created from the newest manual snapshot. The first time, that is `coe-abc-db-final` from assignment 4, and later the snapshot that the last teardown took.

::code{file="examples/tofu/modules/data/main.tf" lines="26-72"}

The data source `aws_db_snapshot` looks for the newest manual snapshot of the database `coe-abc-db`. `snapshot_type = "manual"` leaves out the daily snapshots of the automated backups. The settings match the restore from [chapter 4.1](../../scaling/load-balancer/), gp2, private, seven days of backups. `storage_encrypted = true` has to be in the code, even though RDS takes the encryption from the snapshot anyway. Without that line, the next plan finds an unencrypted database in the code and wants to replace the real one. `manage_master_user_password` lets RDS manage the password in Secrets Manager again. After the restore, the provider makes the change from chapter 4.1 on its own.

When the database is deleted, RDS first takes a final snapshot. Its name must be new, because RDS never overwrites a snapshot. `timestamp()` adds date and time in UTC, for example `coe-abc-db-20261210-1832`, but it returns a new time on every run. The resource `terraform_data` therefore holds on to the time. It creates nothing in AWS, only a value in the state, and after the first `tofu apply`, `ignore_changes` leaves that value alone. The name records the moment `tofu apply` built the stack. After a teardown, the next build starts with a new time.

On the database, `ignore_changes` lists only `snapshot_identifier`, because RDS needs the snapshot once, when it creates the database. As soon as a newer snapshot exists, OpenTofu would otherwise see a different name and plan to replace the database. OpenTofu keeps comparing the name of the final snapshot. If you ever take over the database with `tofu import`, the state lacks that name until the next `tofu apply` fills it in. If the name were in `ignore_changes`, it would stay empty, and `tofu destroy` would fail.

Before it come the table from [chapter 5.2](../state/) and the data source for the bucket of part 3. OpenTofu only reads the bucket and leaves its settings alone.

::code{file="examples/tofu/modules/data/main.tf" lines="1-7"}

## The module app

The module `app` builds what you created with the CLI in part 4. Load balancer, target group and listener have the same settings as in [chapter 4.1](../../scaling/load-balancer/), and the group and its policy the same as in [chapter 4.2](../../scaling/auto-scaling/).

::code{file="examples/tofu/modules/app/main.tf"}

As in part 4, the launch template takes the AMI from `resolve:ssm:`. EC2 resolves the parameter only when an instance starts. A new AMI therefore changes neither the code nor the plan. With the data source from [chapter 5.1](../opentofu/), OpenTofu would see a new version of the template after every new AMI.

`default_tags` reaches neither the group nor the instances and volumes it launches. That is why the data source `aws_default_tags` reads the provider's tags. The two `tag_specifications` blocks of the launch template hand them to every new instance and its volume, and the instance gets its name on top. The block `dynamic "tag"` writes one `tag` block into the group for every tag. With `propagate_at_launch = false`, these tags stay with the group, because its instances already get their tags from the template.

`templatefile` writes the portal's settings into the user data. The template `user-data.sh.tftpl` is the user data from part 2, except that its five settings hold placeholders such as `${db_host}`. OpenTofu reads every `${` as a placeholder. Where the script itself needs `${`, it says `$${`, which turns back into `${` when the values are filled in.

::code{file="examples/tofu/modules/app/user-data.sh.tftpl" lines="10-16"}

Two things are missing from the group on purpose. Without `desired_capacity`, it starts with the minimum of two instances, and the next plan does not reset a desired capacity that target tracking raised. An `instance_refresh` block is missing because the lab denies the instance refresh. `tofu apply` would otherwise fail on every new version of the template.

## Formatting and validating

`tofu fmt` indents all files the same way and aligns the equals signs. `tofu validate` checks whether the code is valid without asking AWS. New modules are loaded only by `tofu init`.

```bash
tofu init
tofu fmt -recursive
tofu validate
```

## The whole stack

Before you plan, take the table into the module `data` with `tofu import` as in [chapter 5.2](../state/). The plan then shows every resource that is created.

```bash
tofu plan
```

With the modules from the course repo, the plan ends with `Plan: 29 to add, 1 to change, 0 to destroy.` The network, the database with its subnet group, and the load balancer and the group are new. For the table, only the tag `part` changes. If the plan wants to create the table or replace it with `-/+`, the import is missing or hit another address. Run `tofu apply` only once that is no longer the case.

```bash
tofu apply
```

In the tests, `tofu apply` took nine and a half to a little over ten minutes. The network was ready after less than half a minute and the load balancer after a little over two minutes. The database took longest, nine to nine and a half minutes. RDS first restores it from the snapshot and then turns on the management of the password. Only then are the launch template and the group created, because the user data needs the database endpoint and the name of the secret. Less than a minute after `tofu apply` finished, the portal answered through the load balancer.

```bash
tofu output
curl $(tofu output -raw url)/status
```

::::exercise[Modules (deep dive)]
If you took the table into the root module with an `import` block in the deep dive of [chapter 5.2](../state/), turn `main.tf` into the root module with the `moved` block. What does `tofu plan` show for the table with the block, and what without it? Run `tofu apply` only once the plan is right.

:::solution
With the block, the plan reports `aws_dynamodb_table.events has moved to module.data.aws_dynamodb_table.events` and no change to the table. Without it, the plan shows `aws_dynamodb_table.events will be destroyed` and `module.data.aws_dynamodb_table.events will be created`. A `tofu apply` would have deleted the table and created it empty, and the items from parts 3 and 4 would be lost.
:::
::::

::::exercise[The whole stack]
Build the whole stack with `tofu apply`. Which resource takes longest? Then call `/status` through the load balancer and compare the members with those from part 4.

:::solution
The database takes longest, nine to nine and a half minutes in the tests for the restore and the managed password. The load balancer took a little over two minutes. `/status` reports PostgreSQL with verified TLS, S3 and DynamoDB as `ok`. Under "Members", you find the same members as at the end of part 4, because the database comes from the final snapshot of assignment 4.
:::
::::
