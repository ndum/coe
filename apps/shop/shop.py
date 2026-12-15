#!/usr/bin/env python3
"""Web shop of Veloatelier Matte for idea A of the project of the course CoE.

The shop of the course CC sold four products from a list in its code. This version keeps the
products, the carts and the orders in a database, so every server behind a load balancer shows the
same shop. Without any configuration it stores everything in SQLite in a local folder. Environment
variables move each part into an AWS service:

    SHOP_DB_HOST, SHOP_DB_SECRET   data in PostgreSQL on RDS instead of SQLite
    SHOP_DB_READ_HOST              product pages from a read replica of the database
    SHOP_CACHE_URL                 carts in Valkey or Redis on ElastiCache instead of the database
    SHOP_BUCKET                    product images from S3 instead of the folder static/images

SHOP_RELEASE=1.1 switches to version 1.1 with the spring campaign, WORK_MS adds work to every page
as in CC, SHOP_OWNER shows your personal code and SHOP_LANG=en switches to English. Locally the
development server of Flask is enough, on a server gunicorn runs the shop with gunicorn.conf.py:

    python3 shop.py
    gunicorn
"""
import datetime
import json
import logging
import os
import pathlib
import secrets
import socket
import sqlite3
import ssl
import time
import urllib.request

from flask import Flask, jsonify, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename

# Version 1.1 differs from 1.0 by the spring campaign, a release swaps one for the other
RELEASES = {"1.0": "1.0.0", "1.1": "1.1.0"}
METADATA = "http://169.254.169.254/latest"
HERE = pathlib.Path(__file__).resolve().parent
COOKIE = "shop_cart"
# More than nine of one product is not a purchase but a typing error
MOST = 9
# A cart in the cache expires one day after its last change
CART_SECONDS = 24 * 3600

log = logging.getLogger("shop")

TEXT = {
    "de": {
        "tagline": "Velos, Zubehör und Service aus der Matte in Bern",
        "products": "Sortiment",
        "cart": "Warenkorb",
        "add": "In den Warenkorb",
        "remove": "Entfernen",
        "quantity": "Anzahl",
        "price": "Preis",
        "total": "Total",
        "empty": "Dein Warenkorb ist leer.",
        "order": "Bestellen",
        "thanks": "Danke für deine Bestellung",
        "number": "Bestellnummer",
        "back": "Zurück zum Sortiment",
        "missing": "Dieses Produkt gibt es nicht.",
        "trouble": "Der Shop hat gerade ein Problem. Versuche es in einer Minute noch einmal.",
        "campaign": "Frühlingsaktion: Bis Ende April prüfen wir jedes Velo aus dem Shop nach 300 Kilometern gratis.",
        "version": "Version",
        "code": "Code",
        "data": "Daten",
        "carts": "Warenkörbe",
        "images": "Bilder",
        "local": "lokal",
        "seed": [
            (1, "Stadtvelo Aare", "Robustes Velo für den Weg zur Arbeit, mit Nabenschaltung und Licht.", 890, "aare.svg"),
            (2, "Gravelbike Gurten", "Leichter Rahmen für Kies und Asphalt, für Touren über den Gurten.", 1690, "gurten.svg"),
            (3, "Kindervelo Bärli", "Für Kinder ab fünf Jahren, mit Stützrädern zum Abschrauben.", 340, "baerli.svg"),
            (4, "E-Bike Emme", "Mit Motor bis 25 km/h und einem Akku für rund 80 Kilometer.", 2990, "emme.svg"),
            (5, "Lastenvelo Matte", "Trägt die Einkäufe und zwei Kinder, mit Motor und Regenverdeck.", 3490, "matte.svg"),
            (6, "Velohelm Bise", "Leichter Helm mit Rücklicht, in drei Grössen.", 89, "bise.svg"),
            (7, "Veloschloss Zytglogge", "Bügelschloss aus gehärtetem Stahl mit zwei Schlüsseln.", 59, "zytglogge.svg"),
            (8, "Veloservice gross", "Wir prüfen und stellen alles ein, Bremsen und Schaltung inbegriffen.", 149, "service.svg"),
        ],
    },
    "en": {
        "tagline": "Bikes, accessories and service from the Matte in Bern",
        "products": "Products",
        "cart": "Cart",
        "add": "Add to cart",
        "remove": "Remove",
        "quantity": "Quantity",
        "price": "Price",
        "total": "Total",
        "empty": "Your cart is empty.",
        "order": "Place order",
        "thanks": "Thank you for your order",
        "number": "Order number",
        "back": "Back to the products",
        "missing": "This product does not exist.",
        "trouble": "The shop has a problem right now. Try again in a minute.",
        "campaign": "Spring campaign: until the end of April, we check every bike from the shop for free after 300 kilometers.",
        "version": "Version",
        "code": "Code",
        "data": "Data",
        "carts": "Carts",
        "images": "Images",
        "local": "local",
        "seed": [
            (1, "City bike Aare", "Sturdy bike for the way to work, with hub gears and lights.", 890, "aare.svg"),
            (2, "Gravel bike Gurten", "Light frame for gravel and asphalt, for rides over the Gurten.", 1690, "gurten.svg"),
            (3, "Kids' bike Bärli", "For children from five years, with training wheels that come off.", 340, "baerli.svg"),
            (4, "E-bike Emme", "With a motor up to 25 km/h and a battery for about 80 kilometers.", 2990, "emme.svg"),
            (5, "Cargo bike Matte", "Carries the groceries and two children, with a motor and a rain cover.", 3490, "matte.svg"),
            (6, "Bike helmet Bise", "Light helmet with a rear light, in three sizes.", 89, "bise.svg"),
            (7, "Bike lock Zytglogge", "U-lock of hardened steel with two keys.", 59, "zytglogge.svg"),
            (8, "Full bike service", "We check and adjust everything, brakes and gears included.", 149, "service.svg"),
        ],
    },
}

