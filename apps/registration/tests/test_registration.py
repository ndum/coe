"""Tests of the registration portal with the stand-ins of memory.py in place of AWS"""
import base64
import datetime
import hashlib
import json
import pathlib
import sys
import threading
import unittest

SRC = pathlib.Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

import common  # noqa: E402
import confirm  # noqa: E402
import memory  # noqa: E402
import report  # noqa: E402
import stats  # noqa: E402
import web  # noqa: E402
from botocore.exceptions import ClientError  # noqa: E402

FAMILY = "0123456789abcdef"
TOKEN = "a" * 32
SMALL = {
    "season": {"de": "Ferienpass Test", "en": "Holiday pass test"}, "year": 2027, "end": "2027-07-23",
    "offers": [
        {"id": "klein", "title": {"de": "Kleiner Kurs", "en": "Small course"}, "date": "2027-07-05", "start": "09:00",
         "end": "12:00", "place": "Schulhaus", "min_age": 6, "max_age": 12, "capacity": 2},
        {"id": "offen", "title": {"de": "Offener Kurs", "en": "Open course"}, "date": "2027-07-06", "start": "13:30",
         "end": "16:00", "place": "Turnhalle", "min_age": 8, "max_age": None, "capacity": 20},
        {"id": "zehn", "title": {"de": "Zehn Plätze", "en": "Ten places"}, "date": "2027-07-07", "start": "08:30",
         "end": "11:30", "place": "Hof", "min_age": 4, "max_age": 17, "capacity": 10},
    ],
}


class Context:
    function_version = "7"


class Recording(memory.MemoryDynamo):
    """Keeps every transaction, so a test can look at its expressions"""

    def __init__(self):
        super().__init__()
        self.transactions = []

    def transact_write_items(self, TransactItems, **unused):
        self.transactions.append(TransactItems)
        return super().transact_write_items(TransactItems=TransactItems)


def build(catalogue=SMALL, **env):
    s3 = memory.MemoryS3()
    s3.put_object(Bucket="bucket", Key="offers.json", Body=json.dumps(catalogue))
    for path in (SRC / "site").iterdir():
        s3.put_object(Bucket="bucket", Key=f"site/{path.name}", Body=path.read_bytes())
    dynamo, sqs = Recording(), memory.MemorySqs()
    clients = {"s3": s3, "dynamodb": dynamo, "sqs": sqs, "sns": memory.MemorySns(),
               "secretsmanager": memory.MemorySecrets({"team": json.dumps({"password": "aus-dem-secret"})}),
               "stepfunctions": memory.MemoryMachine(dynamo, "table", sqs, "queue", seconds=120)}
    settings = {"REGISTRATION_TABLE": "table", "REGISTRATION_BUCKET": "bucket", "REGISTRATION_QUEUE_URL": "queue",
                "REGISTRATION_TOPIC_ARN": "topic", "REGISTRATION_TEAM_PASSWORD": "geheim"}
    settings.update(env)
    return common.Parts(env={key: value for key, value in settings.items() if value is not None}, clients=clients)


def event(method, path, body=None, headers=None, encoded=False):
    if isinstance(body, (dict, list)):
        body = json.dumps(body)
    if encoded and body is not None:
        body = base64.b64encode(body.encode()).decode()
    return {"version": "2.0", "rawPath": path, "headers": headers or {}, "body": body, "isBase64Encoded": encoded,
            "requestContext": {"http": {"method": method}, "domainName": "api.example.com"}}


def call(parts, method, path, body=None, headers=None, encoded=False):
    web.PARTS = parts
    response = web.handler(event(method, path, body, headers, encoded), Context())
    kind = response["headers"]["Content-Type"]
    data = json.loads(response["body"]) if kind.startswith("application/json") else response["body"]
    return response["statusCode"], data, response["headers"]


def request(family=FAMILY, token=TOKEN, children=None, email="eltern@example.com", **extra):
    body = {"family": family, "token": token, "email": email, "lang": "de",
            "children": children if children is not None else [
                {"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein"]}]}
    body.update(extra)
    return body


def bearer(token=TOKEN):
    return {"authorization": "Bearer " + token}


