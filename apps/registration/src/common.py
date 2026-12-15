"""Shared parts of the registration portal of Gemeinde Hinterbüel for idea C of the course CoE.

Parents register their children for the courses of the Ferienpass. The functions share this
module: web delivers the pages and answers the API, confirm writes the confirmations, report writes
the daily report and stats counts the entries of the day log from the stream of the table.
Environment variables connect them to the services of AWS:

    REGISTRATION_TABLE          families, registrations, counters and the log of the day in DynamoDB
    REGISTRATION_BUCKET         the front end under site/, the courses in offers.json, confirmations
                                under outbox/ and reports under reports/ in S3
    REGISTRATION_QUEUE_URL      the messages for the confirmations in SQS
    REGISTRATION_TOPIC_ARN      the counts of the daily report through SNS
    REGISTRATION_TEAM_SECRET    password of the Ferienpass team from Secrets Manager,
                                REGISTRATION_TEAM_PASSWORD sets it directly
    REGISTRATION_STATE_MACHINE  state machine of the waiting list in Step Functions, without it a full
                                course stays full

With the state machine a child goes on the waiting list of a full course. A cancellation in a course
with a waiting list keeps the place and starts the state machine, which offers it to the first child
through the queue with a task token and a deadline. The page of the family answers with
SendTaskSuccess, the state machine then sends moved_up, or declined or expired and the next child gets
the offer. confirm writes the e-mails and the registration of the child that moved up.

REGISTRATION_RELEASE=1.1 switches to version 1.1, which also checks the age of a child on the server
and fails for courses without an upper age limit, the failure test of the project rolls it out and
back. WORK_MS adds work to every registration, REGISTRATION_LANG=en switches to English and
REGISTRATION_OWNER shows the personal code on the pages. Without the settings everything stays in
memory, as local.py and the tests use it.
"""
import base64
import datetime
import hashlib
import hmac
import json
import logging
import os
import pathlib
import random
import re
import threading
import time

from botocore.exceptions import ClientError

import memory

# Version 1.1 differs from 1.0 by the check of the age on the server, a release swaps one for the other
RELEASES = {"1.0": "1.0.0", "1.1": "1.1.0"}
HERE = pathlib.Path(__file__).resolve().parent
TEAM_USER = "team"
MOST_CHILDREN = 3
MOST_CHOICES = 3
# Registrations, confirmations and reports stay 30 days after the end of the Ferienpass
KEEP_DAYS = 30
# Files of the front end and the courses stay a minute in memory, a new upload shows after a minute
CACHE_SECONDS = 60
FAMILY = re.compile(r"[0-9a-f]{16}")
TOKEN = re.compile(r"[0-9a-f]{32}")
OFFER = re.compile(r"[a-z0-9]{1,12}")
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
CLOCK = re.compile(r"[0-2][0-9]:[0-5][0-9]")
CHILD = re.compile(r"[0-9a-f]{8}")
EMAIL = re.compile(r"[^@\s<>\"(),;:]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}")
# Transactions on the counter of one course that run at the same time cancel each other with
# TransactionConflict. A short wait with jitter spreads the next attempts
ATTEMPTS = 8

log = logging.getLogger("registration")
log.setLevel(logging.INFO)

