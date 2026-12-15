"""Check part1 for assignment 1: the exported cost estimate of the web shop in two regions"""
import csv
import io
import json
import pathlib
import re

# The export names each region as the calculator shows it, the spellings also accept the code of the region
REGIONS = (("US East (N. Virginia)", "us-east-1", ("n. virginia", "us-east-1")),
           ("Europe (Zurich)", "eu-central-2", ("zurich", "zürich", "eu-central-2")))
# The load profile of the assignment needs these three services in both regions
SERVICES = (("EC2", ("amazon ec2",)), ("Load Balancer", ("elastic load balancing", "load balancer")),
            ("RDS", ("amazon rds", "rds for")))
FOLDER = pathlib.Path.home() / "coe-part1"


def run(ctx):
    arn = ctx.client("sts").get_caller_identity()["Arn"]
    ctx.check(":assumed-role/voclabs/" in arn, "Du arbeitest mit der Rolle voclabs des Learner Labs",
              "You work with the role voclabs of the Learner Lab", arn.split("/")[0], arn.split("/")[0])
    estimate(ctx)


def amount(text):
    """Reads an amount such as 1,234.56 or USD 12.30, missing or broken values count as 0"""
    match = re.search(r"-?\d[\d,]*(?:\.\d+)?", str(text or ""))
    return float(match.group().replace(",", "")) if match else 0.0


def lines_from_json(data):
    """Collects (region, service, monthly) from every object of the export that names a region and a service"""
    found = []
    def walk(node):
        if isinstance(node, dict):
            keys = {key.lower(): key for key in node}
            region_key = keys.get("region")
            service_key = keys.get("service name") or keys.get("service")
            if region_key and service_key and isinstance(node[region_key], str):
                cost = node.get(keys.get("service cost", ""), {})
                monthly = cost.get("monthly") if isinstance(cost, dict) else node.get(keys.get("monthly", ""))
                found.append((node[region_key], str(node[service_key]), amount(monthly)))
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(data)
    return found


def lines_from_csv(text):
    """Collects (region, service, monthly) from the detailed table of a CSV export"""
    found = []
    header = None
    for row in csv.reader(io.StringIO(text)):
        cells = [cell.strip() for cell in row]
        lower = [cell.lower() for cell in cells]
        if "region" in lower and "service" in lower:
            header = lower
            continue
        if header and len(cells) >= len(header):
            item = dict(zip(header, cells))
            if item.get("region") and item.get("service"):
                found.append((item["region"], item["service"], amount(item.get("monthly"))))
    return found


def estimate_name(text, kind):
    """Reads the name of the estimate, from the key Name of a JSON export or the group hierarchy of a CSV export"""
    try:
        if kind == ".json":
            name = json.loads(text).get("Name", "")
            return name if isinstance(name, str) else ""
        column = None
        for row in csv.reader(io.StringIO(text)):
            lower = [cell.strip().lower() for cell in row]
            if "group hierarchy" in lower:
                column = lower.index("group hierarchy")
            elif column is not None and len(row) > column and row[column].strip():
                return row[column].split(" > ")[0].strip()
    except (ValueError, AttributeError):
        pass
    return ""


def estimate(ctx):
    files = [path for path in FOLDER.glob("*") if path.suffix.lower() in (".json", ".csv")] if FOLDER.is_dir() else []
    ctx.check(files, "Der Export der Schätzung liegt in ~/coe-part1/", "The export of the estimate is in ~/coe-part1/",
              "Exportiere die Schätzung als JSON oder CSV und lade sie in CloudShell nach ~/coe-part1/ hoch.",
              "Export the estimate as JSON or CSV and upload it to ~/coe-part1/ in CloudShell.")
    if not files:
        return
    # The newest upload counts, so a corrected export replaces the old one without deleting it
    path = max(files, key=lambda item: item.stat().st_mtime)
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    try:
        lines = lines_from_json(json.loads(text)) if path.suffix.lower() == ".json" else lines_from_csv(text)
    except ValueError:
        lines = []
    ctx.check(lines, f"Die Datei {path.name} enthält Dienste mit Region und Kosten",
              f"The file {path.name} holds services with region and cost",
              "Exportiere die Schätzung neu, ohne die Datei zu bearbeiten.", "Export the estimate again without editing it.")
    if not lines:
        return
    # The teacher compares the name with the code, the check only shows it
    name = estimate_name(text, path.suffix.lower())
    if name:
        ctx.note(f"Name der Schätzung: {name}", f"Name of the estimate: {name}")
    for name, code, spellings in REGIONS:
        in_region = [(service.lower(), monthly) for region, service, monthly in lines
                     if any(spelling in region.lower() for spelling in spellings)]
        missing = [label for label, words in SERVICES if not any(any(word in service for word in words) for service, _ in in_region)]
        total = sum(monthly for _, monthly in in_region)
        ctx.check(in_region and not missing, f"Die Schätzung enthält EC2, Load Balancer und RDS in {name}",
                  f"The estimate holds EC2, load balancer and RDS in {name}",
                  f"Es fehlt: {', '.join(missing) or name}", f"Missing: {', '.join(missing) or name}")
        ctx.note(f"Monatliche Kosten in {code}: USD {total:,.2f}", f"Monthly cost in {code}: USD {total:,.2f}")
