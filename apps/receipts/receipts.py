#!/usr/bin/env python3
"""Receipts of Treuhand Aaregg for idea B of the project of the course CoE.

Clients of the Treuhand hand in their receipts through a personal link. The API puts every receipt
into storage, notes it in a table and leaves a message in a queue. A worker takes the messages one
by one, checks type and size, finds receipts handed in twice and records the result in the table.
Without any configuration everything stays on the computer, the files in a folder, table and queue
in SQLite. Environment variables move each part into an AWS service:

    RECEIPTS_BUCKET          receipts in S3 instead of the folder data/files
    RECEIPTS_TABLE           mandates and receipts in DynamoDB instead of SQLite
    RECEIPTS_QUEUE_URL       messages in SQS instead of SQLite
    RECEIPTS_ADMIN_SECRET    password of the overview of the Treuhand from Secrets Manager,
                             RECEIPTS_ADMIN_PASSWORD sets it directly

Three switches turn on the extensions: RECEIPTS_TEXTRACT=1 reads vendor, date, total and tax with
Textract, RECEIPTS_STATE_MACHINE hands every checked receipt to a state machine of Step Functions,
RECEIPTS_DIRECT_UPLOAD=1 lets the browser send the files straight to S3, which reports them to the
queue.

RECEIPTS_ROLE=worker runs the worker instead of the API. RECEIPTS_RELEASE=1.1 switches to version 1.1,
which rejects a damaged PDF instead of failing on it, WORK_MS adds work to every receipt,
RECEIPTS_OWNER shows your personal code and RECEIPTS_LANG=en switches to English. Locally one command
runs the API with a worker in the same process, in the container the role decides:

    RECEIPTS_ADMIN_PASSWORD=secret python3 receipts.py
    python3 receipts.py api
    python3 receipts.py worker
"""
import collections
import datetime
import decimal
import hashlib
import hmac
import json
import logging
import os
import pathlib
import re
import secrets
import signal
import socket
import sqlite3
import sys
import threading
import time
import urllib.parse
import urllib.request

from flask import Flask, abort, jsonify, make_response, redirect, render_template, request, send_file, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

# Version 1.1 differs from 1.0 by the check of the end of a PDF, a release swaps one for the other
RELEASES = {"1.0": "1.0.0", "1.1": "1.1.0"}
METADATA = "http://169.254.169.254/latest"
HERE = pathlib.Path(__file__).resolve().parent
# A scan of a receipt stays far below 5 MB, a larger file is a whole folder or a mistake
MOST_BYTES = 5 * 1024 * 1024
MOST_FILES = 10
TYPES = {"pdf": "application/pdf", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}
CATEGORIES = ("invoice", "receipt", "expenses", "bank", "other")
# A receipt in one of these states is done, a later message for it changes nothing
FINAL = ("recorded", "duplicate", "rejected")
# The mandates lie in a partition of their own, so the overview reads them with one query
MANDATES = "#mandates"
OFFICE_USER = "treuhand"
COOKIE_SECONDS = 30 * 24 * 3600
MANDATE_ID = re.compile(r"[0-9a-f]{10}")
RECEIPT_ID = re.compile(r"[0-9]{8}-[0-9]{9}-[0-9a-f]{8}")
KEY = re.compile(r"receipts/([0-9a-f]{10})/([0-9]{8}-[0-9]{9}-[0-9a-f]{8})\.[a-z]+")
# Textract names the fields of a receipt with these types, the pages show them in this order
EXPENSE_FIELDS = ("VENDOR_NAME", "INVOICE_RECEIPT_DATE", "TOTAL", "TAX")
# A file that Textract cannot read is recorded without its fields instead of coming back again
UNREADABLE = ("UnsupportedDocumentException", "BadDocumentException", "DocumentTooLargeException",
              "InvalidParameterException")

log = logging.getLogger("receipts")

