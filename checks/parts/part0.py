"""Check part0 for assignment 0: the role, a tagged bucket and that the CLI on the laptop created it"""
import json


def bucket_tags(s3, name):
    """The tags of a bucket as a dict, empty if it has none"""
    try:
        return {item["Key"]: item["Value"] for item in s3.get_bucket_tagging(Bucket=name)["TagSet"]}
    except Exception:
        return {}


def creation(ctx, name):
    """The CloudTrail event that created the bucket, or None while the event history does not show it yet"""
    events = ctx.call(ctx.client("cloudtrail").lookup_events,
                      LookupAttributes=[{"AttributeKey": "ResourceName", "AttributeValue": name}], MaxResults=50)
    for event in (events or {}).get("Events", []):
        if event.get("EventName") == "CreateBucket":
            return json.loads(event.get("CloudTrailEvent", "{}"))
    return None


def run(ctx):
    arn = ctx.client("sts").get_caller_identity()["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    region = ctx.session.region_name
    ctx.check(region == "us-east-1", f"Die Region ist {region}", f"The region is {region}")

    s3 = ctx.client("s3")
    listed = ctx.call(s3.list_buckets)
    if listed is None:
        return
    # The bucket of the assignment carries the three tags of chapter 0.4 with part 0
    found = [bucket["Name"] for bucket in listed["Buckets"] if bucket["Name"].startswith(f"coe-{ctx.code}-")]
    tagged = [name for name in found if bucket_tags(s3, name).get("part") == "0"]
    name = (tagged or found or [None])[0]
    ctx.check(name, f"Ein Bucket coe-{ctx.code}-… existiert ({name or 'keiner'})",
              f"A bucket coe-{ctx.code}-… exists ({name or 'none'})",
              "Lege den Bucket wie in Kapitel 0.4 mit der CLI auf dem Laptop an.",
              "Create the bucket with the CLI on your laptop as in chapter 0.4.")
    if not name:
        return
    location = ctx.call(s3.get_bucket_location, Bucket=name)
    if location is not None:
        where = location.get("LocationConstraint") or "us-east-1"
        ctx.check(where == "us-east-1", f"Der Bucket liegt in {where}", f"The bucket lies in {where}",
                  "Lösche ihn und lege ihn in us-east-1 neu an.", "Delete it and create it again in us-east-1.")
    tags = bucket_tags(s3, name)
    wanted = {"course": "coe", "owner": ctx.code, "part": "0"}
    missing = [f"{key}={value}" for key, value in wanted.items() if tags.get(key) != value]
    ctx.check(not missing, "Der Bucket trägt die Tags course=coe, owner und part=0",
              "The bucket has the tags course=coe, owner and part=0",
              f"Es fehlt: {', '.join(missing)}", f"Missing: {', '.join(missing)}")

    event = creation(ctx, name)
    if event is None:
        ctx.check(False, "CloudTrail zeigt, wer den Bucket angelegt hat", "CloudTrail shows who created the bucket",
                  "Der Verlauf von CloudTrail zeigt ein Ereignis erst nach einigen Minuten. Warte bis zu 15 Minuten.",
                  "The event history of CloudTrail shows an event only after a few minutes. Wait up to 15 minutes.")
        return
    # The AWS CLI names itself in the user agent, in CloudShell it adds exec-env/CloudShell
    agent = event.get("userAgent", "")
    if "exec-env/CloudShell" in agent:
        hint = ("Der Bucket stammt aus CloudShell. Lösche ihn und lege ihn mit der CLI auf deinem Laptop neu an.",
                "The bucket comes from CloudShell. Delete it and create it again with the CLI on your laptop.")
    else:
        tool = agent.strip("[]").split(" ")[0][:60]
        hint = (f"Der Bucket stammt nicht aus der AWS CLI, CloudTrail nennt {tool}.",
                f"The bucket does not come from the AWS CLI, CloudTrail names {tool}.")
    ctx.check("aws-cli/" in agent and "exec-env/CloudShell" not in agent,
              "Die AWS CLI auf deinem Laptop hat den Bucket angelegt", "The AWS CLI on your laptop created the bucket",
              *hint)