def login(password="geheim", user="team"):
    return {"authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}


def deliver(parts):
    """Hands every message of the queue to confirm, as the event source mapping does"""
    records = [{"messageId": message["MessageId"], "body": message["Body"]} for message in parts.queue.messages]
    parts.queue.messages.clear()
    confirm.PARTS = parts
    return confirm.handler({"Records": records}, Context())


def taken(parts, offer):
    item = parts.store.get(f"offer#{offer}", "count")
    return item["taken"] if item else 0


class CatalogueTest(unittest.TestCase):
    def test_the_courses_of_the_ferienpass(self):
        catalogue = common.parse_catalogue((SRC / "offers.json").read_bytes())
        self.assertEqual(len(catalogue["offers"]), 40)
        self.assertTrue(all(8 <= offer["capacity"] <= 20 for offer in catalogue["offers"]))
        self.assertTrue(all(offer["date"].startswith("2027-07") for offer in catalogue["offers"]))
        self.assertGreater(sum(1 for offer in catalogue["offers"] if offer["max_age"] is None), 0)
        self.assertEqual(catalogue["end"], "2027-07-23")
        self.assertEqual(datetime.datetime.fromtimestamp(catalogue["expires"], datetime.timezone.utc).date(),
                         datetime.date(2027, 8, 22))

    def test_a_broken_catalogue_is_refused(self):
        double = dict(SMALL, offers=SMALL["offers"] + [SMALL["offers"][0]])
        with self.assertRaises(ValueError):
            common.parse_catalogue(json.dumps(double).encode())
        ages = dict(SMALL, offers=[dict(SMALL["offers"][0], min_age=10, max_age=8)])
        with self.assertRaises(ValueError):
            common.parse_catalogue(json.dumps(ages).encode())
        places = dict(SMALL, offers=[dict(SMALL["offers"][0], capacity=0)])
        with self.assertRaises(ValueError):
            common.parse_catalogue(json.dumps(places).encode())


class RegistrationTest(unittest.TestCase):
    def setUp(self):
        self.parts = build()

    def test_a_course_fills_up_and_is_then_fully_booked(self):
        results = []
        for number in range(3):
            status, data, _ = call(self.parts, "POST", "/api/registrations",
                                   request(family=f"{number:016x}", token=f"{number:032x}"))
            self.assertEqual(status, 200)
            results.append(data["results"][0]["result"])
        self.assertEqual(results, ["registered", "registered", "full"])
        self.assertEqual(taken(self.parts, "klein"), 2)
        self.assertEqual(len(self.parts.store.query("offer#klein", prefix="reg#")), 2)
        day = common.bern_day(common.now())
        self.assertEqual(len(self.parts.store.query(f"day#{day}")), 2)

    def test_the_counter_rises_only_below_the_capacity(self):
        call(self.parts, "POST", "/api/registrations", request())
        update, mine, theirs, entry = self.parts.store.client.transactions[-1]
        self.assertEqual(update["Update"]["ConditionExpression"], "attribute_not_exists(#t) OR #t < :cap")
        self.assertEqual(update["Update"]["ExpressionAttributeValues"][":cap"], {"N": "2"})
        self.assertEqual(update["Update"]["UpdateExpression"], "SET #t = if_not_exists(#t, :zero) + :one, #e = if_not_exists(#e, :e)")
        self.assertEqual(mine["Put"]["ConditionExpression"], "attribute_not_exists(#p) OR #s = :c")
        self.assertEqual(theirs["Put"]["ConditionExpression"], "attribute_not_exists(#p)")
        self.assertNotIn("ConditionExpression", entry["Put"])
        for item in (mine["Put"]["Item"], theirs["Put"]["Item"], entry["Put"]["Item"]):
            self.assertEqual(item["expires"], {"N": str(common.expiry("2027-07-23"))})

    def test_many_families_at_once_never_overbook(self):
        self.parts.store.client.conflicts = 6
        results, lock = [], threading.Lock()

        def register(number):
            status, data, _ = call(self.parts, "POST", "/api/registrations", request(
                family=f"{number:016x}", token=f"{number:032x}",
                children=[{"first": "Mia", "last": "Muster", "year": 2017, "offers": ["zehn"]}]))
            with lock:
                results.append(data["results"][0]["result"])
        threads = [threading.Thread(target=register, args=(number,)) for number in range(40)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(results.count("registered"), 10)
        self.assertEqual(results.count("full"), 30)
        self.assertEqual(taken(self.parts, "zehn"), 10)
        self.assertEqual(len(self.parts.store.query("offer#zehn", prefix="reg#")), 10)
        self.assertEqual(self.parts.store.conflicts, 6)

    def test_a_conflict_that_never_ends_is_an_error_of_the_function(self):
        self.parts.store.client.conflicts = 100
        with self.assertRaises(ClientError):
            call(self.parts, "POST", "/api/registrations", request())

    def test_the_same_request_twice_registers_once(self):
        first = call(self.parts, "POST", "/api/registrations", request())
        second = call(self.parts, "POST", "/api/registrations", request())
        self.assertEqual(first[1]["results"], second[1]["results"])
        self.assertEqual(second[1]["results"][0]["result"], "registered")
        self.assertEqual(taken(self.parts, "klein"), 1)
        deliver(self.parts)
        self.assertEqual(len(self.parts.files.keys("outbox/")), 1)

    def test_a_later_request_of_the_family_adds_courses(self):
        call(self.parts, "POST", "/api/registrations", request())
        status, data, _ = call(self.parts, "POST", "/api/registrations", request(children=[
            {"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein", "zehn"]},
            {"first": "Noah", "last": "Muster", "year": 2015, "offers": ["offen"]}]))
        self.assertEqual(status, 200)
        self.assertEqual([item["result"] for item in data["results"]], ["already", "registered", "registered"])
        status, data, _ = call(self.parts, "GET", f"/api/families/{FAMILY}", headers=bearer())
        self.assertEqual(len(data["registrations"]), 3)
        self.assertEqual(len({entry["child"] for entry in data["registrations"]}), 2)

    def test_another_token_cannot_take_over_a_family(self):
        call(self.parts, "POST", "/api/registrations", request())
        status, data, _ = call(self.parts, "POST", "/api/registrations", request(token="b" * 32))
        self.assertEqual((status, data["error"]), (409, "family_taken"))
        family = self.parts.store.get(f"family#{FAMILY}", "family")
        self.assertEqual(family["token"], hashlib.sha256(TOKEN.encode()).hexdigest())
        self.assertNotIn(TOKEN, repr(self.parts.store.client.tables))

    def test_invalid_requests(self):
        cases = [
            (request(family="xyz"), "link"),
            (request(token="short"), "link"),
            (request(email="keine-adresse"), "email"),
            (request(children=[]), "children"),
            (request(children=[{"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein"]}] * 2), "children"),
            (request(children=[{"first": "L3na", "last": "Muster", "year": 2018, "offers": ["klein"]}]), "name"),
            (request(children=[{"first": "<b>", "last": "Muster", "year": 2018, "offers": ["klein"]}]), "name"),
            (request(children=[{"first": "Lena", "last": "Muster", "year": 2024, "offers": ["klein"]}]), "year"),
            (request(children=[{"first": "Lena", "last": "Muster", "year": "alt", "offers": ["klein"]}]), "year"),
            (request(children=[{"first": "Lena", "last": "Muster", "year": 2018, "offers": ["fehlt"]}]), "offers"),
            (request(children=[{"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein", "klein"]}]), "offers"),
            (request(children=[{"first": "Lena", "last": "Muster", "year": 2018,
                                "offers": ["klein", "offen", "zehn", "klein"]}]), "offers"),
            ([1, 2], "json"),
        ]
        for body, code in cases:
            with self.subTest(code=code, body=body):
                status, data, _ = call(self.parts, "POST", "/api/registrations", body)
                self.assertEqual((status, data["error"]), (400, code))
        self.assertEqual(call(self.parts, "POST", "/api/registrations", "{kein json")[0], 400)
        self.assertEqual(call(self.parts, "POST", "/api/registrations", "x" * 20000)[0], 413)
        self.assertEqual(self.parts.store.client.transactions, [])

    def test_names_with_umlauts_apostrophes_and_hyphens(self):
        children = [{"first": "Zoë-Lou", "last": "D'Agostino Müller", "year": 2016, "offers": ["klein"]}]
        status, data, _ = call(self.parts, "POST", "/api/registrations", request(children=children))
        self.assertEqual((status, data["results"][0]["result"]), (200, "registered"))

    def test_an_odd_language_falls_back_to_the_page(self):
        status, _, _ = call(self.parts, "POST", "/api/registrations", request(lang=["en"]))
        self.assertEqual(status, 200)
        message = json.loads(self.parts.queue.messages[-1]["Body"])
        self.assertEqual(message["lang"], "de")

    def test_another_website_cannot_register(self):
        status, data, _ = call(self.parts, "POST", "/api/registrations", request(), {"sec-fetch-site": "cross-site"})
        self.assertEqual((status, data["error"]), (403, "cross_site"))
        self.assertEqual(call(self.parts, "POST", "/api/registrations", request(), {"sec-fetch-site": "same-origin"})[0], 200)

    def test_a_body_in_base64(self):
        status, data, _ = call(self.parts, "POST", "/api/registrations", request(), encoded=True)
        self.assertEqual((status, data["results"][0]["result"]), (200, "registered"))

    def test_the_message_carries_the_link_for_the_mail(self):
        call(self.parts, "POST", "/api/registrations", request())
        message = json.loads(self.parts.queue.messages[-1]["Body"])
        self.assertEqual(message["link"], f"https://api.example.com/f/{FAMILY}#{TOKEN}")
        self.assertEqual((message["kind"], message["email"]), ("registered", "eltern@example.com"))
        self.assertEqual(message["items"][0]["offer"], "klein")

    def test_a_bad_work_setting_means_no_work(self):
        with self.assertLogs("registration", "ERROR"):
            self.assertEqual(build(WORK_MS="viel").work, 0)
        self.assertEqual(build(WORK_MS="250").work, 250)