TEXT = {
    "de": {
        "tagline": "Belege für die Buchhaltung",
        "home": "Hier reichst du die Belege für deine Buchhaltung ein. Den Link zu deinem Mandat bekommst du "
                "von der Treuhand Aaregg.",
        "office": "Übersicht",
        "upload": "Belege hochladen",
        "upload_hint": "PDF, PNG oder JPEG, je höchstens 5 MB, bis zu zehn Dateien auf einmal.",
        "category": "Art",
        "categories": {"invoice": "Rechnung", "receipt": "Quittung", "expenses": "Spesen", "bank": "Bankauszug",
                       "other": "Anderes"},
        "send": "Hochladen",
        "receipts": "Deine Belege",
        "none": "Noch keine Belege.",
        "file": "Datei",
        "received": "Eingegangen",
        "status": "Stand",
        "result": "Ergebnis",
        "statuses": {"received": "eingegangen", "processing": "in Arbeit", "recorded": "erfasst",
                     "duplicate": "Duplikat", "rejected": "abgelehnt", "failed": "Fehler",
                     "uploading": "wird hochgeladen", "missing": "nicht angekommen"},
        "reasons": {"type": "kein PDF, PNG oder JPEG", "size": "grösser als 5 MB", "empty": "leere Datei",
                    "damaged": "Datei beschädigt", "count": "mehr als zehn Dateien",
                    "error": "Verarbeitung fehlgeschlagen, wird wiederholt",
                    "missing": "nicht hochgeladen, bitte nochmals einreichen"},
        "added": "Eingegangen: {added}.",
        "refused": "Abgewiesen: {refused}, nur PDF, PNG oder JPEG bis 5 MB und höchstens zehn Dateien.",
        "page": "1 Seite",
        "pages": "{pages} Seiten",
        "pixels": "{width} × {height} Pixel",
        "after": "nach {seconds} s",
        "same": "gleiche Datei wie {name}",
        "total": "Total",
        "tax": "MWST",
        "mandates": "Mandate",
        "new_mandate": "Neues Mandat",
        "name": "Name",
        "create": "Erstellen",
        "new_link": "Neuer Link",
        "count": "Belege",
        "open": "offen",
        "queue": "Warteschlange",
        "visible": "wartend",
        "in_flight": "in Arbeit",
        "dead_letter": "in der Dead-Letter-Queue",
        "recent": "Neueste Belege",
        "mandate": "Mandat",
        "link_title": "Link für {name}",
        "link_text": "Gib diesen Link nur an das Mandat weiter. Die Treuhand speichert ihn nicht und zeigt ihn "
                     "nur jetzt, ein neuer Link ersetzt ihn.",
        "back": "Zurück zur Übersicht",
        "missing": "Diese Seite gibt es nicht. Der Link eines Mandats gilt nur, bis die Treuhand einen neuen "
                   "erstellt.",
        "closed": "Die Übersicht ist geschlossen, weil kein Passwort eingerichtet ist.",
        "login": "Für die Übersicht brauchst du den Benutzer treuhand und das Passwort.",
        "large": "Die Dateien sind zusammen zu gross. Lade höchstens zehn Dateien mit je höchstens 5 MB hoch.",
        "foreign": "Diese Anfrage kam von einer anderen Website und wurde abgewiesen.",
        "trouble": "Die Belegablage hat gerade ein Problem. Versuche es in einer Minute noch einmal.",
        "no_name": "Das Mandat braucht einen Namen.",
        "version": "Version",
        "code": "Code",
        "files": "Dateien",
        "table": "Tabelle",
        "local": "lokal",
    },
    "en": {
        "tagline": "Receipts for the bookkeeping",
        "home": "This is where you hand in the receipts for your bookkeeping. Treuhand Aaregg gives you the "
                "link to your mandate.",
        "office": "Overview",
        "upload": "Upload receipts",
        "upload_hint": "PDF, PNG or JPEG, at most 5 MB each, up to ten files at once.",
        "category": "Kind",
        "categories": {"invoice": "Invoice", "receipt": "Receipt", "expenses": "Expenses", "bank": "Bank statement",
                       "other": "Other"},
        "send": "Upload",
        "receipts": "Your receipts",
        "none": "No receipts yet.",
        "file": "File",
        "received": "Received",
        "status": "Status",
        "result": "Result",
        "statuses": {"received": "received", "processing": "processing", "recorded": "recorded",
                     "duplicate": "duplicate", "rejected": "rejected", "failed": "error",
                     "uploading": "uploading", "missing": "never arrived"},
        "reasons": {"type": "not a PDF, PNG or JPEG", "size": "larger than 5 MB", "empty": "empty file",
                    "damaged": "damaged file", "count": "more than ten files",
                    "error": "processing failed, will be retried",
                    "missing": "not uploaded, please hand it in again"},
        "added": "Received: {added}.",
        "refused": "Refused: {refused}, only PDF, PNG or JPEG up to 5 MB and at most ten files.",
        "page": "1 page",
        "pages": "{pages} pages",
        "pixels": "{width} × {height} pixels",
        "after": "after {seconds} s",
        "same": "same file as {name}",
        "total": "Total",
        "tax": "Tax",
        "mandates": "Mandates",
        "new_mandate": "New mandate",
        "name": "Name",
        "create": "Create",
        "new_link": "New link",
        "count": "Receipts",
        "open": "open",
        "queue": "Queue",
        "visible": "waiting",
        "in_flight": "processing",
        "dead_letter": "in the dead-letter queue",
        "recent": "Newest receipts",
        "mandate": "Mandate",
        "link_title": "Link for {name}",
        "link_text": "Give this link only to the mandate. The Treuhand does not store it and shows it only now, "
                     "a new link replaces it.",
        "back": "Back to the overview",
        "missing": "This page does not exist. The link of a mandate is valid only until the Treuhand creates a "
                   "new one.",
        "closed": "The overview is closed because no password is set up.",
        "login": "The overview needs the user treuhand and the password.",
        "large": "The files are too large together. Upload at most ten files of at most 5 MB each.",
        "foreign": "This request came from another website and was refused.",
        "trouble": "The receipt service has a problem right now. Try again in a minute.",
        "no_name": "The mandate needs a name.",
        "version": "Version",
        "code": "Code",
        "files": "Files",
        "table": "Table",
        "local": "local",
    },
}


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def stamp(moment=None):
    """A time as text in UTC with milliseconds, which sorts like the time itself"""
    return (moment or now()).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_stamp(text):
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def bern_time(moment):
    """A time in Bern by the rule of Switzerland and the EU, summer time runs from the last Sunday of
    March to the last Sunday of October at 1.00 UTC. The rule needs no time zone data in the image"""
    def last_sunday(month):
        last = datetime.datetime(moment.year, month + 1, 1, 1, tzinfo=datetime.timezone.utc) - datetime.timedelta(days=1)
        return last - datetime.timedelta(days=(last.weekday() + 1) % 7)
    summer = last_sunday(3) <= moment < last_sunday(10)
    return moment.astimezone(datetime.timezone(datetime.timedelta(hours=2 if summer else 1)))


def busy(millis):
    """Keeps one CPU busy, like the reading of a receipt, so a load test drives the CPU up"""
    end = time.perf_counter() + millis / 1000
    while time.perf_counter() < end:
        pass


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def error_code(error):
    return getattr(error, "response", {}).get("Error", {}).get("Code", "")


