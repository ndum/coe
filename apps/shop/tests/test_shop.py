"""Tests of the web shop, run them in apps/shop with python -m unittest"""
import pathlib
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import load  # noqa: E402
import shop  # noqa: E402

PLACE = {"instance": "i-0123456789", "zone": "us-east-1a", "region": "us-east-1"}


class FakeCache:
    """Keeps hashes in a dict and answers the few calls of the carts in the cache"""

    def __init__(self):
        self.hashes = {}
        self.expiry = {}

    def hincrby(self, key, field, amount):
        values = self.hashes.setdefault(key, {})
        values[field] = str(int(values.get(field, "0")) + amount)
        return int(values[field])

    def hset(self, key, field, value):
        self.hashes.setdefault(key, {})[field] = str(value)

    def expire(self, key, seconds):
        self.expiry[key] = seconds

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    def hdel(self, key, field):
        self.hashes.get(key, {}).pop(field, None)

    def delete(self, key):
        self.hashes.pop(key, None)

    def ping(self):
        return True


class FakeS3:
    def generate_presigned_url(self, method, Params, ExpiresIn):
        return f"https://{Params['Bucket']}.s3.amazonaws.com/{Params['Key']}?expires={ExpiresIn}"

    def head_bucket(self, Bucket):
        return {}


class Recorder:
    """A replica that reads the same SQLite file and remembers every statement"""

    def __init__(self, database):
        self.database = database
        self.kind = "postgresql"
        self.tls = "verified"
        self.statements = []

    def run(self, sql, params=()):
        self.statements.append(sql)
        return self.database.run(sql, params)

    def check(self):
        self.database.check()


class Base(unittest.TestCase):
    env = {}
    fakes = None

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.app = shop.create_app({"SHOP_DATA_DIR": self.folder.name, "SHOP_OWNER": "abc", **self.env},
                                   place=PLACE, fakes=self.fakes)
        self.client = self.app.test_client()

    def rows(self, sql):
        connection = sqlite3.connect(pathlib.Path(self.folder.name) / "shop.db")
        try:
            return connection.execute(sql).fetchall()
        finally:
            connection.close()

    def page(self, path):
        answer = self.client.get(path)
        return answer, answer.get_data(as_text=True)


