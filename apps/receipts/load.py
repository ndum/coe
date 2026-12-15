#!/usr/bin/env python3
"""Load generator for the receipts of Treuhand Aaregg, it needs only the standard library of Python.

Without options it plays the end of a month compressed into 15 minutes. In the first five minutes
a client hands in a receipt now and then, in the next five 30 clients hand in 20 receipts each, a
few files at a time, and in the last five it is quiet again. The script creates the mandates of the
test with the password of the overview, builds fictitious receipts as PDF and PNG and sends some of
them twice, so the worker finds duplicates. Every ten seconds it prints the receipts handed in, the
queue, the receipts done, the workers and p50 and p95 of the time from upload to result. At the end
it waits until every receipt is done and sums up.

    python3 load.py https://<address of the load balancer> --insecure
    python3 load.py https://<address> --insecure --minutes 6 --clients 10 --receipts 10
    python3 load.py https://<address> --insecure --damaged 5

The password of the overview comes from the variable RECEIPTS_PASSWORD or from --password. A load
balancer with a self-signed certificate needs --insecure, as curl needs -k.
"""
import argparse
import base64
import datetime
import http.cookiejar
import io
import itertools
import json
import os
import random
import ssl
import struct
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

FINAL = ("recorded", "duplicate", "rejected")
# Fictitious shops and their goods. Their streets do not exist in Bern and carry no house number, the UID is a
# sample, and every receipt says that it is a test
VENDORS = [
    ("Papeterie Aarehof", "Tintenweg, 3011 Bern", [("Druckerpapier A4", 9.90), ("Ordner breit", 5.40),
                                                       ("Kugelschreiber", 2.20), ("Notizblock A5", 3.80)]),
    ("Bäckerei Lorrainebrücke", "Mehlgasse, 3013 Bern", [("Gipfeli", 1.60), ("Zopf 500 g", 6.80),
                                                                 ("Kaffee", 4.50), ("Sandwich", 7.90)]),
    ("Garage Wankdorffeld", "Kolbenweg, 3014 Bern", [("Ölwechsel", 89.00), ("Scheibenwischer", 34.50),
                                                                  ("Reifenwechsel", 60.00)]),
    ("Druckerei Marzilibad", "Letterngasse, 3005 Bern", [("Visitenkarten 250 Stk.", 48.00), ("Flyer A5", 120.00),
                                                           ("Couverts C5", 18.50)]),
    ("Bürobedarf Bümplizplatz", "Bürogasse, 3018 Bern", [("Toner schwarz", 79.00), ("Bostitch", 14.90),
                                                               ("Archivschachtel", 6.20), ("USB-Stick", 12.00)]),
    ("Restaurant Altenbergsteg", "Suppenweg, 3013 Bern", [("Mittagsmenü", 19.50), ("Mineralwasser", 4.80),
                                                                    ("Espresso", 4.20)]),
]
VAT = 8.1


def receipt_pdf(number, day):
    """A one-page PDF with the text of a receipt, built without libraries"""
    vendor, address, goods = random.choice(VENDORS)
    lines, total = [], 0.0
    for name, price in random.sample(goods, random.randint(1, len(goods))):
        quantity = random.randint(1, 4)
        total += quantity * price
        lines.append(f"{name:<24}{quantity:>3} x {price:>7.2f} {quantity * price:>9.2f}")
    vat = total * VAT / (100 + VAT)
    text = [vendor, address, "MWST-Nr. CHE-123.456.789 MWST", f"Quittung Nr. {number}",
            f"Datum: {day:%d.%m.%Y}", ""] + lines + ["", f"{'Total CHF':<36}{total:>9.2f}",
                                                    f"{'davon MWST ' + str(VAT) + ' %':<36}{vat:>9.2f}", "",
                                                    "Testbeleg, keine echte Rechnung"]
    escaped = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in text]
    stream = "BT /F1 11 Tf 60 780 Td 15 TL " + " ".join(f"({line}) Tj T*" for line in escaped) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for index, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{index} 0 obj\n{body}\nendobj\n".encode("latin-1"))
    start = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return out.getvalue()


def damaged_pdf(number, day):
    """A receipt that broke off before its end, without the table and the trailer of the PDF"""
    data = receipt_pdf(number, day)
    return data[:data.rindex(b"xref\n0 ")]