TABLES = [
    "CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,"
    " price INTEGER NOT NULL, image TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS carts (cart TEXT NOT NULL, product INTEGER NOT NULL, quantity INTEGER NOT NULL,"
    " updated TEXT NOT NULL, PRIMARY KEY (cart, product))",
    "CREATE TABLE IF NOT EXISTS order_lines (order_id INTEGER NOT NULL, product INTEGER NOT NULL,"
    " quantity INTEGER NOT NULL, price INTEGER NOT NULL, PRIMARY KEY (order_id, product))",
]
ORDERS = {
    "sqlite": "CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, cart TEXT NOT NULL, created TEXT NOT NULL,"
              " items INTEGER NOT NULL, total INTEGER NOT NULL, instance TEXT NOT NULL, zone TEXT NOT NULL)",
    "postgresql": "CREATE TABLE IF NOT EXISTS orders (id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,"
                  " cart TEXT NOT NULL, created TEXT NOT NULL, items INTEGER NOT NULL, total INTEGER NOT NULL,"
                  " instance TEXT NOT NULL, zone TEXT NOT NULL)",
}


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def busy(millis):
    """Keeps one CPU busy, like a page that takes long to render, so a load test drives the CPU up"""
    end = time.perf_counter() + millis / 1000
    while time.perf_counter() < end:
        pass


