#!/usr/bin/env python3
"""Writes the credentials of your Learner Lab session into an AWS profile.

In the Learner Lab, «AWS Details» shows a block for the AWS CLI that starts with [default] and holds
the access key, the secret key and the session token of the running session. Copy the block, then:

    python3 tools/coe-creds.py                   reads the block from the clipboard, profile coe
    python3 tools/coe-creds.py --stdin           paste the block, end with Ctrl+D (Windows: Ctrl+Z, Enter)
    python3 tools/coe-creds.py --profile other   another profile name

The profile lands in ~/.aws/credentials, its region us-east-1 in ~/.aws/config. Other profiles stay,
comments in the two files do not. The script prints no key. A session ends after four hours, the
next session has new keys, so run the script again after every start of the lab.
"""
import argparse
import configparser
import os
import pathlib
import re
import shutil
import subprocess
import sys

KEYS = ("aws_access_key_id", "aws_secret_access_key", "aws_session_token")
ENGLISH = os.environ.get("COE_LANG", "de") == "en"
# Git Bash on Windows hands Python a pipe in the code page of Windows, umlauts then break
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def tr(de, en):
    return en if ENGLISH else de


def clipboard():
    """Reads the clipboard with the tool of the operating system"""
    if sys.platform == "win32":
        commands = [["powershell", "-NoProfile", "-Command", "Get-Clipboard"]]
    elif sys.platform == "darwin":
        commands = [["pbpaste"]]
    else:
        commands = [["wl-paste", "--no-newline"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "--clipboard"]]
    for command in commands:
        if shutil.which(command[0]):
            done = subprocess.run(command, capture_output=True, text=True)
            if done.returncode == 0:
                return done.stdout
    sys.exit(tr("Die Zwischenablage ist nicht lesbar, nimm --stdin.", "The clipboard cannot be read, use --stdin."))


def parse(text):
    found = dict(re.findall(r"(aws_access_key_id|aws_secret_access_key|aws_session_token)\s*=\s*(\S+)", text))
    missing = [key for key in KEYS if key not in found]
    if missing:
        sys.exit(tr(f"Im Text fehlt {', '.join(missing)}. Kopiere den ganzen Block unter «AWS CLI» in «AWS Details».",
                    f'The text lacks {", ".join(missing)}. Copy the whole block under "AWS CLI" in "AWS Details".'))
    if not found["aws_access_key_id"].startswith("ASIA"):
        print(tr("Hinweis: Der Schlüssel ist kein temporärer Schlüssel einer Sitzung (ASIA...).",
                 "Note: the key is not the temporary key of a session (ASIA...)."))
    return found


def write(path, section, values):
    config = configparser.ConfigParser(interpolation=None)
    config.read(path, encoding="utf-8")
    if not config.has_section(section):
        config.add_section(section)
    for key, value in values.items():
        config.set(section, key, value)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as target:
        config.write(target)
    if os.name == "posix":
        path.chmod(0o600)


def main():
    parser = argparse.ArgumentParser(description=tr("Schreibt die Zugangsdaten des Learner Labs in ein AWS-Profil",
                                                    "Writes the credentials of the Learner Lab into an AWS profile"))
    parser.add_argument("--profile", default="coe", help="name of the profile (coe)")
    parser.add_argument("--stdin", action="store_true", help="read the block from the input instead of the clipboard")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.profile):
        sys.exit(tr("Der Profilname darf nur Buchstaben, Ziffern, Punkt, Minus und Unterstrich enthalten.",
                    "The profile name may only hold letters, digits, dot, minus and underscore."))

    if args.stdin:
        print(tr("Füge den Block ein und schliesse mit Ctrl+D ab (Windows: Ctrl+Z und Enter).",
                 "Paste the block and finish with Ctrl+D (Windows: Ctrl+Z and Enter)."))
    values = parse(sys.stdin.read() if args.stdin else clipboard())

    aws = pathlib.Path.home() / ".aws"
    credentials = pathlib.Path(os.environ.get("AWS_SHARED_CREDENTIALS_FILE", aws / "credentials"))
    config = pathlib.Path(os.environ.get("AWS_CONFIG_FILE", aws / "config"))
    write(credentials, args.profile, values)
    # In the config file every profile except default carries the word profile in its name.
    # The empty pager keeps the CLI from opening a pager that Git Bash may not have
    write(config, "default" if args.profile == "default" else f"profile {args.profile}",
          {"region": "us-east-1", "output": "json", "cli_pager": ""})
    print(tr(f"Profil {args.profile} geschrieben, Region us-east-1.", f"Profile {args.profile} written, region us-east-1."))

    if shutil.which("aws"):
        done = subprocess.run(["aws", "sts", "get-caller-identity", "--profile", args.profile, "--query", "Arn",
                               "--output", "text"], capture_output=True, text=True)
        if done.returncode == 0:
            print(tr(f"Test gelungen: {done.stdout.strip().rsplit('/', 1)[0]}", f"Test passed: {done.stdout.strip().rsplit('/', 1)[0]}"))
        else:
            print(tr("Der Test mit der AWS CLI schlug fehl: ", "The test with the AWS CLI failed: ") + done.stderr.strip()[:200])


if __name__ == "__main__":
    main()