class FamilyTest(unittest.TestCase):
    def setUp(self):
        self.parts = build()
        call(self.parts, "POST", "/api/registrations", request(children=[
            {"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein", "zehn"]}]))
        self.child = common.child_key("Lena", "Muster", 2018)

    def test_only_the_token_opens_the_page(self):
        self.assertEqual(call(self.parts, "GET", f"/api/families/{FAMILY}")[0], 404)
        self.assertEqual(call(self.parts, "GET", f"/api/families/{FAMILY}", headers=bearer("b" * 32))[0], 404)
        self.assertEqual(call(self.parts, "GET", f"/api/families/{'f' * 16}", headers=bearer())[0], 404)
        status, data, _ = call(self.parts, "GET", f"/api/families/{FAMILY}", headers=bearer())
        self.assertEqual(status, 200)
        self.assertEqual([entry["offer"]["id"] for entry in data["registrations"]], ["klein", "zehn"])
        self.assertEqual(data["registrations"][0]["status"], "registered")

    def test_a_cancellation_frees_the_place_once(self):
        path = f"/api/families/{FAMILY}/registrations/klein/{self.child}"
        self.assertEqual(call(self.parts, "DELETE", path, headers=bearer("b" * 32))[0], 404)
        status, data, _ = call(self.parts, "DELETE", path, headers=bearer())
        self.assertEqual((status, data["result"]), (200, "cancelled"))
        self.assertEqual(taken(self.parts, "klein"), 0)
        self.assertEqual(self.parts.store.query("offer#klein", prefix="reg#"), [])
        self.assertEqual(self.parts.store.get(f"family#{FAMILY}", f"reg#klein#{self.child}")["status"], "cancelled")
        status, data, _ = call(self.parts, "DELETE", path, headers=bearer())
        self.assertEqual((status, data["result"]), (409, "not_registered"))
        self.assertEqual(taken(self.parts, "klein"), 0)
        message = json.loads(self.parts.queue.messages[-1]["Body"])
        self.assertEqual((message["kind"], message["items"][0]["result"]), ("cancelled", "cancelled"))
        kinds = [entry["kind"] for entry in self.parts.store.query(f"day#{common.bern_day(common.now())}")]
        self.assertEqual(sorted(kinds), ["cancelled", "registered", "registered"])

    def test_after_a_cancellation_the_child_can_register_again(self):
        call(self.parts, "DELETE", f"/api/families/{FAMILY}/registrations/klein/{self.child}", headers=bearer())
        status, data, _ = call(self.parts, "POST", "/api/registrations", request(children=[
            {"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein"]}], email="neu@example.com"))
        self.assertEqual(data["results"][0]["result"], "registered")
        self.assertEqual(taken(self.parts, "klein"), 1)

    def test_a_cancellation_of_another_family_is_not_found(self):
        call(self.parts, "POST", "/api/registrations", request(family="1" * 16, token="1" * 32))
        path = f"/api/families/{'1' * 16}/registrations/klein/{self.child}"
        self.assertEqual(call(self.parts, "DELETE", path, headers=bearer())[0], 404)
        self.assertEqual(taken(self.parts, "klein"), 2)


class TeamTest(unittest.TestCase):
    def setUp(self):
        self.parts = build()
        call(self.parts, "POST", "/api/registrations", request(email="=1+1@example.com"))

    def test_the_team_signs_in(self):
        status, _, headers = call(self.parts, "GET", "/team")
        self.assertEqual(status, 401)
        self.assertTrue(headers["WWW-Authenticate"].startswith("Basic realm="))
        self.assertEqual(call(self.parts, "GET", "/team", headers=login("falsch"))[0], 401)
        self.assertEqual(call(self.parts, "GET", "/team", headers=login("geheim", "admin"))[0], 401)
        self.assertEqual(call(self.parts, "GET", "/team", headers={"authorization": "Basic %%%"})[0], 401)
        status, html, headers = call(self.parts, "GET", "/team", headers=login())
        self.assertEqual(status, 200)
        self.assertIn("team.js", html)
        self.assertEqual(call(self.parts, "GET", "/team/api/overview")[0], 401)

    def test_the_overview_and_the_list_of_a_course(self):
        status, data, _ = call(self.parts, "GET", "/team/api/overview", headers=login())
        self.assertEqual(status, 200)
        self.assertEqual(data["totals"], {"capacity": 32, "taken": 1, "held": 0, "waiting": 0, "full": 0})
        self.assertEqual(data["stats"], {"hours": [], "offers": {}, "years": []})
        self.assertEqual(data["reports"], [])
        status, data, _ = call(self.parts, "GET", "/team/api/offers/klein", headers=login())
        self.assertEqual(data["registrations"][0]["first"], "Lena")
        self.assertEqual(data["registrations"][0]["email"], "=1+1@example.com")
        self.assertEqual(call(self.parts, "GET", "/team/api/offers/fehlt", headers=login())[0], 404)

    def test_the_reports_of_the_team(self):
        path = f"/team/reports/{common.bern_day(common.now())}/registrations.csv"
        self.assertEqual(call(self.parts, "GET", path, headers=login())[0], 404)
        report.PARTS = self.parts
        report.handler({}, Context())
        status, text, headers = call(self.parts, "GET", path, headers=login())
        self.assertEqual(status, 200)
        self.assertTrue(headers["Content-Type"].startswith("text/csv"))
        self.assertIn("attachment", headers["Content-Disposition"])
        self.assertIn("'=1+1@example.com", text)
        status, data, _ = call(self.parts, "GET", "/team/api/overview", headers=login())
        self.assertEqual(data["reports"][0]["files"], ["occupancy.csv", "registrations.csv"])

    def test_the_password_from_secrets_manager(self):
        parts = build(REGISTRATION_TEAM_PASSWORD=None, REGISTRATION_TEAM_SECRET="team")
        secrets = parts.clients["secretsmanager"]
        self.assertEqual(call(parts, "GET", "/team", headers=login("aus-dem-secret"))[0], 200)
        secrets.values["team"] = "neu"
        # A new password counts only after a minute, so a guess cannot make the function read the secret each time
        self.assertEqual(call(parts, "GET", "/team", headers=login("neu"))[0], 401)
        self.assertEqual(secrets.reads, 1)
        parts.team.read_at -= 61
        self.assertEqual(call(parts, "GET", "/team", headers=login("neu"))[0], 200)
        self.assertEqual(secrets.reads, 2)

    def test_without_a_password_the_team_stays_out(self):
        parts = build(REGISTRATION_TEAM_PASSWORD=None)
        self.assertEqual(call(parts, "GET", "/team", headers=login(""))[0], 401)
        status, data, _ = call(parts, "GET", "/status")
        self.assertEqual((status, data["problems"]), (503, ["secret"]))


