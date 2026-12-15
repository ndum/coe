"""Function stats of the registration portal, at the stream of the table.

The event source mapping filters the stream and hands it only new entries of the day log. For every
entry the function raises three counts in the same table, per hour in Bern, per course and per year
of birth, each with one number per kind of entry:

    stats  hour#2027-05-03T19   registered 41, waiting 3
    stats  offer#zirkus         registered 12, cancelled 1, waiting 5, moved_up 1
    stats  year#2016            registered 30

The overview of the team shows them. A stream delivers a record at least once, so the transaction of
an entry also marks it as counted and skips an entry that carries the mark already. A record that
fails returns its sequence number (ReportBatchItemFailures), Lambda then hands it and the records
after it again.
"""
import common

PARTS = None
log = common.log
KINDS = ("registered", "cancelled", "waiting", "moved_up")


def handler(event, context):
    global PARTS
    if PARTS is None:
        PARTS = common.Parts()
    counted = skipped = 0
    for record in event.get("Records", []):
        change = record.get("dynamodb") or {}
        try:
            entry = common.plain(change.get("NewImage") or {})
            # The filter of the mapping lets only these through, the check keeps a wrong filter harmless
            if (record.get("eventName") != "INSERT" or not str(entry.get("pk", "")).startswith("day#")
                    or entry.get("kind") not in KINDS):
                skipped += 1
            elif PARTS.store.count(entry) == "new":
                counted += 1
            else:
                skipped += 1
        except Exception:
            log.exception("ERROR record %s was not counted", change.get("SequenceNumber"))
            log.info("STATS counted %s, skipped %s before the error", counted, skipped)
            return {"batchItemFailures": [{"itemIdentifier": change.get("SequenceNumber")}]}
    log.info("STATS counted %s, skipped %s", counted, skipped)
    return {"batchItemFailures": []}
