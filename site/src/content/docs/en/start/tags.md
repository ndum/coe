---
title: Tags and cleanup
description: The tags course, owner and part, finding resources by tag, what costs money while idle and what is free, the cleanup script with its dry run and the budget display.
sidebar:
  order: 4
---

:::message[Beat Kläy]
"In our own cloud we know what every member uses. The board wants to know the same on AWS. I never want to see a bill that nobody can explain."
:::

:::goals
After this chapter you can:

- Tag resources the way the course expects
- Find all resources with a tag with the CLI
- Judge what costs money while idle and what is free
- Find and delete cost drivers with the cleanup script
- Read the budget display correctly
:::

## Tags

A tag is a key and a value that you attach to a resource. It changes nothing about how the resource behaves. Tags help you find resources again and assign costs, and IAM permissions can refer to them as well. The course puts three tags on everything you create.

| Key | Value | Purpose |
|---|---|---|
| `course` | `coe` | The cleanup script and the checks recognize the course's resources by it |
| `owner` | Your code, such as `abc` | Shows whose resource it is, the checks compare it with your code |
| `part` | The number of the part, such as `0` | Shows which part created the resource |

Many resources also carry the tag `Name`, which the console shows as their name. Keys and values are case sensitive, so `Course` is a different tag from `course`.

## A bucket with tags

As a first example, create an empty S3 bucket from your laptop. It is also the bucket of assignment 0. A bucket holds files, and part 3 covers it in depth. Its name is shared across all AWS accounts worldwide and may exist only once. That is why you append your account ID, which the CLI looks up for you.

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api create-bucket --bucket "coe-abc-tags-$ACCOUNT"
aws s3api put-bucket-tagging --bucket "coe-abc-tags-$ACCOUNT" \
  --tagging 'TagSet=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=0}]'
aws s3api get-bucket-tagging --bucket "coe-abc-tags-$ACCOUNT"
```

In us-east-1, `create-bucket` needs nothing more. In any other region it also wants the region in `--create-bucket-configuration`. `put-bucket-tagging` replaces all tags of a bucket at once, so to add a tag you always pass all of them. EC2 instances and other EC2 resources get their tags when you create them, as part 2 shows.

## Finding resources by tag

The Resource Groups Tagging API finds every resource with a given tag, across all services of a region. This query lists everything in us-east-1 that belongs to the course:

```bash
aws resourcegroupstaggingapi get-resources --tag-filters Key=course,Values=coe \
  --query 'ResourceTagMappingList[].ResourceARN' --output table
```

In the console, the Tag Editor would do this search. The lab blocks it. The console redirects it to Resource Explorer, whose search is blocked as well. In the test of December 13, 2026, a notice in the console also announced that the Tag Editor goes away in 2027.

Deleted resources stay in the list for a while, terminated instances and deleted NAT gateways sometimes for more than an hour. The console of each service tells you whether a resource still exists.

## Costs while idle

Many resources cost money for as long as they exist, whether you use them or not. Others cost only while they compute or store data. The table shows how AWS bills them while idle. AWS counts a month as 730 hours.

| Resource | Cost while idle |
|---|---|
| VPC, subnets, route tables, internet gateway and security groups | None |
| Empty S3 bucket | None, stored data is billed per GB per month |
| Stopped EC2 instance | No compute time, but its gp3 volume is still billed per GB per month |
| Snapshot of a volume | Per GB per month |
| Public IPv4 address or Elastic IP | Per hour |
| NAT gateway | Per hour, plus its Elastic IP |
| Application Load Balancer | Per hour |
| RDS database | Costs by the hour while it runs, its storage even while stopped |

An Elastic IP always costs money, even while its instance is stopped. The most expensive mistake in the course is a forgotten NAT gateway, because it runs day and night. The parts that create these resources repeat their costs.

## Cleaning up with the script

The cleanup script `tools/cleanup.py` from the course repo searches both regions of the lab for everything that costs money by the hour. It finds running instances, NAT gateways, unattached Elastic IPs, interface endpoints, load balancers, RDS databases, ECS services and EKS clusters, as well as the buckets with the tag `course=coe`. In CloudShell you run it like this.

```bash
python3 ~/coe/tools/cleanup.py
```

Without options the script deletes nothing. It only prints a list, which is its dry run. Only with `--delete` does it delete, and only after you confirm with `yes`.

```bash
python3 ~/coe/tools/cleanup.py --delete
```

The script deletes in an order that works, for example a NAT gateway before its Elastic IP. An RDS database gets a final snapshot first. Without further options it deletes every cost driver, including those without the course tags. `--tagged` limits it to resources with `course=coe`. It never touches the lab's own resources. On your laptop you run it from the course repo with `python3 tools/cleanup.py`, and the profile `coe` already applies there.

## Keeping an eye on the budget

The budget display in the lab lags by hours, as [chapter 0.2](../lab/) explains. Cost Explorer in the console also updates costs at most once a day. So don't rely on the display. Work out what a task costs before you start it. At the end of every session, run the dry run of the cleanup script and delete whatever it lists that should not run overnight.

:::cc
In CC you used showback to assign each member its usage, see [Showback](https://cc.ndum.ch/en/tenants/showback/). On AWS, tags take over this job. For billing to split costs by a tag, someone with access to billing activates it as a "cost allocation tag".
:::

::::exercise[A bucket with tags]
Create the bucket `coe-abc-tags-…` with the three tags from your laptop. Find it by its tags with the CLI. Run the dry run of the cleanup script in CloudShell. Does the bucket show up? Don't delete it yet, because it is the bucket of assignment 0.

:::solution
The query shows the ARN of the bucket, and with `--query 'ResourceTagMappingList[].Tags'` also its three tags. The dry run lists it as "S3 bucket" with `course=coe`, because the script looks for buckets with this tag. An empty bucket costs nothing, so it can stay until you hand in assignment 0. After that, the script deletes it with `--delete` and `yes`, along with everything in it. It then disappears from the S3 console right away, while the list of the Tagging API may still show it for a while.
:::
::::

::::exercise[A weekend while idle (deep dive)]
Your session ends on Friday at 5 p.m. Your account holds a t3.micro instance with an 8 GB volume, a NAT gateway with its Elastic IP and an empty bucket. Which of them cost money until Monday at 8 a.m.? What happens when you start the lab on Monday?

:::solution
Until Monday at 8 a.m., 63 hours pass. The instance is stopped and costs no compute time, but its volume keeps costing money. The NAT gateway costs money for each of the 63 hours, and so does its Elastic IP. The empty bucket costs nothing. Most of the cost comes from the NAT gateway. When you start the lab on Monday, the instance starts again and costs compute time from then on. So delete the NAT gateway before the weekend, and terminate the instance as soon as you no longer need it.
:::
::::
