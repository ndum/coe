"""Tests of the member portal, run them in apps/portal with python -m unittest"""
import io
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import portal  # noqa: E402

PLACE = {"instance": "i-0123456789", "zone": "us-east-1a", "region": "us-east-1"}


class FakeS3:
    """Keeps objects in a dict and answers the few calls the portal makes"""

    def __init__(self):
        self.objects = {}

    def upload_fileobj(self, stream, bucket, key):
        self.objects[key] = stream.read()

    def get_paginator(self, name):
        objects = self.objects

        class Pages:
            def paginate(self, Bucket, Prefix):
                return [{"Contents": [{"Key": key, "Size": len(value)} for key, value in sorted(objects.items())
                                      if key.startswith(Prefix)]}]
        return Pages()

    def generate_presigned_url(self, method, Params, ExpiresIn):
        return f"https://{Params['Bucket']}.s3.amazonaws.com/{Params['Key']}?expires={ExpiresIn}"

    def head_bucket(self, Bucket):
        return {}


class FakeDynamo:
    def __init__(self):
        self.items = []

    def put_item(self, TableName, Item):
        self.items.append(Item)

    def query(self, **request):
        day = request["ExpressionAttributeValues"][":d"]["S"]
        found = sorted((item for item in self.items if item["day"]["S"] == day), key=lambda item: item["at"]["S"], reverse=True)
        return {"Items": found[:request["Limit"]]}

    def describe_table(self, TableName):
        return {"Table": {"TableName": TableName}}


