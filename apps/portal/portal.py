#!/usr/bin/env python3
"""Member portal of Wolkenwerk Bern, the running example of the course CoE.

The portal keeps the members, the announcements and the files of the cooperative. Without any
configuration it stores everything in a local folder, which is enough for one server. Environment
variables move each part into an AWS service:

    PORTAL_DB_HOST, PORTAL_DB_SECRET   data in PostgreSQL on RDS instead of SQLite
    PORTAL_BUCKET                      files in S3 instead of the local folder
    PORTAL_EVENTS_TABLE                a record of every change in DynamoDB

PORTAL_OWNER shows your personal code on every page, PORTAL_LANG=en switches to English.
Locally the development server of Flask is enough, on a server gunicorn runs the portal with the
settings of gunicorn.conf.py:

    python3 portal.py
    gunicorn
"""
import datetime
import json
import logging
import os
import pathlib
import socket
import ssl
import sqlite3
import time
import urllib.request
import uuid

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename

VERSION = "1.0.0"
METADATA = "http://169.254.169.254/latest"

log = logging.getLogger("portal")

TEXT = {
    "de": {
        "portal": "Mitgliederportal",
        "home": "Start",
        "members": "Mitglieder",
        "files": "Dateien",
        "announcements": "Mitteilungen",
        "no_announcements": "Noch keine Mitteilungen.",
        "title": "Titel",
        "text": "Text",
        "publish": "Veröffentlichen",
        "events": "Ereignisse von heute",
        "name": "Name",
        "sector": "Branche",
        "joined": "Dabei seit",
        "admit": "Aufnehmen",
        "exists": "Dieses Mitglied gibt es schon.",
        "missing": "Bitte fülle alle Felder aus.",
        "no_files": "Noch keine Dateien.",
        "file": "Datei",
        "size": "Grösse",
        "upload": "Hochladen",
        "version": "Version",
        "code": "Code",
        "local": "lokal",
        "off": "aus",
        "data": "Daten",
        "events_short": "Ereignisse",
        "first_title": "Generalversammlung 2027",
        "first_text": "Die Generalversammlung findet dieses Jahr online statt. Die Einladung folgt.",
        "seed": [
            ("Veloatelier Matte", "Velogeschäft mit Webshop"),
            ("Treuhand Aaregg", "Treuhandbüro"),
            ("Gemeinde Hinterbüel", "Gemeinde"),
            ("Praxis Rosenweg", "Hausarztpraxis"),
        ],
    },
    "en": {
        "portal": "Member portal",
        "home": "Home",
        "members": "Members",
        "files": "Files",
        "announcements": "Announcements",
        "no_announcements": "No announcements yet.",
        "title": "Title",
        "text": "Text",
        "publish": "Publish",
        "events": "Events of today",
        "name": "Name",
        "sector": "Sector",
        "joined": "Member since",
        "admit": "Admit",
        "exists": "This member already exists.",
        "missing": "Please fill in every field.",
        "no_files": "No files yet.",
        "file": "File",
        "size": "Size",
        "upload": "Upload",
        "version": "Version",
        "code": "Code",
        "local": "local",
        "off": "off",
        "data": "Data",
        "events_short": "Events",
        "first_title": "General assembly 2027",
        "first_text": "This year the general assembly takes place online. The invitation follows.",
        "seed": [
            ("Veloatelier Matte", "Bike shop with a web shop"),
            ("Treuhand Aaregg", "Fiduciary office"),
            ("Gemeinde Hinterbüel", "Municipality"),
            ("Praxis Rosenweg", "Medical practice"),
        ],
    },
}