class LocalShop(Base):
    def test_home_lists_the_products_and_the_footer(self):
        answer, page = self.page("/")
        self.assertEqual(answer.status_code, 200)
        for text in ("Stadtvelo Aare", "Veloservice gross", "CHF 1’690.–", "CHF 3’490.–", "Version 1.0.0",
                     "i-0123456789", "us-east-1a", "Code abc", "Daten: sqlite · Warenkörbe: database · Bilder: lokal"):
            self.assertIn(text, page)
        self.assertNotIn("Frühlingsaktion", page)

    def test_product_page_and_a_missing_product(self):
        answer, page = self.page("/product/2")
        self.assertEqual(answer.status_code, 200)
        self.assertIn("Gravelbike Gurten", page)
        self.assertIn('name="product" value="2"', page)
        answer, page = self.page("/product/99")
        self.assertEqual(answer.status_code, 404)
        self.assertIn("Dieses Produkt gibt es nicht.", page)

    def test_cart_and_order(self):
        answer = self.client.post("/cart", data={"product": "1", "quantity": "2"})
        self.assertEqual(answer.status_code, 303)
        self.assertIn("shop_cart=", answer.headers["Set-Cookie"])
        self.assertIn("HttpOnly", answer.headers["Set-Cookie"])
        self.client.post("/cart", data={"product": "6"})
        _, page = self.page("/cart")
        self.assertIn("Stadtvelo Aare", page)
        self.assertIn("CHF 1’869.–", page)
        answer = self.client.post("/order")
        page = answer.get_data(as_text=True)
        self.assertEqual(answer.status_code, 200)
        self.assertIn("Bestellnummer 1", page)
        self.assertIn("CHF 1’869.–", page)
        self.assertEqual(self.rows("SELECT items, total, instance, zone FROM orders"), [(3, 1869, "i-0123456789", "us-east-1a")])
        self.assertEqual(self.rows("SELECT product, quantity, price FROM order_lines ORDER BY product"),
                         [(1, 2, 890), (6, 1, 89)])
        _, page = self.page("/cart")
        self.assertIn("Dein Warenkorb ist leer.", page)

    def test_quantity_is_capped_and_lines_can_be_removed(self):
        for _ in range(2):
            self.client.post("/cart", data={"product": "3", "quantity": "50"})
        self.assertEqual(self.rows("SELECT quantity FROM carts"), [(9,)])
        self.client.post("/cart", data={"product": "3", "action": "remove"})
        self.assertEqual(self.rows("SELECT COUNT(*) FROM carts"), [(0,)])

    def test_unknown_product_and_empty_cart(self):
        self.client.post("/cart", data={"product": "42"})
        self.assertEqual(self.rows("SELECT COUNT(*) FROM carts"), [(0,)])
        answer = self.client.post("/order")
        self.assertEqual(answer.status_code, 303)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM orders"), [(0,)])

    def test_a_foreign_cookie_is_ignored(self):
        self.client.set_cookie("shop_cart", "../../etc")
        _, page = self.page("/cart")
        self.assertIn("Dein Warenkorb ist leer.", page)

    def test_status_reports_the_local_backends(self):
        answer = self.client.get("/status")
        self.assertEqual(answer.status_code, 200)
        body = answer.get_json()
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["version"], "1.0.0")
        self.assertEqual(body["release"], "1.0")
        self.assertEqual(body["zone"], "us-east-1a")
        self.assertEqual({name: part["kind"] for name, part in body["backends"].items()},
                         {"database": "sqlite", "carts": "database", "images": "local"})

    def test_healthz_headers_images_and_api(self):
        answer = self.client.get("/healthz")
        self.assertEqual(answer.get_data(as_text=True), "ok\n")
        self.assertEqual(answer.headers["X-Shop-Instance"], "i-0123456789")
        self.assertEqual(answer.headers["X-Shop-Zone"], "us-east-1a")
        self.assertEqual(answer.headers["X-Shop-Version"], "1.0.0")
        answer = self.client.get("/images/aare.svg")
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.mimetype, "image/svg+xml")
        answer.close()
        products = self.client.get("/api/products").get_json()
        self.assertEqual(len(products), 8)
        self.assertEqual(products[0], {"id": 1, "name": "Stadtvelo Aare", "price": 890})

    def test_every_product_has_its_image(self):
        folder = pathlib.Path(shop.__file__).parent / "static" / "images"
        for lang in ("de", "en"):
            for _, _, _, _, image in shop.TEXT[lang]["seed"]:
                self.assertTrue((folder / image).is_file(), image)

    def test_a_second_start_keeps_the_orders(self):
        self.client.post("/cart", data={"product": "8"})
        self.client.post("/order")
        again = shop.create_app({"SHOP_DATA_DIR": self.folder.name}, place=PLACE).test_client()
        self.assertEqual(again.get("/api/products").get_json()[7]["price"], 149)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM orders"), [(1,)])
        self.assertEqual(self.rows("SELECT COUNT(*) FROM products"), [(8,)])


class Release(Base):
    env = {"SHOP_RELEASE": "1.1", "WORK_MS": "abc"}

    def test_version_1_1_shows_the_campaign(self):
        answer, page = self.page("/")
        self.assertEqual(answer.status_code, 200)
        self.assertIn("Frühlingsaktion", page)
        self.assertIn("Version 1.1.0", page)
        self.assertEqual(answer.headers["X-Shop-Version"], "1.1.0")
        self.assertEqual(self.client.get("/status").get_json()["release"], "1.1")

    def test_an_unknown_release_stays_at_1_0(self):
        app = shop.create_app({"SHOP_DATA_DIR": self.folder.name, "SHOP_RELEASE": "2.0"}, place=PLACE)
        self.assertEqual(app.test_client().get("/status").get_json()["version"], "1.0.0")