TEXT = {
    "de": {
        "sender": "Ferienpass Hinterbüel <ferienpass@hinterbuel.invalid>",
        "subject_registered": "Ferienpass Hinterbüel: Ihre Anmeldung",
        "subject_cancelled": "Ferienpass Hinterbüel: Ihre Abmeldung",
        "greeting": "Guten Tag",
        "intro_registered": "Vielen Dank für Ihre Anmeldung zum Ferienpass. Das ist das Ergebnis:",
        "intro_cancelled": "Sie haben diese Anmeldung zurückgezogen, der Platz ist wieder frei:",
        "link": "Unter Ihrem persönlichen Link sehen Sie den Stand und können Kinder abmelden. "
                "Geben Sie den Link nicht weiter:",
        "closing": "Freundliche Grüsse\nFerienpass-Team der Gemeinde Hinterbüel",
        "results": {"registered": "angemeldet", "already": "schon angemeldet", "full": "ausgebucht",
                    "too_young": "zu jung für diesen Kurs", "too_old": "zu alt für diesen Kurs",
                    "cancelled": "abgemeldet", "waiting": "auf der Warteliste"},
        "subject_offered": "Ferienpass Hinterbüel: Ein Platz ist frei geworden",
        "subject_moved_up": "Ferienpass Hinterbüel: Ihre Anmeldung von der Warteliste",
        "subject_expired": "Ferienpass Hinterbüel: Frist abgelaufen",
        "subject_declined": "Ferienpass Hinterbüel: Platz abgelehnt",
        "body_offered": "Auf der Warteliste ist für {first} {last} ein Platz frei geworden:\n\n- {course}\n\n"
                        "Sie können den Platz bis {deadline} annehmen oder ablehnen. Öffnen Sie dazu Ihren "
                        "persönlichen Link aus der Bestätigung Ihrer Anmeldung. Ohne Antwort geht der Platz nach "
                        "Ablauf der Frist an das nächste Kind auf der Warteliste.",
        "body_moved_up": "Sie haben den freien Platz angenommen. {first} {last} ist angemeldet:\n\n- {course}\n\n"
                         "Den Stand sehen Sie unter Ihrem persönlichen Link aus der Bestätigung Ihrer Anmeldung.",
        "body_expired": "Die Frist für den freien Platz ist abgelaufen, er geht an das nächste Kind auf der "
                        "Warteliste. {first} {last} steht nicht mehr auf der Warteliste für:\n\n- {course}\n\n"
                        "Sie können {first} wieder auf die Warteliste setzen, dann am Ende der Liste.",
        "body_declined": "Sie haben den freien Platz abgelehnt, er geht an das nächste Kind auf der Warteliste. "
                         "{first} {last} steht nicht mehr auf der Warteliste für:\n\n- {course}",
        "deadline": "{date}, {time} Uhr",
        "weekdays": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
        "months": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
                   "Oktober", "November", "Dezember"],
        "date": "{weekday}, {day}. {month} {year}",
        "time": "{start}–{end} Uhr",
        "report_subject": "Ferienpass Hinterbüel: Bericht vom {day}",
        "report_message": "Bericht vom {day} für die 24 Stunden bis {time} Uhr.\n\n"
                          "Neue Anmeldungen: {registered}\nAbmeldungen: {cancelled}\n"
                          "Belegte Plätze: {taken} von {capacity}\nAusgebuchte Kurse: {full} von {offers}\n\n"
                          "Die Listen mit den Namen liegen im Bucket unter {prefix}, im Mail stehen nur Zahlen.",
        "report_waitlist": "\n\nAuf die Warteliste: {waiting}\nVon der Warteliste nachgerückt: {moved_up}\n"
                           "Kinder auf Wartelisten: {listed}",
        "columns_registrations": ["Zeit", "Art", "Kurs", "Titel", "Datum", "Vorname", "Name", "Jahrgang",
                                  "E-Mail", "Familie"],
        "columns_occupancy": ["Kurs", "Titel", "Datum", "Zeit", "Ort", "Plätze", "Belegt", "Angeboten", "Frei",
                              "Warteliste"],
        "kinds": {"registered": "Anmeldung", "cancelled": "Abmeldung", "waiting": "Warteliste",
                  "moved_up": "Nachgerückt"},
    },
    "en": {
        "sender": "Holiday pass Hinterbüel <ferienpass@hinterbuel.invalid>",
        "subject_registered": "Holiday pass Hinterbüel: your registration",
        "subject_cancelled": "Holiday pass Hinterbüel: your cancellation",
        "greeting": "Hello",
        "intro_registered": "Thank you for registering for the holiday pass. This is the result:",
        "intro_cancelled": "You cancelled this registration, the place is free again:",
        "link": "Your personal link shows the state and lets you cancel. Do not pass it on:",
        "closing": "Kind regards\nHoliday pass team of Gemeinde Hinterbüel",
        "results": {"registered": "registered", "already": "already registered", "full": "fully booked",
                    "too_young": "too young for this course", "too_old": "too old for this course",
                    "cancelled": "cancelled", "waiting": "on the waiting list"},
        "subject_offered": "Holiday pass Hinterbüel: a place became free",
        "subject_moved_up": "Holiday pass Hinterbüel: your registration from the waiting list",
        "subject_expired": "Holiday pass Hinterbüel: deadline passed",
        "subject_declined": "Holiday pass Hinterbüel: place declined",
        "body_offered": "A place on the waiting list became free for {first} {last}:\n\n- {course}\n\n"
                        "You can accept or decline it until {deadline}. Open your personal link from the "
                        "confirmation of your registration to do so. Without an answer the place goes to the next "
                        "child on the waiting list when the deadline has passed.",
        "body_moved_up": "You accepted the free place. {first} {last} is registered:\n\n- {course}\n\n"
                         "Your personal link from the confirmation of your registration shows the state.",
        "body_expired": "The deadline for the free place has passed, it goes to the next child on the waiting "
                        "list. {first} {last} is no longer on the waiting list for:\n\n- {course}\n\n"
                        "You can put {first} on the waiting list again, then at its end.",
        "body_declined": "You declined the free place, it goes to the next child on the waiting list. "
                         "{first} {last} is no longer on the waiting list for:\n\n- {course}",
        "deadline": "{date}, {time}",
        "weekdays": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                   "October", "November", "December"],
        "date": "{weekday}, {month} {day}, {year}",
        "time": "{start}–{end}",
        "report_subject": "Holiday pass Hinterbüel: report of {day}",
        "report_message": "Report of {day} for the 24 hours until {time}.\n\n"
                          "New registrations: {registered}\nCancellations: {cancelled}\n"
                          "Places taken: {taken} of {capacity}\nFully booked courses: {full} of {offers}\n\n"
                          "The lists with the names lie in the bucket under {prefix}, the e-mail holds only numbers.",
        "report_waitlist": "\n\nOnto the waiting list: {waiting}\nMoved up from the waiting list: {moved_up}\n"
                           "Children on waiting lists: {listed}",
        "columns_registrations": ["Time", "Kind", "Course", "Title", "Date", "First name", "Last name", "Year",
                                  "E-mail", "Family"],
        "columns_occupancy": ["Course", "Title", "Date", "Time", "Place", "Places", "Taken", "Offered", "Free",
                              "Waiting list"],
        "kinds": {"registered": "registration", "cancelled": "cancellation", "waiting": "waiting list",
                  "moved_up": "moved up"},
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
    March to the last Sunday of October at 1.00 UTC. The rule needs no time zone data in the runtime"""
    def last_sunday(month):
        last = datetime.datetime(moment.year, month + 1, 1, 1, tzinfo=datetime.timezone.utc) - datetime.timedelta(days=1)
        return last - datetime.timedelta(days=(last.weekday() + 1) % 7)
    summer = last_sunday(3) <= moment < last_sunday(10)
    return moment.astimezone(datetime.timezone(datetime.timedelta(hours=2 if summer else 1)))


def bern_day(moment):
    return bern_time(moment).date().isoformat()


def busy(millis):
    """Keeps the CPU busy, like a check of the registration would, so the load test sees the work"""
    end = time.perf_counter() + millis / 1000
    while time.perf_counter() < end:
        pass


def pause(attempt):
    time.sleep(random.uniform(0, min(0.5, 0.025 * 2 ** attempt)))


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def child_key(first, last, year):
    """The same child gets the same key in every request of its family, without its name in the key"""
    return hashlib.sha256(f"{first.casefold()}|{last.casefold()}|{year}".encode()).hexdigest()[:8]


def error_code(error):
    return getattr(error, "response", {}).get("Error", {}).get("Code", "")


def S(value):
    return {"S": str(value)}


def N(value):
    return {"N": str(value)}


def plain(item):
    """An item of DynamoDB as Python values, whole numbers as int"""
    def value(attribute):
        if "S" in attribute:
            return attribute["S"]
        if "N" in attribute:
            number = attribute["N"]
            return int(number) if re.fullmatch(r"-?[0-9]+", number) else float(number)
        if "BOOL" in attribute:
            return attribute["BOOL"]
        if "L" in attribute:
            return [value(entry) for entry in attribute["L"]]
        if "M" in attribute:
            return {key: value(entry) for key, entry in attribute["M"].items()}
        if "NULL" in attribute:
            return None
        raise ValueError(f"unknown attribute {attribute}")
    return {key: value(attribute) for key, attribute in item.items()}


def long_date(day, lang):
    moment = datetime.date.fromisoformat(day)
    text = TEXT[lang]
    return text["date"].format(weekday=text["weekdays"][moment.weekday()], day=moment.day,
                               month=text["months"][moment.month - 1], year=moment.year)


def clock(value, lang):
    hours, minutes = value.split(":")
    return f"{int(hours)}.{minutes}" if lang == "de" else f"{int(hours)}:{minutes}"


def describe(offer, lang):
    """A course in one line, as the confirmation and the report show it"""
    times = TEXT[lang]["time"].format(start=clock(offer["start"], lang), end=clock(offer["end"], lang))
    return f"{offer['title'][lang]}, {long_date(offer['date'], lang)}, {times}, {offer['place']}"


def deadline_text(stamp_text, lang):
    """The deadline of an offer in Bern, as the e-mail names it"""
    moment = bern_time(parse_stamp(stamp_text))
    return TEXT[lang]["deadline"].format(date=long_date(moment.date().isoformat(), lang),
                                         time=clock(moment.strftime("%H:%M"), lang))


def expiry(end_day):
    """Seconds since 1970 at which DynamoDB may delete an item, KEEP_DAYS after the end of the Ferienpass"""
    last = datetime.datetime.combine(datetime.date.fromisoformat(end_day), datetime.time(23, 59),
                                     tzinfo=datetime.timezone.utc)
    return int((last + datetime.timedelta(days=KEEP_DAYS)).timestamp())


class Store:
    """Families, registrations, the counters of the courses, the waiting lists, the log of the day and
    the counts of stats in one table with the keys pk and sk:

        family#<family>  family                  token as SHA-256, e-mail, language
        family#<family>  reg#<offer>#<child>     a registration as the family sees it
        family#<family>  wait#<offer>#<child>    a child on a waiting list, key names its entry
        offer#<offer>    count                   taken, waiting and held of the course
        offer#<offer>    reg#<family>#<child>    a registration as the team sees it per course
        offer#<offer>    wait#<time>#<family>#<child>  an entry of the waiting list, in the order of arrival
        day#<date>       <time>#...              registrations, cancellations and waiting lists of a day in Bern
        stats            hour#<hour>, offer#<offer>, year#<year>  the counts of stats per kind

    taken counts the registrations and the places held for the waiting list, held the places that the
    state machine offers right now, waiting the children whose entry still waits. Every change keeps
    one rule: a place is free only when no child waits, so nobody passes a child on the waiting list.
    Every item carries expires, after which DynamoDB deletes it with its time to live."""

    def __init__(self, client, table):
        self.client, self.table = client, table
        self.conflicts = 0

    def get(self, pk, sk):
        item = self.client.get_item(TableName=self.table, Key={"pk": S(pk), "sk": S(sk)}, ConsistentRead=True).get("Item")
        return plain(item) if item else None

    def query(self, pk, prefix=None, between=None):
        names, values, condition = {"#p": "pk"}, {":p": S(pk)}, "#p = :p"
        if prefix:
            condition += " AND begins_with(#s, :s)"
            names["#s"], values[":s"] = "sk", S(prefix)
        if between:
            condition += " AND #s BETWEEN :a AND :b"
            names["#s"], values[":a"], values[":b"] = "sk", S(between[0]), S(between[1])
        # Read after write: the page of a family shows a registration right after its answer
        request = {"TableName": self.table, "KeyConditionExpression": condition, "ExpressionAttributeNames": names,
                   "ExpressionAttributeValues": values, "ConsistentRead": True}
        items = []
        while True:
            answer = self.client.query(**request)
            items.extend(plain(item) for item in answer.get("Items", []))
            if not answer.get("LastEvaluatedKey"):
                return items
            request["ExclusiveStartKey"] = answer["LastEvaluatedKey"]

    def transact(self, items, meanings, success):
        """Writes the items in one transaction. meanings names the result when the condition of an item
        fails, in the order of priority, a conflict with another transaction leads to a new attempt"""
        for attempt in range(ATTEMPTS):
            try:
                self.client.transact_write_items(TransactItems=items)
                return success
            except ClientError as error:
                code = error_code(error)
                retry = code in ("ThrottlingException", "ProvisionedThroughputExceededException",
                                 "TransactionInProgressException")
                if code == "TransactionCanceledException":
                    reasons = [reason.get("Code", "None") for reason in error.response.get("CancellationReasons", [])]
                    for index, meaning in meanings:
                        if index < len(reasons) and reasons[index] == "ConditionalCheckFailed":
                            return meaning
                    retry = any(reason in ("TransactionConflict", "ThrottlingError", "ProvisionedThroughputExceeded")
                                for reason in reasons)
                    if retry:
                        self.conflicts += 1
                if not retry or attempt + 1 == ATTEMPTS:
                    raise
                pause(attempt)

    def create_family(self, family, token_hash, email, lang, expires):
        """True for a new family or the same family again with its token, as a repeated request or a later
        registration from the page of the family sends it. The names of the children stay with their
        registrations only"""
        try:
            self.client.update_item(
                TableName=self.table, Key={"pk": S(f"family#{family}"), "sk": S("family")},
                UpdateExpression="SET #k = :k, #m = :m, #l = :l, #e = :e, #c = if_not_exists(#c, :now)",
                ConditionExpression="attribute_not_exists(#p) OR #k = :k",
                ExpressionAttributeNames={"#p": "pk", "#k": "token", "#m": "email", "#l": "lang", "#e": "expires",
                                          "#c": "created"},
                ExpressionAttributeValues={":k": S(token_hash), ":m": S(email), ":l": S(lang), ":e": N(expires),
                                           ":now": S(stamp())})
            return True
        except ClientError as error:
            if error_code(error) == "ConditionalCheckFailedException":
                return False
            raise

    def batch_get(self, keys):
        """Items by their keys, read consistently in batches of at most 100"""
        found = []
        for start in range(0, len(keys), 100):
            request = {self.table: {"Keys": keys[start:start + 100], "ConsistentRead": True}}
            for attempt in range(ATTEMPTS):
                answer = self.client.batch_get_item(RequestItems=request)
                found.extend(plain(item) for item in answer.get("Responses", {}).get(self.table, []))
                request = answer.get("UnprocessedKeys") or {}
                if not request:
                    break
                pause(attempt)
            else:
                raise RuntimeError("some items stayed unread after every attempt")
        return found

    def register(self, family, child, offer, capacity, person, request, expires, waitlist=False):
        """One child for one course: raises the counter below the capacity, writes the registration for
        the family, for the course and in the log of the day, all or nothing. With the waiting list a
        child that waits for the course keeps waiting, also when a place is free"""
        moment = stamp()
        names = {"first": S(person["first"]), "last": S(person["last"]), "year": N(person["year"])}
        mine = {"pk": S(f"family#{family}"), "sk": S(f"reg#{offer}#{child}"), "offer": S(offer), "child": S(child),
                "status": S("registered"), "registered": S(moment), "request": S(request), "expires": N(expires), **names}
        theirs = {"pk": S(f"offer#{offer}"), "sk": S(f"reg#{family}#{child}"), "family": S(family), "child": S(child),
                  "email": S(person["email"]), "registered": S(moment), "expires": N(expires), **names}
        entry = {"pk": S(f"day#{bern_day(parse_stamp(moment))}"), "sk": S(f"{moment}#{family}#{offer}#{child}#registered"),
                 "kind": S("registered"), "offer": S(offer), "family": S(family), "child": S(child),
                 "email": S(person["email"]), "at": S(moment), "expires": N(expires), **names}
        items = [
            {"Update": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S("count")},
                        "UpdateExpression": "SET #t = if_not_exists(#t, :zero) + :one, #e = if_not_exists(#e, :e)",
                        "ConditionExpression": "attribute_not_exists(#t) OR #t < :cap",
                        "ExpressionAttributeNames": {"#t": "taken", "#e": "expires"},
                        "ExpressionAttributeValues": {":zero": N(0), ":one": N(1), ":cap": N(capacity), ":e": N(expires)}}},
            {"Put": {"TableName": self.table, "Item": mine, "ConditionExpression": "attribute_not_exists(#p) OR #s = :c",
                     "ExpressionAttributeNames": {"#p": "pk", "#s": "status"},
                     "ExpressionAttributeValues": {":c": S("cancelled")}}},
            {"Put": {"TableName": self.table, "Item": theirs, "ConditionExpression": "attribute_not_exists(#p)",
                     "ExpressionAttributeNames": {"#p": "pk"}}},
            {"Put": {"TableName": self.table, "Item": entry}},
        ]
        meanings = [(1, "already"), (2, "already")]
        if waitlist:
            items.append({"ConditionCheck": {"TableName": self.table,
                                             "Key": {"pk": S(f"family#{family}"), "sk": S(f"wait#{offer}#{child}")},
                                             "ConditionExpression": "attribute_not_exists(#p)",
                                             "ExpressionAttributeNames": {"#p": "pk"}}})
            meanings.append((4, "waiting"))
        # A registration that exists already wins over a course that is full in the meantime
        return self.transact(items, meanings + [(0, "full")], "registered")

    def join(self, family, child, offer, capacity, person, request, expires):
        """Puts a child on the waiting list of a course that is full, the entry under the course keeps
        the order of arrival. free means that a place became free in the meantime"""
        moment = stamp()
        key = f"wait#{moment}#{family}#{child}"
        names = {"first": S(person["first"]), "last": S(person["last"]), "year": N(person["year"])}
        mine = {"pk": S(f"family#{family}"), "sk": S(f"wait#{offer}#{child}"), "offer": S(offer), "child": S(child),
                "key": S(key), "joined": S(moment), "request": S(request), "expires": N(expires), **names}
        theirs = {"pk": S(f"offer#{offer}"), "sk": S(key), "family": S(family), "child": S(child),
                  "email": S(person["email"]), "status": S("waiting"), "joined": S(moment), "request": S(request),
                  "expires": N(expires), **names}
        entry = {"pk": S(f"day#{bern_day(parse_stamp(moment))}"), "sk": S(f"{moment}#{family}#{offer}#{child}#waiting"),
                 "kind": S("waiting"), "offer": S(offer), "family": S(family), "child": S(child),
                 "email": S(person["email"]), "at": S(moment), "expires": N(expires), **names}
        items = [
            {"Update": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S("count")},
                        "UpdateExpression": "SET #w = if_not_exists(#w, :zero) + :one", "ConditionExpression": "#t >= :cap",
                        "ExpressionAttributeNames": {"#w": "waiting", "#t": "taken"},
                        "ExpressionAttributeValues": {":zero": N(0), ":one": N(1), ":cap": N(capacity)}}},
            {"Put": {"TableName": self.table, "Item": mine, "ConditionExpression": "attribute_not_exists(#p)",
                     "ExpressionAttributeNames": {"#p": "pk"}}},
            {"Put": {"TableName": self.table, "Item": theirs, "ConditionExpression": "attribute_not_exists(#p)",
                     "ExpressionAttributeNames": {"#p": "pk"}}},
            {"Put": {"TableName": self.table, "Item": entry}},
        ]
        return self.transact(items, [(1, "waiting"), (0, "free")], "waiting")

    def waiting_of(self, family):
        """The waiting lists of a family, each with the state of its entry under the course"""
        index = self.query(f"family#{family}", prefix="wait#")
        found = {(item["pk"], item["sk"]): item
                 for item in self.batch_get([{"pk": S(f"offer#{item['offer']}"), "sk": S(item["key"])} for item in index])}
        listed = []
        for item in index:
            entry = found.get((f"offer#{item['offer']}", item["key"]))
            if entry:
                listed.append(dict(item, **{name: entry[name] for name in ("status", "deadline", "offered", "answered")
                                            if name in entry}))
        return listed

    def position(self, offer, key):
        """Place of an entry among the children that wait for the course, 1 for the next one"""
        return 1 + sum(1 for entry in self.query(f"offer#{offer}", prefix="wait#")
                       if entry["status"] == "waiting" and entry["sk"] < key)

    def leave(self, family, child, offer, key):
        """Takes a child that still waits off the waiting list, the counter of the course goes with it"""
        items = [
            {"Delete": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S(key)},
                        "ConditionExpression": "#s = :w", "ExpressionAttributeNames": {"#s": "status"},
                        "ExpressionAttributeValues": {":w": S("waiting")}}},
            {"Delete": {"TableName": self.table, "Key": {"pk": S(f"family#{family}"), "sk": S(f"wait#{offer}#{child}")}}},
            {"Update": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S("count")},
                        "UpdateExpression": "SET #w = #w - :one", "ConditionExpression": "#w > :zero",
                        "ExpressionAttributeNames": {"#w": "waiting"},
                        "ExpressionAttributeValues": {":one": N(1), ":zero": N(0)}}},
        ]
        return self.transact(items, [(0, "not_waiting"), (2, "not_waiting")], "left")

    def answered(self, offer, key, status):
        """Notes the answer of the family on the offer, unless the state machine was quicker"""
        try:
            self.client.update_item(
                TableName=self.table, Key={"pk": S(f"offer#{offer}"), "sk": S(key)},
                UpdateExpression="SET #s = :s, #a = :now", ConditionExpression="#s = :o",
                ExpressionAttributeNames={"#s": "status", "#a": "answered"},
                ExpressionAttributeValues={":s": S(status), ":now": S(stamp()), ":o": S("offered")})
        except ClientError as error:
            if error_code(error) != "ConditionalCheckFailedException":
                raise

    def offered(self, offer, key, execution, token, deadline):
        """Keeps the task token of the offer for the answer of the family, only for the execution that
        made the offer. False for a message that comes too late"""
        try:
            self.client.update_item(
                TableName=self.table, Key={"pk": S(f"offer#{offer}"), "sk": S(key)},
                UpdateExpression="SET #k = :k, #d = :d", ConditionExpression="#s = :o AND #x = :x",
                ExpressionAttributeNames={"#k": "token", "#d": "deadline", "#s": "status", "#x": "execution"},
                ExpressionAttributeValues={":k": S(token), ":d": S(deadline), ":o": S("offered"), ":x": S(execution)})
            return True
        except ClientError as error:
            if error_code(error) == "ConditionalCheckFailedException":
                return False
            raise

    def give(self, offer, key, moment):
        """Turns an accepted offer into a registration on the place that the waiting list held, all or
        nothing. done means that an earlier delivery of the same message did it already"""
        entry = self.get(f"offer#{offer}", key)
        if not entry:
            return "done", None
        family, child = entry["family"], entry["child"]
        names = {"first": S(entry["first"]), "last": S(entry["last"]), "year": N(entry["year"])}
        mine = {"pk": S(f"family#{family}"), "sk": S(f"reg#{offer}#{child}"), "offer": S(offer), "child": S(child),
                "status": S("registered"), "registered": S(moment), "confirmed": S(moment), "request": S(entry["request"]),
                "source": S("waiting"), "expires": N(entry["expires"]), **names}
        theirs = {"pk": S(f"offer#{offer}"), "sk": S(f"reg#{family}#{child}"), "family": S(family), "child": S(child),
                  "email": S(entry["email"]), "registered": S(moment), "expires": N(entry["expires"]), **names}
        log_entry = {"pk": S(f"day#{bern_day(parse_stamp(moment))}"), "sk": S(f"{moment}#{family}#{offer}#{child}#moved_up"),
                     "kind": S("moved_up"), "offer": S(offer), "family": S(family), "child": S(child),
                     "email": S(entry["email"]), "at": S(moment), "expires": N(entry["expires"]), **names}
        items = [
            {"Update": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S("count")},
                        "UpdateExpression": "SET #h = #h - :one", "ConditionExpression": "#h > :zero",
                        "ExpressionAttributeNames": {"#h": "held"}, "ExpressionAttributeValues": {":one": N(1), ":zero": N(0)}}},
            {"Delete": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S(key)},
                        "ConditionExpression": "#s = :a OR #s = :o", "ExpressionAttributeNames": {"#s": "status"},
                        "ExpressionAttributeValues": {":a": S("accepted"), ":o": S("offered")}}},
            {"Delete": {"TableName": self.table, "Key": {"pk": S(f"family#{family}"), "sk": S(f"wait#{offer}#{child}")}}},
            {"Put": {"TableName": self.table, "Item": mine, "ConditionExpression": "attribute_not_exists(#p) OR #s = :c",
                     "ExpressionAttributeNames": {"#p": "pk", "#s": "status"},
                     "ExpressionAttributeValues": {":c": S("cancelled")}}},
            {"Put": {"TableName": self.table, "Item": theirs, "ConditionExpression": "attribute_not_exists(#p)",
                     "ExpressionAttributeNames": {"#p": "pk"}}},
            {"Put": {"TableName": self.table, "Item": log_entry}},
        ]
        return self.transact(items, [(1, "done"), (3, "already"), (4, "already"), (0, "not_held")], "registered"), entry

    def drop(self, offer, key):
        """Takes a child whose offer expired or that declined off the waiting list. The place stays with
        the state machine, which offers it to the next child"""
        entry = self.get(f"offer#{offer}", key)
        if not entry:
            return "done", None
        items = [
            {"Delete": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S(key)},
                        "ConditionExpression": "#s = :o OR #s = :d", "ExpressionAttributeNames": {"#s": "status"},
                        "ExpressionAttributeValues": {":o": S("offered"), ":d": S("declined")}}},
            {"Delete": {"TableName": self.table,
                        "Key": {"pk": S(f"family#{entry['family']}"), "sk": S(f"wait#{offer}#{entry['child']}")}}},
        ]
        return self.transact(items, [(0, "done")], "dropped"), entry

    def count(self, entry):
        """Counts one entry of the day log for stats, per hour in Bern, per course and per year of birth.
        The mark counted in the same transaction makes a second delivery of the stream count nothing"""
        hour = bern_time(parse_stamp(entry["at"])).strftime("%Y-%m-%dT%H")
        items = [{"Update": {"TableName": self.table, "Key": {"pk": S(entry["pk"]), "sk": S(entry["sk"])},
                             "UpdateExpression": "SET #c = :now",
                             "ConditionExpression": "attribute_exists(#p) AND attribute_not_exists(#c)",
                             "ExpressionAttributeNames": {"#p": "pk", "#c": "counted"},
                             "ExpressionAttributeValues": {":now": S(stamp())}}}]
        for target in (f"hour#{hour}", f"offer#{entry['offer']}", f"year#{entry['year']}"):
            items.append({"Update": {"TableName": self.table, "Key": {"pk": S("stats"), "sk": S(target)},
                                     "UpdateExpression": "SET #k = if_not_exists(#k, :zero) + :one, #e = :e",
                                     "ExpressionAttributeNames": {"#k": entry["kind"], "#e": "expires"},
                                     "ExpressionAttributeValues": {":zero": N(0), ":one": N(1), ":e": N(entry["expires"])}}})
        return self.transact(items, [(0, "counted")], "new")

    def cancel(self, family, registration, request, email, expires):
        """Frees the place of one registration, the counter goes down only with the registration. When
        children wait for the course, the place stays taken and held for the waiting list, the answer is
        then held instead of cancelled"""
        moment = stamp()
        offer, child = registration["offer"], registration["child"]
        names = {"first": S(registration["first"]), "last": S(registration["last"]), "year": N(registration["year"])}
        entry = {"pk": S(f"day#{bern_day(parse_stamp(moment))}"), "sk": S(f"{moment}#{family}#{offer}#{child}#cancelled"),
                 "kind": S("cancelled"), "offer": S(offer), "family": S(family), "child": S(child), "email": S(email),
                 "at": S(moment), "expires": N(expires), **names}
        counter = self.get(f"offer#{offer}", "count") or {}
        hold = counter.get("waiting", 0) > 0
        for attempt in range(3):
            if hold:
                update = {"UpdateExpression": "SET #h = if_not_exists(#h, :zero) + :one", "ConditionExpression": "#w > :zero",
                          "ExpressionAttributeNames": {"#h": "held", "#w": "waiting"},
                          "ExpressionAttributeValues": {":one": N(1), ":zero": N(0)}}
            else:
                update = {"UpdateExpression": "SET #t = #t - :one",
                          "ConditionExpression": "#t > :zero AND (attribute_not_exists(#w) OR #w = :zero)",
                          "ExpressionAttributeNames": {"#t": "taken", "#w": "waiting"},
                          "ExpressionAttributeValues": {":one": N(1), ":zero": N(0)}}
            result = self.cancel_once(family, offer, child, request, moment, entry, update, "held" if hold else "cancelled")
            if result != "switch":
                return result
            # A child came onto the waiting list or left it in the meantime
            hold = not hold
        raise RuntimeError(f"the counter of {offer} changed during every attempt of the cancellation")

    def cancel_once(self, family, offer, child, request, moment, entry, update, success):
        items = [
            {"Update": dict({"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S("count")}}, **update)},
            {"Update": {"TableName": self.table, "Key": {"pk": S(f"family#{family}"), "sk": S(f"reg#{offer}#{child}")},
                        "UpdateExpression": "SET #s = :c, #x = :now, #q = :q", "ConditionExpression": "#s = :r",
                        "ExpressionAttributeNames": {"#s": "status", "#x": "cancelled", "#q": "cancel_request"},
                        "ExpressionAttributeValues": {":c": S("cancelled"), ":now": S(moment), ":q": S(request),
                                                      ":r": S("registered")}}},
            {"Delete": {"TableName": self.table, "Key": {"pk": S(f"offer#{offer}"), "sk": S(f"reg#{family}#{child}")},
                        "ConditionExpression": "attribute_exists(#p)", "ExpressionAttributeNames": {"#p": "pk"}}},
            {"Put": {"TableName": self.table, "Item": entry}},
        ]
        return self.transact(items, [(1, "not_registered"), (2, "not_registered"), (0, "switch")], success)

    def counters(self, offers):
        """The counters per course: taken with the held places, waiting and held"""
        found = {offer: {"taken": 0, "waiting": 0, "held": 0} for offer in offers}
        for item in self.batch_get([{"pk": S(f"offer#{offer}"), "sk": S("count")} for offer in offers]):
            found[item["pk"].split("#", 1)[1]] = {name: int(item.get(name, 0)) for name in ("taken", "waiting", "held")}
        return found

    def mark(self, family, keys, field, moment):
        """Notes the time of a confirmation on registrations that have none yet"""
        for offer, child in keys:
            try:
                self.client.update_item(
                    TableName=self.table, Key={"pk": S(f"family#{family}"), "sk": S(f"reg#{offer}#{child}")},
                    UpdateExpression="SET #c = :now", ConditionExpression="attribute_exists(#p) AND attribute_not_exists(#c)",
                    ExpressionAttributeNames={"#p": "pk", "#c": field}, ExpressionAttributeValues={":now": S(moment)})
            except ClientError as error:
                if error_code(error) != "ConditionalCheckFailedException":
                    raise


class Files:
    """The bucket. Without REGISTRATION_BUCKET the front end and the courses come from the folder of the
    code and the rest stays in memory"""

    def __init__(self, client, bucket, from_folder):
        self.client, self.bucket, self.from_folder = client, bucket, from_folder
        self.cache = {}
        self.lock = threading.Lock()

    def read(self, key):
        try:
            return self.client.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        except ClientError as error:
            if error_code(error) in ("NoSuchKey", "404", "NotFound"):
                return None
            raise

    def cached(self, key, make=None):
        with self.lock:
            hit = self.cache.get(key)
        if hit and time.monotonic() - hit[1] < CACHE_SECONDS:
            return hit[0]
        if self.from_folder:
            path = HERE / key
            data = path.read_bytes() if path.is_file() else None
        else:
            data = self.read(key)
        value = make(data) if make and data is not None else data
        with self.lock:
            self.cache[key] = (value, time.monotonic())
        return value

    def site(self, name):
        return self.cached(f"site/{name}")

    def catalogue(self):
        """The courses of the Ferienpass from offers.json, checked once per minute"""
        found = self.cached("offers.json", parse_catalogue)
        if found is None:
            raise ValueError("offers.json is missing")
        return found

    def put(self, key, text, content_type):
        self.client.put_object(Bucket=self.bucket, Key=key, Body=text.encode("utf-8"), ContentType=content_type)

    def keys(self, prefix):
        found = []
        for page in self.client.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix):
            found.extend(entry["Key"] for entry in page.get("Contents", []))
        return found


def parse_catalogue(data):
    raw = json.loads(data.decode("utf-8"))
    offers = []
    for offer in raw["offers"]:
        if not OFFER.fullmatch(offer["id"]) or not DAY.fullmatch(offer["date"]):
            raise ValueError(f"bad course {offer.get('id')}")
        if not (CLOCK.fullmatch(offer["start"]) and CLOCK.fullmatch(offer["end"])):
            raise ValueError(f"bad times of course {offer['id']}")
        capacity, low, high = int(offer["capacity"]), int(offer["min_age"]), offer.get("max_age")
        if capacity < 1 or (high is not None and int(high) < low):
            raise ValueError(f"bad places or ages of course {offer['id']}")
        offers.append({"id": offer["id"], "title": {"de": offer["title"]["de"], "en": offer["title"].get("en") or offer["title"]["de"]},
                       "date": offer["date"], "start": offer["start"], "end": offer["end"], "place": offer["place"],
                       "min_age": low, "max_age": None if high is None else int(high), "capacity": capacity})
    if len({offer["id"] for offer in offers}) != len(offers):
        raise ValueError("two courses with the same id")
    end = raw.get("end") or max(offer["date"] for offer in offers)
    return {"season": raw["season"], "year": int(raw["year"]), "end": end, "offers": offers,
            "index": {offer["id"]: offer for offer in offers}, "expires": expiry(end)}


class Team:
    """The password of the team, from Secrets Manager or set directly. The function reads the secret
    once and again after a failed login at most once a minute, so a new password works without a
    new version and nobody can make the function call Secrets Manager with every attempt"""

    def __init__(self, env, client_of):
        self.secret = env.get("REGISTRATION_TEAM_SECRET", "")
        self.direct = env.get("REGISTRATION_TEAM_PASSWORD", "")
        self.client_of = client_of
        self.value = None
        self.read_at = 0.0
        self.kind = "secretsmanager" if self.secret else "password" if self.direct else "closed"

    def password(self, fresh=False):
        if not self.secret:
            return self.direct
        if self.value is None or (fresh and time.monotonic() - self.read_at > 60):
            text = self.client_of("secretsmanager").get_secret_value(SecretId=self.secret)["SecretString"]
            # The secret may hold the password alone or JSON with a field password
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = text
            self.value = parsed["password"] if isinstance(parsed, dict) else text
            self.read_at = time.monotonic()
        return self.value

    def accepts(self, authorization):
        """True for the header Authorization of Basic authentication with the user team and the password"""
        if self.kind == "closed" or not authorization.startswith("Basic "):
            return False
        try:
            user, _, given = base64.b64decode(authorization[6:]).decode("utf-8").partition(":")
        except ValueError:
            return False
        if not given or not hmac.compare_digest(user.encode(), TEAM_USER.encode()):
            return False
        if hmac.compare_digest(given.encode(), self.password().encode()):
            return True
        return self.secret != "" and hmac.compare_digest(given.encode(), self.password(fresh=True).encode())


class Parts:
    """Everything the three functions share, built once per execution environment from the settings.
    clients replaces the clients of AWS, local.py and the tests pass the stand-ins of memory.py"""

    def __init__(self, env=None, clients=None):
        env = dict(os.environ if env is None else env)
        self.clients = dict(clients or {})
        self.lang = "en" if env.get("REGISTRATION_LANG") == "en" else "de"
        self.owner = re.sub(r"[^A-Za-z0-9-]", "", env.get("REGISTRATION_OWNER", ""))[:40]
        self.release = env.get("REGISTRATION_RELEASE") if env.get("REGISTRATION_RELEASE") in RELEASES else "1.0"
        self.version = RELEASES[self.release]
        try:
            self.work = max(0, min(int(env.get("WORK_MS", "0") or 0), 10000))
        except ValueError:
            log.error("ERROR WORK_MS is not a number, the registrations run without extra work")
            self.work = 0
        self.region = env.get("AWS_REGION") or env.get("AWS_DEFAULT_REGION") or "us-east-1"
        self.in_lambda = bool(env.get("AWS_LAMBDA_FUNCTION_NAME"))
        self.settings = {"table": env.get("REGISTRATION_TABLE", ""), "bucket": env.get("REGISTRATION_BUCKET", ""),
                         "queue": env.get("REGISTRATION_QUEUE_URL", ""), "topic": env.get("REGISTRATION_TOPIC_ARN", "")}
        # The waiting list is an extension, without the state machine a full course stays full
        self.machine_arn = env.get("REGISTRATION_STATE_MACHINE", "")
        self.waitlist = bool(self.machine_arn)
        self.lock = threading.Lock()
        self.store = Store(self.client("dynamodb", "table", memory.MemoryDynamo), self.settings["table"] or "registration")
        self.files = Files(self.client("s3", "bucket", memory.MemoryS3), self.settings["bucket"] or "registration",
                           from_folder=not self.settings["bucket"])
        self.queue = self.client("sqs", "queue", memory.MemorySqs)
        self.topic = self.client("sns", "topic", memory.MemorySns)
        self.team = Team(env, self.client)
        for name, value in self.settings.items():
            if self.in_lambda and not value:
                log.error("ERROR %s is not set, the function keeps it in memory and loses it", name)

    def client(self, service, setting=None, stand_in=None):
        """The client of a service, the stand-in of memory.py when its setting is missing"""
        with self.lock:
            if service not in self.clients:
                if setting and not self.settings.get(setting):
                    self.clients[service] = stand_in()
                else:
                    import boto3
                    from botocore.config import Config
                    # The HTTP API waits at most 30 seconds, so a call to a service gives up after a few
                    config = Config(connect_timeout=2, read_timeout=5, retries={"mode": "standard", "max_attempts": 3})
                    self.clients[service] = boto3.client(service, region_name=self.region, config=config)
            return self.clients[service]

    @property
    def machine(self):
        return self.client("stepfunctions")

    def send(self, message):
        self.queue.send_message(QueueUrl=self.settings["queue"] or "memory",
                                MessageBody=json.dumps(message, ensure_ascii=False))

    def status(self):
        """What the functions reach, for /status and the check of the project"""
        backends, problems = {}, []
        for name, value in self.settings.items():
            if not value:
                backends[name] = "memory"
                if self.in_lambda:
                    problems.append(name)
        try:
            self.store.get("status", "status")
            backends.setdefault("table", "dynamodb")
        except ClientError as error:
            backends["table"], problems = error_code(error), problems + ["table"]
        try:
            catalogue = self.files.catalogue()
            backends.setdefault("bucket", "s3")
            backends["offers"] = len(catalogue["offers"])
        except Exception as error:  # a broken offers.json counts like a missing bucket
            backends["bucket"], problems = error_code(error) or type(error).__name__, problems + ["bucket"]
        try:
            answer = self.queue.get_queue_attributes(
                QueueUrl=self.settings["queue"] or "memory",
                AttributeNames=["ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible"])["Attributes"]
            backends.setdefault("queue", "sqs")
            backends["waiting"] = int(answer.get("ApproximateNumberOfMessages", 0))
            backends["in_flight"] = int(answer.get("ApproximateNumberOfMessagesNotVisible", 0))
        except ClientError as error:
            backends["queue"], problems = error_code(error), problems + ["queue"]
        backends.setdefault("topic", "sns")
        backends["waitlist"] = "stepfunctions" if self.waitlist else "off"
        try:
            backends["secret"] = self.team.kind if self.team.password() else "empty"
            if backends["secret"] in ("closed", "empty"):
                problems.append("secret")
        except ClientError as error:
            backends["secret"], problems = error_code(error), problems + ["secret"]
        return backends, sorted(set(problems))