SCHEMA = {
    "sqlite": [
        "CREATE TABLE IF NOT EXISTS members (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,"
        " sector TEXT NOT NULL, joined TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS announcements (id INTEGER PRIMARY KEY, title TEXT NOT NULL,"
        " body TEXT NOT NULL, created TEXT NOT NULL)",
    ],
    "postgresql": [
        "CREATE TABLE IF NOT EXISTS members (id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,"
        " name TEXT NOT NULL UNIQUE, sector TEXT NOT NULL, joined TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS announcements (id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,"
        " title TEXT NOT NULL, body TEXT NOT NULL, created TEXT NOT NULL)",
    ],
}


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def find_place(timeout=0.5):
    """Instance or task, zone and region, so every page shows which copy of the portal answered"""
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
    processes only after it has loaded the portal"""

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
            # Download links are signed with Signature Version 4 like those of the AWS CLI, because
            # botocore signs them in us-east-1 with version 2 otherwise, which S3 has deprecated
            config = Config(signature_version="s3v4") if service == "s3" else None
            self.clients[service] = boto3.client(service, region_name=self.region, config=config)
        return self.clients[service]


class Database:
    """SQLite in the data folder or PostgreSQL on RDS, with the same few statements for both"""

    def __init__(self, env, data_dir, aws):
        self.env = env
        self.aws = aws
        self.host = env.get("PORTAL_DB_HOST", "")
        self.kind = "postgresql" if self.host else "sqlite"
        self.path = data_dir / "portal.db"
        self.lang = "en" if env.get("PORTAL_LANG") == "en" else "de"
        self.login = None
        self.tls = ""
        self.context = None
        self.ready = False

    def credentials(self, fresh=False):
        secret = self.env.get("PORTAL_DB_SECRET", "")
        if not secret:
            return self.env.get("PORTAL_DB_USER", "portal"), self.env.get("PORTAL_DB_PASSWORD", "")
        # RDS keeps the password as JSON in Secrets Manager. The portal reads it once and again only
        # after a failed login, a rotated password then works without a restart and the portal does
        # not pay for one API call per page
        if self.login is None or fresh:
            if fresh:
                log.info("login failed, reading the password again from Secrets Manager")
            value = self.aws.client("secretsmanager").get_secret_value(SecretId=secret)
            parsed = json.loads(value["SecretString"])
            self.login = (parsed["username"], parsed["password"])
        return self.login

    def tls_context(self):
        if self.context:
            return self.context
        bundle = pathlib.Path(self.env.get("PORTAL_DB_CA", "rds-ca.pem"))
        if bundle.is_file():
            self.tls = "verified"
            self.context = ssl.create_default_context(cafile=str(bundle))
            return self.context
        # Without the certificates of RDS the connection stays encrypted, but the portal cannot tell
        # whether it talks to the real database
        self.tls = "unverified"
        self.context = ssl.create_default_context()
        self.context.check_hostname = False
        self.context.verify_mode = ssl.CERT_NONE
        return self.context

    def connect(self):
        if self.kind == "sqlite":
            connection = sqlite3.connect(self.path, timeout=10)
            connection.row_factory = sqlite3.Row
            return connection
        import pg8000.dbapi
        name = self.env.get("PORTAL_DB_NAME", "portal")
        for attempt in range(2):
            user, password = self.credentials(fresh=attempt > 0)
            try:
                return pg8000.dbapi.connect(user=user, password=password, host=self.host, database=name,
                                            port=int(self.env.get("PORTAL_DB_PORT", "5432")),
                                            ssl_context=self.tls_context(), timeout=5)
            except pg8000.dbapi.DatabaseError as error:
                code = error.args[0].get("C") if error.args and isinstance(error.args[0], dict) else ""
                if code == "3D000":
                    self.create_database(name, user, password)
                elif code != "28P01" or attempt:
                    raise
        raise RuntimeError("no connection to PostgreSQL")

    def create_database(self, name, user, password):
        """RDS creates no database unless you name one, so the portal creates its own on first start"""
        import pg8000.dbapi
        connection = pg8000.dbapi.connect(user=user, password=password, host=self.host, database="postgres",
                                          port=int(self.env.get("PORTAL_DB_PORT", "5432")),
                                          ssl_context=self.tls_context(), timeout=5)
        connection.autocommit = True
        try:
            connection.cursor().execute(f'CREATE DATABASE "{name}"')
            log.info("database %s created", name)
        finally:
            connection.close()

    def run(self, sql, params=()):
        """Runs one statement and returns its rows as dicts. pg8000 marks parameters with %s, SQLite with ?"""
        if not self.ready:
            self.setup()
        if self.kind == "postgresql":
            sql = sql.replace("?", "%s")
        connection = self.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, params)
            names = [column[0] for column in cursor.description or []]
            rows = [dict(zip(names, row)) for row in cursor.fetchall()] if names else []
            connection.commit()
            return rows, cursor.rowcount
        finally:
            connection.close()

    def setup(self, lang=None):
        """Creates the tables and the four members of the cooperative, safe to run more than once. When the
        database was not ready at start, the first page runs it again in the language of the settings"""
        lang = lang or self.lang
        self.ready = True
        try:
            for statement in SCHEMA[self.kind]:
                self.run(statement)
            for name, sector in TEXT[lang]["seed"]:
                self.run("INSERT INTO members (name, sector, joined) VALUES (?, ?, ?) ON CONFLICT (name) DO NOTHING",
                         (name, sector, "2024"))
            rows, _ = self.run("SELECT COUNT(*) AS n FROM announcements")
            if rows[0]["n"] == 0:
                self.run("INSERT INTO announcements (title, body, created) VALUES (?, ?, ?)",
                         (TEXT[lang]["first_title"], TEXT[lang]["first_text"], now().isoformat(timespec="seconds")))
        except Exception:
            self.ready = False
            raise

    def check(self):
        self.run("SELECT 1 AS one")


class LocalFiles:
    kind = "local"

    def __init__(self, folder):
        self.folder = folder
        self.folder.mkdir(parents=True, exist_ok=True)

    def list(self):
        return [{"name": path.name, "size": path.stat().st_size} for path in sorted(self.folder.iterdir()) if path.is_file()]

    def save(self, name, stream):
        with open(self.folder / name, "wb") as target:
            target.write(stream.read())

    def send(self, name):
        return send_from_directory(self.folder, name, as_attachment=True)

    def check(self):
        if not os.access(self.folder, os.W_OK):
            raise OSError(f"{self.folder} is not writable")


class S3Files:
    kind = "s3"
    prefix = "uploads/"

    def __init__(self, bucket, aws):
        self.bucket = bucket
        self.aws = aws

    def list(self):
        pages = self.aws.client("s3").get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=self.prefix)
        return [{"name": item["Key"][len(self.prefix):], "size": item["Size"]}
                for page in pages for item in page.get("Contents", [])]

    def save(self, name, stream):
        self.aws.client("s3").upload_fileobj(stream, self.bucket, self.prefix + name)

    def send(self, name):
        # The browser fetches the file from S3 itself with a link that is valid for five minutes,
        # so a large file does not pass through the portal
        url = self.aws.client("s3").generate_presigned_url(
            "get_object", ExpiresIn=300,
            Params={"Bucket": self.bucket, "Key": self.prefix + name,
                    "ResponseContentDisposition": f'attachment; filename="{name}"'})
        return redirect(url)

    def check(self):
        self.aws.client("s3").head_bucket(Bucket=self.bucket)


class Events:
    """Writes every change as an item into DynamoDB, the partition key is the day"""

    def __init__(self, table, aws, place):
        self.table = table
        self.kind = "dynamodb" if table else "off"
        self.aws = aws
        self.place = place

    def record(self, kind, detail):
        log.info("event %s %s", kind, detail)
        if not self.table:
            return
        moment = now()
        item = {
            "day": {"S": moment.date().isoformat()},
            "at": {"S": f"{moment.isoformat(timespec='microseconds')}#{uuid.uuid4().hex[:6]}"},
            "type": {"S": kind},
            "detail": {"S": detail},
            "source": {"S": self.place["instance"]},
        }
        try:
            self.aws.client("dynamodb").put_item(TableName=self.table, Item=item)
        except Exception as error:
            log.error("ERROR event %s not stored: %s", kind, error)

    def recent(self, limit=8):
        if not self.table:
            return []
        # day is a reserved word of DynamoDB, the placeholder #d stands for the attribute
        try:
            answer = self.aws.client("dynamodb").query(
                TableName=self.table, KeyConditionExpression="#d = :d", ExpressionAttributeNames={"#d": "day"},
                ExpressionAttributeValues={":d": {"S": now().date().isoformat()}}, ScanIndexForward=False, Limit=limit)
        except Exception as error:
            log.error("ERROR events not read: %s", error)
            return []
        return [{key: value.get("S", "") for key, value in item.items()} for item in answer.get("Items", [])]

    def check(self):
        if self.table:
            self.aws.client("dynamodb").describe_table(TableName=self.table)


def create_app(env=None, place=None, fakes=None):
    """Builds the portal, gunicorn calls it once through wsgi_app in gunicorn.conf.py"""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    env = dict(os.environ if env is None else env)
    lang = "en" if env.get("PORTAL_LANG") == "en" else "de"
    text = TEXT[lang]
    owner = env.get("PORTAL_OWNER", "")
    place = place or find_place()
    region = env.get("AWS_REGION") or env.get("AWS_DEFAULT_REGION") or place["region"] or "us-east-1"
    aws = Aws(region, fakes)
    data_dir = pathlib.Path(env.get("PORTAL_DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)

    db = Database(env, data_dir, aws)
    files = S3Files(env["PORTAL_BUCKET"], aws) if env.get("PORTAL_BUCKET") else LocalFiles(data_dir / "uploads")
    events = Events(env.get("PORTAL_EVENTS_TABLE", ""), aws, place)
    try:
        db.setup(lang)
    except Exception as error:
        # The portal starts anyway and tries again with the next page, the error stays in the log
        log.error("ERROR database not ready: %s", error)

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
    backends = f"{text['data']}: {db.kind} · {text['files']}: {text['local'] if files.kind == 'local' else 's3'}" \
               f" · {text['events_short']}: {text['off'] if events.kind == 'off' else events.kind}"

    @app.context_processor
    def common():
        return {"t": text, "lang": lang, "place": place, "owner": owner, "version": VERSION, "backends": backends}

    @app.template_filter("size")
    def size(value):
        # Swiss German groups thousands with an apostrophe, English with a comma
        return f"{value:,}".replace(",", "’" if lang == "de" else ",") + " B"

    @app.after_request
    def mark(response):
        # The load generator counts the answers per copy of the portal with this header
        response.headers["X-Portal-Instance"] = place["instance"]
        return response

    @app.get("/")
    def home():
        announcements, _ = db.run("SELECT title, body, created FROM announcements ORDER BY id DESC LIMIT 10")
        return render_template("index.html", announcements=announcements, events=events.recent())

    @app.post("/")
    def publish():
        title, body = request.form.get("title", "").strip(), request.form.get("body", "").strip()
        if title and body:
            db.run("INSERT INTO announcements (title, body, created) VALUES (?, ?, ?)",
                   (title[:120], body[:2000], now().isoformat(timespec="seconds")))
            events.record("announcement", title[:120])
        return redirect(url_for("home"))

    @app.route("/members", methods=["GET", "POST"])
    def members():
        notice = ""
        if request.method == "POST":
            name, sector = request.form.get("name", "").strip(), request.form.get("sector", "").strip()
            if not name or not sector:
                notice = text["missing"]
            else:
                _, added = db.run("INSERT INTO members (name, sector, joined) VALUES (?, ?, ?) ON CONFLICT (name) DO NOTHING",
                                  (name[:80], sector[:80], str(now().year)))
                if added:
                    events.record("member", name[:80])
                    return redirect(url_for("members"))
                notice = text["exists"]
        rows, _ = db.run("SELECT name, sector, joined FROM members ORDER BY name")
        return render_template("members.html", members=rows, notice=notice)

    @app.route("/files", methods=["GET", "POST"])
    def file_list():
        if request.method == "POST":
            upload = request.files.get("file")
            name = secure_filename(upload.filename or "") if upload else ""
            if name:
                files.save(name, upload.stream)
                events.record("upload", name)
            return redirect(url_for("file_list"))
        return render_template("files.html", files=files.list())

    @app.get("/files/<name>")
    def download(name):
        return files.send(secure_filename(name))

    @app.get("/healthz")
    def healthz():
        # A load balancer asks every few seconds, so this answer checks only that the process runs
        return "ok\n", 200, {"Content-Type": "text/plain"}

    @app.get("/status")
    def status():
        parts = {}
        for name, backend in (("database", db), ("files", files), ("events", events)):
            try:
                backend.check()
                parts[name] = {"kind": backend.kind, "ok": True}
            except Exception as error:
                parts[name] = {"kind": backend.kind, "ok": False, "error": str(error)[:300]}
        if db.kind == "postgresql":
            parts["database"]["tls"] = db.tls
        healthy = all(part["ok"] for part in parts.values())
        body = {"portal": "wolkenwerk", "version": VERSION, "owner": owner, **place,
                "status": "ok" if healthy else "degraded", "backends": parts}
        return jsonify(body), 200 if healthy else 503

    @app.get("/work")
    def work():
        # Keeps one CPU busy for the given time, like a page that takes long to render. The load
        # test of part 4 uses it to drive the CPU of the instances up
        millis = max(0, min(request.args.get("ms", 50, type=int), 1000))
        end = time.perf_counter() + millis / 1000
        while time.perf_counter() < end:
            pass
        return jsonify({"ms": millis, "instance": place["instance"], "zone": place["zone"]})

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
