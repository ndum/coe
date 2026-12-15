---
title: Tools and hand-in repo
description: VS Code, the AWS CLI, the Session Manager plugin, OpenTofu, Git and Python on your laptop, Git Bash on Windows, the profile coe, CloudShell with the course repo, the check start and your hand-in repo.
sidebar:
  order: 3
---

:::message[Simone Wyss]
"In the pilot we work from our laptops, the way we will in production. Set up your workplace so that every command from the instructions runs for you. And keep a record of what you build, so the board can follow it."
:::

:::goals
After this chapter you can:

- Install the course tools on your laptop
- Write the credentials of a session into the profile `coe` with the helper script
- Set up CloudShell with the course repo and run the check `start`
- Create your hand-in repo and hand in work with a tag
:::

## Tools on your laptop

You work in three places. On your laptop you write code and send commands to your account. In the console and in CloudShell you work in the browser, right inside the Learner Lab. Your hand-ins go to your hand-in repo. The figure shows how these places fit together.

![Your workplace in three places. On the left is the laptop with VS Code and the tools of the course. The helper script coe-creds.py writes the keys from AWS Details into the profile coe, which the AWS CLI and OpenTofu use. On the right is the Learner Lab with your AWS account in us-east-1 and CloudShell, which holds the course repo and the checks. You download the report of a check to the laptop and hand it in with Git in your hand-in repo at the bottom. Notice that the keys are valid only until the session ends.](../../../../assets/figures/en/p0c3-workplace.svg)

Your laptop can run Windows, macOS or Linux. You need these tools during the Praktikum.

| Tool | Used for |
|---|---|
| VS Code | Editing code, configuration and answers, with a built-in terminal |
| Git | The course repo and your hand-in repo, with Git Bash on Windows |
| AWS CLI v2 | Commands to your AWS account |
| Session Manager plugin | Shells and port forwarding to instances from part 2 on |
| OpenTofu 1.10 or newer | Infrastructure as code from part 5 on |
| Python 3 | The helper scripts of the course |

On Windows, install everything with winget in PowerShell.

```powershell
winget install --id Git.Git -e
winget install --id Microsoft.VisualStudioCode -e
winget install --id Amazon.AWSCLI -e
winget install --id Amazon.SessionManagerPlugin -e
winget install --id OpenTofu.Tofu -e
winget install --id Python.Python.3.14 -e
```

On macOS, use Homebrew.

```bash
brew install git awscli opentofu python
brew install --cask visual-studio-code session-manager-plugin
```

