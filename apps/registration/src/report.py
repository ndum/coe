"""Function report of the registration portal, called by EventBridge Scheduler every morning.

It writes two lists into the bucket under reports/<day>/, the day in Bern when it runs:
registrations.csv with the registrations, cancellations and waiting lists of the 24 hours before,
and occupancy.csv with the places and waiting lists per course. A second run on the same day writes the same files
again. Then it sends the counts through SNS, without names, because an e-mail is no place for them.

The event of the schedule may name the end of the 24 hours as {"at": "2027-07-05T04:00:00Z"}, a run
with the CLI does the same. The lists use semicolons and start with a byte order mark, so a
spreadsheet in Switzerland opens them with umlauts in columns.
"""
import csv
import datetime
import io

import common

PARTS = None
log = common.log


def handler(event, context):
    global PARTS
    if PARTS is None:
        PARTS = common.Parts()
    moment = common.now()
    if isinstance(event, dict) and event.get("at"):
        moment = common.parse_stamp(event["at"])
    return report(PARTS, moment)


def cell(value):
    """A spreadsheet must not take a name for a formula"""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def table(rows, columns):
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";", lineterminator="\r\n")
    writer.writerow(columns)
    for row in rows:
        writer.writerow([cell(value) for value in row])
    return "﻿" + out.getvalue()


def report(parts, moment):
    lang = parts.lang
    text = common.TEXT[lang]
    catalogue = parts.files.catalogue()
    start = moment - datetime.timedelta(hours=24)
    entries = []
    for day in sorted({common.bern_day(start), common.bern_day(moment)}):
        entries += parts.store.query(f"day#{day}", between=(common.stamp(start), common.stamp(moment) + "~"))
    entries.sort(key=lambda entry: entry["sk"])
    rows = []
    for entry in entries:
        offer = catalogue["index"].get(entry["offer"])
        at = common.bern_time(common.parse_stamp(entry["at"]))
        rows.append([at.strftime("%Y-%m-%d %H:%M:%S"), text["kinds"].get(entry["kind"], entry["kind"]), entry["offer"],
                     offer["title"][lang] if offer else "", offer["date"] if offer else "", entry["first"],
                     entry["last"], entry["year"], entry["email"], entry["family"]])
    counters = parts.store.counters([offer["id"] for offer in catalogue["offers"]])
    places = []
    for offer in catalogue["offers"]:
        counter = counters[offer["id"]]
        times = text["time"].format(start=common.clock(offer["start"], lang), end=common.clock(offer["end"], lang))
        places.append([offer["id"], offer["title"][lang], offer["date"], times, offer["place"], offer["capacity"],
                       counter["taken"] - counter["held"], counter["held"], max(0, offer["capacity"] - counter["taken"]),
                       counter["waiting"]])
    day = common.bern_day(moment)
    prefix = f"reports/{day}/"
    parts.files.put(prefix + "registrations.csv", table(rows, text["columns_registrations"]), "text/csv; charset=utf-8")
    parts.files.put(prefix + "occupancy.csv", table(places, text["columns_occupancy"]), "text/csv; charset=utf-8")
    kinds = [entry["kind"] for entry in entries]
    counts = {"registered": kinds.count("registered"), "cancelled": kinds.count("cancelled"),
              "taken": sum(counter["taken"] - counter["held"] for counter in counters.values()),
              "capacity": sum(offer["capacity"] for offer in catalogue["offers"]),
              "full": sum(1 for offer in catalogue["offers"] if counters[offer["id"]]["taken"] >= offer["capacity"]),
              "offers": len(catalogue["offers"]), "waiting": kinds.count("waiting"), "moved_up": kinds.count("moved_up"),
              "listed": sum(counter["waiting"] for counter in counters.values())}
    shown = common.long_date(day, lang)
    clock = common.clock(common.bern_time(moment).strftime("%H:%M"), lang)
    message = text["report_message"].format(day=shown, time=clock, prefix=prefix, **counts)
    # The lines of the waiting list appear only where it is in use
    if counts["waiting"] or counts["moved_up"] or counts["listed"]:
        message += text["report_waitlist"].format(**counts)
    parts.topic.publish(TopicArn=parts.settings["topic"] or "memory", Subject=text["report_subject"].format(day=shown),
                        Message=message)
    log.info("REPORT %s %s", day, " ".join(f"{name}={value}" for name, value in counts.items()))
    return dict(counts, day=day, files=[prefix + "registrations.csv", prefix + "occupancy.csv"])
