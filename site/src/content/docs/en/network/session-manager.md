---
title: Session Manager
description: Access to instances without SSH and without an open port through Session Manager, the agent's path to AWS through a public address, a NAT gateway or endpoints, and a shell and port forwarding from your laptop.
sidebar:
  order: 4
---

:::message[Simone Wyss]
"When something in the portal gets stuck, someone from the platform team has to get onto the server. I still don't want an open SSH port. Is there a way without one, even for servers that aren't on the internet at all?"
:::

:::goals
After this chapter you can:

- Explain how Session Manager reaches an instance without an open port
- Name the three paths the agent can take to AWS and compare what they cost
- Open a shell on an instance in the console and from your laptop
- Bring a port of an instance to your laptop with port forwarding
:::

## Access without an open port

Session Manager is part of AWS Systems Manager. The SSM Agent runs on the instance and comes preinstalled with Amazon Linux 2023. The agent itself opens an outbound HTTPS connection to the Systems Manager endpoints of the region and keeps it open. When you start a session, AWS hands it to the agent over this connection. The instance needs no inbound rule, no SSH key and no jump host.

IAM decides who may start a session, and in your Learner Lab your role `voclabs` may. The agent signs in with the role of the instance profile, and `LabRole` includes the policy `AmazonSSMManagedInstanceCore` for this purpose. An instance without an instance profile never shows up in Session Manager. Every session is visible in AWS and can be recorded to S3 or CloudWatch Logs if you want.

![The path of a Session Manager session. On the left you open a session on your laptop with the AWS CLI and the Session Manager plugin, or in the console in your browser. Both reach the Systems Manager endpoints of the region. On the right, inside the VPC, the SSM Agent on the instance opens an outbound HTTPS connection to the same endpoints. It can take three paths there, through its public address and the internet gateway, from a private subnet through a NAT gateway, or through interface endpoints in the VPC. Notice that every arrow of an agent points out of the VPC and that the instance needs no inbound port.](../../../../assets/figures/en/p2c4-session-manager.svg)

## The path to AWS

To reach the endpoints, the agent needs a way out of the VPC. There are three:

| Path | When | Cost |
|---|---|---|
| public address and internet gateway | instance in a public subnet | per hour for the address |
| NAT gateway | instance in a private subnet | per hour and per GB, plus the Elastic IP address |
| interface endpoints for ssm, ssmmessages and ec2messages | private subnets without any way to the internet | per hour, endpoint and zone |

The portal sits in a public subnet and takes the first path. A database or an internal service in a private subnet needs the second or the third. Interface endpoints pay off when a network must have no way to the internet at all for security reasons. The agent registers a few minutes after boot. If it finds no way out at boot, it tries again later, which can take a while. Rebooting the instance speeds this up.

## A shell in the console

In the EC2 service, select the instance, choose "Connect" and the tab "Session Manager". A shell opens in your browser as the user `ssm-user`, who may run commands as root with `sudo`. Use it to look at the portal:

```bash
systemctl status portal
sudo journalctl -u portal -n 20
cat /etc/portal.env
curl -s localhost/status
```

`systemctl status portal` reports the service as `active (running)`, and the log shows gunicorn starting on port 80.

## From your laptop

With the AWS CLI and the Session Manager plugin from [chapter 0.3](../../start/tools/), you open the same shell in a terminal on your laptop. `exit` closes it.

```bash
aws ssm start-session --target i-0123456789abcdef0
```

Port forwarding brings a port of the instance to your laptop. The portal then answers at `http://localhost:8080`, and the traffic never touches its public address. In part 3 this is also how you reach the database in the private subnet. `Ctrl+C` ends the forwarding.

```bash
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSession --parameters portNumber=80,localPortNumber=8080
```

::::exercise[Shell]
Open a shell on the portal's instance, once in the console and once from your laptop. Where is the code stored that the portal shows? What does `curl -s localhost/status` report for the database?

:::solution
The code is in `/etc/portal.env` as `PORTAL_OWNER`. The user data script read it from the `owner` tag at first boot. For `database`, `/status` reports the kind `sqlite`, because the portal knows no database yet and keeps its data in a file on the volume.
:::
::::

::::exercise[Port forwarding]
Forward port 80 of the instance to port 8080 on your laptop and open the portal at `http://localhost:8080`. Keep the forwarding running and briefly remove the rule for port 80 from the group `web`. What still works, and what no longer does? Put the rule back afterwards.

:::solution
The portal still answers at `localhost:8080` but no longer at its public address. The forwarding runs through the agent's outbound connection and reaches port 80 from inside the instance. The security group only checks what comes in from outside.
:::
::::

::::exercise[Private instance (deep dive)]
Launch an instance `coe-abc-private` in the private subnet `private1` without a public address, with `LabInstanceProfile` and the default group of the VPC. Does it show up in Session Manager after five minutes?

Then give the instance a way to the internet for a short time. Create a NAT gateway in zonal mode in the subnet `public1` with a new Elastic IP address. Then add the route 0.0.0.0/0 to the NAT gateway to the route table of `private1`. Reboot the instance and open a shell. Which address does `curl -s https://checkip.amazonaws.com` report?

Clean up right away. Terminate the instance, delete the route and the NAT gateway, and release the Elastic IP address once the NAT gateway is gone. That keeps the exercise cheap.

:::solution
Without the NAT gateway the instance does not show up, since the agent cannot reach the endpoints. With the NAT gateway in place, it registers within a few minutes of the reboot. `checkip` shows the Elastic IP address of the NAT gateway, because all packets from the private subnets reach the internet with this address. You can release the Elastic IP address only after the NAT gateway is fully deleted. Until then it belongs to the gateway.
:::
::::