class English(Base):
    env = {"SHOP_LANG": "en"}

    def test_english_texts_and_prices(self):
        _, page = self.page("/")
        for text in ("City bike Aare", "CHF 1,690.00", "Products", "Data: sqlite · Carts: database · Images: local"):
            self.assertIn(text, page)
        _, page = self.page("/product/1")
        self.assertIn("Add to cart", page)


class CacheAndBucket(Base):
    env = {"SHOP_CACHE_URL": "rediss://cache.example:6379", "SHOP_BUCKET": "coe-abc-shop-123456789012"}

    def setUp(self):
        self.cache = FakeCache()
        self.fakes = {"cache": self.cache, "s3": FakeS3()}
        super().setUp()

    def test_the_cart_lives_in_the_cache(self):
        self.client.post("/cart", data={"product": "5", "quantity": "2"})
        self.client.post("/cart", data={"product": "5", "quantity": "9"})
        (key, values), = self.cache.hashes.items()
        self.assertTrue(key.startswith("cart:"))
        self.assertEqual(values, {"5": "9"})
        self.assertEqual(self.cache.expiry[key], 24 * 3600)
        self.assertEqual(self.rows("SELECT COUNT(*) FROM carts"), [(0,)])
        _, page = self.page("/cart")
        self.assertIn("Lastenvelo Matte", page)
        self.client.post("/order")
        self.assertEqual(self.cache.hashes, {})
        self.assertEqual(self.rows("SELECT items, total FROM orders"), [(9, 31410)])

    def test_images_come_from_s3(self):
        answer = self.client.get("/images/aare.svg")
        self.assertEqual(answer.status_code, 302)
        self.assertEqual(answer.headers["Location"],
                         "https://coe-abc-shop-123456789012.s3.amazonaws.com/images/aare.svg?expires=300")

    def test_status_names_cache_and_s3(self):
        body = self.client.get("/status").get_json()
        self.assertEqual(body["backends"]["carts"], {"kind": "cache", "ok": True})
        self.assertEqual(body["backends"]["images"], {"kind": "s3", "ok": True})
        _, page = self.page("/")
        self.assertIn("Warenkörbe: cache · Bilder: s3", page)


class Replica(Base):
    def test_product_pages_read_from_the_replica(self):
        primary = shop.Database({}, pathlib.Path(self.folder.name), None, "de")
        reader = Recorder(primary)
        client = shop.create_app({"SHOP_DATA_DIR": self.folder.name}, place=PLACE, fakes={"reader": reader}).test_client()
        client.get("/")
        client.get("/product/4")
        client.post("/cart", data={"product": "4"})
        client.post("/order")
        self.assertTrue(all("FROM products" in sql for sql in reader.statements))
        self.assertEqual(len(reader.statements), 3)
        self.assertEqual(self.rows("SELECT total FROM orders"), [(2990,)])
        body = client.get("/status").get_json()
        self.assertEqual(body["backends"]["replica"], {"kind": "postgresql", "ok": True, "tls": "verified"})
        self.assertIn("sqlite + replica", client.get("/").get_data(as_text=True))


class Saturday(unittest.TestCase):
    def test_the_profile_of_the_saturday(self):
        self.assertEqual(load.share(8.0), 0.1)
        self.assertEqual(load.share(9.5), 0.1)
        self.assertEqual(load.share(10.0), 0.5)
        self.assertAlmostEqual(load.share(11.0), 0.75)
        self.assertEqual(load.share(13.0), 1.0)
        self.assertAlmostEqual(load.share(15.5), 0.6)
        self.assertEqual(load.share(17.0), 0.2)

    def test_clock_and_quantile(self):
        self.assertEqual(load.clock(10.5), "10:30")
        self.assertEqual(load.clock(9.0), "09:00")
        self.assertEqual(load.quantile([0.1, 0.2, 0.3, 0.4], 0.5), 300.0)
        self.assertEqual(load.quantile([], 0.95), 0.0)


if __name__ == "__main__":
    unittest.main()