class LocalPortal(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        app = portal.create_app({"PORTAL_DATA_DIR": self.folder.name, "PORTAL_OWNER": "abc"}, place=PLACE)
        self.client = app.test_client()

    def test_home_shows_first_announcement_and_footer(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Generalversammlung 2027", page)
        self.assertIn("i-0123456789", page)
        self.assertIn("Code abc", page)

    def test_announcement_is_published(self):
        self.client.post("/", data={"title": "Wartung", "body": "Am Samstag ab 7 Uhr"})
        self.assertIn("Am Samstag ab 7 Uhr", self.client.get("/").get_data(as_text=True))

    def test_members_are_seeded_once_and_names_stay_unique(self):
        self.assertIn("Praxis Rosenweg", self.client.get("/members").get_data(as_text=True))
        answer = self.client.post("/members", data={"name": "Praxis Rosenweg", "sector": "Hausarztpraxis"})
        self.assertIn("gibt es schon", answer.get_data(as_text=True))
        self.client.post("/members", data={"name": "Bäckerei Lorraine", "sector": "Bäckerei"})
        page = self.client.get("/members").get_data(as_text=True)
        self.assertEqual(page.count("Praxis Rosenweg"), 1)
        self.assertIn("Bäckerei Lorraine", page)

    def test_upload_and_download(self):
        self.client.post("/files", data={"file": (io.BytesIO(b"x" * 1500), "Jahresbericht 2026.pdf")},
                         content_type="multipart/form-data")
        page = self.client.get("/files").get_data(as_text=True)
        self.assertIn("Jahresbericht_2026.pdf", page)
        self.assertIn("1’500 B", page)
        with self.client.get("/files/Jahresbericht_2026.pdf") as download:
            self.assertEqual(download.data, b"x" * 1500)

    def test_status_reports_local_backends(self):
        answer = self.client.get("/status")
        self.assertEqual(answer.status_code, 200)
        body = answer.get_json()
        self.assertEqual(body["owner"], "abc")
        self.assertEqual(body["instance"], "i-0123456789")
        self.assertEqual({name: part["kind"] for name, part in body["backends"].items()},
                         {"database": "sqlite", "files": "local", "events": "off"})

    def test_healthz_and_instance_header(self):
        answer = self.client.get("/healthz")
        self.assertEqual(answer.data, b"ok\n")
        self.assertEqual(answer.headers["X-Portal-Instance"], "i-0123456789")

    def test_work_is_capped(self):
        self.assertEqual(self.client.get("/work?ms=5").get_json()["ms"], 5)
        self.assertEqual(self.client.get("/work?ms=-3").get_json()["ms"], 0)
        self.assertEqual(self.client.get("/work?ms=99999").get_json()["ms"], 1000)

    def test_second_start_keeps_the_data(self):
        self.client.post("/", data={"title": "Bleibt", "body": "auch nach dem Neustart"})
        again = portal.create_app({"PORTAL_DATA_DIR": self.folder.name}, place=PLACE).test_client()
        page = again.get("/").get_data(as_text=True)
        self.assertIn("auch nach dem Neustart", page)
        self.assertEqual(page.count("Generalversammlung 2027"), 1)


class EnglishPortal(unittest.TestCase):
    def test_english_texts(self):
        with tempfile.TemporaryDirectory() as folder:
            client = portal.create_app({"PORTAL_DATA_DIR": folder, "PORTAL_LANG": "en"}, place=PLACE).test_client()
            self.assertIn("General assembly 2027", client.get("/").get_data(as_text=True))
            self.assertIn("Medical practice", client.get("/members").get_data(as_text=True))


    def test_late_setup_keeps_the_language(self):
        # A database that is not ready at start is set up by the first page, still in English
        with tempfile.TemporaryDirectory() as folder:
            db = portal.Database({"PORTAL_LANG": "en"}, pathlib.Path(folder), portal.Aws("us-east-1"))
            rows, _ = db.run("SELECT sector FROM members WHERE name = ?", ("Praxis Rosenweg",))
            self.assertEqual(rows[0]["sector"], "Medical practice")


class AwsPortal(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.s3, self.dynamo = FakeS3(), FakeDynamo()
        env = {"PORTAL_DATA_DIR": self.folder.name, "PORTAL_BUCKET": "coe-abc-uploads", "PORTAL_EVENTS_TABLE": "coe-abc-events"}
        app = portal.create_app(env, place=PLACE, fakes={"s3": self.s3, "dynamodb": self.dynamo})
        self.client = app.test_client()

    def test_upload_goes_to_s3_and_becomes_an_event(self):
        self.client.post("/files", data={"file": (io.BytesIO(b"pdf"), "beleg.pdf")}, content_type="multipart/form-data")
        self.assertEqual(self.s3.objects, {"uploads/beleg.pdf": b"pdf"})
        self.assertEqual(self.dynamo.items[0]["type"]["S"], "upload")
        self.assertEqual(self.dynamo.items[0]["source"]["S"], "i-0123456789")
        download = self.client.get("/files/beleg.pdf")
        self.assertEqual(download.status_code, 302)
        self.assertIn("coe-abc-uploads.s3.amazonaws.com/uploads/beleg.pdf", download.headers["Location"])

    def test_events_appear_on_the_home_page(self):
        self.client.post("/members", data={"name": "Kita Sonnenhof", "sector": "Kindertagesstätte"})
        self.assertIn("Kita Sonnenhof", self.client.get("/").get_data(as_text=True))

    def test_status_names_the_aws_backends(self):
        body = self.client.get("/status").get_json()
        self.assertEqual(body["backends"]["files"]["kind"], "s3")
        self.assertEqual(body["backends"]["events"]["kind"], "dynamodb")
        self.assertEqual(body["status"], "ok")

    def test_missing_database_makes_the_status_degraded(self):
        # Port 1 on the own machine refuses the connection at once
        env = {"PORTAL_DATA_DIR": self.folder.name, "PORTAL_DB_HOST": "127.0.0.1", "PORTAL_DB_PORT": "1", "PORTAL_DB_PASSWORD": "x"}
        client = portal.create_app(env, place=PLACE).test_client()
        answer = client.get("/status")
        self.assertEqual(answer.status_code, 503)
        self.assertFalse(answer.get_json()["backends"]["database"]["ok"])


if __name__ == "__main__":
    unittest.main()
