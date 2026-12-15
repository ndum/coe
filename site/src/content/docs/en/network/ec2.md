---
title: EC2 and EBS
description: The member portal on an EC2 instance with Amazon Linux 2023, the instance types of the Learner Lab, user data, the instance profile, IMDSv2, EBS volumes and snapshots, and the difference between stopping and terminating.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"The network is ready. Now I'd like to see the portal in it, on a server that we can rebuild the same way at any time. And tell me what it costs while it runs and while it just sits there."
:::

:::goals
After this chapter you can:

- Launch an EC2 instance with a suitable image and instance type
- Install an application at first boot with user data
- Explain what the instance profile and IMDSv2 are for
- Use EBS volumes and snapshots and estimate what they cost
- Tell stopping an instance from terminating it
:::

## Image and instance type

An EC2 instance is a virtual machine. It boots from an Amazon Machine Image (AMI), which holds the operating system and defaults such as the size of the root volume. The portal runs on Amazon Linux 2023, a system that AWS maintains for EC2 and supports with updates until mid-2029. The SSM Agent for Session Manager and the AWS CLI come preinstalled.

The instance type sets CPU and memory. The Learner Lab allows only the sizes nano, micro, small, medium and large, and only On-Demand instances. Each region runs at most nine instances with 32 vCPUs between them at a time, and the lab terminates any instance beyond that. With 20 or more instances running at once, AWS Academy deactivates the account and deletes everything in it. The portal needs little. A `t3.micro` with two vCPUs and 1 GiB of memory is enough and costs money for as long as it runs.

Instance types of the T family are burstable. Over time they may use only part of their CPU, 10% per vCPU for a `t3.micro`, and they earn credits while they stay below that baseline. Load peaks spend the credits. T3 instances start in unlimited mode, so once the credits are gone, AWS charges the extra CPU time per vCPU hour. A portal with a few visitors never gets there, but the load test in part 4 will.

## User data

At first boot, cloud-init runs the script that you hand to the instance as user data. The script runs as root, may be up to 16 KB in size and writes its output to `/var/log/cloud-init-output.log`. User data sets up every instance the same way, however often you rebuild it. The portal's script installs Python, downloads the portal from the course repo, reads the `owner` tag of the instance and starts the portal as a systemd service:

::code{file="apps/portal/deploy/user-data.sh"}

The service runs gunicorn with the portal under a user of its own, `portal`, without root privileges. Ports below 1024 are otherwise reserved for root, so systemd grants the service the right to open port 80 and nothing else:

::code{file="apps/portal/deploy/portal.service"}

:::cc
In CC you set up VMs with the context of OpenNebula and cloud-init, see [Images, templates and context](https://cc.ndum.ch/en/iaas/images/). User data works on the same principle. EC2 passes the script on through its metadata service, and cloud-init runs it at first boot.
:::

## Instance profile and IMDSv2

The script reads the `owner` tag with the AWS CLI, so the instance needs an identity in AWS. It gets one through an instance profile, a wrapper around an IAM role. In the Learner Lab that is `LabInstanceProfile` with the role `LabRole`. Programs on the instance fetch short-lived keys for this role from the metadata service at the address 169.254.169.254, so no key is ever stored in a file on the server. The SSM Agent also signs in to AWS with this role.

The metadata service comes in two versions. IMDSv2 requires a token before every query, and only a PUT request can get one. A web application that can be tricked into fetching a URL of an attacker's choice therefore cannot leak the keys of the role. Amazon Linux 2023 requires IMDSv2 by default, which is why the script above fetches a token first.

## Launching the portal

In the EC2 service, you launch the instance with "Launch instances":

1. Name it `coe-abc-portal`. Under "Add additional tags", add `course`, `owner` and `part` for both the instance and its volume.
2. Pick "Amazon Linux 2023" from the Quick Start as the image and `t3.micro` as the type.
3. Under "Key pair", choose "Proceed without a key pair". You reach the instance through Session Manager.
4. Under "Network settings", choose "Edit", then your VPC, the subnet `public1` in us-east-1a, "Enable" for "Auto-assign public IP" and the existing group `web`.
5. Under "Advanced details", set "IAM instance profile" to `LabInstanceProfile` and leave "Metadata version" at "V2 only (token required)".
6. Paste the script from above into the field "User data".

After the launch, the script needs two to three minutes. The CLI shows the public address and the zone of the instance:

```bash
aws ec2 describe-instances --filters Name=tag:owner,Values=abc Name=instance-state-name,Values=running \
  --query 'Reservations[].Instances[].[InstanceId, PublicIpAddress, Placement.AvailabilityZone]' --output table
```

The portal answers at `http://` followed by this address. Its footer names the version, the instance, the zone and your code. For programs, `/status` returns the same as JSON, along with the state of the database, the file storage and the events:

```bash
curl http://203.0.113.10/status
```

## EBS volumes and snapshots

The root volume of the instance is an EBS volume, a disk on the network of its zone. Amazon Linux 2023 brings 8 GB of the type gp3. A volume lives in one zone and attaches to an instance in the same zone. The Learner Lab allows volumes up to 100 GB and the types gp2, gp3, sc1 and standard. gp3 is billed per GB and month, from the moment you create the volume and also while the instance is stopped.

A snapshot backs up a volume to S3. The first snapshot copies every block in use, each later one only the blocks that changed. From a snapshot you can create a new volume, in another zone as well. Snapshots are billed per GB and month as well. This creates a snapshot of the portal:

```bash
ID=i-0123456789abcdef0
VOL=$(aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].BlockDeviceMappings[0].Ebs.VolumeId' --output text)
aws ec2 create-snapshot --volume-id "$VOL" --description "Portal after part 2" \
  --tag-specifications 'ResourceType=snapshot,Tags=[{Key=course,Value=coe},{Key=owner,Value=abc}]'
```

## Stopping and terminating

A stopped instance no longer costs compute time, but its volume remains and is still billed. AWS takes the public IPv4 address back when the instance stops, so it gets a new one at its next start. If you need a fixed address, use an Elastic IP address. Like every public address, it is billed by the hour, also while the instance is stopped. "Terminate" deletes the instance and its root volume for good.

At the end of your session, the Learner Lab stops all running instances and starts them again when your next session begins. Terminate every instance that you no longer need. Thanks to its user data, the portal is back within a few minutes.

::::exercise[Portal]
Launch the portal as described and open it in your browser. Read the instance and the zone from its footer. Then use Session Manager from [chapter 2.4](../session-manager/) to look at `/var/log/cloud-init-output.log`. Which steps of the script can you recognize?

:::solution
The footer shows the ID of the instance, the zone us-east-1a and your code. The log lists the packages that dnf installs for Python 3.14 and ends with the message of cloud-init that the script has finished. The steps with curl and pip run quietly and only show up when something fails. `systemctl status portal` tells you whether the portal is running.
:::
::::

::::exercise[Snapshot (deep dive)]
Create a snapshot of the volume and post an announcement in the portal. Stop the instance and start it again. What happened to the public address, and what to the announcement? What would be left if you terminated the instance? Delete the snapshot afterwards with `aws ec2 delete-snapshot --snapshot-id snap-…`.

:::solution
After the start the instance has a new public address, and the announcement is still there. Without a database the portal keeps everything in SQLite on its root volume, which survives a stop. Terminating would delete the volume and the announcement with it. Only the snapshot would be left, and it does not contain the new announcement. That is why the portal moves its data to a database and its files to S3 in part 3.
:::
::::
