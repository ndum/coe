"""Tests of the two functions of part 6 with fake clients, they need boto3 but no AWS account"""
import datetime
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import unittest

SOURCE = pathlib.Path(__file__).resolve().parent.parent / "src"
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ["TABLE"] = "coe-test-events"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SOURCE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Context:
    function_name = "coe-test-files"


class FakeS3:
    def __init__(self, content):
        self.content = content
        self.keys = []

    def get_object(self, Bucket, Key):
        self.keys.append(Key)
        return {"Body": io.BytesIO(self.content)}


class FakeTable:
    def __init__(self, days=None):
        self.items = []
        self.days = days or {}
        self.queried = []

    def put_item(self, TableName, Item):
        self.items.append(Item)

    def get_paginator(self, name):
        table = self

        class Paginator:
            def paginate(self, **query):
                day = query["ExpressionAttributeValues"][":d"]["S"]
                table.queried.append(day)
                return [{"Items": table.days.get(day, [])}]
        return Paginator()


def upload_event(key, size):
    return {"Records": [{"eventSource": "aws:s3", "s3": {"bucket": {"name": "coe-test-files-1"},
                                                          "object": {"key": key, "size": size}}}]}


class FilesTest(unittest.TestCase):
    def test_records_the_file_with_size_and_checksum(self):
        files = load("files")
        files.s3, files.dynamodb = FakeS3(b"Protokoll der GV"), FakeTable()
        answer = files.handler(upload_event("uploads/Protokoll+GV+2027.pdf", 16), Context())
        self.assertEqual(answer, {"recorded": 1})
        self.assertEqual(files.s3.keys, ["uploads/Protokoll GV 2027.pdf"])
        item = files.dynamodb.items[0]
        checksum = hashlib.sha256(b"Protokoll der GV").hexdigest()
        self.assertEqual(item["type"], {"S": "file"})
        self.assertEqual(item["size"], {"N": "16"})
        self.assertEqual(item["sha256"], {"S": checksum})
        self.assertEqual(item["detail"], {"S": f"Protokoll GV 2027.pdf sha256 {checksum[:16]}"})
        self.assertEqual(item["source"], {"S": "coe-test-files"})
        self.assertEqual(item["day"]["S"], datetime.datetime.now(datetime.timezone.utc).date().isoformat())

    def test_an_event_without_records_changes_nothing(self):
        files = load("files")
        files.s3, files.dynamodb = FakeS3(b""), FakeTable()
        self.assertEqual(files.handler({}, Context()), {"recorded": 0})
        self.assertEqual(files.dynamodb.items, [])


class StatsTest(unittest.TestCase):
    def test_counts_the_events_of_seven_days(self):
        stats = load("stats")
        today = datetime.datetime.now(datetime.timezone.utc).date()
        days = {
            today.isoformat(): [{"type": {"S": "member"}}, {"type": {"S": "file"}, "size": {"N": "1200"}}],
            (today - datetime.timedelta(days=6)).isoformat(): [{"type": {"S": "file"}, "size": {"N": "300"}}],
            (today - datetime.timedelta(days=7)).isoformat(): [{"type": {"S": "member"}}],
        }
        stats.dynamodb = FakeTable(days)
        first = stats.handler({"rawPath": "/stats"}, None)
        body = json.loads(first["body"])
        self.assertEqual(first["statusCode"], 200)
        self.assertEqual(len(stats.dynamodb.queried), 7)
        self.assertEqual(body["events"], {"file": 2, "member": 1})
        self.assertEqual(body["files"], {"count": 2, "bytes": 1500})
        self.assertEqual(body["since"], (today - datetime.timedelta(days=6)).isoformat())
        self.assertTrue(body["cold"])
        second = json.loads(stats.handler({"rawPath": "/stats"}, None)["body"])
        self.assertFalse(second["cold"])
        self.assertEqual(second["calls"], 2)


if __name__ == "__main__":
    unittest.main()
