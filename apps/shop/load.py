#!/usr/bin/env python3
"""Load generator for the web shop of Veloatelier Matte, it needs only the standard library of Python.

Without options it plays a spring Saturday compressed into 20 minutes: a few early visitors from
nine, the rush when the shop opens at ten, the peak from noon to two and a quieter afternoon until
five. Every user looks at the products, puts some into the cart and orders now and then, each with a
cookie of its own and half a second between two pages. Every ten seconds the script prints the time
of the Saturday, the users, the requests per second, the errors, p50 and p95 and which servers,
zones and versions answered. At the end it sums up the whole Saturday and the peak.

    python3 load.py http://<address of the load balancer>
    python3 load.py http://<address of the load balancer> --minutes 10 --peak 60
    python3 load.py http://<address of the load balancer> --users 20 --minutes 5
"""
import argparse
import collections
import http.cookiejar
import random
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

# Hour of the Saturday and share of the peak. The shop opens at ten, so the load jumps there
SATURDAY = [(9.0, 0.1), (10.0, 0.1), (10.0, 0.5), (12.0, 1.0), (14.0, 1.0), (17.0, 0.2)]
FIRST, LAST = SATURDAY[0][0], SATURDAY[-1][0]
PEAK = (12.0, 14.0)
PRODUCTS = range(1, 9)


def share(hour):
    """Share of the peak at an hour of the Saturday"""
    if hour < FIRST:
        return SATURDAY[0][1]
    for (start, low), (end, high) in zip(SATURDAY, SATURDAY[1:]):
        if start <= hour < end:
            return low + (high - low) * (hour - start) / (end - start)
    return SATURDAY[-1][1]


def clock(hour):
    return f"{int(hour):02d}:{int(hour % 1 * 60):02d}"


def quantile(times, part):
    return times[min(len(times) - 1, int(part * len(times)))] * 1000 if times else 0.0


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()
        self.all = []
        self.peak = []
        self.total = 0
        self.failed = 0
        self.orders = 0

    def reset(self):
        self.times = []
        self.errors = 0
        self.servers = collections.Counter()
        self.zones = collections.Counter()
        self.versions = collections.Counter()

    def add(self, seconds, answer, hour, ordered=False):
        with self.lock:
            self.total += 1
            if answer is None:
                self.errors += 1
                self.failed += 1
                return
            self.times.append(seconds)
            self.all.append(seconds)
            if hour is not None and PEAK[0] <= hour < PEAK[1]:
                self.peak.append(seconds)
            self.servers[answer.get("X-Shop-Instance", "?")] += 1
            self.zones[answer.get("X-Shop-Zone", "?")] += 1
            self.versions[answer.get("X-Shop-Version", "?")] += 1
            self.orders += ordered

    def line(self, label, users, interval):
        with self.lock:
            times, errors = sorted(self.times), self.errors
            servers, zones, versions = self.servers, self.zones, self.versions
            self.reset()
        count = len(times) + errors
        rate = 100 * errors / count if count else 0.0

        def shares(counter):
            whole = sum(counter.values()) or 1
            return ", ".join(f"{name} {100 * part / whole:.0f} %" for name, part in sorted(counter.items()))
        return (f"{label}  users {users:3d}  {count / interval:6.1f} req/s  errors {rate:4.1f} %"
                f"  p50 {quantile(times, 0.5):5.0f} ms  p95 {quantile(times, 0.95):5.0f} ms"
                f"  servers {len(servers)}  {shares(zones)}  {shares(versions)}")

    def summary(self, saturday):
        with self.lock:
            every, peak = sorted(self.all), sorted(self.peak)
            total, failed, orders = self.total, self.failed, self.orders
        rate = 100 * failed / total if total else 0.0
        lines = [f"total {total} requests, errors {rate:.2f} %, p95 {quantile(every, 0.95):.0f} ms, {orders} orders"]
        if saturday and peak:
            lines.append(f"peak from {clock(PEAK[0])} to {clock(PEAK[1])}: {len(peak)} requests, "
                         f"p50 {quantile(peak, 0.5):.0f} ms, p95 {quantile(peak, 0.95):.0f} ms")
        return "\n".join(lines)


