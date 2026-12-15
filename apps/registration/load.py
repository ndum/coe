#!/usr/bin/env python3
"""Load generator for the registration of the Ferienpass of Gemeinde Hinterbüel, it needs only the
standard library of Python.

Without options it plays the morning on which the registration opens, compressed into 15 minutes.
In the first two minutes a few parents look at the courses. Then 200 families register within
five minutes, half of them in the first quarter, each with one to three children and one to three
courses per child that fit the age and still have places. Like the page, the script repeats a
request that the API refused with 429 or 503 with exponential backoff and jitter. Afterwards
families look at their page again and some cancel a course. Every ten seconds it prints the
requests, the refused answers and p50 and p95 of a registration with its retries. At the end it
waits until every confirmation is in the outbox and checks with the password of the team that no
course holds more registrations than places.

With the waiting list of the extension the families also choose full courses, and their children go
on the waiting lists. After the peak these families look at their page every --poll seconds. A free
place that the state machine offers them they accept with the share --accept, decline with the share
--decline and otherwise leave until its deadline passes. At the end the script checks that no course
has a free place while children wait for it.

    python3 load.py https://<id>.execute-api.us-east-1.amazonaws.com
    python3 load.py https://<id>.execute-api.us-east-1.amazonaws.com --minutes 6 --families 60
    python3 load.py http://127.0.0.1:8080 --minutes 3 --families 30 --before 0.5 --peak 1

The password of the team comes from the variable REGISTRATION_PASSWORD or from --password.
"""
import argparse
import base64
import datetime
import json
import os
import random
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

# Fictitious families, the last names say that they come from a test
FIRST_NAMES = ["Lena", "Noah", "Mia", "Luca", "Emma", "Leon", "Lina", "Elias", "Mila", "Nino", "Sofia", "Jonas",
               "Laura", "Gian", "Alina", "Matteo", "Nina", "Levin", "Elena", "Tim", "Anna", "Jan", "Sara", "Rafael"]
LAST_NAMES = ["Muster", "Beispiel", "Probe", "Versuch", "Lasttest"]
REFUSED = (429, 503, 0)


def quantile(values, part):
    values = sorted(values)
    return values[min(len(values) - 1, int(part * len(values)))] if values else 0.0


def parse(text):
    return datetime.datetime.strptime(text.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S.%f%z")


def clock(seconds):
    return f"{int(seconds // 60):02d}:{int(seconds % 60):02d}"


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.statuses = {}
        self.functions = set()
        self.registrations = []
        self.window = []
        self.results = {}
        self.failed = {}
        self.retries = 0
        self.cancelled = 0
        self.cancel_failed = {}
        self.started = 0
        self.nothing = 0
        self.offers = {"seen": 0, "accept": 0, "decline": 0, "ignore": 0, "too_late": 0, "failed": 0}

    def answer(self, status, headers):
        with self.lock:
            self.statuses[status] = self.statuses.get(status, 0) + 1
            if headers and headers.get("X-Registration-Function"):
                self.functions.add(headers.get("X-Registration-Function"))

    def count(self, status):
        with self.lock:
            return self.statuses.get(status, 0)


class Client:
    def __init__(self, base, insecure, retries, stats):
        self.base = base.rstrip("/")
        self.retries = retries
        self.stats = stats
        context = ssl.create_default_context()
        if insecure:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        self.opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=context))

    def call(self, method, path, body=None, headers=None, timeout=35):
        ask = urllib.request.Request(self.base + path, data=body, method=method, headers=headers or {})
        try:
            with self.opener.open(ask, timeout=timeout) as answer:
                return answer.status, answer.read(), answer.headers
        except urllib.error.HTTPError as error:
            return error.code, error.read(), error.headers
        except (OSError, ValueError) as error:
            return 0, str(error).encode(), {}

    def ask(self, method, path, body=None, headers=None):
        """One request as the page sends it, repeated after 429, 503 or a broken connection with exponential
        backoff and full jitter. Returns the status, the JSON, the seconds with all retries and the retries"""
        began = time.monotonic()
        merged = {"Accept": "application/json", "Content-Type": "application/json"}
        merged.update(headers or {})
        for attempt in range(self.retries + 1):
            status, data, answer_headers = self.call(method, path, body, merged)
            self.stats.answer(status, answer_headers)
            if status in REFUSED and attempt < self.retries:
                time.sleep(random.uniform(0, min(8.0, 0.5 * 2 ** attempt)))
                continue
            try:
                parsed = json.loads(data) if data else None
            except ValueError:
                parsed = None
            return status, parsed, time.monotonic() - began, attempt