class ReleaseTest(unittest.TestCase):
    def test_version_one_point_one_checks_the_age(self):
        parts = build(REGISTRATION_RELEASE="1.1")
        status, data, headers = call(parts, "POST", "/api/registrations", request(children=[
            {"first": "Mia", "last": "Muster", "year": 2023, "offers": ["klein"]},
            {"first": "Noah", "last": "Muster", "year": 2012, "offers": ["klein"]}]))
        self.assertEqual([item["result"] for item in data["results"]], ["too_young", "too_old"])
        self.assertEqual(taken(parts, "klein"), 0)
        self.assertEqual((headers["X-Registration-Version"], headers["X-Registration-Function"]), ("1.1.0", "7"))

    def test_version_one_point_one_fails_for_a_course_without_upper_limit(self):
        parts = build(REGISTRATION_RELEASE="1.1")
        with self.assertRaises(TypeError):
            call(parts, "POST", "/api/registrations", request(children=[
                {"first": "Noah", "last": "Muster", "year": 2015, "offers": ["offen"]}]))
        self.assertEqual(parts.queue.messages, [])

    def test_version_one_point_zero_leaves_the_age_to_the_page(self):
        parts = build()
        status, data, headers = call(parts, "POST", "/api/registrations", request(children=[
            {"first": "Mia", "last": "Muster", "year": 2023, "offers": ["klein", "offen"]}]))
        self.assertEqual([item["result"] for item in data["results"]], ["registered", "registered"])
        self.assertEqual(headers["X-Registration-Version"], "1.0.0")


class ConfirmTest(unittest.TestCase):
    def setUp(self):
        self.parts = build()

    def test_the_confirmation_lands_in_the_outbox(self):
        call(self.parts, "POST", "/api/registrations", request(children=[
            {"first": "Lena", "last": "Muster", "year": 2018, "offers": ["klein", "zehn"]}]))
        call(self.parts, "POST", "/api/registrations", request(family="1" * 16, token="1" * 32))
        call(self.parts, "POST", "/api/registrations", request(family="2" * 16, token="2" * 32))
        self.assertEqual(deliver(self.parts), {"batchItemFailures": []})
        key = self.parts.files.keys(f"outbox/{FAMILY}/")[0]
        text = self.parts.files.read(key).decode("utf-8")
        self.assertIn("To: <eltern@example.com>", text)
        self.assertIn("Subject: Ferienpass Hinterbüel: Ihre Anmeldung", text)
        self.assertIn("- Lena Muster: Kleiner Kurs, Montag, 5. Juli 2027, 9.00–12.00 Uhr, Schulhaus: angemeldet", text)
        self.assertIn(f"https://api.example.com/f/{FAMILY}#{TOKEN}", text)
        late = self.parts.files.read(self.parts.files.keys(f"outbox/{'2' * 16}/")[0]).decode("utf-8")
        self.assertIn("Kleiner Kurs, Montag, 5. Juli 2027, 9.00–12.00 Uhr, Schulhaus: ausgebucht", late)
        status, data, _ = call(self.parts, "GET", f"/api/families/{FAMILY}", headers=bearer())
        self.assertTrue(all(entry["confirmed"] for entry in data["registrations"]))

    def test_a_message_twice_writes_one_file(self):
        call(self.parts, "POST", "/api/registrations", request())
        message = self.parts.queue.messages[0]
        self.parts.queue.messages.append(dict(message, MessageId="again"))
        self.assertEqual(deliver(self.parts), {"batchItemFailures": []})
        self.assertEqual(len(self.parts.files.keys("outbox/")), 1)

    def test_a_broken_message_returns_alone(self):
        call(self.parts, "POST", "/api/registrations", request())
        self.parts.queue.messages.append({"MessageId": "broken", "Body": "{}"})
        with self.assertLogs("registration", "ERROR"):
            self.assertEqual(deliver(self.parts), {"batchItemFailures": [{"itemIdentifier": "broken"}]})
        self.assertEqual(len(self.parts.files.keys("outbox/")), 1)

    def test_a_cancellation_in_english(self):
        call(self.parts, "POST", "/api/registrations", request(lang="en"))
        child = common.child_key("Lena", "Muster", 2018)
        call(self.parts, "DELETE", f"/api/families/{FAMILY}/registrations/klein/{child}", headers=bearer())
        deliver(self.parts)
        texts = [self.parts.files.read(key).decode("utf-8") for key in self.parts.files.keys("outbox/")]
        cancelled = [text for text in texts if "your cancellation" in text][0]
        self.assertIn("Lena Muster: Small course, Monday, July 5, 2027, 9:00–12:00, Schulhaus: cancelled", cancelled)
        entry = self.parts.store.get(f"family#{FAMILY}", f"reg#klein#{child}")
        self.assertTrue(entry["cancel_confirmed"])


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.parts = build()
        report.PARTS = self.parts

    def entry(self, moment, kind="registered", first="Lena"):
        stamp = common.stamp(moment)
        item = {"pk": {"S": f"day#{common.bern_day(moment)}"}, "sk": {"S": f"{stamp}#{FAMILY}#klein#abc#{kind}"},
                "kind": {"S": kind}, "offer": {"S": "klein"}, "family": {"S": FAMILY}, "child": {"S": "abc"},
                "email": {"S": "eltern@example.com"}, "at": {"S": stamp}, "first": {"S": first},
                "last": {"S": "Muster"}, "year": {"N": "2018"}, "expires": {"N": "1"}}
        self.parts.store.client.put_item(TableName="table", Item=item)

    def test_the_report_takes_the_24_hours_before(self):
        run = datetime.datetime(2027, 5, 18, 4, 0, tzinfo=datetime.timezone.utc)
        self.entry(run - datetime.timedelta(hours=25), first="Alt")
        self.entry(run - datetime.timedelta(hours=7), first="Abends")
        self.entry(run - datetime.timedelta(hours=2), first="Nachts")
        self.entry(run - datetime.timedelta(hours=1), kind="cancelled", first="Nachts")
        result = report.handler({"at": common.stamp(run)}, Context())
        self.assertEqual(result["day"], "2027-05-18")
        self.assertEqual((result["registered"], result["cancelled"]), (2, 1))
        text = self.parts.files.read("reports/2027-05-18/registrations.csv").decode("utf-8")
        self.assertTrue(text.startswith("﻿Zeit;Art;Kurs;Titel;Datum;Vorname;Name;Jahrgang;E-Mail;Familie\r\n"))
        self.assertNotIn("Alt", text)
        self.assertIn("2027-05-17 23:00:00;Anmeldung;klein;Kleiner Kurs;2027-07-05;Abends;Muster;2018", text)
        self.assertIn("Abmeldung", text)
        occupancy = self.parts.files.read("reports/2027-05-18/occupancy.csv").decode("utf-8")
        self.assertTrue(occupancy.startswith("﻿Kurs;Titel;Datum;Zeit;Ort;Plätze;Belegt;Angeboten;Frei;Warteliste\r\n"))
        self.assertIn("klein;Kleiner Kurs;2027-07-05;9.00–12.00 Uhr;Schulhaus;2;0;0;2;0", occupancy)

    def test_the_mail_holds_numbers_only(self):
        call(self.parts, "POST", "/api/registrations", request())
        report.handler({}, Context())
        message = self.parts.topic.published[-1]
        self.assertIn("Neue Anmeldungen: 1", message["message"])
        self.assertNotIn("Warteliste", message["message"])
        self.assertIn("Belegte Plätze: 1 von 32", message["message"])
        self.assertNotIn("Lena", message["message"])
        self.assertNotIn("example.com", message["message"])
        self.assertLess(len(message["subject"]), 100)

    def test_a_second_run_on_the_same_day_overwrites(self):
        report.handler({}, Context())
        report.handler({}, Context())
        self.assertEqual(len(self.parts.files.keys("reports/")), 2)