def find_place(timeout=0.5):
    """Task or instance, zone and region, so every page and every receipt shows which copy worked"""
    task_uri = os.environ.get("ECS_CONTAINER_METADATA_URI_V4")
    try:
        if task_uri:
            with urllib.request.urlopen(f"{task_uri}/task", timeout=timeout) as answer:
                task = json.load(answer)
            zone = task.get("AvailabilityZone", "")
            return {"instance": "task " + task["TaskARN"].rsplit("/", 1)[-1][:12], "zone": zone, "region": zone[:-1]}
        # IMDSv2 first hands out a token with a PUT request, a request without it is refused
        ask = urllib.request.Request(f"{METADATA}/api/token", method="PUT",
                                     headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"})
        with urllib.request.urlopen(ask, timeout=timeout) as answer:
            token = answer.read().decode()

        def meta(path):
            query = urllib.request.Request(f"{METADATA}/meta-data/{path}", headers={"X-aws-ec2-metadata-token": token})
            with urllib.request.urlopen(query, timeout=timeout) as answer:
                return answer.read().decode()
        return {"instance": meta("instance-id"), "zone": meta("placement/availability-zone"),
                "region": meta("placement/region")}
    except (OSError, ValueError, KeyError):
        return {"instance": socket.gethostname(), "zone": "local", "region": ""}


class Aws:
    """boto3 clients, created on first use and once per process, because gunicorn starts its
    processes only after it has loaded the API"""

    def __init__(self, region, fakes=None):
        self.region = region
        self.fakes = fakes or {}
        self.pid = None
        self.clients = {}

    def client(self, service):
        if service in self.fakes:
            return self.fakes[service]
        if self.pid != os.getpid():
            self.pid, self.clients = os.getpid(), {}
        if service not in self.clients:
            import boto3
            from botocore.config import Config
            # Without a way to a service a call fails after a few seconds instead of minutes. The read
            # timeout stays above the 20 seconds that the worker waits for a message. Links to S3 are
            # signed with Signature Version 4, which S3 asks for
            config = Config(connect_timeout=5, read_timeout=30, retries={"mode": "standard", "max_attempts": 3},
                            signature_version="s3v4" if service == "s3" else None)
            self.clients[service] = boto3.client(service, region_name=self.region, config=config)
        return self.clients[service]


class Rejected(Exception):
    """A receipt that the worker refuses, the reason is a word that the pages translate"""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def kind_of(data):
    """The type of a file by its first bytes, a name ending in .pdf proves nothing"""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    return ""


def read_pdf(data, careful):
    """Follows the trailer at the end of a PDF and counts its pages. Version 1.0 trusts that every
    PDF ends with its trailer and fails on a damaged one, version 1.1 checks first and rejects it"""
    tail = data[-1024:]
    try:
        start = int(tail[tail.rindex(b"startxref") + 9:].split()[0])
    except (ValueError, IndexError):
        # Version 1.0 lets the error through, so the message stays in the queue and comes back
        if not careful:
            raise
        raise Rejected("damaged") from None
    if careful and (b"%%EOF" not in tail or not 0 < start < len(data)):
        raise Rejected("damaged")
    counts = [int(found) for found in re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", data)]
    counts += [int(found) for found in re.findall(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", data)]
    # A PDF that packs its objects into compressed streams hides the count, it still counts as fine
    return {"pages": max(counts)} if counts else {}


def read_png(data):
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise Rejected("damaged")
    return {"width": int.from_bytes(data[16:20], "big"), "height": int.from_bytes(data[20:24], "big")}


def read_jpeg(data):
    """Walks the segments of a JPEG up to its frame header, which holds the size of the picture"""
    at = 2
    while at + 9 <= len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if marker == 0xFF:
            at += 1
            continue
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            return {"height": int.from_bytes(data[at + 5:at + 7], "big"),
                    "width": int.from_bytes(data[at + 7:at + 9], "big")}
        at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
    raise Rejected("damaged")


def examine(data, careful):
    """Checks a receipt and returns what the worker records about it"""
    if not data:
        raise Rejected("empty")
    if len(data) > MOST_BYTES:
        raise Rejected("size")
    kind = kind_of(data)
    if kind == "pdf":
        return {"kind": kind, **read_pdf(data, careful)}
    if kind == "png":
        return {"kind": kind, **read_png(data)}
    if kind == "jpeg":
        return {"kind": kind, **read_jpeg(data)}
    raise Rejected("type")


def expense_fields(answer):
    """Vendor, date, total and tax from the answer of Textract AnalyzeExpense, by the types of Textract"""
    found = {}
    for document in answer.get("ExpenseDocuments", [])[:1]:
        for field in document.get("SummaryFields", []):
            kind = field.get("Type", {}).get("Text", "")
            text = field.get("ValueDetection", {}).get("Text", "").strip()
            if kind in EXPENSE_FIELDS and text and kind not in found:
                found[kind] = text
    return found


def new_receipt():
    """Date and time to the millisecond and a random part, so the table returns the receipts in the
    order they came"""
    return now().strftime("%Y%m%d-%H%M%S%f")[:-3] + "-" + secrets.token_hex(4)


def disposition(name):
    """Shows a receipt in the browser under its own name, also with umlauts"""
    plain = name.encode("ascii", "replace").decode().replace('"', "'")
    return f"inline; filename=\"{plain}\"; filename*=UTF-8''{urllib.parse.quote(name)}"


class LocalFiles:
    kind = "local"

    def __init__(self, folder):
        self.folder = folder

    def path(self, key):
        path = (self.folder / key).resolve()
        if self.folder.resolve() not in path.parents:
            raise ValueError("key outside the folder of the receipts")
        return path

    def put(self, key, data, content_type):
        path = self.path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def get(self, key):
        return self.path(key).read_bytes()

    def document(self, key, data):
        return {"Bytes": data}

    def send(self, key, name, content_type):
        answer = send_file(self.path(key), mimetype=content_type, max_age=0)
        answer.headers["Content-Disposition"] = disposition(name)
        return answer

    def check(self):
        self.folder.mkdir(parents=True, exist_ok=True)


class S3Files:
    """Receipts under receipts/ in a bucket. The browser fetches a receipt from S3 itself with a link
    that is valid for five minutes, so the bucket stays private"""
    kind = "s3"

    def __init__(self, bucket, aws):
        self.bucket = bucket
        self.aws = aws

    def put(self, key, data, content_type):
        self.aws.client("s3").put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def get(self, key):
        return self.aws.client("s3").get_object(Bucket=self.bucket, Key=key)["Body"].read()

    def document(self, key, data):
        # Textract reads the receipt from the bucket itself, the worker does not send it again
        return {"S3Object": {"Bucket": self.bucket, "Name": key}}

    def sign_upload(self, key, content_type):
        """A form with which the browser may put exactly this file of at most 5 MB into the bucket
        within five minutes"""
        return self.aws.client("s3").generate_presigned_post(
            Bucket=self.bucket, Key=key, Fields={"Content-Type": content_type},
            Conditions=[{"Content-Type": content_type}, ["content-length-range", 1, MOST_BYTES]], ExpiresIn=300)

    def origins(self):
        return [f"https://{self.bucket}.s3.amazonaws.com", f"https://{self.bucket}.s3.{self.aws.region}.amazonaws.com"]

    def send(self, key, name, content_type):
        url = self.aws.client("s3").generate_presigned_url("get_object", ExpiresIn=300, Params={
            "Bucket": self.bucket, "Key": key, "ResponseContentType": content_type,
            "ResponseContentDisposition": disposition(name)})
        return redirect(url)

    def check(self):
        self.aws.client("s3").head_bucket(Bucket=self.bucket)


class Local:
    """One SQLite file for table and queue, which the API and the worker share on one computer"""

    def __init__(self, path):
        self.path = path
        self.transaction(lambda db: db.executescript(
            "CREATE TABLE IF NOT EXISTS items (mandate TEXT NOT NULL, item TEXT NOT NULL, data TEXT NOT NULL,"
            " PRIMARY KEY (mandate, item));"
            "CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, body TEXT NOT NULL, visible REAL NOT NULL,"
            " receives INTEGER NOT NULL);"
            "CREATE TABLE IF NOT EXISTS dead (id INTEGER PRIMARY KEY, body TEXT NOT NULL, receives INTEGER NOT NULL);"),
            begin=False)

    def transaction(self, work, begin=True):
        """Runs work in one transaction that locks the file, so API and worker never mix their writes"""
        connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            if begin:
                connection.execute("BEGIN IMMEDIATE")
            try:
                result = work(connection)
            except BaseException:
                if begin:
                    connection.execute("ROLLBACK")
                raise
            if begin:
                connection.execute("COMMIT")
            return result
        finally:
            connection.close()


class LocalTable:
    """Items in SQLite with the same few operations as the table in DynamoDB"""
    kind = "sqlite"

    def __init__(self, local):
        self.local = local

    @staticmethod
    def row(mandate, item, data):
        return {"mandate": mandate, "item": item, **json.loads(data)}

    def create(self, mandate, item, values):
        return self.local.transaction(lambda db: db.execute(
            "INSERT INTO items (mandate, item, data) VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
            (mandate, item, json.dumps(values))).rowcount == 1)

    def get(self, mandate, item):
        found = self.local.transaction(lambda db: db.execute(
            "SELECT data FROM items WHERE mandate = ? AND item = ?", (mandate, item)).fetchone(), begin=False)
        return self.row(mandate, item, found[0]) if found else None

    def update(self, mandate, item, values=None, add=None, unless=()):
        def work(db):
            found = db.execute("SELECT data FROM items WHERE mandate = ? AND item = ?", (mandate, item)).fetchone()
            if not found:
                return False
            data = json.loads(found[0])
            if data.get("status") in unless:
                return False
            data.update(values or {})
            for name, amount in (add or {}).items():
                data[name] = data.get(name, 0) + amount
            db.execute("UPDATE items SET data = ? WHERE mandate = ? AND item = ?", (json.dumps(data), mandate, item))
            return True
        return self.local.transaction(work)

    def query(self, mandate, prefix, limit=None):
        rows = self.local.transaction(lambda db: db.execute(
            "SELECT item, data FROM items WHERE mandate = ? AND substr(item, 1, ?) = ? ORDER BY item DESC LIMIT ?",
            (mandate, len(prefix), prefix, limit or -1)).fetchall(), begin=False)
        return [self.row(mandate, item, data) for item, data in rows]

    def check(self):
        self.local.transaction(lambda db: db.execute("SELECT 1").fetchone(), begin=False)


class DynamoTable:
    """Mandates and receipts in one table with the partition key mandate and the sort key item. Every
    write that must not happen twice carries a condition, so a message that arrives twice changes
    nothing the second time"""
    kind = "dynamodb"

    def __init__(self, name, aws):
        from boto3.dynamodb.types import TypeDeserializer, TypeSerializer
        self.name = name
        self.aws = aws
        self.to_wire = TypeSerializer().serialize
        self.from_wire = TypeDeserializer().deserialize

    def plain(self, item):
        values = {name: self.from_wire(value) for name, value in item.items()}
        # DynamoDB returns every number as Decimal, the pages and JSON want int
        return {name: int(value) if isinstance(value, decimal.Decimal) else value for name, value in values.items()}

    @staticmethod
    def key(mandate, item):
        return {"mandate": {"S": mandate}, "item": {"S": item}}

    def create(self, mandate, item, values):
        try:
            self.aws.client("dynamodb").put_item(
                TableName=self.name, Item={name: self.to_wire(value) for name, value in
                                           {"mandate": mandate, "item": item, **values}.items()},
                ConditionExpression="attribute_not_exists(#i)", ExpressionAttributeNames={"#i": "item"})
            return True
        except Exception as error:
            if error_code(error) == "ConditionalCheckFailedException":
                return False
            raise

    def get(self, mandate, item):
        answer = self.aws.client("dynamodb").get_item(TableName=self.name, Key=self.key(mandate, item),
                                                      ConsistentRead=True)
        return self.plain(answer["Item"]) if "Item" in answer else None

    def update(self, mandate, item, values=None, add=None, unless=()):
        # Every name goes through a placeholder, because DynamoDB reserves words such as status and name
        names, wire, sets, adds = {"#i": "item"}, {}, [], []
        for number, (name, value) in enumerate((values or {}).items()):
            names[f"#v{number}"], wire[f":v{number}"] = name, self.to_wire(value)
            sets.append(f"#v{number} = :v{number}")
        for number, (name, amount) in enumerate((add or {}).items()):
            names[f"#a{number}"], wire[f":a{number}"] = name, self.to_wire(amount)
            adds.append(f"#a{number} :a{number}")
        expression = " ".join(part for part in ("SET " + ", ".join(sets) if sets else "",
                                                "ADD " + ", ".join(adds) if adds else "") if part)
        condition = "attribute_exists(#i)"
        if unless:
            names["#s"] = "status"
            wire.update({f":u{number}": {"S": status} for number, status in enumerate(unless)})
            condition += " AND NOT (#s IN (" + ", ".join(f":u{number}" for number in range(len(unless))) + "))"
        try:
            self.aws.client("dynamodb").update_item(
                TableName=self.name, Key=self.key(mandate, item), UpdateExpression=expression,
                ConditionExpression=condition, ExpressionAttributeNames=names, ExpressionAttributeValues=wire)
            return True
        except Exception as error:
            if error_code(error) == "ConditionalCheckFailedException":
                return False
            raise

    def query(self, mandate, prefix, limit=None):
        items, start = [], None
        while True:
            ask = {"TableName": self.name, "KeyConditionExpression": "#m = :m AND begins_with(#i, :p)",
                   "ExpressionAttributeNames": {"#m": "mandate", "#i": "item"},
                   "ExpressionAttributeValues": {":m": {"S": mandate}, ":p": {"S": prefix}},
                   "ScanIndexForward": False, "ConsistentRead": True}
            if limit:
                ask["Limit"] = limit - len(items)
            if start:
                ask["ExclusiveStartKey"] = start
            answer = self.aws.client("dynamodb").query(**ask)
            items += [self.plain(item) for item in answer.get("Items", [])]
            start = answer.get("LastEvaluatedKey")
            if not start or (limit and len(items) >= limit):
                return items

    def check(self):
        self.aws.client("dynamodb").describe_table(TableName=self.name)


class Message:
    def __init__(self, body, handle, receives):
        self.body = body
        self.handle = handle
        self.receives = receives


class LocalQueue:
    """Messages in SQLite that behave like those of SQS: a received message stays invisible for a
    while, and after three receives it moves to the dead letters, as a redrive policy does"""
    kind = "sqlite"
    visibility = 60
    most_receives = 3

    def __init__(self, local):
        self.local = local

    def send(self, body):
        self.local.transaction(lambda db: db.execute("INSERT INTO messages (body, visible, receives) VALUES (?, ?, 0)",
                                                     (json.dumps(body), time.time())))

    def take(self, db):
        while True:
            found = db.execute("SELECT id, body, receives FROM messages WHERE visible <= ? ORDER BY id LIMIT 1",
                               (time.time(),)).fetchone()
            if not found:
                return None
            ident, body, receives = found
            if receives >= self.most_receives:
                db.execute("INSERT INTO dead (id, body, receives) VALUES (?, ?, ?)", found)
                db.execute("DELETE FROM messages WHERE id = ?", (ident,))
                continue
            db.execute("UPDATE messages SET visible = ?, receives = receives + 1 WHERE id = ?",
                       (time.time() + self.visibility, ident))
            return Message(body, ident, receives + 1)

    def receive(self, wait):
        end = time.monotonic() + wait
        while True:
            message = self.local.transaction(self.take)
            if message or time.monotonic() >= end:
                return [message] if message else []
            time.sleep(0.2)

    def delete(self, message):
        self.local.transaction(lambda db: db.execute("DELETE FROM messages WHERE id = ?", (message.handle,)))

    def release(self, message):
        self.local.transaction(lambda db: db.execute("UPDATE messages SET visible = ? WHERE id = ?",
                                                     (time.time(), message.handle)))

    def counts(self):
        def work(db):
            moment = time.time()
            return {"visible": db.execute("SELECT COUNT(*) FROM messages WHERE visible <= ?", (moment,)).fetchone()[0],
                    "in_flight": db.execute("SELECT COUNT(*) FROM messages WHERE visible > ?", (moment,)).fetchone()[0],
                    "dead_letter": db.execute("SELECT COUNT(*) FROM dead").fetchone()[0]}
        return self.local.transaction(work, begin=False)

    def check(self):
        return self.counts()


class SqsQueue:
    """A queue in SQS. The worker asks for one message at a time and waits up to 20 seconds for it,
    which costs one request per message or per 20 seconds"""
    kind = "sqs"

    def __init__(self, url, aws):
        self.url = url
        self.aws = aws

    def send(self, body):
        self.aws.client("sqs").send_message(QueueUrl=self.url, MessageBody=json.dumps(body))

    def receive(self, wait):
        answer = self.aws.client("sqs").receive_message(QueueUrl=self.url, MaxNumberOfMessages=1, WaitTimeSeconds=wait,
                                                        MessageSystemAttributeNames=["ApproximateReceiveCount"])
        return [Message(message["Body"], message["ReceiptHandle"],
                        int(message.get("Attributes", {}).get("ApproximateReceiveCount", "1")))
                for message in answer.get("Messages", [])]

    def delete(self, message):
        self.aws.client("sqs").delete_message(QueueUrl=self.url, ReceiptHandle=message.handle)

    def release(self, message):
        self.aws.client("sqs").change_message_visibility(QueueUrl=self.url, ReceiptHandle=message.handle,
                                                         VisibilityTimeout=0)

    def counts(self):
        sqs = self.aws.client("sqs")
        attributes = sqs.get_queue_attributes(QueueUrl=self.url, AttributeNames=[
            "ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible", "RedrivePolicy"])["Attributes"]
        counts = {"visible": int(attributes.get("ApproximateNumberOfMessages", 0)),
                  "in_flight": int(attributes.get("ApproximateNumberOfMessagesNotVisible", 0))}
        if attributes.get("RedrivePolicy"):
            # The redrive policy names the dead-letter queue by its ARN, its URL follows from it
            target = json.loads(attributes["RedrivePolicy"])["deadLetterTargetArn"]
            _, _, _, region, account, name = target.split(":", 5)
            dead = sqs.get_queue_attributes(QueueUrl=f"https://sqs.{region}.amazonaws.com/{account}/{name}",
                                            AttributeNames=["ApproximateNumberOfMessages"])["Attributes"]
            counts["dead_letter"] = int(dead.get("ApproximateNumberOfMessages", 0))
        return counts

    def check(self):
        return self.counts()


class Office:
    """The password of the overview, from Secrets Manager or set directly. The API reads the secret
    once and again after a failed login at most once a minute, so a new password works without a
    restart and nobody can make the API call Secrets Manager with every attempt"""

    def __init__(self, env, aws):
        self.secret = env.get("RECEIPTS_ADMIN_SECRET", "")
        self.direct = env.get("RECEIPTS_ADMIN_PASSWORD", "")
        self.aws = aws
        self.value = None
        self.read_at = 0.0
        self.kind = "secretsmanager" if self.secret else "password" if self.direct else "closed"

    def password(self, fresh=False):
        if not self.secret:
            return self.direct
        if self.value is None or (fresh and time.monotonic() - self.read_at > 60):
            text = self.aws.client("secretsmanager").get_secret_value(SecretId=self.secret)["SecretString"]
            # The secret may hold the password alone or JSON with a field password
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = text
            self.value = parsed["password"] if isinstance(parsed, dict) else text
            self.read_at = time.monotonic()
        return self.value

    def accepts(self, given):
        if self.kind == "closed" or not given:
            return False
        if hmac.compare_digest(given.encode(), self.password().encode()):
            return True
        return self.secret != "" and hmac.compare_digest(given.encode(), self.password(fresh=True).encode())


class Parts:
    """Everything that API and worker share, built from the settings"""

    def __init__(self, env=None, place=None, fakes=None):
        env = dict(os.environ if env is None else env)
        self.lang = "en" if env.get("RECEIPTS_LANG") == "en" else "de"
        self.owner = env.get("RECEIPTS_OWNER", "")
        self.release = env.get("RECEIPTS_RELEASE") if env.get("RECEIPTS_RELEASE") in RELEASES else "1.0"
        self.version = RELEASES[self.release]
        try:
            self.work = max(0, min(int(env.get("WORK_MS", "0") or 0), 10000))
        except ValueError:
            log.error("ERROR WORK_MS is not a number, the worker works without extra work")
            self.work = 0
        self.place = place or find_place()
        region = env.get("AWS_REGION") or env.get("AWS_DEFAULT_REGION") or self.place["region"] or "us-east-1"
        self.aws = Aws(region, fakes)
        data_dir = pathlib.Path(env.get("RECEIPTS_DATA_DIR", "data"))
        local = None
        if not (env.get("RECEIPTS_TABLE") and env.get("RECEIPTS_QUEUE_URL")):
            data_dir.mkdir(parents=True, exist_ok=True)
            local = Local(data_dir / "receipts.db")
        self.table = DynamoTable(env["RECEIPTS_TABLE"], self.aws) if env.get("RECEIPTS_TABLE") else LocalTable(local)
        self.queue = SqsQueue(env["RECEIPTS_QUEUE_URL"], self.aws) if env.get("RECEIPTS_QUEUE_URL") else LocalQueue(local)
        self.files = S3Files(env["RECEIPTS_BUCKET"], self.aws) if env.get("RECEIPTS_BUCKET") else LocalFiles(data_dir / "files")
        self.office = Office(env, self.aws)
        self.textract = env.get("RECEIPTS_TEXTRACT") == "1"
        self.state_machine = env.get("RECEIPTS_STATE_MACHINE", "")
        self.direct = env.get("RECEIPTS_DIRECT_UPLOAD") == "1" and self.files.kind == "s3"
        if env.get("RECEIPTS_DIRECT_UPLOAD") == "1" and not self.direct:
            log.error("ERROR direct upload needs RECEIPTS_BUCKET, the files go through the API")


class Worker:
    """Takes the messages of the queue one by one and records every receipt in the table. A message
    leaves the queue only after the table holds the result, so a worker that stops in the middle
    loses no receipt, another worker takes the message once it is visible again"""

    def __init__(self, parts, wait=20):
        self.parts = parts
        self.wait = wait
        self.stopping = threading.Event()

    def halt(self, *_):
        if not self.stopping.is_set():
            log.info("worker stops after the current receipt and takes no new one")
        self.stopping.set()

    def run(self):
        place = self.parts.place
        log.info("worker in %s, %s with version %s waits for receipts", place["instance"], place["zone"],
                 self.parts.version)
        while not self.stopping.is_set():
            try:
                messages = self.parts.queue.receive(self.wait)
            except Exception as error:
                log.error("ERROR no message from the queue: %s", error)
                self.stopping.wait(5)
                continue
            for message in messages:
                if self.stopping.is_set():
                    # A message that arrived after the stop goes back to the queue at once
                    self.parts.queue.release(message)
                else:
                    self.handle(message)
        log.info("worker stopped")

    def handle(self, message):
        began = time.monotonic()
        try:
            outcomes = [self.process(body) for body in self.bodies(json.loads(message.body))]
        except Exception as error:
            log.error("ERROR receipt failed at receive %s and stays in the queue: %r", message.receives, error)
            self.fail(message, error)
            return
        self.parts.queue.delete(message)
        log.info("%s after %.1f s", ", ".join(outcomes) or "message without a receipt dropped",
                 time.monotonic() - began)

    @staticmethod
    def bodies(body):
        """The receipts of a message, one from the API, one per record of an event of S3 and none from
        the test event that S3 sends when it gets the notification"""
        if "Records" in body:
            found = []
            for record in body["Records"]:
                key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
                match = KEY.fullmatch(key)
                if match:
                    found.append({"mandate": match[1], "receipt": match[2], "key": key,
                                  "at": record.get("eventTime", "")})
            return found
        return [] if body.get("Event") == "s3:TestEvent" else [body]

    def fail(self, message, error):
        try:
            for body in self.bodies(json.loads(message.body)):
                self.parts.table.update(body["mandate"], "receipt#" + body["receipt"],
                                        {"status": "failed", "reason": "error", "error": repr(error)[:300],
                                         "failed": stamp()}, unless=FINAL)
        except Exception as second:
            log.error("ERROR the failure could not be noted: %r", second)

    def process(self, body):
        mandate, receipt, key = body["mandate"], body["receipt"], body["key"]
        item = "receipt#" + receipt
        table, place = self.parts.table, self.parts.place
        name = f"receipt {receipt} of mandate {mandate}"
        record = table.get(mandate, item)
        if record is None:
            return f"{name} unknown, message dropped"
        if record.get("status") in FINAL:
            return f"{name} was already {record['status']}"
        values = {"status": "processing", "started": stamp(), "worker": place["instance"], "zone": place["zone"],
                  "version": self.parts.version}
        if record.get("status") == "uploading":
            # A file that the browser sent straight to S3 counts from the moment S3 stored it
            values["received"] = stamp(parse_stamp(body["at"])) if body.get("at") else stamp()
        if not table.update(mandate, item, values, add={"attempts": 1}, unless=FINAL):
            return f"{name} done by another worker"
        data = self.parts.files.get(key)
        try:
            details = examine(data, careful=self.parts.release != "1.0")
        except Rejected as rejected:
            table.update(mandate, item, {"status": "rejected", "reason": rejected.reason, "done": stamp()},
                         unless=FINAL)
            return f"{name} rejected ({rejected.reason})"
        checksum = hashlib.sha256(data).hexdigest()
        busy(self.parts.work)
        if self.parts.state_machine:
            table.update(mandate, item, {"sha256": checksum, **details}, unless=FINAL)
            return self.hand_over(mandate, receipt, key, checksum, name)
        # The first receipt with this content claims its checksum. A second message for the same
        # receipt finds its own claim and goes on, another receipt with the same file is a duplicate
        if not table.create(mandate, "hash#" + checksum, {"receipt": receipt, "at": stamp()}):
            first = (table.get(mandate, "hash#" + checksum) or {}).get("receipt", receipt)
            if first != receipt:
                original = table.get(mandate, "receipt#" + first) or {}
                table.update(mandate, item, {"status": "duplicate", "sha256": checksum, "duplicate_of": first,
                                             "duplicate_name": original.get("name", first), "done": stamp()},
                             unless=FINAL)
                return f"{name} is a duplicate of {first}"
        if self.parts.textract:
            details.update(self.read_expense(key, data))
        table.update(mandate, item, {"status": "recorded", "sha256": checksum, "done": stamp(), **details},
                     unless=FINAL)
        return f"{name} recorded"

    def read_expense(self, key, data):
        """Vendor, date, total and tax of a receipt from Textract AnalyzeExpense, as JSON for the table"""
        try:
            answer = self.parts.aws.client("textract").analyze_expense(Document=self.parts.files.document(key, data))
        except Exception as error:
            if error_code(error) in UNREADABLE:
                return {"expense": "{}", "expense_error": error_code(error)}
            raise
        return {"expense": json.dumps(expense_fields(answer), ensure_ascii=False)}

    def hand_over(self, mandate, receipt, key, checksum, name):
        """Hands a checked receipt to the state machine, which claims the checksum and records the
        receipt. The receipt names the execution, so a second message cannot start a second one"""
        task = {"mandate": mandate, "receipt": receipt, "key": key, "checksum": checksum,
                "bucket": getattr(self.parts.files, "bucket", ""), "textract": self.parts.textract}
        try:
            self.parts.aws.client("stepfunctions").start_execution(
                stateMachineArn=self.parts.state_machine, name=receipt, input=json.dumps(task))
        except Exception as error:
            if error_code(error) != "ExecutionAlreadyExists":
                raise
            return f"{name} was already handed to the state machine"
        return f"{name} handed to the state machine"


def clean_name(name, most=120):
    """The name of a file without folders and control characters, the pages escape the rest"""
    name = (name or "").replace("\\", "/").rsplit("/", 1)[-1]
    return "".join(char for char in name if char.isprintable()).strip()[:most]


def create_app(env=None, place=None, fakes=None, parts=None):
    """Builds the API, gunicorn calls it once through wsgi_app in gunicorn.conf.py"""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    parts = parts or Parts(env, place, fakes)
    text = TEXT[parts.lang]
    files, table, queue, office, place = parts.files, parts.table, parts.queue, parts.office, parts.place
    app = Flask(__name__)
    # The load balancer ends HTTPS and names the original protocol and client in two headers, which
    # the API trusts from this one proxy, so links and cookies know that the browser uses HTTPS
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)
    app.config["MAX_CONTENT_LENGTH"] = MOST_FILES * MOST_BYTES + 1024 * 1024
    app.extensions["receipts"] = parts
    backends = f"{text['files']}: {text['local'] if files.kind == 'local' else 's3'} · " \
               f"{text['table']}: {table.kind} · {text['queue']}: {queue.kind}"

    def page(title, message, code):
        return make_response(render_template("message.html", title=title, message=message), code)

    def wants_json():
        return request.accept_mimetypes.best_match(["text/html", "application/json"]) == "application/json"

    def cookie(mandate):
        return "receipts_" + mandate

    def open_mandate(mandate):
        """The mandate whose link or cookie came with the request, for anyone else it does not exist"""
        token = request.args.get("t") or request.cookies.get(cookie(mandate), "")
        record = table.get(MANDATES, "mandate#" + mandate) if MANDATE_ID.fullmatch(mandate) and token else None
        if not record or not hmac.compare_digest(record.get("token", ""), digest(token)):
            abort(404)
        return record

    def office_login():
        if office.kind == "closed":
            abort(page(text["office"], text["closed"], 403))
        login = request.authorization
        if login and login.type == "basic" and login.username == OFFICE_USER and office.accepts(login.password):
            return
        answer = page(text["office"], text["login"], 401)
        answer.headers["WWW-Authenticate"] = 'Basic realm="Treuhand Aaregg", charset="UTF-8"'
        abort(answer)

    def view(record):
        """A receipt with the texts that the pages show"""
        status = record.get("status", "received")
        if status == "uploading" and parse_stamp(record["received"]) < now() - datetime.timedelta(minutes=10):
            # The form for S3 was valid five minutes, a file that has not come by now never comes
            status = "missing"
        result = ""
        if status == "recorded":
            if record.get("pages"):
                result = text["page"] if record["pages"] == 1 else text["pages"].format(pages=record["pages"])
            elif record.get("width"):
                result = text["pixels"].format(width=record["width"], height=record["height"])
            if record.get("done"):
                seconds = (parse_stamp(record["done"]) - parse_stamp(record["received"])).total_seconds()
                result = " · ".join(part for part in (result, text["after"].format(seconds=round(seconds))) if part)
        elif status == "duplicate":
            result = text["same"].format(name=record.get("duplicate_name", ""))
        elif status in ("rejected", "failed"):
            result = text["reasons"].get(record.get("reason", "error"), "")
        elif status == "missing":
            result = text["reasons"]["missing"]
        fields = json.loads(record.get("expense") or "{}")
        expense = [fields.get("VENDOR_NAME", ""), fields.get("INVOICE_RECEIPT_DATE", ""),
                   f"{text['total']} {fields['TOTAL']}" if fields.get("TOTAL") else "",
                   f"{text['tax']} {fields['TAX']}" if fields.get("TAX") else ""]
        return {**record, "label": text["statuses"].get(status, status), "status": status, "result": result,
                "kind_label": text["categories"].get(record.get("category"), ""),
                "expense_text": " · ".join(part for part in expense if part)}

    def public(record):
        return {name: value for name, value in record.items() if name not in ("mandate", "item", "key")}

    def send_receipt(mandate, receipt):
        record = table.get(mandate, "receipt#" + receipt) if RECEIPT_ID.fullmatch(receipt) else None
        if not record:
            abort(404)
        return files.send(record["key"], record["name"], record["type"])

    def show_link(record, token):
        link = url_for("mandate_page", mandate=record["id"], t=token, _external=True)
        if wants_json():
            return jsonify({"mandate": record["id"], "name": record["name"], "link": link}), 201
        return render_template("link.html", record=record, link=link), 201

    @app.context_processor
    def common():
        return {"t": text, "lang": parts.lang, "place": place, "owner": parts.owner, "version": parts.version,
                "backends": backends}

    @app.template_filter("when")
    def when(value):
        moment = bern_time(parse_stamp(value))
        return moment.strftime("%d.%m.%Y %H.%M" if parts.lang == "de" else "%b %d, %Y, %H:%M")

    @app.before_request
    def same_site():
        # The browser sends the password of the overview and the cookie of a mandate with every
        # request, so a form on another website must not be able to post here
        if request.method == "POST" and request.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            abort(page(text["office"], text["foreign"], 403))

    @app.after_request
    def mark(response):
        # The load generator counts the answers per task, zone and version with these headers
        response.headers["X-Receipts-Instance"] = place["instance"]
        response.headers["X-Receipts-Zone"] = place["zone"]
        response.headers["X-Receipts-Version"] = parts.version
        response.headers["X-Content-Type-Options"] = "nosniff"
        # A link of a mandate must not travel on to another website in the Referer header
        response.headers["Referrer-Policy"] = "no-referrer"
        # With direct uploads the script of the page may send files to the bucket and nowhere else
        connect = " ".join(["'self'"] + (files.origins() if parts.direct else []))
        response.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                       f"connect-src {connect}; form-action 'self'; "
                                                       "frame-ancestors 'none'")
        if request.path.startswith(("/mandate", "/office")):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(404)
    def missing(error):
        return page(text["tagline"], text["missing"], 404)

    @app.errorhandler(413)
    def too_large(error):
        if wants_json():
            return jsonify({"error": "too large"}), 413
        return page(text["upload"], text["large"], 413)

    @app.errorhandler(500)
    def trouble(error):
        return page(text["tagline"], text["trouble"], 500)

    @app.get("/")
    def home():
        return render_template("home.html")

    @app.get("/mandate/<mandate>")
    def mandate_page(mandate):
        record = open_mandate(mandate)
        if "t" in request.args:
            # The token moves from the address into a cookie, so it shows neither in the address bar
            # nor in a screenshot, and later requests do not carry it in their address
            answer = redirect(url_for("mandate_page", mandate=mandate), code=303)
            answer.set_cookie(cookie(mandate), request.args["t"], max_age=COOKIE_SECONDS, path=f"/mandate/{mandate}",
                              httponly=True, samesite="Lax", secure=request.is_secure)
            return answer
        receipts = [view(found) for found in table.query(mandate, "receipt#", limit=100)]
        waiting = any(found["status"] in ("received", "processing", "uploading") for found in receipts)
        return render_template("mandate.html", mandate=record, receipts=receipts, categories=CATEGORIES,
                               waiting=waiting, direct=parts.direct, added=request.args.get("added", type=int),
                               refused=request.args.get("refused", 0, type=int))

    @app.post("/mandate/<mandate>/receipts")
    def upload(mandate):
        open_mandate(mandate)
        category = request.form.get("category", "other")
        category = category if category in CATEGORIES else "other"
        accepted, refused = [], []
        for number, sent in enumerate(request.files.getlist("files")):
            name = clean_name(sent.filename)
            if not name:
                continue
            extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
            data = sent.read(MOST_BYTES + 1) if extension in TYPES and number < MOST_FILES else b""
            reason = ("count" if number >= MOST_FILES else "type" if extension not in TYPES else
                      "size" if len(data) > MOST_BYTES else "empty" if not data else "")
            if reason:
                refused.append({"name": name, "reason": reason})
                continue
            receipt = new_receipt()
            key = f"receipts/{mandate}/{receipt}.{extension}"
            # The item comes before the file, because S3 may report a new file to the worker at once
            table.create(mandate, "receipt#" + receipt, {
                "receipt": receipt, "name": name, "category": category, "size": len(data), "key": key,
                "type": TYPES[extension], "status": "received", "received": stamp(), "api": place["instance"],
                "attempts": 0})
            try:
                files.put(key, data, TYPES[extension])
            except Exception:
                table.update(mandate, "receipt#" + receipt, {"status": "failed", "reason": "error", "failed": stamp()})
                raise
            # With direct uploads S3 reports every new file to the queue, also a file that came this way
            if not parts.direct:
                queue.send({"mandate": mandate, "receipt": receipt, "key": key})
            accepted.append({"receipt": receipt, "name": name})
        log.info("mandate %s handed in %s receipts, %s refused", mandate, len(accepted), len(refused))
        if wants_json():
            return jsonify({"accepted": accepted, "refused": refused}), 201 if accepted else 400
        return redirect(url_for("mandate_page", mandate=mandate, added=len(accepted), refused=len(refused)), code=303)

    @app.post("/mandate/<mandate>/uploads")
    def sign_upload(mandate):
        """A presigned POST for one file, which the browser sends straight to S3"""
        open_mandate(mandate)
        if not parts.direct:
            abort(404)
        given = request.get_json(silent=True) or {}
        name = clean_name(str(given.get("name", "")))
        extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        size = given.get("size") if isinstance(given.get("size"), int) else 0
        category = given.get("category") if given.get("category") in CATEGORIES else "other"
        reason = "type" if extension not in TYPES else "size" if size > MOST_BYTES else "empty" if size < 1 else ""
        if reason:
            return jsonify({"name": name, "reason": reason}), 400
        receipt = new_receipt()
        key = f"receipts/{mandate}/{receipt}.{extension}"
        table.create(mandate, "receipt#" + receipt, {
            "receipt": receipt, "name": name, "category": category, "size": size, "key": key,
            "type": TYPES[extension], "status": "uploading", "received": stamp(), "api": place["instance"],
            "attempts": 0})
        form = files.sign_upload(key, TYPES[extension])
        return jsonify({"receipt": receipt, "url": form["url"], "fields": form["fields"]}), 201

    @app.get("/mandate/<mandate>/receipts.json")
    def receipts_json(mandate):
        open_mandate(mandate)
        return jsonify({"mandate": mandate, "receipts": [public(found) for found in table.query(mandate, "receipt#")]})

    @app.get("/mandate/<mandate>/receipts/<receipt>")
    def receipt_file(mandate, receipt):
        open_mandate(mandate)
        return send_receipt(mandate, receipt)

    @app.get("/office")
    def office_page():
        office_login()
        mandates, recent, totals = [], [], collections.Counter()
        for record in table.query(MANDATES, "mandate#"):
            receipts = table.query(record["id"], "receipt#")
            counts = collections.Counter(found.get("status", "received") for found in receipts)
            counts["open"] = counts["received"] + counts["processing"] + counts["failed"]
            totals.update(counts)
            totals["count"] += len(receipts)
            mandates.append({**record, "counts": counts, "count": len(receipts)})
            recent += [{**view(found), "mandate_id": record["id"], "mandate_name": record["name"]} for found in receipts]
        recent.sort(key=lambda found: found["received"], reverse=True)
        try:
            waiting = queue.counts()
        except Exception as error:
            log.error("ERROR queue: %s", error)
            waiting = None
        mandates.sort(key=lambda record: record["name"].lower())
        return render_template("office.html", mandates=mandates, recent=recent[:20], totals=totals, queue=waiting)

    @app.post("/office/mandates")
    def create_mandate():
        office_login()
        given = (request.get_json(silent=True) or {}).get("name", "") if request.is_json else request.form.get("name", "")
        name = clean_name(str(given), most=80)
        if not name:
            if wants_json():
                return jsonify({"error": "name missing"}), 400
            return page(text["new_mandate"], text["no_name"], 400)
        for _ in range(3):
            token = secrets.token_urlsafe(24)
            record = {"id": secrets.token_hex(5), "name": name, "token": digest(token), "created": stamp()}
            if table.create(MANDATES, "mandate#" + record["id"], record):
                log.info("mandate %s created", record["id"])
                return show_link(record, token)
        raise RuntimeError("no free number for a mandate")

    @app.post("/office/mandates/<mandate>/link")
    def renew_link(mandate):
        office_login()
        record = table.get(MANDATES, "mandate#" + mandate) if MANDATE_ID.fullmatch(mandate) else None
        if not record:
            abort(404)
        token = secrets.token_urlsafe(24)
        table.update(MANDATES, "mandate#" + mandate, {"token": digest(token), "renewed": stamp()})
        log.info("mandate %s got a new link", mandate)
        return show_link(record, token)

    @app.get("/office/receipts/<mandate>/<receipt>")
    def office_receipt(mandate, receipt):
        office_login()
        return send_receipt(mandate, receipt)

    @app.get("/healthz")
    def healthz():
        # A load balancer asks every few seconds, so this answer checks only that the process runs
        return "ok\n", 200, {"Content-Type": "text/plain"}

    @app.get("/status")
    def status():
        found = {}
        for name, backend in (("files", files), ("table", table), ("queue", queue)):
            try:
                extra = backend.check()
                found[name] = {"kind": backend.kind, "ok": True, **(extra or {})}
            except Exception as error:
                found[name] = {"kind": backend.kind, "ok": False, "error": str(error)[:300]}
        try:
            # The password itself never shows, only whether the API can read it
            if office.kind == "secretsmanager":
                office.password()
            found["office"] = {"kind": office.kind, "ok": True}
        except Exception as error:
            found["office"] = {"kind": office.kind, "ok": False, "error": str(error)[:300]}
        healthy = all(part["ok"] for part in found.values())
        body = {"app": "treuhand-aaregg-receipts", "version": parts.version, "release": parts.release, "role": "api",
                "owner": parts.owner, **place, "status": "ok" if healthy else "degraded", "backends": found,
                "extensions": {"textract": parts.textract, "state_machine": bool(parts.state_machine),
                               "direct_upload": parts.direct}}
        return jsonify(body), 200 if healthy else 503

    return app


def main(argv):
    role = argv[1] if len(argv) > 1 else os.environ.get("RECEIPTS_ROLE", "demo")
    if role == "api":
        # gunicorn takes over the process and reads gunicorn.conf.py from the folder of the API
        os.chdir(HERE)
        os.execvp("gunicorn", ["gunicorn"])
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    if role == "worker":
        worker = Worker(Parts())
        # ECS sends SIGTERM before it stops a task and waits 30 seconds by default, enough for the
        # receipt that the worker has in hand
        signal.signal(signal.SIGTERM, worker.halt)
        signal.signal(signal.SIGINT, worker.halt)
        worker.run()
        return
    if role != "demo":
        sys.exit("usage: python3 receipts.py [api|worker]")
    app = create_app()
    worker = Worker(app.extensions["receipts"], wait=1)
    threading.Thread(target=worker.run, daemon=True).start()
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8080")))


if __name__ == "__main__":
    main(sys.argv)
