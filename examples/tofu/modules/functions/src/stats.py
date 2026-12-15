"""Function coe-<code>-stats behind the route GET /stats: counts the events of the last seven days.

The answer lists the events by type, the number and the total size of the files that the function
coe-<code>-files recorded, and whether this call started a new execution environment.
"""
import collections
import datetime
import json
import os

import boto3

dynamodb = boto3.client("dynamodb")
TABLE = os.environ["TABLE"]
# Counts the calls of this execution environment, the first one is the cold start
calls = 0


def handler(event, context):
    global calls
    calls += 1
    today = datetime.datetime.now(datetime.timezone.utc).date()
    days = [(today - datetime.timedelta(days=offset)).isoformat() for offset in range(7)]
    events = collections.Counter()
    files, size = 0, 0
    for day in days:
        # One query per day reads only the partition of that day, a scan would read the whole table.
        # day, type and size are reserved words of DynamoDB, placeholders stand for them
        pages = dynamodb.get_paginator("query").paginate(
            TableName=TABLE, KeyConditionExpression="#d = :d", ProjectionExpression="#t, #s",
            ExpressionAttributeNames={"#d": "day", "#t": "type", "#s": "size"},
            ExpressionAttributeValues={":d": {"S": day}})
        for page in pages:
            for item in page.get("Items", []):
                kind = item.get("type", {}).get("S", "unknown")
                events[kind] += 1
                if kind == "file":
                    files += 1
                    size += int(item.get("size", {}).get("N", "0"))
    body = {"since": days[-1], "events": dict(sorted(events.items())), "files": {"count": files, "bytes": size},
            "cold": calls == 1, "calls": calls}
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}