def family_of(number):
    return str(number) * 16, str(number) * 32


def register_child(parts, number, first, offers=("klein",), year=2018):
    family, token = family_of(number)
    status, data, _ = call(parts, "POST", "/api/registrations", request(
        family=family, token=token, email=f"familie{number}@example.com",
        children=[{"first": first, "last": "Muster", "year": year, "offers": list(offers)}]))
    return data["results"][0]["result"]


def page_of(parts, number):
    family, token = family_of(number)
    return call(parts, "GET", f"/api/families/{family}", headers=bearer(token))[1]


def counter(parts, offer="klein"):
    item = parts.store.get(f"offer#{offer}", "count") or {}
    return {name: item.get(name, 0) for name in ("taken", "waiting", "held")}


class WaitlistTest(unittest.TestCase):
    """Course klein has two places, families 1 and 2 take them, 3 and 4 wait in this order"""

    def setUp(self):
        self.parts = build(REGISTRATION_STATE_MACHINE="memory")
        self.machine = self.parts.clients["stepfunctions"]
        self.assertEqual(register_child(self.parts, 1, "Anna"), "registered")
        self.assertEqual(register_child(self.parts, 2, "Ben"), "registered")
        self.assertEqual(register_child(self.parts, 3, "Clara"), "waiting")
        self.assertEqual(register_child(self.parts, 4, "Dario"), "waiting")
        deliver(self.parts)

    def cancel(self, number, first):
        family, token = family_of(number)
        child = common.child_key(first, "Muster", 2018)
        return call(self.parts, "DELETE", f"/api/families/{family}/registrations/klein/{child}", headers=bearer(token))

    def answer(self, number, first, word):
        family, token = family_of(number)
        child = common.child_key(first, "Muster", 2018)
        return call(self.parts, "POST", f"/api/families/{family}/waiting/klein/{child}", {"answer": word},
                    headers=bearer(token))

    def outbox(self, number, kind):
        family, _ = family_of(number)
        keys = [key for key in self.parts.files.keys(f"outbox/{family}/") if key.split("/")[-1].startswith(kind)]
        return [self.parts.files.read(key).decode("utf-8") for key in keys]

    def test_a_full_course_puts_the_child_on_its_waiting_list(self):
        self.assertEqual(counter(self.parts), {"taken": 2, "waiting": 2, "held": 0})
        self.assertEqual([(entry["status"], entry["position"]) for entry in page_of(self.parts, 3)["waiting"]],
                         [("waiting", 1)])
        self.assertEqual(page_of(self.parts, 4)["waiting"][0]["position"], 2)
        self.assertEqual(page_of(self.parts, 4)["registrations"], [])
        # The same request again changes nothing
        self.assertEqual(register_child(self.parts, 3, "Clara"), "waiting")
        self.assertEqual(counter(self.parts)["waiting"], 2)
        status, data, _ = call(self.parts, "GET", "/api/offers")
        self.assertEqual((data["waitlist"], data["offers"][0]["free"], data["offers"][0]["waiting"]), (True, 0, 2))
        mail = self.outbox(3, "")[0]
        self.assertIn("Clara Muster: Kleiner Kurs, Montag, 5. Juli 2027, 9.00–12.00 Uhr, Schulhaus: auf der Warteliste", mail)
        kinds = [entry["kind"] for entry in self.parts.store.query(f"day#{common.bern_day(common.now())}")]
        self.assertEqual(sorted(kinds), ["registered", "registered", "waiting", "waiting"])

    def test_a_cancellation_offers_the_place_to_the_first_child(self):
        status, data, _ = self.cancel(1, "Anna")
        self.assertEqual((status, data["result"]), (200, "cancelled"))
        self.assertEqual(counter(self.parts), {"taken": 2, "waiting": 1, "held": 1})
        self.assertEqual(self.machine.status("RUNNING"), 1)
        self.assertEqual(page_of(self.parts, 3)["waiting"][0]["status"], "offered")
        self.assertIsNone(page_of(self.parts, 3)["waiting"][0]["deadline"])
        deliver(self.parts)
        entry = page_of(self.parts, 3)["waiting"][0]
        self.assertEqual(entry["status"], "offered")
        self.assertTrue(entry["deadline"].endswith("Z"))
        self.assertNotIn("token", json.dumps(page_of(self.parts, 3)))
        mail = self.outbox(3, "offered")[0]
        self.assertIn("Subject: Ferienpass Hinterbüel: Ein Platz ist frei geworden", mail)
        self.assertIn("Auf der Warteliste ist für Clara Muster ein Platz frei geworden", mail)
        self.assertNotIn(family_of(3)[1], mail)
        # The held place is not free for a new family, it waits like the others
        self.assertEqual(register_child(self.parts, 5, "Eva"), "waiting")
        self.assertEqual(page_of(self.parts, 4)["waiting"][0]["position"], 1)
        # The same cancellation starts no second execution
        started = json.loads(next(iter(self.machine.executions.values()))["input"])
        web.start_waitlist(self.parts, started["offer"], started["cancellation"])
        self.assertEqual(len(self.machine.executions), 1)

    def test_an_accepted_offer_becomes_a_registration(self):
        self.cancel(1, "Anna")
        deliver(self.parts)
        status, data, _ = self.answer(3, "Clara", "accept")
        self.assertEqual((status, data["result"]), (200, "accepted"))
        self.assertEqual(self.machine.status("SUCCEEDED"), 1)
        self.assertEqual(page_of(self.parts, 3)["waiting"][0]["status"], "accepted")
        moved = [message for message in self.parts.queue.messages if json.loads(message["Body"])["kind"] == "moved_up"]
        self.assertEqual(len(moved), 1)
        deliver(self.parts)
        page = page_of(self.parts, 3)
        self.assertEqual(page["waiting"], [])
        self.assertEqual([(entry["offer"]["id"], entry["status"]) for entry in page["registrations"]], [("klein", "registered")])
        self.assertTrue(page["registrations"][0]["confirmed"])
        self.assertEqual(counter(self.parts), {"taken": 2, "waiting": 1, "held": 0})
        self.assertIn("Sie haben den freien Platz angenommen. Clara Muster ist angemeldet", self.outbox(3, "moved_up")[0])
        listed = call(self.parts, "GET", "/team/api/offers/klein", headers=login())[1]
        self.assertEqual(sorted(person["first"] for person in listed["registrations"]), ["Ben", "Clara"])
        self.assertEqual([person["first"] for person in listed["waiting"]], ["Dario"])
        # A message that arrives twice registers once
        self.parts.queue.messages.append(dict(moved[0], MessageId="again"))
        self.assertEqual(deliver(self.parts), {"batchItemFailures": []})
        self.assertEqual(counter(self.parts), {"taken": 2, "waiting": 1, "held": 0})
        self.assertEqual(len(self.outbox(3, "moved_up")), 1)
        self.assertEqual(len(self.parts.store.query("offer#klein", prefix="reg#")), 2)

    def test_a_declined_offer_goes_to_the_next_child(self):
        self.cancel(1, "Anna")
        deliver(self.parts)
        status, data, _ = self.answer(3, "Clara", "decline")
        self.assertEqual((status, data["result"]), (200, "declined"))
        self.assertEqual(page_of(self.parts, 4)["waiting"][0]["status"], "offered")
        deliver(self.parts)
        self.assertEqual(page_of(self.parts, 3)["waiting"], [])
        self.assertIn("Sie haben den freien Platz abgelehnt", self.outbox(3, "declined")[0])
        self.assertTrue(page_of(self.parts, 4)["waiting"][0]["deadline"])
        self.assertEqual(counter(self.parts), {"taken": 2, "waiting": 0, "held": 1})

    def test_an_offer_expires_after_its_deadline(self):
        self.cancel(1, "Anna")
        deliver(self.parts)
        self.assertEqual(self.machine.expire(common.now()), 0)
        self.assertEqual(self.machine.expire(common.now() + datetime.timedelta(minutes=3)), 1)
        deliver(self.parts)
        self.assertIn("Die Frist für den freien Platz ist abgelaufen", self.outbox(3, "expired")[0])
        self.assertIn("Sie können Clara wieder auf die Warteliste setzen", self.outbox(3, "expired")[0])
        self.assertEqual(page_of(self.parts, 3)["waiting"], [])
        self.assertEqual(self.answer(3, "Clara", "accept")[1]["result"], "not_waiting")
        self.assertEqual(page_of(self.parts, 4)["waiting"][0]["status"], "offered")

    def test_an_answer_after_the_deadline_comes_too_late(self):
        self.cancel(1, "Anna")
        deliver(self.parts)
        for token, (name, flow, deadline) in list(self.machine.pending.items()):
            self.machine.pending[token] = (name, flow, deadline - datetime.timedelta(hours=1))
        status, data, _ = self.answer(3, "Clara", "accept")
        self.assertEqual((status, data["result"]), (409, "expired"))
        self.assertEqual(page_of(self.parts, 4)["waiting"][0]["status"], "offered")

    def test_without_a_waiting_child_the_place_goes_back_to_the_course(self):
        call(self.parts, "DELETE", f"/api/families/{family_of(4)[0]}/waiting/klein/{common.child_key('Dario', 'Muster', 2018)}",
             headers=bearer(family_of(4)[1]))
        self.cancel(1, "Anna")
        deliver(self.parts)
        self.answer(3, "Clara", "decline")
        self.assertEqual(self.machine.status("SUCCEEDED"), 1)
        self.assertEqual(counter(self.parts), {"taken": 1, "waiting": 0, "held": 0})
        self.assertEqual(register_child(self.parts, 5, "Eva"), "registered")

    def test_a_child_on_the_list_does_not_register_past_it(self):
        call(self.parts, "DELETE", f"/api/families/{family_of(4)[0]}/waiting/klein/{common.child_key('Dario', 'Muster', 2018)}",
             headers=bearer(family_of(4)[1]))
        self.cancel(1, "Anna")
        deliver(self.parts)
        # Nobody waits any more, so the second cancellation frees its place for everybody
        self.cancel(2, "Ben")
        self.assertEqual(counter(self.parts), {"taken": 1, "waiting": 0, "held": 1})
        self.assertEqual(register_child(self.parts, 3, "Clara"), "waiting")
        self.assertEqual(register_child(self.parts, 5, "Eva"), "registered")

    def test_a_child_leaves_the_waiting_list(self):
        family, token = family_of(4)
        path = f"/api/families/{family}/waiting/klein/{common.child_key('Dario', 'Muster', 2018)}"
        self.assertEqual(call(self.parts, "DELETE", path, headers=bearer("b" * 32))[0], 404)
        status, data, _ = call(self.parts, "DELETE", path, headers=bearer(token))
        self.assertEqual((status, data["result"]), (200, "left"))
        self.assertEqual(counter(self.parts)["waiting"], 1)
        self.assertEqual(page_of(self.parts, 4)["waiting"], [])
        self.assertEqual(call(self.parts, "DELETE", path, headers=bearer(token))[1]["result"], "not_waiting")
        self.cancel(1, "Anna")
        offered = f"/api/families/{family_of(3)[0]}/waiting/klein/{common.child_key('Clara', 'Muster', 2018)}"
        self.assertEqual(call(self.parts, "DELETE", offered, headers=bearer(family_of(3)[1]))[1]["result"], "offered")
        self.assertEqual(self.answer(3, "Clara", "vielleicht")[0], 400)

    def test_the_team_and_the_report_see_the_waiting_list(self):
        self.cancel(1, "Anna")
        status, data, _ = call(self.parts, "GET", "/team/api/overview", headers=login())
        klein = data["offers"][0]
        self.assertEqual((klein["taken"], klein["held"], klein["waiting"], klein["free"]), (1, 1, 1, 0))
        self.assertEqual((data["totals"]["held"], data["totals"]["waiting"], data["waitlist"]), (1, 1, True))
        report.PARTS = self.parts
        result = report.handler({}, Context())
        message = self.parts.topic.published[-1]["message"]
        self.assertIn("Auf die Warteliste: 2", message)
        self.assertIn("Kinder auf Wartelisten: 1", message)
        occupancy = self.parts.files.read(result["files"][1]).decode("utf-8")
        self.assertIn("klein;Kleiner Kurs;2027-07-05;9.00–12.00 Uhr;Schulhaus;2;1;1;0;1", occupancy)
        registrations = self.parts.files.read(result["files"][0]).decode("utf-8")
        self.assertIn(";Warteliste;klein;", registrations)

    def test_without_the_state_machine_there_is_no_waiting_list(self):
        parts = build()
        register_child(parts, 1, "Anna")
        register_child(parts, 2, "Ben")
        self.assertEqual(register_child(parts, 3, "Clara"), "full")
        path = f"/api/families/{family_of(3)[0]}/waiting/klein/{common.child_key('Clara', 'Muster', 2018)}"
        self.assertEqual(call(parts, "POST", path, {"answer": "accept"}, headers=bearer(family_of(3)[1]))[0], 404)
        self.assertEqual(page_of(parts, 3)["waiting"], [])
        self.assertEqual(call(parts, "GET", "/status")[1]["backends"]["waitlist"], "off")


