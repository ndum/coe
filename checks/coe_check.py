#!/usr/bin/env python3
"""Checks your work in the Learner Lab and writes a report with a hash.

Run it in CloudShell, where the course repo lies in ~/coe:

    python3 ~/coe/checks/coe_check.py start   chapter 0.3, CloudShell, personal code and region
    python3 ~/coe/checks/coe_check.py part0   assignment 0, the tagged bucket from the laptop
    python3 ~/coe/checks/coe_check.py part1   assignment 1, the exported estimate
    python3 ~/coe/checks/coe_check.py part2   assignment 2, the portal in its own network
    python3 ~/coe/checks/coe_check.py part3   assignment 3, the portal's data in S3, RDS and DynamoDB
    python3 ~/coe/checks/coe_check.py part4   assignment 4, load balancer, Auto Scaling, alarm and tests
    python3 ~/coe/checks/coe_check.py part5   assignment 5, the portal as OpenTofu code with its state in S3
    python3 ~/coe/checks/coe_check.py part6   assignment 6, the portal in containers on Fargate and two functions
    python3 ~/coe/checks/coe_check.py part7   assignment 7, logs, audit, a customer managed key, backup and restore
    python3 ~/coe/checks/coe_check.py part7 --final   the end of assignment 7 after tofu destroy
    python3 ~/coe/checks/coe_check.py project --idea a   the project, here idea A with the web shop in two zones
    python3 ~/coe/checks/coe_check.py project --idea b   the project, here idea B with the receipts in containers
    python3 ~/coe/checks/coe_check.py project --idea c   the project, here idea C with the registration in functions
    python3 ~/coe/checks/coe_check.py project --idea d   the project, here idea D across two regions
    python3 ~/coe/checks/coe_check.py project   an own project, only the general part of the mandatory blocks
    python3 ~/coe/checks/coe_check.py project --final   the end of the project after tofu destroy

The personal code comes from COE_CODE or --code, the language from COE_LANG (de or en). The report
lands in ~/coe-reports/ and is printed. The hash at its end covers the whole report, so a changed
report no longer matches it. The script is public, so the hash proves only that nobody edited the
report by hand afterwards, not that the check really ran.
"""
import argparse
import importlib
import os
import pathlib
import re
import sys

# Git Bash on Windows hands Python a pipe in the code page of Windows, umlauts then break
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import checklib  # noqa: E402

PARTS = ["start", "part0", "part1", "part2", "part3", "part4", "part5", "part6", "part7", "project"]
# The ideas whose acceptance criteria the check project can read so far
IDEAS = ["a", "b", "c", "d"]


def main():
    parser = argparse.ArgumentParser(description="Checks of the course CoE, they only read")
    parser.add_argument("part", choices=PARTS)
    parser.add_argument("--code", default=os.environ.get("COE_CODE", ""), help="personal code, default COE_CODE")
    parser.add_argument("--lang", default=os.environ.get("COE_LANG", "de"), choices=["de", "en"])
    parser.add_argument("--profile", help="AWS profile, only needed outside CloudShell")
    parser.add_argument("--final", action="store_true", help="part7 and project, the end after tofu destroy")
    parser.add_argument("--idea", choices=IDEAS, help="project only, the letter of your project idea")
    args = parser.parse_args()
    if args.final and args.part not in ("part7", "project"):
        parser.error("--final belongs to part7 and project")
    if args.idea and args.part != "project":
        parser.error("--idea belongs to project")
    code = args.code.strip().lower()
    english = args.lang == "en"
    if not re.fullmatch(r"[a-z][a-z0-9]{1,11}", code):
        sys.exit("Set your personal code with export COE_CODE=... or --code, 2 to 12 letters and digits." if english else
                 "Setze deinen persönlichen Code mit export COE_CODE=... oder --code, 2 bis 12 Buchstaben und Ziffern.")
    try:
        import boto3
        session = boto3.Session(profile_name=args.profile, region_name="us-east-1")
        account = session.client("sts").get_caller_identity()["Account"]
    except Exception as error:
        sys.exit(("No access to AWS: " if english else "Kein Zugriff auf AWS: ") + str(error)[:300])

    ctx = checklib.Context(code, args.lang, session, final=args.final, idea=args.idea or "")
    importlib.import_module(f"parts.{args.part}").run(ctx)
    # The final mode checks the cost drivers itself, a second list would only repeat them
    if not args.final:
        ctx.warnings += checklib.cost_drivers(ctx)
    name = f"{args.part}-final" if args.final else args.part
    stamp, text = checklib.report(ctx, name, account)
    folder = pathlib.Path.home() / "coe-reports"
    folder.mkdir(exist_ok=True)
    path = folder / f"{name}-{stamp.replace(':', '')}.md"
    path.write_text(text, encoding="utf-8")
    print(text)
    print(("Report saved in " if english else "Bericht gespeichert in ") + str(path))
    sys.exit(1 if ctx.failed else 0)


if __name__ == "__main__":
    main()
