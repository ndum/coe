"""Function coe-<code>-files: records every new file of the portal in the table of events.

S3 calls the function for every object under uploads/. The function reads the file, computes its
SHA-256 checksum and writes an item of the type file with the size and the checksum, which the start
page of the portal lists among the events of today.
"""
import datetime
import hashlib
import os
import urllib.parse
import uuid

import boto3

# Code outside the handler runs once per execution environment, every later call reuses the clients
s3 = boto3.client("s3")
dynamodb = boto3.client("dynamodb")
TABLE = os.environ["TABLE"]


def handler(event, context):
    recorded = 0
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        # S3 writes the key URL-encoded into the event, a space arrives as +
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        size = record["s3"]["object"].get("size", 0)
        digest = hashlib.sha256()
        body = s3.get_object(Bucket=bucket, Key=key)["Body"]
        for chunk in iter(lambda: body.read(1024 * 1024), b""):
            digest.update(chunk)
        checksum = digest.hexdigest()
        moment = datetime.datetime.now(datetime.timezone.utc)
        name = key.split("/", 1)[-1]
        dynamodb.put_item(TableName=TABLE, Item={
            "day": {"S": moment.date().isoformat()},
            "at": {"S": f"{moment.isoformat(timespec='microseconds')}#{uuid.uuid4().hex[:6]}"},
            "type": {"S": "file"},
            "detail": {"S": f"{name} sha256 {checksum[:16]}"},
            "source": {"S": context.function_name},
            "size": {"N": str(size)},
            "sha256": {"S": checksum},
        })
        print(f"recorded {key} with {size} bytes and sha256 {checksum}")
        recorded += 1
    return {"recorded": recorded}