class Shopper:
    """One visitor with a cookie of its own, so the shop keeps a cart for each visitor"""

    def __init__(self, url, stats, now):
        self.url = url.rstrip("/")
        self.stats = stats
        self.now = now
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.filled = False

    def request(self, path, form=None, ordered=False):
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        start = time.monotonic()
        try:
            with self.opener.open(self.url + path, data=data, timeout=10) as answer:
                answer.read()
                self.stats.add(time.monotonic() - start, answer.headers, self.now(), ordered)
                return True
        except (urllib.error.URLError, OSError):
            self.stats.add(time.monotonic() - start, None, self.now())
            # A failed request comes back at once, the pause keeps the user from hammering a dead target
            time.sleep(0.5)
            return False

    def visit(self, think):
        product = random.choice(PRODUCTS)
        steps = [("/", None), (f"/product/{product}", None)]
        if random.random() < 0.35:
            steps.append(("/cart", {"product": product, "quantity": 1}))
        for path, form in steps:
            ok = self.request(path, form)
            if form is not None and ok:
                self.filled = True
            time.sleep(think)
        # The POST of an order follows the redirect of the shop like a browser
        if self.filled and random.random() < 0.15 and self.request("/order", {}, ordered=True):
            self.filled = False
            time.sleep(think)


def main():
    parser = argparse.ArgumentParser(description="Load generator for the web shop of Veloatelier Matte")
    parser.add_argument("url", help="address of the shop, for example http://coe-abc-shop-123.us-east-1.elb.amazonaws.com")
    parser.add_argument("--minutes", type=float, default=20, help="duration in minutes (20)")
    parser.add_argument("--peak", type=int, default=40, help="users at the peak of the Saturday (40)")
    parser.add_argument("--users", type=int, help="a constant number of users instead of the Saturday")
    parser.add_argument("--think", type=float, default=0.5, help="seconds a user waits between two pages (0.5)")
    parser.add_argument("--interval", type=int, default=10, help="seconds between two lines (10)")
    args = parser.parse_args()

    saturday = args.users is None
    begin = time.monotonic()
    stop = begin + args.minutes * 60

    def hour():
        elapsed = min(1.0, (time.monotonic() - begin) / (args.minutes * 60))
        return FIRST + (LAST - FIRST) * elapsed if saturday else None

    def wanted():
        return max(1, round(args.peak * share(hour()))) if saturday else args.users

    stats = Stats()
    most = args.peak if saturday else args.users
    target = [wanted()]

    def user(number):
        shopper = Shopper(args.url, stats, hour)
        while time.monotonic() < stop:
            if number >= target[0]:
                time.sleep(0.2)
                continue
            shopper.visit(args.think)

    for number in range(most):
        threading.Thread(target=user, args=(number,), daemon=True).start()
    if saturday:
        print(f"A Saturday from {clock(FIRST)} to {clock(LAST)} in {args.minutes:g} minutes with up to {args.peak} users"
              f" on {args.url}, the shop opens at 10:00 after {args.minutes * 60 / (LAST - FIRST) / 60:.1f} minutes."
              " Ctrl+C stops earlier")
    else:
        print(f"{args.users} users visit {args.url} for {args.minutes:g} minutes, Ctrl+C stops earlier")
    try:
        next_line = begin + args.interval
        while time.monotonic() < stop:
            time.sleep(min(1.0, max(0.0, stop - time.monotonic())))
            target[0] = wanted()
            if time.monotonic() >= next_line:
                label = f"Sat {clock(hour())}" if saturday else time.strftime("%H:%M:%S")
                print(stats.line(label, target[0], args.interval), flush=True)
                next_line += args.interval
    except KeyboardInterrupt:
        print("stopped")
    print(stats.summary(saturday), flush=True)


if __name__ == "__main__":
    main()
