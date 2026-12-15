---
title: Containers and ECR
description: The Dockerfile of the portal, layers and the build cache, building in CloudShell, a private repository in ECR with immutable tags, a lifecycle policy and scanning, logging in and pushing.
sidebar:
  order: 1
---

:::message[Simone Wyss]
"Members keep asking for new things in the portal. For you, every new version means new instances, and those take minutes to come up. Someone told me containers do it in seconds. Show me what's behind that."
:::

:::goals
After this chapter, you can:

- Build an image from a Dockerfile and explain its layers
- Create a private repository in ECR with immutable tags
- Clean up old images with a lifecycle policy
- Build an image in CloudShell and push it to ECR
- Assess the findings of a scan
:::

:::cc
In CC, you compared VMs and containers, see [VMs and containers](https://cc.ndum.ch/en/basics/virtualization/#vms-and-containers). The web shop ran on k3s as an image from the GitHub registry, see [The web shop](https://cc.ndum.ch/en/platform/gitops/#the-web-shop). In part 6, ECR takes the role of the registry and ECS with Fargate the role of k3s.
:::

## Containers instead of instances

So far, every instance of the portal booted a fresh Amazon Linux. The user data installed Python, created a virtual environment, ran `pip` for the packages and fetched the RDS certificates. Only then did the instance answer its first request. Every new version and every replacement instance repeated that work.

A container brings all of it along. It is a process with its own view of the file system, the network and the process list, and it shares the kernel of the machine it runs on. Its file system comes from an **image**. You build the image once and then start it the same way everywhere, on your laptop, in CloudShell and in AWS. If an installation step fails, you find out during the build, not when an instance starts. A new version of the portal is a new image.

## The Dockerfile of the portal

The course repo has a Dockerfile in the folder `apps/portal`. It describes step by step how the image is made:

::code{file="apps/portal/Dockerfile"}

`FROM` picks the base image, here the official slim Python 3.14 image on Debian. `COPY` and `RUN` first copy only `requirements.txt` and install the packages. The code of the portal comes after that. `ADD` downloads the RDS certificates that the portal uses to recognize its database. `USER 10001` runs the portal without root privileges. `ENV` sets port 8080 and the paths, and `EXPOSE` documents the port. `CMD` starts gunicorn, which reads its settings from `gunicorn.conf.py`.

Every step that changes files adds a **layer** on top of the previous one. Docker keeps the layers. If you change only `portal.py`, Docker rebuilds from the step `COPY portal.py` on and takes everything below from the cache. That is why the packages come before the code. They rarely change and take the longest to install.

![On the left is CloudShell. The Dockerfile of the portal lies there in the course repo under apps/portal, and docker build turns it into the image coe-abc-portal:1.0.0. The image consists of layers, from the bottom up the base image python:3.14-slim, the packages from requirements.txt, the certificates of RDS and the code of the portal. On top are the settings, user 10001, port 8080 and the command gunicorn. In the middle, the repository coe-abc-portal in ECR takes the image with docker push. Its tags are immutable, a scan checks every new image, and a lifecycle policy removes old images. On the right, a task on Fargate pulls the image through its public address and starts a container from it. Notice that only layers the repository does not have yet travel to ECR.](../../../../assets/figures/en/p6c1-image.svg)

## Building in CloudShell

Docker comes preinstalled in CloudShell. In the test of December 13, 2026, the environment reported two vCPUs and 3.7 GB of memory, which is enough for the portal. A build of the portal took 26 seconds there. Only your home directory with 1 GB persists. Images live outside of it and are gone when the session ends. You lose nothing, because by then the finished image is in ECR.

```bash
cd ~/coe && git pull
docker build --provenance=false -t coe-abc-portal:1.0.0 apps/portal
docker images coe-abc-portal
```

The first build takes less than a minute. Unpacked, the image is about 190 MB. `--provenance=false` stops Docker from attaching a description of the build as a second manifest, which ECR would list as a separate untagged artifact.

A tag such as `1.0.0` names the version. Avoid `latest`. It doesn't tell you which version is running, and after every push it points to a different image.

::::exercise[The portal in a container (deep dive)]
Start the image in CloudShell with `docker run -d --name portal -p 8080:8080 coe-abc-portal:1.0.0`. Call `curl -s localhost:8080/status`, and use `docker exec portal id` to find out which user the portal runs as. Where does the portal keep members, files and events now? Remove the container afterwards with `docker rm -f portal`.

:::solution
`/status` reports `"status":"ok"`, with `sqlite` as the database, `local` for the files and `off` for the events. The instance name is the name of the container, and the zone is `local`. Without the environment variables for RDS, S3 and DynamoDB, the portal stores its data under `/tmp/portal` inside the container, and it disappears with the container. `id` prints `uid=10001`, so the portal does not run as root.
:::
::::

## The repository in ECR

Amazon ECR (Elastic Container Registry) stores images in private repositories in your account. Create one for the portal:

```bash
aws ecr create-repository --repository-name coe-abc-portal \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=6
```

You create the repository with the CLI, not in the OpenTofu code. It has to survive every `tofu destroy`, just like the bucket with the state. If OpenTofu deleted it during a teardown, all images would be gone, and the next build would find no image to start. The code only reads the repository later, through a data source.

`IMMUTABLE` makes the tags immutable, so `1.0.0` always refers to the same image. If you push a different image under a tag that already exists, ECR rejects it:

```text
The image tag '1.0.0' already exists in the 'coe-abc-portal' repository and cannot be overwritten because the tag is immutable.
```

Pushing the same image again under the same tag works without an error. A new version gets a new tag, such as `1.0.1`. That way you know which code runs in every task, and you can go back to an earlier version when you need to.

### Lifecycle policy

Every version stays in the repository until you delete it. A lifecycle policy does the cleanup for you. The rules in the folder `examples/ecr` expire untagged images after one day and otherwise keep the five newest:

::code{file="examples/ecr/lifecycle.json"}

```bash
aws ecr put-lifecycle-policy --repository-name coe-abc-portal \
  --lifecycle-policy-text file://$HOME/coe/examples/ecr/lifecycle.json
```

ECR applies the rules with some delay, usually within a day.

## Logging in and pushing

Docker logs in to ECR with a password that the CLI fetches and that is valid for twelve hours. The registry address contains your account ID and the region:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGISTRY=$ACCOUNT.dkr.ecr.us-east-1.amazonaws.com
aws ecr get-login-password | docker login --username AWS --password-stdin $REGISTRY
docker tag coe-abc-portal:1.0.0 $REGISTRY/coe-abc-portal:1.0.0
docker push $REGISTRY/coe-abc-portal:1.0.0
aws ecr describe-images --repository-name coe-abc-portal \
  --query 'imageDetails[].[imageTags[0],imageSizeInBytes,imagePushedAt]' --output table
```

`docker tag` gives the image a second name with the address of the repository. `docker push` uploads only the layers that ECR doesn't have yet. In the test, the push took less than five seconds. ECR stores the image compressed, at 79 MB. That storage is the only charge, billed per GB and month.

You may push from CloudShell because the CLI there works with your lab role. `LabRole` can only read from ECR. That is enough for the tasks in [chapter 6.2](../fargate/), since they only pull the image.

## The scan

With `scanOnPush=true`, ECR checks every new image for known vulnerabilities. This basic scan is free and runs at most once every 24 hours per image. It compares the operating system packages in the image with public vulnerability lists (CVEs). Packages that `pip` installed are covered only by the paid enhanced scanning with Amazon Inspector.

```bash
aws ecr describe-image-scan-findings --repository-name coe-abc-portal --image-id imageTag=1.0.0 \
  --query 'imageScanFindings.findings[].[severity,name,attributes[?key==`package_name`].value|[0]]' --output table
```

In the test, the result was ready twelve seconds after the push. It reported five high and three medium findings, all of them in Debian packages of the base image, such as `util-linux` and `perl`. `aws ecr describe-images` shows no status for the basic scan. If you ask for the findings right after the push, ECR answers with `ScanNotFoundException`, so wait a minute.

A finding doesn't mean the portal can be attacked. Check whether the affected program runs in the container at all and whether an attacker can reach it. The finding is fixed only once Debian ships a corrected package and you rebuild the image with `docker build --pull`. The new image gets a new tag.

::::exercise[Immutable tags (deep dive)]
Rebuild the image with `docker build --no-cache --provenance=false -t coe-abc-portal:1.0.0 apps/portal` and push it again as `1.0.0`. What does ECR report? Then push it as `1.0.1` and list the images in the repository.

:::solution
The new build produces a different image with a different digest, because Docker downloads the packages again and every layer carries new timestamps. ECR rejects the push as `1.0.0` because the tag is immutable. ECR accepts the image as `1.0.1`, and `describe-images` then lists two images. If you hadn't rebuilt the image, ECR would have accepted the push as `1.0.0`, since it's the same image.
:::
::::

::::exercise[Assessing findings (deep dive)]
List the findings of your image with `describe-image-scan-findings`. Pick a finding with the severity `HIGH`, open its description through the field `uri` and decide whether it affects the portal.

:::solution
The answer depends on the finding. In the test, one high finding concerned the program `nsenter` from `util-linux`. An attacker would already need to be logged in on the machine, and someone with root privileges would have to run `nsenter --join-cgroup` against the attacker's container. The portal never calls `nsenter` and doesn't run as root. The risk is low, but the package stays on the list until a new base image fixes it.
:::
::::
