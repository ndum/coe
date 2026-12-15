#!/usr/bin/env python3
"""Runs the registration portal on this computer with everything in memory, to try the pages.

    python local.py                                   http://127.0.0.1:8080/ and /team
    python local.py --lang en --release 1.1 --limit 4
    python local.py --waitlist 2 --stats              with the waiting list and the statistics

The team signs in with the user team and the password of --password, REGISTRATION_TEAM_PASSWORD or
ferienpass. A confirmation follows a registration after a moment, as with the queue, and the
daily report runs every few minutes. --limit answers 429 as the throttle of the HTTP API does when
more requests run at once, so the retries of the page and of load.py show. --waitlist runs the
waiting list with a stand-in for the state machine and offers a free place for the given minutes,
--stats counts the day log with a stand-in for the stream of the table. The data is gone when the
program ends.
"""
import argparse
import http.server
import json
import os
import pathlib
import random
import sys
import threading
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

import common  # noqa: E402
import confirm  # noqa: E402
import memory  # noqa: E402
import report  # noqa: E402
import stats  # noqa: E402
import web  # noqa: E402


class Context:
    function_version = "local"


def gateway_error(status, message):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps({"message": message})}


def main():
    parser = argparse.ArgumentParser(description="Registration portal of the Ferienpass on this computer")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--lang", choices=["de", "en"], default="de")
    parser.add_argument("--release", choices=sorted(common.RELEASES), default="1.0")
    parser.add_argument("--password", default=os.environ.get("REGISTRATION_TEAM_PASSWORD", "ferienpass"),
                        help="password of the team, otherwise from REGISTRATION_TEAM_PASSWORD or ferienpass")
    parser.add_argument("--work", type=int, default=0, help="milliseconds of work per registration, as WORK_MS")
    parser.add_argument("--limit", type=int, default=0, help="requests at once before 429, 0 for no limit")
    parser.add_argument("--delay", type=float, default=2.0, help="seconds until a confirmation, on average")
    parser.add_argument("--report", type=float, default=5.0, help="minutes between daily reports, 0 for none")
    parser.add_argument("--owner", default="", help="personal code shown in the footer")
    parser.add_argument("--waitlist", type=float, default=0, help="minutes to accept a free place, 0 for no waiting list")
    parser.add_argument("--stats", action="store_true", help="count the day log as the function stats does")
    parser.add_argument("--quiet", action="store_true", help="do not print requests and confirmations")
    args = parser.parse_args()

    def deliver(message):
        # The queue hands the message to confirm a moment later, in a thread of its own
        def later():
            time.sleep(args.delay * random.uniform(0.5, 1.5))
            answer = confirm.handler({"Records": [{"messageId": message["MessageId"], "body": message["Body"]}]}, Context())
            if answer["batchItemFailures"]:
                print("confirmation failed, see the error above", flush=True)
            elif not args.quiet:
                key = confirm.outbox_key(json.loads(message["Body"]))
                written = parts.files.read(key)
                if written is not None:
                    print(f"\n----- {key}\n{written.decode('utf-8')}-----", flush=True)
        threading.Thread(target=later, daemon=True).start()

    env = {"REGISTRATION_LANG": args.lang, "REGISTRATION_RELEASE": args.release, "REGISTRATION_TEAM_PASSWORD": args.password,
           "WORK_MS": str(args.work), "REGISTRATION_OWNER": args.owner}
    if args.waitlist > 0:
        env["REGISTRATION_STATE_MACHINE"] = "memory"
    parts = common.Parts(env=env, clients={"sqs": memory.MemorySqs(deliver)})
    web.PARTS = confirm.PARTS = report.PARTS = stats.PARTS = parts
    if args.waitlist > 0:
        machine = memory.MemoryMachine(parts.store.client, parts.store.table, parts.queue, "memory", args.waitlist * 60)
        parts.clients["stepfunctions"] = machine

        def deadlines():
            # The timeout of the state ends an offer whose deadline has passed
            while True:
                time.sleep(1)
                machine.expire()
        threading.Thread(target=deadlines, daemon=True).start()
    if args.stats:
        stream, stream_lock = [], threading.Lock()

        def record(table, change):
            # The filter of the event source mapping: new entries of the day log only
            if change["eventName"] == "INSERT" and change["dynamodb"]["Keys"]["pk"]["S"].startswith("day#"):
                with stream_lock:
                    stream.append(change)
        parts.store.client.listeners.append(record)

        def counting():
            while True:
                time.sleep(2)
                with stream_lock:
                    batch = stream[:100]
                    del stream[:100]
                if batch:
                    answer = stats.handler({"Records": batch}, Context())
                    if answer["batchItemFailures"]:
                        print("counting failed, see the error above", flush=True)
        threading.Thread(target=counting, daemon=True).start()

    def reports():
        while True:
            time.sleep(args.report * 60)
            result = report.handler({}, Context())
            message = parts.topic.published[-1]
            print(f"\n----- report {', '.join(result['files'])}\n{message['subject']}\n{message['message']}\n-----", flush=True)

    if args.report > 0:
        threading.Thread(target=reports, daemon=True).start()
    slots = threading.BoundedSemaphore(args.limit) if args.limit > 0 else None

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def answer(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length).decode("utf-8", "replace") if length else ""
            path, _, query = self.path.partition("?")
            # The event has the form of an HTTP API with the payload format 2.0
            headers = {key.lower(): value for key, value in self.headers.items()}
            headers["x-forwarded-proto"] = "http"
            event = {"version": "2.0", "rawPath": path, "rawQueryString": query, "headers": headers, "body": body,
                     "isBase64Encoded": False,
                     "requestContext": {"http": {"method": self.command, "path": path},
                                        "domainName": self.headers.get("Host", f"{args.host}:{args.port}")}}
            if slots is not None and not slots.acquire(blocking=False):
                response = gateway_error(429, "Too Many Requests")
            else:
                try:
                    response = web.handler(event, Context())
                except Exception:
                    traceback.print_exc()
                    response = gateway_error(500, "Internal Server Error")
                finally:
                    if slots is not None:
                        slots.release()
            data = response["body"].encode("utf-8")
            self.send_response(response["statusCode"])
            for key, value in response["headers"].items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        do_GET = do_POST = do_DELETE = do_HEAD = do_PUT = do_PATCH = answer

        def log_message(self, form, *values):
            if not args.quiet:
                sys.stderr.write(f"{self.command} {self.path.split('#')[0]} {values[1] if len(values) > 1 else ''}\n")

    class Server(http.server.ThreadingHTTPServer):
        # Many connections at once wait in the queue of the socket, as behind an HTTP API
        request_queue_size = 256
        daemon_threads = True

    server = Server((args.host, args.port), Handler)
    extensions = [name for name, on in (("waiting list", args.waitlist > 0), ("statistics", args.stats)) if on]
    print(f"Registration on http://{args.host}:{args.port}/, the team on /team with the user {common.TEAM_USER}, "
          f"version {parts.version}{', with ' + ' and '.join(extensions) if extensions else ''}, stop with Ctrl+C", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