class StatsTest(unittest.TestCase):
    def setUp(self):
        self.parts = build(REGISTRATION_STATE_MACHINE="memory")
        self.records = []
        self.parts.store.client.listeners.append(lambda table, record: self.records.append(record))
        stats.PARTS = self.parts

    def stream(self):
        """The records that the filter of the event source mapping lets through"""
        return [record for record in self.records if record["eventName"] == "INSERT"
                and record["dynamodb"]["Keys"]["pk"]["S"].startswith("day#")]

    def test_the_counts_per_hour_course_and_year(self):
        register_child(self.parts, 1, "Anna", offers=("klein", "zehn"))
        register_child(self.parts, 2, "Ben", year=2016)
        register_child(self.parts, 3, "Clara")
        self.assertEqual(stats.handler({"Records": self.stream()}, Context()), {"batchItemFailures": []})
        data = call(self.parts, "GET", "/team/api/overview", headers=login())[1]["stats"]
        hour = common.bern_time(common.now()).strftime("%Y-%m-%dT%H")
        self.assertEqual(data["hours"], [{"hour": hour, "registered": 3, "cancelled": 0, "waiting": 1, "moved_up": 0}])
        self.assertEqual(data["offers"]["klein"], {"registered": 2, "cancelled": 0, "waiting": 1, "moved_up": 0})
        self.assertEqual([(entry["year"], entry["registered"]) for entry in data["years"]], [(2016, 1), (2018, 2)])

    def test_a_record_delivered_twice_counts_once(self):
        register_child(self.parts, 1, "Anna")
        records = self.stream()
        stats.handler({"Records": records}, Context())
        with self.assertLogs("registration", "INFO") as logged:
            stats.handler({"Records": records}, Context())
        self.assertIn("STATS counted 0, skipped 1", logged.output[-1])
        self.assertEqual(self.parts.store.get("stats", "offer#klein")["registered"], 1)

    def test_other_changes_are_skipped_and_a_bad_record_returns(self):
        register_child(self.parts, 1, "Anna")
        others = [record for record in self.records if record not in self.stream()]
        self.assertEqual(stats.handler({"Records": others}, Context()), {"batchItemFailures": []})
        self.assertEqual(self.parts.store.query("stats"), [])
        broken = json.loads(json.dumps(self.stream()[0]))
        del broken["dynamodb"]["NewImage"]["at"]
        with self.assertLogs("registration", "ERROR"):
            answer = stats.handler({"Records": [broken]}, Context())
        self.assertEqual(answer, {"batchItemFailures": [{"itemIdentifier": broken["dynamodb"]["SequenceNumber"]}]})