class Family:
    def __init__(self, number, run):
        self.id = os.urandom(8).hex()
        self.token = os.urandom(16).hex()
        self.email = f"lasttest-{run}-{number}@example.com"
        self.last = random.choice(LAST_NAMES)
        self.results = []
        self.registered = False
        self.waiting = False
        self.decided = set()
        self.final = []

    def register(self, client, stats):
        status, offers, _, _ = client.ask("GET", "/api/offers")
        if status != 200 or not offers:
            with stats.lock:
                stats.failed[f"offers {status}"] = stats.failed.get(f"offers {status}", 0) + 1
            return
        year = offers["year"]
        waitlist = bool(offers.get("waitlist"))
        children = []
        for first in random.sample(FIRST_NAMES, random.choice([1, 1, 2, 2, 2, 3])):
            birth = random.randint(year - 13, year - 5)
            age = year - birth
            # The page shows only courses that fit the age and still have free places, with the waiting
            # list also the full ones
            fitting = [offer["id"] for offer in offers["offers"] if (offer["free"] > 0 or waitlist)
                       and offer["min_age"] <= age and (offer["max_age"] is None or age <= offer["max_age"])]
            if fitting:
                chosen = random.sample(fitting, min(len(fitting), random.randint(1, 3)))
                children.append({"first": first, "last": self.last, "year": birth, "offers": chosen})
        if not children:
            # Every course that fits the children is full, the page offers them nothing to choose
            with stats.lock:
                stats.nothing += 1
            return
        body = json.dumps({"family": self.id, "token": self.token, "email": self.email, "lang": "de",
                           "children": children}).encode()
        status, answer, seconds, retries = client.ask("POST", "/api/registrations", body)
        with stats.lock:
            stats.retries += retries
            if status == 200 and answer:
                stats.registrations.append(seconds)
                stats.window.append(seconds)
                self.registered = True
                self.results = answer["results"]
                self.waiting = any(item["result"] == "waiting" for item in self.results)
                for item in self.results:
                    stats.results[item["result"]] = stats.results.get(item["result"], 0) + 1
            else:
                key = f"{status} {(answer or {}).get('error') or (answer or {}).get('message') or ''}".strip()
                stats.failed[key] = stats.failed.get(key, 0) + 1
        if self.registered:
            self.page(client)

    def page(self, client, whole=False):
        status, answer, _, _ = client.ask("GET", f"/api/families/{self.id}", headers={"Authorization": "Bearer " + self.token})
        if whole:
            return answer if status == 200 and answer else None
        return answer["registrations"] if status == 200 and answer else None

    def follow(self, client, stats, accept, decline):
        """Looks for offers of the waiting list and answers each of them once, or lets it pass"""
        page = self.page(client, whole=True)
        if not page:
            return
        for entry in page.get("waiting", []):
            mark = (entry["offer"]["id"], entry["child"], entry.get("deadline"))
            if entry["status"] != "offered" or not entry.get("deadline") or mark in self.decided:
                continue
            self.decided.add(mark)
            roll = random.random()
            word = "accept" if roll < accept else "decline" if roll < accept + decline else None
            with stats.lock:
                stats.offers["seen"] += 1
                stats.offers[word or "ignore"] += 1
            if word is None:
                continue
            path = f"/api/families/{self.id}/waiting/{entry['offer']['id']}/{entry['child']}"
            status, answer, _, _ = client.ask("POST", path, json.dumps({"answer": word}).encode(),
                                              headers={"Authorization": "Bearer " + self.token})
            if status != 200:
                with stats.lock:
                    stats.offers[word] -= 1
                    stats.offers["too_late" if status == 409 else "failed"] += 1

    def cancel(self, client, stats):
        registrations = [entry for entry in self.page(client) or [] if entry["status"] == "registered"]
        if not registrations:
            return
        entry = random.choice(registrations)
        path = f"/api/families/{self.id}/registrations/{entry['offer']['id']}/{entry['child']}"
        status, _, _, _ = client.ask("DELETE", path, headers={"Authorization": "Bearer " + self.token})
        with stats.lock:
            if status == 200:
                stats.cancelled += 1
            else:
                stats.cancel_failed[status] = stats.cancel_failed.get(status, 0) + 1