def receipt_png(width=420, height=240):
    """A photo of a receipt in grey, the random lines make every picture a file of its own"""
    lines = set(random.sample(range(height), min(12, height)))
    rows = b"".join(b"\x00" + (b"\x50" if row in lines else b"\xf4") * width for row in range(height))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def multipart(fields, files):
    boundary = "receipts" + os.urandom(8).hex()
    out = io.BytesIO()
    for name, value in fields:
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    for name, filename, content_type, data in files:
        out.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'
                  f"Content-Type: {content_type}\r\n\r\n".encode())
        out.write(data)
        out.write(b"\r\n")
    out.write(f"--{boundary}--\r\n".encode())
    return out.getvalue(), "multipart/form-data; boundary=" + boundary


def quantile(values, part):
    values = sorted(values)
    return values[min(len(values) - 1, int(part * len(values)))] if values else 0.0


def parse(text):
    return datetime.datetime.strptime(text.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S.%f%z")


def clock(seconds):
    return f"{int(seconds // 60):02d}:{int(seconds % 60):02d}"


def span(seconds):
    return f"{int(seconds // 60)} min {int(seconds % 60):02d} s" if seconds >= 60 else f"{seconds:.0f} s"


class Client:
    """HTTP with a cookie jar of its own, as one browser"""

    def __init__(self, base, insecure):
        self.base = base.rstrip("/")
        context = ssl.create_default_context()
        if insecure:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
                                                  urllib.request.HTTPSHandler(context=context))

    def call(self, method, path, body=None, headers=None, timeout=60):
        url = path if path.startswith("http") else self.base + path
        ask = urllib.request.Request(url, data=body, method=method, headers=headers or {})
        began = time.monotonic()
        try:
            with self.opener.open(ask, timeout=timeout) as answer:
                return answer.status, answer.read(), answer.headers, time.monotonic() - began
        except urllib.error.HTTPError as error:
            return error.code, error.read(), error.headers, time.monotonic() - began
        except (OSError, ValueError) as error:
            return 0, str(error).encode(), {}, time.monotonic() - began


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.receipts = {}
        self.requests = 0
        self.failed = 0
        self.refused = 0
        self.uploads = []
        self.window = []
        self.apis = set()
        self.errors = {}

    def sent(self, mandate, phase, status, body, headers, seconds, damaged):
        with self.lock:
            self.requests += 1
            if headers and headers.get("X-Receipts-Instance"):
                self.apis.add(headers.get("X-Receipts-Instance"))
            if status != 201:
                self.failed += 1
                key = str(status) if status else body.decode(errors="replace")[:80]
                self.errors[key] = self.errors.get(key, 0) + 1
                return
            self.uploads.append(seconds)
            self.window.append(seconds)
            answer = json.loads(body)
            self.refused += len(answer.get("refused", []))
            for item in answer.get("accepted", []):
                self.receipts[item["receipt"]] = {"mandate": mandate, "phase": phase, "damaged": damaged,
                                                  "status": "received"}


class Mandate:
    def __init__(self, base, insecure, link):
        self.client = Client(base, insecure)
        self.id = urllib.parse.urlparse(link).path.rsplit("/", 1)[-1]
        self.path = f"/mandate/{self.id}"
        self.earlier = []
        # The link sets the cookie of the mandate, as in a browser
        status, _, _, _ = self.client.call("GET", link)
        if status != 200:
            raise RuntimeError(f"the link of mandate {self.id} answered {status}")

    def hand_in(self, stats, phase, count, numbers, day, duplicates, images, damaged=0):
        files = []
        for _ in range(count):
            if self.earlier and random.random() < duplicates:
                files.append(random.choice(self.earlier))
                continue
            number = next(numbers)
            if random.random() < images:
                files.append(("files", f"receipt-{number}.png", "image/png", receipt_png()))
            else:
                files.append(("files", f"receipt-{number}.pdf", "application/pdf", receipt_pdf(number, day)))
            self.earlier.append(files[-1])
        for _ in range(damaged):
            number = next(numbers)
            files.append(("files", f"receipt-{number}.pdf", "application/pdf", damaged_pdf(number, day)))
        category = random.choice(["invoice", "receipt", "receipt", "expenses", "other"])
        body, kind = multipart([("category", category)], files)
        status, answer, headers, seconds = self.client.call(
            "POST", self.path + "/receipts", body, {"Content-Type": kind, "Accept": "application/json"})
        stats.sent(self.id, phase, status, answer, headers, seconds, damaged > 0)

    def receipts(self):
        status, body, _, _ = self.client.call("GET", self.path + "/receipts.json", headers={"Accept": "application/json"})
        return json.loads(body)["receipts"] if status == 200 else None