class TimeTest(unittest.TestCase):
    def test_summer_time_in_bern(self):
        def offset(*values):
            moment = datetime.datetime(*values, tzinfo=datetime.timezone.utc)
            return common.bern_time(moment).utcoffset().total_seconds() / 3600
        self.assertEqual(offset(2027, 3, 28, 0, 59), 1)
        self.assertEqual(offset(2027, 3, 28, 1, 0), 2)
        self.assertEqual(offset(2027, 10, 31, 0, 59), 2)
        self.assertEqual(offset(2027, 10, 31, 1, 0), 1)
        self.assertEqual(common.bern_day(datetime.datetime(2027, 7, 4, 22, 30, tzinfo=datetime.timezone.utc)), "2027-07-05")

    def test_dates_and_times_in_both_languages(self):
        self.assertEqual(common.long_date("2027-07-05", "de"), "Montag, 5. Juli 2027")
        self.assertEqual(common.long_date("2027-07-05", "en"), "Monday, July 5, 2027")
        self.assertEqual(common.clock("09:00", "de"), "9.00")
        self.assertEqual(common.clock("13:30", "en"), "13:30")


class PageTest(unittest.TestCase):
    def setUp(self):
        self.parts = build(REGISTRATION_OWNER="ft<script>")

    def test_the_pages_and_their_headers(self):
        for path in ("/", f"/f/{FAMILY}"):
            status, html, headers = call(self.parts, "GET", path)
            self.assertEqual(status, 200)
            self.assertIn('<html lang="de">', html)
            self.assertIn('data-owner="ftscript"', html)
            self.assertNotIn("__", html)
            self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
            self.assertEqual(headers["X-Registration-Version"], "1.0.0")
        status, html, _ = call(self.parts, "GET", "/")
        self.assertRegex(html, r'<script src="/app.js\?v=[0-9a-f]{10}" defer>')
        self.assertRegex(html, r'href="/style.css\?v=[0-9a-f]{10}"')
        self.assertEqual(call(self.parts, "HEAD", "/")[0], 200)
        status, script, headers = call(self.parts, "GET", "/app.js")
        self.assertTrue(headers["Content-Type"].startswith("text/javascript"))
        self.assertEqual(call(self.parts, "GET", "/style.css")[2]["Content-Type"], "text/css; charset=utf-8")
        self.assertEqual(call(self.parts, "GET", "/secret.txt")[0], 404)
        self.assertEqual(call(self.parts, "GET", "/f/kurz")[0], 404)

    def test_english_pages(self):
        status, html, _ = call(build(REGISTRATION_LANG="en"), "GET", "/")
        self.assertIn('<html lang="en">', html)
        status, data, _ = call(build(REGISTRATION_LANG="en"), "GET", "/api/offers")
        self.assertEqual((data["season"], data["offers"][0]["title"]), ("Holiday pass test", "Small course"))

    def test_the_offers_with_free_places(self):
        call(self.parts, "POST", "/api/registrations", request())
        status, data, _ = call(self.parts, "GET", "/api/offers")
        self.assertEqual(status, 200)
        self.assertEqual([offer["free"] for offer in data["offers"]], [1, 20, 10])

    def test_a_missing_front_end(self):
        del self.parts.files.client.objects[("bucket", "site/index.html")]
        self.assertEqual(call(self.parts, "GET", "/")[0], 503)

    def test_health_and_status(self):
        self.assertEqual(call(self.parts, "GET", "/healthz")[1], "ok")
        status, data, _ = call(self.parts, "GET", "/status")
        self.assertEqual((status, data["status"], data["problems"]), (200, "ok", []))
        self.assertEqual(data["backends"]["offers"], 3)

    def test_a_function_without_its_settings_reports_it(self):
        with self.assertLogs("registration", "ERROR") as logged:
            parts = common.Parts(env={"AWS_LAMBDA_FUNCTION_NAME": "web", "REGISTRATION_TEAM_PASSWORD": "geheim"}, clients={})
        self.assertEqual(len(logged.output), 4)
        status, data, _ = call(parts, "GET", "/status")
        self.assertEqual((status, data["problems"]), (503, ["bucket", "queue", "table", "topic"]))