def confirmations(client, families, wait, stop):
    """Looks at the pages of the families until every registration and cancellation carries its
    confirmation, returns the delays and the time of the last registration and the last confirmation"""
    pending = [family for family in families if family.registered]
    delays, last_registered, last_confirmed, open_count = [], None, None, 0
    deadline = time.monotonic() + wait
    while pending and not stop.is_set():
        still, lock = [], threading.Lock()

        def look(chunk):
            for family in chunk:
                registrations = family.page(client)
                done = registrations is not None and all(
                    entry.get("cancel_confirmed") if entry["status"] == "cancelled" else entry.get("confirmed")
                    for entry in registrations)
                with lock:
                    if not done:
                        still.append(family)
                    else:
                        family.final = registrations
        chunks = [pending[index::8] for index in range(8)]
        threads = [threading.Thread(target=look, args=(chunk,), daemon=True) for chunk in chunks]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        pending = still
        open_count = len(pending)
        if not pending or time.monotonic() > deadline:
            break
        stop.wait(10)
    for family in families:
        for entry in family.final:
            stamps = [(entry.get("registered"), entry.get("confirmed"))]
            if entry["status"] == "cancelled":
                stamps.append((entry.get("cancelled"), entry.get("cancel_confirmed")))
            for begun, ended in stamps:
                if begun and ended:
                    delays.append((parse(ended) - parse(begun)).total_seconds())
                    last_registered = max(last_registered or parse(begun), parse(begun))
                    last_confirmed = max(last_confirmed or parse(ended), parse(ended))
    return delays, last_registered, last_confirmed, open_count


def places(client, password):
    """Compares the places of every course with its counter and with the list of the team"""
    login = {"Authorization": "Basic " + base64.b64encode(f"team:{password}".encode()).decode()}
    status, overview, _, _ = client.ask("GET", "/team/api/overview", headers=login)
    if status != 200 or not overview:
        return None, f"the overview of the team answered {status}"
    overbooked, differ = [], []
    for offer in overview["offers"]:
        held, waiting = offer.get("held", 0), offer.get("waiting", 0)
        if offer["taken"] + held > offer["capacity"]:
            overbooked.append(f"{offer['id']} {offer['taken']}+{held}/{offer['capacity']}")
        # Nobody may pass a child on the waiting list, so a free place with children that wait is a fault
        if offer["free"] > 0 and waiting > 0:
            overbooked.append(f"{offer['id']} {offer['free']} free while {waiting} wait")
        status, listed, _, _ = client.ask("GET", f"/team/api/offers/{offer['id']}", headers=login)
        if status != 200 or listed is None or len(listed["registrations"]) != offer["taken"]:
            differ.append(f"{offer['id']} counter {offer['taken']}, list "
                          f"{len(listed['registrations']) if listed else status}")
    return overview, (overbooked, differ)