def find_place(timeout=0.5):
    """Instance or task, zone and region, so every page shows which copy of the shop answered"""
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
    processes only after it has loaded the shop"""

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
            # Image links are signed with Signature Version 4 like those of the AWS CLI, because
            # botocore signs them in us-east-1 with version 2 otherwise, which S3 has deprecated
            config = Config(signature_version="s3v4") if service == "s3" else None
            self.clients[service] = boto3.client(service, region_name=self.region, config=config)
        return self.clients[service]


class Database:
    """SQLite in the data folder or PostgreSQL on RDS, with the same few statements for both. A read
    replica is a second Database with its own host that only reads and never creates tables"""

    def __init__(self, env, data_dir, aws, lang, host=None):
        self.env = env
        self.aws = aws
        self.lang = lang
        self.replica = host is not None
        self.host = host if self.replica else env.get("SHOP_DB_HOST", "")
        self.kind = "postgresql" if self.host else "sqlite"
        self.path = data_dir / "shop.db"
        self.login = None
        self.tls = ""
        self.context = None
        self.ready = self.replica

    def credentials(self, fresh=False):
        secret = self.env.get("SHOP_DB_SECRET", "")
        if not secret:
            return self.env.get("SHOP_DB_USER", "shop"), self.env.get("SHOP_DB_PASSWORD", "")
        # The secret holds username and password as JSON, the secret of RDS as well as one that you
        # write yourself. The shop reads it once and again only after a failed login, so a rotated
        # password works without a restart and a page costs no call to Secrets Manager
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
        bundle = pathlib.Path(self.env.get("SHOP_DB_CA", "rds-ca.pem"))
        if bundle.is_file():
            self.tls = "verified"
            self.context = ssl.create_default_context(cafile=str(bundle))
            return self.context
        # Without the certificates of RDS the connection stays encrypted, but the shop cannot tell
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
        name = self.env.get("SHOP_DB_NAME", "shop")
        for attempt in range(2):
            user, password = self.credentials(fresh=attempt > 0)
            try:
                return pg8000.dbapi.connect(user=user, password=password, host=self.host, database=name,
                                            port=int(self.env.get("SHOP_DB_PORT", "5432")),
                                            ssl_context=self.tls_context(), timeout=5)
            except pg8000.dbapi.DatabaseError as error:
                code = error.args[0].get("C") if error.args and isinstance(error.args[0], dict) else ""
                if code == "3D000" and not self.replica:
                    self.create_database(name, user, password)
                elif code != "28P01" or attempt:
                    raise
        raise RuntimeError("no connection to PostgreSQL")

    def create_database(self, name, user, password):
        """RDS creates no database unless you name one, so the shop creates its own on first start"""
        import pg8000.dbapi
        connection = pg8000.dbapi.connect(user=user, password=password, host=self.host, database="postgres",
                                          port=int(self.env.get("SHOP_DB_PORT", "5432")),
                                          ssl_context=self.tls_context(), timeout=5)
        connection.autocommit = True
        try:
            connection.cursor().execute(f'CREATE DATABASE "{name}"')
            log.info("database %s created", name)
        finally:
            connection.close()

    def mark(self, sql):
        """pg8000 marks parameters with %s, SQLite with ?"""
        return sql.replace("?", "%s") if self.kind == "postgresql" else sql

    def run(self, sql, params=()):
        """Runs one statement and returns its rows as dicts"""
        if not self.ready:
            self.setup()
        connection = self.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(self.mark(sql), params)
            names = [column[0] for column in cursor.description or []]
            rows = [dict(zip(names, row)) for row in cursor.fetchall()] if names else []
            connection.commit()
            return rows, cursor.rowcount
        finally:
            connection.close()

    def setup(self, lang=None):
        """Creates the tables and the products, safe to run more than once. When the database was not
        ready at start, the first page runs it again in the language of the settings"""
        lang = lang or self.lang
        self.ready = True
        try:
            for statement in TABLES + [ORDERS[self.kind]]:
                self.run(statement)
            for product in TEXT[lang]["seed"]:
                self.run("INSERT INTO products (id, name, description, price, image) VALUES (?, ?, ?, ?, ?)"
                         " ON CONFLICT (id) DO NOTHING", product)
        except Exception:
            self.ready = False
            raise

    def place_order(self, cart, items, place):
        """Writes the order with its lines in one transaction and returns its number and total, the
        prices come from the database and not from the cart"""
        if not self.ready:
            self.setup()
        ids = sorted(items)
        connection = self.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(self.mark(f"SELECT id, price FROM products WHERE id IN ({', '.join('?' * len(ids))})"), ids)
            prices = {row[0]: row[1] for row in cursor.fetchall()}
            lines = [(product, min(items[product], MOST), prices[product]) for product in ids if product in prices]
            if not lines:
                return None, 0
            total = sum(quantity * price for _, quantity, price in lines)
            cursor.execute(self.mark("INSERT INTO orders (cart, created, items, total, instance, zone)"
                                     " VALUES (?, ?, ?, ?, ?, ?) RETURNING id"),
                           (cart, now().isoformat(timespec="seconds"), sum(line[1] for line in lines), total,
                            place["instance"], place["zone"]))
            number = cursor.fetchone()[0]
            for product, quantity, price in lines:
                cursor.execute(self.mark("INSERT INTO order_lines (order_id, product, quantity, price) VALUES (?, ?, ?, ?)"),
                               (number, product, quantity, price))
            connection.commit()
            return number, total
        finally:
            connection.close()

    def check(self):
        self.run("SELECT 1 AS one")


class DatabaseCarts:
    """Carts as rows of the database, every server sees the same cart"""
    kind = "database"

    def __init__(self, db):
        self.db = db

    def add(self, cart, product, quantity):
        # CASE caps the quantity in SQLite and PostgreSQL alike, which name the function for it differently
        self.db.run("INSERT INTO carts (cart, product, quantity, updated) VALUES (?, ?, ?, ?)"
                    " ON CONFLICT (cart, product) DO UPDATE SET quantity = CASE WHEN carts.quantity + excluded.quantity"
                    f" > {MOST} THEN {MOST} ELSE carts.quantity + excluded.quantity END, updated = excluded.updated",
                    (cart, product, quantity, now().isoformat(timespec="seconds")))

    def items(self, cart):
        rows, _ = self.db.run("SELECT product, quantity FROM carts WHERE cart = ?", (cart,))
        return {row["product"]: row["quantity"] for row in rows}

    def remove(self, cart, product):
        self.db.run("DELETE FROM carts WHERE cart = ? AND product = ?", (cart, product))

    def clear(self, cart):
        self.db.run("DELETE FROM carts WHERE cart = ?", (cart,))

    def check(self):
        self.db.check()


class CacheCarts:
    """Carts as hashes in Valkey or Redis, for example on ElastiCache. The cache takes the load of the
    carts off the database and forgets a cart one day after its last change"""
    kind = "cache"

    def __init__(self, url, fake=None):
        self.url = url
        self.fake = fake
        self.pid = None
        self.connection = None

    def client(self):
        if self.fake is not None:
            return self.fake
        # Every process of gunicorn opens its own connections
        if self.pid != os.getpid():
            import redis
            self.pid = os.getpid()
            self.connection = redis.Redis.from_url(self.url, decode_responses=True,
                                                   socket_timeout=2, socket_connect_timeout=2)
        return self.connection

    @staticmethod
    def key(cart):
        return f"cart:{cart}"

    def add(self, cart, product, quantity):
        client, key = self.client(), self.key(cart)
        if client.hincrby(key, str(product), quantity) > MOST:
            client.hset(key, str(product), MOST)
        client.expire(key, CART_SECONDS)

    def items(self, cart):
        return {int(product): min(int(quantity), MOST) for product, quantity in self.client().hgetall(self.key(cart)).items()}

    def remove(self, cart, product):
        self.client().hdel(self.key(cart), str(product))

    def clear(self, cart):
        self.client().delete(self.key(cart))

    def check(self):
        self.client().ping()


class LocalImages:
    kind = "local"

    def __init__(self, folder):
        self.folder = folder

    def send(self, name):
        return send_from_directory(self.folder, name, max_age=3600)

    def check(self):
        if not self.folder.is_dir():
            raise OSError(f"{self.folder} is missing")


class S3Images:
    """Images under images/ in a bucket. The browser fetches each image from S3 itself with a link that
    is valid for five minutes, so the bucket stays private"""
    kind = "s3"
    prefix = "images/"

    def __init__(self, bucket, aws):
        self.bucket = bucket
        self.aws = aws

    def send(self, name):
        url = self.aws.client("s3").generate_presigned_url(
            "get_object", ExpiresIn=300, Params={"Bucket": self.bucket, "Key": self.prefix + name})
        return redirect(url)

    def check(self):
        self.aws.client("s3").head_bucket(Bucket=self.bucket)


def create_app(env=None, place=None, fakes=None):
    """Builds the shop, gunicorn calls it once through wsgi_app in gunicorn.conf.py"""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    env = dict(os.environ if env is None else env)
    fakes = fakes or {}
    lang = "en" if env.get("SHOP_LANG") == "en" else "de"
    text = TEXT[lang]
    owner = env.get("SHOP_OWNER", "")
    release = env.get("SHOP_RELEASE", "1.0") if env.get("SHOP_RELEASE") in RELEASES else "1.0"
    version = RELEASES[release]
    try:
        work = max(0, min(int(env.get("WORK_MS", "0") or 0), 1000))
    except ValueError:
        log.error("ERROR WORK_MS is not a number, the shop works without extra work")
        work = 0
    place = place or find_place()
    region = env.get("AWS_REGION") or env.get("AWS_DEFAULT_REGION") or place["region"] or "us-east-1"
    aws = Aws(region, fakes)
    data_dir = pathlib.Path(env.get("SHOP_DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)

    db = Database(env, data_dir, aws, lang)
    if "reader" in fakes:
        reader = fakes["reader"]
    elif env.get("SHOP_DB_READ_HOST"):
        reader = Database(env, data_dir, aws, lang, host=env["SHOP_DB_READ_HOST"])
    else:
        reader = db
    carts = CacheCarts(env["SHOP_CACHE_URL"], fakes.get("cache")) if env.get("SHOP_CACHE_URL") else DatabaseCarts(db)
    images = S3Images(env["SHOP_BUCKET"], aws) if env.get("SHOP_BUCKET") else LocalImages(HERE / "static" / "images")
    try:
        db.setup(lang)
    except Exception as error:
        # The shop starts anyway and tries again with the next page, the error stays in the log
        log.error("ERROR database not ready: %s", error)

    app = Flask(__name__, static_folder=None)
    data_kind = db.kind + (" + replica" if reader is not db else "")
    backends = f"{text['data']}: {data_kind} · {text['carts']}: {carts.kind} · " \
               f"{text['images']}: {text['local'] if images.kind == 'local' else 's3'}"

    def cart_id():
        """The cookie holds a random number that names the cart, nothing else"""
        value = request.cookies.get(COOKIE, "")
        return value if 16 <= len(value) <= 64 and value.replace("-", "").replace("_", "").isalnum() else ""

    def cart_lines(cart):
        items = carts.items(cart) if cart else {}
        if not items:
            return [], 0
        ids = sorted(items)
        rows, _ = reader.run(f"SELECT id, name, price, image FROM products WHERE id IN ({', '.join('?' * len(ids))})", ids)
        lines = [{**row, "quantity": items[row["id"]], "sum": items[row["id"]] * row["price"]} for row in rows]
        return lines, sum(line["sum"] for line in lines)

    @app.context_processor
    def common():
        return {"t": text, "lang": lang, "place": place, "owner": owner, "version": version,
                "campaign": release == "1.1", "backends": backends}

    @app.template_filter("chf")
    def chf(value):
        # Swiss German groups thousands with an apostrophe and writes whole francs with a dash
        if lang == "de":
            return f"CHF {value:,}.–".replace(",", "’")
        return f"CHF {value:,}.00"

    @app.after_request
    def mark(response):
        # The load generator counts the answers per server, zone and version with these headers
        response.headers["X-Shop-Instance"] = place["instance"]
        response.headers["X-Shop-Zone"] = place["zone"]
        response.headers["X-Shop-Version"] = version
        return response

    @app.errorhandler(500)
    def trouble(error):
        return render_template("trouble.html"), 500

    @app.get("/")
    def home():
        busy(work)
        products, _ = reader.run("SELECT id, name, price, image FROM products ORDER BY id")
        return render_template("index.html", products=products)

    @app.get("/product/<int:number>")
    def product(number):
        busy(work)
        rows, _ = reader.run("SELECT id, name, description, price, image FROM products WHERE id = ?", (number,))
        return render_template("product.html", product=rows[0] if rows else None), 200 if rows else 404

    @app.get("/cart")
    def cart():
        busy(work)
        lines, total = cart_lines(cart_id())
        return render_template("cart.html", lines=lines, total=total)

    @app.post("/cart")
    def change_cart():
        busy(work)
        cart = cart_id() or secrets.token_urlsafe(18)
        number = request.form.get("product", 0, type=int)
        if request.form.get("action") == "remove":
            carts.remove(cart, number)
        else:
            quantity = max(1, min(request.form.get("quantity", 1, type=int), MOST))
            rows, _ = reader.run("SELECT id FROM products WHERE id = ?", (number,))
            if rows:
                carts.add(cart, number, quantity)
        answer = redirect(url_for("cart"), code=303)
        answer.set_cookie(COOKIE, cart, max_age=CART_SECONDS, httponly=True, samesite="Lax")
        return answer

    @app.post("/order")
    def order():
        busy(work)
        cart = cart_id()
        items = carts.items(cart) if cart else {}
        if not items:
            return redirect(url_for("cart"), code=303)
        number, total = db.place_order(cart, items, place)
        if number is None:
            return redirect(url_for("cart"), code=303)
        carts.clear(cart)
        log.info("order %s with %s items for %s", number, sum(items.values()), total)
        return render_template("order.html", number=number, total=total)

    @app.get("/api/products")
    def api_products():
        products, _ = reader.run("SELECT id, name, price FROM products ORDER BY id")
        return jsonify(products)

    @app.get("/images/<name>")
    def image(name):
        return images.send(secure_filename(name))

    @app.get("/healthz")
    def healthz():
        # A load balancer asks every few seconds, so this answer checks only that the process runs
        return "ok\n", 200, {"Content-Type": "text/plain"}

    @app.get("/status")
    def status():
        parts = {}
        checks = [("database", db), ("carts", carts), ("images", images)]
        if reader is not db:
            checks.insert(1, ("replica", reader))
        for name, backend in checks:
            try:
                backend.check()
                parts[name] = {"kind": backend.kind, "ok": True}
            except Exception as error:
                parts[name] = {"kind": backend.kind, "ok": False, "error": str(error)[:300]}
        for name, backend in (("database", db), ("replica", reader)):
            if name in parts and getattr(backend, "kind", "") == "postgresql":
                parts[name]["tls"] = backend.tls
        healthy = all(part["ok"] for part in parts.values())
        body = {"shop": "veloatelier-matte", "version": version, "release": release, "owner": owner, **place,
                "status": "ok" if healthy else "degraded", "backends": parts}
        return jsonify(body), 200 if healthy else 503

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
