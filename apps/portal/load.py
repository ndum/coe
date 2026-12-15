#!/usr/bin/env python3
"""Load generator for the member portal, it needs only the standard library of Python.

Several users send requests one after the other for a few minutes. Every ten seconds the script
prints how many requests succeeded, how long they took and which copies of the portal answered, so
a load test shows when a load balancer spreads the load and when an Auto Scaling group adds
instances.

    python3 load.py http://<address of the portal>/work
    python3 load.py http://<address of the portal>/work --users 40 --minutes 10
"""
import argparse
import collections
import threading
import time
import urllib.error
import urllib.request


class Stats:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.times = []
        self.errors = 0
        self.copies = collections.Counter()

    def add(self, seconds, ok, copy):
        with self.lock:
            if ok:
                self.times.append(seconds)
                self.copies[copy] += 1
            else:
                self.errors += 1

    def line(self, interval):
        with self.lock:
            times, errors, copies = sorted(self.times), self.errors, self.copies
            self.reset()
        total = len(times) + errors
        if not times:
            return f"{time.strftime('%H:%M:%S')}  {total / interval:6.1f} req/s  errors {errors}"

        def quantile(share):
            return times[min(len(times) - 1, int(share * len(times)))] * 1000
        spread = ", ".join(f"{name} {count}" for name, count in copies.most_common())
        return (f"{time.strftime('%H:%M:%S')}  {total / interval:6.1f} req/s  errors {100 * errors / total:4.1f} %"
                f"  p50 {quantile(0.5):5.0f} ms  p95 {quantile(0.95):5.0f} ms  copies {len(copies)}: {spread}")


def user(url, stop, stats):
    while time.monotonic() < stop:
        start = time.monotonic()
        try:
            with urllib.request.urlopen(url, timeout=10) as answer:
                answer.read()
                stats.add(time.monotonic() - start, True, answer.headers.get("X-Portal-Instance", "?"))
        except (urllib.error.URLError, OSError):
            stats.add(time.monotonic() - start, False, "")
            # A failed request comes back at once, the pause keeps the user from hammering a dead target
            time.sleep(0.5)


def main():
    parser = argparse.ArgumentParser(description="Load generator for the member portal")
    parser.add_argument("url", help="address of the portal with the path, for example http://203.0.113.10/work")
    parser.add_argument("--users", type=int, default=20, help="users who send requests at the same time (20)")
    parser.add_argument("--minutes", type=float, default=5, help="duration of the test in minutes (5)")
    parser.add_argument("--interval", type=int, default=10, help="seconds between two lines (10)")
    args = parser.parse_args()

    stats = Stats()
    stop = time.monotonic() + args.minutes * 60
    for _ in range(args.users):
        threading.Thread(target=user, args=(args.url, stop, stats), daemon=True).start()
    print(f"{args.users} users send requests to {args.url} for {args.minutes:g} minutes, Ctrl+C stops earlier")
    try:
        while time.monotonic() < stop:
            time.sleep(min(args.interval, max(0.0, stop - time.monotonic())))
            print(stats.line(args.interval), flush=True)
    except KeyboardInterrupt:
        print("stopped")


if __name__ == "__main__":
    main()