def main():
    parser = argparse.ArgumentParser(description="End of the month for the receipts of Treuhand Aaregg")
    parser.add_argument("url", help="address of the load balancer, for example https://coe-abc-alb-123.us-east-1.elb.amazonaws.com")
    parser.add_argument("--password", default=os.environ.get("RECEIPTS_PASSWORD", ""),
                        help="password of the overview, otherwise from RECEIPTS_PASSWORD")
    parser.add_argument("--insecure", action="store_true", help="accept a self-signed certificate")
    parser.add_argument("--minutes", type=float, default=15, help="length of the month end, the peak is the middle third")
    parser.add_argument("--clients", type=int, default=30, help="mandates that hand in receipts at the peak")
    parser.add_argument("--receipts", type=int, default=20, help="receipts per mandate at the peak")
    parser.add_argument("--quiet", type=float, default=6, help="receipts per minute before and after the peak")
    parser.add_argument("--duplicates", type=float, default=0.05, help="share of receipts that a mandate sends twice")
    parser.add_argument("--images", type=float, default=0.1, help="share of receipts as PNG instead of PDF")
    parser.add_argument("--damaged", type=int, default=0, help="damaged PDFs handed in during the peak")
    parser.add_argument("--wait", type=float, default=10, help="minutes to wait for the last receipts after the end")
    args = parser.parse_args()
    if not args.password:
        sys.exit("The password of the overview is missing, set RECEIPTS_PASSWORD or use --password")
    base = args.url.rstrip("/")
    office = Client(base, args.insecure)
    login = {"Authorization": "Basic " + base64.b64encode(f"treuhand:{args.password}".encode()).decode(),
             "Content-Type": "application/json", "Accept": "application/json"}
    run = datetime.datetime.now().strftime("%H%M")
    mandates = []
    for number in range(1, args.clients + 1):
        name = json.dumps({"name": f"Lasttest {run} {number:02d}"}).encode()
        status, body, _, _ = office.call("POST", "/office/mandates", name, login)
        if status != 201:
            sys.exit(f"The overview answered {status} when creating a mandate: {body.decode(errors='replace')[:200]}")
        mandates.append(Mandate(base, args.insecure, json.loads(body)["link"]))
    print(f"{len(mandates)} mandates of the test created, the month end runs {args.minutes:g} minutes", flush=True)

    stats = Stats()
    # Receipt numbers for all threads, next() of a count is safe in threads, a generator is not
    numbers = itertools.count(random.randint(1000, 9000) * 1000)
    today = datetime.date.today()
    day = today.replace(day=1) - datetime.timedelta(days=1)
    total = args.minutes * 60
    peak = (total / 3, total * 2 / 3)
    began = time.monotonic()
    stop = threading.Event()

    def at(moment):
        stop.wait(max(0.0, began + moment - time.monotonic()))
        return not stop.is_set()

    def quiet():
        moment = 0.0
        while moment < total:
            moment += random.expovariate(args.quiet / 60) if args.quiet > 0 else total
            if peak[0] <= moment < peak[1]:
                moment = peak[1]
                continue
            if moment < total and at(moment):
                phase = "before" if moment < peak[0] else "after"
                random.choice(mandates).hand_in(stats, phase, 1, numbers, day, args.duplicates, args.images)

    def rush(mandate, damaged):
        # The receipts of a mandate arrive in a few uploads of one to four files at random times
        left, plan = args.receipts, []
        while left > 0:
            count = min(left, random.randint(1, 4))
            plan.append((random.uniform(*peak), count, 0))
            left -= count
        plan += [(random.uniform(*peak), 0, 1) for _ in range(damaged)]
        for moment, count, broken in sorted(plan):
            if at(moment):
                mandate.hand_in(stats, "peak", count, numbers, day, args.duplicates, args.images, broken)

    broken = [0] * len(mandates)
    for _ in range(args.damaged):
        broken[random.randrange(len(mandates))] += 1
    threads = [threading.Thread(target=quiet, daemon=True)]
    threads += [threading.Thread(target=rush, args=(mandate, count), daemon=True) for mandate, count in zip(mandates, broken)]
    for thread in threads:
        thread.start()

    seen = {}
    workers_at_once = 0
    workers = set()
    empty_after = None
    latencies = {"all": [], "peak": []}
    header = "time   phase   uploads  errors  queue  in work  dead  done  workers  p50 s  p95 s  API tasks"
    print(header, flush=True)
    try:
        tick = 0
        while True:
            tick += 10
            stop.wait(max(0.0, began + tick - time.monotonic()))
            moment = time.monotonic() - began
            status, body, _, _ = office.call("GET", "/status", headers={"Accept": "application/json"})
            try:
                queue = json.loads(body)["backends"]["queue"]
            except (ValueError, KeyError):
                queue = {}
            done, finished_by = [], set()
            for mandate in mandates:
                for receipt in mandate.receipts() or []:
                    before = seen.get(receipt["receipt"])
                    seen[receipt["receipt"]] = receipt
                    if receipt["status"] in FINAL and (before is None or before["status"] not in FINAL):
                        if receipt.get("done"):
                            seconds = (parse(receipt["done"]) - parse(receipt["received"])).total_seconds()
                            done.append(seconds)
                            latencies["all"].append(seconds)
                            if stats.receipts.get(receipt["receipt"], {}).get("phase") == "peak":
                                latencies["peak"].append(seconds)
                        if receipt.get("worker"):
                            finished_by.add(receipt["worker"])
            workers |= finished_by
            workers_at_once = max(workers_at_once, len(finished_by))
            waiting = queue.get("visible", 0) + queue.get("in_flight", 0)
            if moment >= peak[1] and empty_after is None and queue.get("ok") and waiting == 0:
                empty_after = moment - peak[1]
            with stats.lock:
                uploads, stats.window = len(stats.window), []
                phase = "before" if moment < peak[0] else "peak" if moment < peak[1] else "after" if moment < total else "drain"
                print(f"{clock(moment):>5}  {phase:<7} {uploads:>7} {stats.failed:>7} {queue.get('visible', '-'):>6} "
                      f"{queue.get('in_flight', '-'):>8} {queue.get('dead_letter', '-'):>5} {len(done):>5} "
                      f"{len(finished_by):>8} {quantile(done, 0.5):>6.1f} {quantile(done, 0.95):>6.1f}  {len(stats.apis)}",
                      flush=True)
                open_receipts = [ident for ident, sent in stats.receipts.items()
                                 if seen.get(ident, sent)["status"] not in FINAL and not sent["damaged"]]
            if moment >= total and not any(thread.is_alive() for thread in threads):
                if not open_receipts and waiting == 0:
                    break
                if moment >= total + args.wait * 60:
                    print(f"Stopped waiting after {args.wait:g} min with {len(open_receipts)} open receipts and "
                          f"{waiting} messages in the queue", flush=True)
                    break
    except KeyboardInterrupt:
        stop.set()
        print("Stopped by hand", flush=True)

    states = {}
    for ident in stats.receipts:
        state = seen.get(ident, {}).get("status", "missing")
        states[state] = states.get(state, 0) + 1
    upload_p95 = quantile(stats.uploads, 0.95)
    print()
    print(f"Month end of {args.minutes:g} minutes with {len(mandates)} mandates")
    print(f"  handed in        {len(stats.receipts)} receipts in {stats.requests} requests, {stats.failed} failed "
          f"requests, {stats.refused} files refused, p95 of an upload {upload_p95:.2f} s")
    if stats.errors:
        print("  failed requests  " + ", ".join(f"{count} x {key}" for key, count in sorted(stats.errors.items())))
    print("  result           " + ", ".join(f"{count} {state}" for state, count in sorted(states.items())))
    print(f"  upload to result p50 {quantile(latencies['all'], 0.5):.1f} s, p95 {quantile(latencies['all'], 0.95):.1f} s, "
          f"at the peak p50 {quantile(latencies['peak'], 0.5):.1f} s, p95 {quantile(latencies['peak'], 0.95):.1f} s")
    print("  queue empty      " + (f"{span(empty_after)} after the end of the peak" if empty_after is not None else "not seen"))
    print(f"  workers          at most {workers_at_once} within ten seconds, {len(workers)} in all")
    print(f"  API tasks        {len(stats.apis)}: {', '.join(sorted(stats.apis))}")
    print(f"  missing          {states.get('missing', 0)} receipts that the API took but the list does not show")


if __name__ == "__main__":
    main()