def main():
    parser = argparse.ArgumentParser(description="Opening of the registration for the Ferienpass of Hinterbüel")
    parser.add_argument("url", help="address of the HTTP API, for example https://abc123.execute-api.us-east-1.amazonaws.com")
    parser.add_argument("--password", default=os.environ.get("REGISTRATION_PASSWORD", ""),
                        help="password of the team, otherwise from REGISTRATION_PASSWORD")
    parser.add_argument("--insecure", action="store_true", help="accept a self-signed certificate")
    parser.add_argument("--minutes", type=float, default=15, help="length of the morning")
    parser.add_argument("--before", type=float, default=2, help="minutes before the registration opens")
    parser.add_argument("--peak", type=float, default=5, help="minutes in which the families register")
    parser.add_argument("--families", type=int, default=200, help="families that register at the peak")
    parser.add_argument("--browse", type=float, default=10, help="parents per minute who look at the courses before")
    parser.add_argument("--cancel", type=float, default=0.15, help="share of the families that cancel a course afterwards")
    parser.add_argument("--retries", type=int, default=6, help="retries after 429, 503 or a broken connection")
    parser.add_argument("--wait", type=float, default=5, help="minutes to wait for the last confirmations")
    parser.add_argument("--poll", type=float, default=30, help="seconds between two looks at the page with the waiting list")
    parser.add_argument("--accept", type=float, default=0.6, help="share of the offers of the waiting list that families accept")
    parser.add_argument("--decline", type=float, default=0.15, help="share of the offers that families decline")
    args = parser.parse_args()
    if not args.password:
        sys.exit("The password of the team is missing, set REGISTRATION_PASSWORD or use --password")
    if args.before + args.peak > args.minutes:
        sys.exit("--before and --peak together must not be longer than --minutes")
    if args.accept + args.decline > 1:
        sys.exit("--accept and --decline together must not be more than 1")

    stats = Stats()
    client = Client(args.url, args.insecure, args.retries, stats)
    status, _, _, _ = client.ask("GET", "/healthz")
    if status != 200:
        sys.exit(f"The API answered {status} on /healthz, check the address")
    run = datetime.datetime.now().strftime("%H%M")
    families = [Family(number, run) for number in range(1, args.families + 1)]
    total, opens, closes = args.minutes * 60, args.before * 60, (args.before + args.peak) * 60
    began = time.monotonic()
    stop = threading.Event()

    def at(moment):
        stop.wait(max(0.0, began + moment - time.monotonic()))
        return not stop.is_set()

    def browse():
        moment = 0.0
        while args.browse > 0:
            moment += random.expovariate(args.browse / 60)
            if moment >= opens or not at(moment):
                return
            client.ask("GET", "/api/offers")

    def rush(family):
        # Most families wait for the opening, half of them arrive in the first quarter of the peak
        if at(opens + (closes - opens) * random.random() ** 2):
            with stats.lock:
                stats.started += 1
            family.register(client, stats)

    def afterwards():
        chosen = [family for family in families if random.random() < args.cancel]
        moments = sorted(random.uniform(closes, total) for _ in chosen)
        for family, moment in zip(chosen, moments):
            if at(moment) and family.registered:
                family.cancel(client, stats)

    def offers():
        # Cancellations come after the peak, so the families with waiting children look from then on
        moment = closes
        while at(moment) and moment < total:
            waiting = [family for family in families if family.waiting]
            chunks = [waiting[index::8] for index in range(8)]
            pool = [threading.Thread(target=lambda chunk: [family.follow(client, stats, args.accept, args.decline)
                                                           for family in chunk], args=(chunk,), daemon=True)
                    for chunk in chunks if chunk]
            for thread in pool:
                thread.start()
            for thread in pool:
                thread.join()
            moment += args.poll

    threads = [threading.Thread(target=browse, daemon=True), threading.Thread(target=afterwards, daemon=True),
               threading.Thread(target=offers, daemon=True)]
    threads += [threading.Thread(target=rush, args=(family,), daemon=True) for family in families]
    for thread in threads:
        thread.start()

    print(f"{args.families} families, the registration opens after {args.before:g} min and the peak lasts "
          f"{args.peak:g} min of {args.minutes:g}", flush=True)
    print("time   phase    families  requests   429   503  failed  registered  full   p50 s  p95 s", flush=True)
    try:
        tick = 0
        while True:
            tick += 10
            stop.wait(max(0.0, began + tick - time.monotonic()))
            moment = time.monotonic() - began
            with stats.lock:
                window, stats.window = stats.window, []
                phase = "before" if moment < opens else "peak" if moment < closes else "after"
                print(f"{clock(moment):>5}  {phase:<7} {stats.started:>9} {sum(stats.statuses.values()):>9} "
                      f"{stats.statuses.get(429, 0):>5} {stats.statuses.get(503, 0):>5} {sum(stats.failed.values()):>7} "
                      f"{stats.results.get('registered', 0):>11} {stats.results.get('full', 0):>5} "
                      f"{quantile(window, 0.5):>7.2f} {quantile(window, 0.95):>6.2f}", flush=True)
            if moment >= total and not any(thread.is_alive() for thread in threads):
                break
    except KeyboardInterrupt:
        stop.set()
        print("Stopped by hand", flush=True)

    print("Waiting for the confirmations", flush=True)
    delays, last_registered, last_confirmed, open_count = confirmations(client, families, args.wait * 60, stop)
    overview, problems = places(client, args.password)

    registered = [family for family in families if family.registered]
    print()
    print(f"Opening of {args.minutes:g} minutes with {args.families} families")
    print(f"  requests          {sum(stats.statuses.values())}, " + ", ".join(
        f"{count} x {status if status else 'no connection'}" for status, count in sorted(stats.statuses.items())))
    print(f"  registrations     {stats.started} families came, {len(registered)} answered 200, {stats.nothing} found "
          f"no free course for their children, {sum(stats.failed.values())} failed for good, {stats.retries} retries")
    if stats.failed:
        print("  failed for good   " + ", ".join(f"{count} x {key}" for key, count in sorted(stats.failed.items())))
    print("  result            " + ", ".join(f"{count} {result}" for result, count in sorted(stats.results.items())))
    print(f"  registration      p50 {quantile(stats.registrations, 0.5):.2f} s, p95 "
          f"{quantile(stats.registrations, 0.95):.2f} s, longest {max(stats.registrations or [0]):.2f} s with retries")
    print(f"  cancellations     {stats.cancelled}" + (
        ", failed " + ", ".join(f"{count} x {status}" for status, count in stats.cancel_failed.items())
        if stats.cancel_failed else ""))
    if any(family.waiting for family in families):
        offered = stats.offers
        print(f"  waiting list      {stats.results.get('waiting', 0)} children went on it, {offered['seen']} offers seen, "
              f"{offered['accept']} accepted, {offered['decline']} declined, {offered['ignore']} left to expire, "
              f"{offered['too_late']} answers too late, {offered['failed']} failed")
    if delays:
        print(f"  confirmations     {len(delays)} in the outbox, delay p50 {quantile(delays, 0.5):.1f} s, "
              f"p95 {quantile(delays, 0.95):.1f} s, longest {max(delays):.1f} s, the last one "
              f"{(last_confirmed - last_registered).total_seconds():.0f} s after the last registration")
    if open_count:
        print(f"  open              {open_count} families still wait for a confirmation after {args.wait:g} min")
    if overview is None:
        print(f"  places            not checked, {problems}")
    else:
        overbooked, differ = problems
        totals = overview["totals"]
        print(f"  places            {totals['taken']} of {totals['capacity']} taken, "
              f"{totals['full']} courses fully booked, "
              f"{len(overbooked)} overbooked or passed, counter and list differ in {len(differ)} courses")
        if overview.get("waitlist"):
            print(f"                    {totals.get('waiting', 0)} children still wait, {totals.get('held', 0)} places on offer")
        for line in overbooked + differ:
            print(f"                    {line}")
    print(f"  function versions {', '.join(sorted(stats.functions)) or 'none seen'}")


if __name__ == "__main__":
    main()