On Linux, follow the instructions for the [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), the [Session Manager plugin](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-install-plugin.html) and [OpenTofu](https://opentofu.org/docs/intro/install/), and take Git and Python from your distribution. Open a new terminal after installing so it finds the new programs. These commands show whether everything is in place.

```bash
git --version
aws --version
session-manager-plugin
tofu version
```

## Git Bash on Windows

The commands on these pages are Bash. On macOS and Linux they run in the regular terminal. On Windows you use Git Bash, which comes with Git. In VS Code, make it the default terminal with "Select Default Profile" in the command palette.

Git Bash turns arguments that start with `/` into Windows paths. A parameter name such as `/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64` would become a path on your disk. The variable `MSYS_NO_PATHCONV=1` switches this conversion off. In exchange, Windows programs such as Git, Python or the AWS CLI no longer understand paths like `~/coe`. That is why the pages change into a folder with `cd` and give files as relative paths. Variables that hold a path get a Windows path from `cygpath -m`.

Add these lines once to the file `~/.bashrc` of Git Bash. They also set the profile `coe` for the AWS CLI and the cache of OpenTofu. The last line makes `python3` start Python as it does in CloudShell, because the command is called `py` on Windows.

```bash
cat >> ~/.bashrc <<'EOF'
export MSYS_NO_PATHCONV=1
export AWS_PROFILE=coe
export TF_PLUGIN_CACHE_DIR="$(cygpath -m "$HOME")/.terraform.d/plugin-cache"
alias python3='py -3'
EOF
mkdir -p ~/.terraform.d/plugin-cache
source ~/.bashrc
```

On macOS and Linux two variables are enough. Put them into `~/.zshrc` on macOS and into `~/.bashrc` on Linux.

```bash
cat >> ~/.zshrc <<'EOF'
export AWS_PROFILE=coe
export TF_PLUGIN_CACHE_DIR="$HOME/.terraform.d/plugin-cache"
EOF
mkdir -p ~/.terraform.d/plugin-cache
source ~/.zshrc
```

OpenTofu downloads the AWS provider for every project, and unpacked it takes about 800 MB. With the cache in `TF_PLUGIN_CACHE_DIR` it downloads the provider only once, and every project points to the same copy.

## The profile coe

The AWS CLI needs credentials. In the Learner Lab they are valid only for the current session and expire after four hours or with "End Lab". The helper script `coe-creds.py` from the course repo writes them into the profile `coe`, which the commands on these pages use. First, get the course repo onto your laptop.

```bash
cd ~
git clone https://github.com/ndum/coe.git
```

In the lab, open "AWS Details" and click "Show" next to "AWS CLI". Copy the whole block that starts with `[default]`. The script reads it from the clipboard.

```bash
cd ~/coe
python3 tools/coe-creds.py
```

The script writes the profile `coe` with the region us-east-1 into the files under `~/.aws` and finally shows which role the CLI works with. Other profiles in these files stay as they are. Every session has new keys, so repeat this step after each start of the lab. This command tells you whether the CLI works.

```bash
aws sts get-caller-identity
```

The output shows your account ID and the role `voclabs` under `Arn`. If the CLI reports "ExpiredToken", the session has ended and you fetch new keys. The keys give access to your account. Keep them out of every repo, every screenshot and every prompt to an AI assistant.

## CloudShell

CloudShell is a terminal in the browser that you open from its icon in the top bar of the console. It works with the rights of your session, so you need no profile there. Your home folder has 1 GB of space and stays between sessions. The checks of the course run in CloudShell. The first time you start it in a region, CloudShell greets you with a window that you close with "Close".

The checks need your personal code. Your teacher gives it to you, usually your short name. It has two to twelve lowercase letters and digits and starts with a letter. In the examples on these pages it is "abc". If you enter your code in the field "Your code" at the top, every command shows it and you can copy the commands as they are. Your browser remembers the code. Without an entry, replace "abc" yourself. These lines fetch the course repo, store your code in `~/.bashrc`, switch the reports to English and run the check `start`.

```bash
git clone https://github.com/ndum/coe.git ~/coe
echo 'export COE_CODE=abc' >> ~/.bashrc
echo 'export COE_LANG=en' >> ~/.bashrc
source ~/.bashrc
python3 ~/coe/checks/coe_check.py start
```

The check looks at Python, CloudShell, the role, the region and your code. Each line with `[x]` is met, and below a line with `[ ]` the check says what is missing. It saves the report in `~/coe-reports/`, and you download it with "Actions" › "Download file".

## The hand-in repo

For your hand-ins you create a private repo, on your school's GitLab or on GitHub. Name it `coe-` plus your code, for example `coe-abc`, and create it with a README. On GitLab, give your teacher the Reporter role, which can only read. On GitHub, invite them as a collaborator, because a private repo of a personal account only offers write access there. Your teacher tells you the user name.

Git writes your name and email address into every commit. Set both once on your laptop. The third line makes `git pull` replay your own commits on top of the new state when the repo has new commits from the browser.

```bash
git config --global user.name "Max Muster"
git config --global user.email "max.muster@example.ch"
git config --global pull.rebase true
```

Then clone the repo into your home folder. Your repo shows its address under "Code". How you sign in is described in the guides of [GitHub](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository) and [GitLab](https://docs.gitlab.com/topics/git/clone/).

```bash
cd ~
git clone https://github.com/mmuster/coe-abc.git
```

For every assignment you create a folder in the repo, from `part0/` to `part7/`. It holds the report of the check and your answers in `answers.md`. An assignment is handed in with a Git tag named after the part, such as `part0`. If you improve an assignment, set another tag like `part0-2`. The newest tag counts. Later the project goes into the folder `project/` in the same repo, as [The project](../../project/overview/#hand-in) describes.

:::cc
In CC you created a hand-in repo `cc-` plus your code, see [The hand-in repo](https://cc.ndum.ch/en/start/tools/). For CoE you add a second repo `coe-` plus your code. The steps are the same, except that here you work on your laptop instead of a server.
:::

::::exercise[Workplace]
Set up your laptop and CloudShell until the check `start` meets every line. Create your hand-in repo and clone it to your laptop. Then compare the output of `aws sts get-caller-identity` on the laptop and in CloudShell. Which role do you work with in each place? Where do the credentials come from?

:::solution
Both outputs show the same account and the role `voclabs`. On the laptop the credentials come from "AWS Details", sit in the profile `coe` and are valid until the session ends. CloudShell gets them from your console sign-in, so there is nothing to set up. If a line of the check `start` is not met, `COE_CODE` is usually missing from `~/.bashrc` or the check is not running in CloudShell.
:::
::::