class MemoryTest(unittest.TestCase):
    def test_parentheses_filters_and_the_stream(self):
        dynamo = memory.MemoryDynamo()
        records = []
        dynamo.listeners.append(lambda table, record: records.append(record["eventName"]))
        for number, status in enumerate(["waiting", "offered", "waiting"]):
            dynamo.put_item(TableName="t", Item={"pk": {"S": "o"}, "sk": {"S": f"w{number}"}, "status": {"S": status},
                                                  "n": {"N": str(number)}})
        found = dynamo.query(TableName="t", KeyConditionExpression="#p = :p AND begins_with(#s, :s)",
                             FilterExpression="#t = :w", ExpressionAttributeNames={"#p": "pk", "#s": "sk", "#t": "status"},
                             ExpressionAttributeValues={":p": {"S": "o"}, ":s": {"S": "w"}, ":w": {"S": "waiting"}})
        self.assertEqual([item["sk"]["S"] for item in found["Items"]], ["w0", "w2"])
        dynamo.update_item(TableName="t", Key={"pk": {"S": "o"}, "sk": {"S": "w2"}}, UpdateExpression="SET #n = :n",
                           ConditionExpression="#n > :z AND (attribute_not_exists(#x) OR #x = :z)",
                           ExpressionAttributeNames={"#n": "n", "#x": "x"}, ExpressionAttributeValues={":n": {"N": "5"}, ":z": {"N": "0"}})
        dynamo.delete_item(TableName="t", Key={"pk": {"S": "o"}, "sk": {"S": "w0"}})
        self.assertEqual(records, ["INSERT", "INSERT", "INSERT", "MODIFY", "REMOVE"])

    def test_an_unknown_expression_is_an_error(self):
        dynamo = memory.MemoryDynamo()
        with self.assertRaises(ValueError):
            dynamo.put_item(TableName="t", Item={"pk": {"S": "a"}, "sk": {"S": "b"}},
                            ConditionExpression="size(#p) > :n", ExpressionAttributeNames={"#p": "pk"},
                            ExpressionAttributeValues={":n": {"N": "1"}})

    def test_a_transaction_writes_all_or_nothing(self):
        dynamo = memory.MemoryDynamo()
        items = [{"Put": {"TableName": "t", "Item": {"pk": {"S": "a"}, "sk": {"S": "1"}}}},
                 {"Put": {"TableName": "t", "Item": {"pk": {"S": "b"}, "sk": {"S": "1"}},
                          "ConditionExpression": "attribute_exists(#p)", "ExpressionAttributeNames": {"#p": "pk"}}}]
        with self.assertRaises(ClientError) as raised:
            dynamo.transact_write_items(TransactItems=items)
        self.assertEqual([reason["Code"] for reason in raised.exception.response["CancellationReasons"]],
                         ["None", "ConditionalCheckFailed"])
        self.assertEqual(dynamo.table("t"), {})


if __name__ == "__main__":
    unittest.main()
