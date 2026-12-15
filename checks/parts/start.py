"""Check start for chapter 0.3: CloudShell, the personal code and the region"""
import os
import sys


def run(ctx):
    version = ".".join(str(number) for number in sys.version_info[:3])
    ctx.check(sys.version_info >= (3, 9), f"Python {version} läuft", f"Python {version} runs")
    import boto3
    ctx.note(f"boto3 {boto3.__version__}", f"boto3 {boto3.__version__}")
    ctx.check(os.environ.get("AWS_EXECUTION_ENV", "").startswith("CloudShell"),
              "Der Check läuft in CloudShell", "The check runs in CloudShell",
              "Starte den Check in CloudShell, dort hat er die Rechte deiner Sitzung.",
              "Start the check in CloudShell, where it has the rights of your session.")
    arn = ctx.client("sts").get_caller_identity()["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    region = ctx.session.region_name
    ctx.check(region == "us-east-1", f"Die Region ist {region}", f"The region is {region}")
    ctx.check(os.environ.get("COE_CODE", "") == ctx.code, f"COE_CODE ist gesetzt ({ctx.code})",
              f"COE_CODE is set ({ctx.code})", "Trage export COE_CODE=... in ~/.bashrc ein.",
              "Add export COE_CODE=... to ~/.bashrc.")
