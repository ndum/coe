"""Function confirm of the registration portal, at the queue of the confirmations.

For every message it writes the confirmation as an e-mail into the bucket under
outbox/<family>/<request>.txt and notes the time on the registrations. Outside the lab the same
function would hand the text to SES or to the mail server of the municipality. The name of the file
comes from the request, so a message that arrives twice writes the same file again.

The state machine of the waiting list sends four more kinds through the same queue: offered with the
task token, which the function keeps on the entry for the answer of the family, moved_up, which turns
the accepted offer into a registration, and expired and declined, which take the child off the list.
Each of them writes an e-mail too. The token stays in the table, the e-mail names the deadline only.

A message that fails comes back to the queue alone, the function answers with the failed messages
(ReportBatchItemFailures), and after three attempts it lands in the dead-letter queue.
"""
import email.utils
import hashlib
import json

import common

PARTS = None
log = common.log
WAITLIST = ("offered", "moved_up", "expired", "declined")


def handler(event, context):
    global PARTS
    if PARTS is None:
        PARTS = common.Parts()
    failures = []
    for record in event.get("Records", []):
        try:
            confirm(PARTS, json.loads(record["body"]))
        except Exception:
            log.exception("ERROR confirmation of message %s failed", record.get("messageId"))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}


def head(text, address, moment, subject):
    return [f"From: {text['sender']}", f"To: <{address}>", f"Date: {email.utils.format_datetime(moment)}",
            f"Subject: {subject}", "Content-Type: text/plain; charset=utf-8", "", text["greeting"], ""]


def letter(message, catalogue, moment):
    lang = message["lang"] if message.get("lang") in common.TEXT else "de"
    text = common.TEXT[lang]
    kind = "cancelled" if message["kind"] == "cancelled" else "registered"
    lines = head(text, message["email"], moment, text["subject_" + kind]) + [text["intro_" + kind], ""]
    for item in message["items"]:
        offer = catalogue["index"].get(item["offer"])
        course = common.describe(offer, lang) if offer else item["offer"]
        lines.append(f"- {item['first']} {item['last']}: {course}: {text['results'][item['result']]}")
    lines += ["", text["link"], message["link"], "", text["closing"], ""]
    return "\n".join(lines)


def outbox_key(message):
    """Where the e-mail of a message lands, one file per request or per offer and kind, so a message
    that arrives twice writes the same file again"""
    if message["kind"] in WAITLIST:
        name = hashlib.sha256(f"{message['execution']}|{message['key']}".encode()).hexdigest()[:12]
        return f"outbox/{message['family']}/{message['kind']}-{name}.txt"
    return f"outbox/{message['family']}/{message['request']}.txt"


def notice(parts, message, entry, catalogue, moment):
    """The e-mail of the waiting list to the family of the entry. It cannot hold the personal link,
    because the table keeps only the hash of the token"""
    family = parts.store.get(f"family#{entry['family']}", "family") or {}
    lang = family.get("lang") if family.get("lang") in common.TEXT else parts.lang
    text = common.TEXT[lang]
    kind = message["kind"]
    offer = catalogue["index"].get(message["offer"])
    course = common.describe(offer, lang) if offer else message["offer"]
    deadline = common.deadline_text(message["deadline"], lang) if message.get("deadline") else ""
    body = text["body_" + kind].format(first=entry["first"], last=entry["last"], course=course, deadline=deadline)
    lines = head(text, entry["email"], moment, text["subject_" + kind]) + [body, "", text["closing"], ""]
    parts.files.put(outbox_key(message), "\n".join(lines), "text/plain; charset=utf-8")


def waitlist(parts, message, catalogue, moment):
    offer, key, kind = message["offer"], message["key"], message["kind"]
    entry = parts.store.get(f"offer#{offer}", key)
    if not entry:
        # An earlier delivery of the same message finished the entry already
        log.info("CONFIRM %s %s %s done before", message["family"], kind, offer)
        return
    if kind == "offered":
        if not parts.store.offered(offer, key, message["execution"], message["token"], message["deadline"]):
            log.info("CONFIRM %s offered %s too late", message["family"], offer)
            return
        notice(parts, message, entry, catalogue, moment)
    elif kind == "moved_up":
        notice(parts, message, entry, catalogue, moment)
        result, _ = parts.store.give(offer, key, common.stamp(moment))
        if result not in ("registered", "done"):
            raise RuntimeError(f"the place of {offer} could not go to the child that moved up: {result}")
    else:
        notice(parts, message, entry, catalogue, moment)
        parts.store.drop(offer, key)
    log.info("CONFIRM %s %s %s", message["family"], kind, offer)


def confirm(parts, message):
    catalogue = parts.files.catalogue()
    moment = common.now()
    if message["kind"] in WAITLIST:
        waitlist(parts, message, catalogue, moment)
        return
    parts.files.put(outbox_key(message), letter(message, catalogue, moment), "text/plain; charset=utf-8")
    if message["kind"] == "cancelled":
        keys = [(item["offer"], item["child"]) for item in message["items"] if item["result"] == "cancelled"]
        parts.store.mark(message["family"], keys, "cancel_confirmed", common.stamp(moment))
    else:
        keys = [(item["offer"], item["child"]) for item in message["items"] if item["result"] in ("registered", "already")]
        parts.store.mark(message["family"], keys, "confirmed", common.stamp(moment))
    log.info("CONFIRM %s %s %s", message["family"], message["kind"], len(message["items"]))
