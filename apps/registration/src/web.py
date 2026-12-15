"""Function web of the registration portal of Gemeinde Hinterbüel, behind an HTTP API.

It delivers the front end from the bucket and answers the API (payload format 2.0):

    GET    /, /f/<family>        registration page and page of a family
    GET    /app.js, /style.css   files of the front end, from the bucket under site/
    GET    /api/offers           the courses with their free places
    POST   /api/registrations    registers the children of a family, one transaction per course
    GET    /api/families/<family>                                   registrations of a family
    DELETE /api/families/<family>/registrations/<course>/<child>    cancels one registration
    POST   /api/families/<family>/waiting/<course>/<child>          answers an offer, accept or decline
    DELETE /api/families/<family>/waiting/<course>/<child>          takes a child off a waiting list
    GET    /team, /team/api/..., /team/reports/<day>/<file>.csv     overview of the Ferienpass team
    GET    /healthz, /status

With REGISTRATION_STATE_MACHINE a full course takes the child onto its waiting list. A cancellation in a
course whose list has children that wait keeps the place and starts an execution of the state
machine, named after the cancellation. When the start fails, the function fails as well, so the
alarm sees it, and the place stays held until someone starts the execution by hand with the input
{"offer": "<course>"}.

The browser makes up family and token itself and keeps the token after the # of its link, which a
browser never sends to a server. The API gets the token as Bearer in the header Authorization, the
table keeps only its SHA-256. A repeated request with the same family and token changes nothing, so
the front end may repeat a request that the API refused. The team signs in with Basic
authentication, the user is team.

An unexpected error is not caught: Lambda counts it as an error of the function, which the alarm
watches, and the HTTP API answers 500.
"""
import base64
import hashlib
import hmac
import json
import re

import common

PARTS = None
log = common.log

MOST_BODY = 16 * 1024
JSON = "application/json; charset=utf-8"
TYPES = {"html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8",
         "css": "text/css; charset=utf-8", "svg": "image/svg+xml"}
ASSETS = ("app.js", "team.js", "style.css", "favicon.svg")
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
FAMILY_PAGE = re.compile(r"/f/[0-9a-f]{16}")
FAMILY_API = re.compile(r"/api/families/([0-9a-f]{16})")
REGISTRATION_API = re.compile(r"/api/families/([0-9a-f]{16})/registrations/([a-z0-9]{1,12})/([0-9a-f]{8})")
WAITING_API = re.compile(r"/api/families/([0-9a-f]{16})/waiting/([a-z0-9]{1,12})/([0-9a-f]{8})")
OFFER_API = re.compile(r"/team/api/offers/([a-z0-9]{1,12})")
REPORT_FILE = re.compile(r"/team/reports/([0-9]{4}-[0-9]{2}-[0-9]{2})/(registrations|occupancy)\.csv")
# A name has letters, and between them spaces, apostrophes, hyphens or a dot
LETTER = re.compile(r"[^\W\d_]")
# The kinds of the day log that stats counts
KINDS = ("registered", "cancelled", "waiting", "moved_up")
NAME_SIGN = re.compile(r"[^\W\d_]|[ '’.-]")


class Invalid(Exception):
    """A registration that the API refuses, the code is a word that the front end translates"""


class Request:
    def __init__(self, event):
        context = event.get("requestContext") or {}
        self.method = (context.get("http") or {}).get("method", "GET").upper()
        self.path = event.get("rawPath") or "/"
        self.headers = {key.lower(): value for key, value in (event.get("headers") or {}).items()}
        body = event.get("body") or ""
        if event.get("isBase64Encoded") and body:
            body = base64.b64decode(body).decode("utf-8", "replace")
        self.body = body
        self.host = context.get("domainName") or self.headers.get("host", "")
        self.scheme = "http" if self.headers.get("x-forwarded-proto") == "http" else "https"

    def bearer(self):
        header = self.headers.get("authorization", "")
        token = header[7:] if header.startswith("Bearer ") else ""
        return token if common.TOKEN.fullmatch(token) else ""


def answer(status, body, kind=JSON, headers=None, cache="no-store"):
    if not isinstance(body, str):
        body = json.dumps(body, ensure_ascii=False)
    merged = {"Content-Type": kind, "Cache-Control": cache, "X-Content-Type-Options": "nosniff",
              "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", "Content-Security-Policy": CSP}
    merged.update(headers or {})
    return {"statusCode": status, "headers": merged, "body": body}


def handler(event, context):
    global PARTS
    if PARTS is None:
        PARTS = common.Parts()
    response = route(PARTS, Request(event))
    # The version of the code and the version of the function show which release answered
    response["headers"]["X-Registration-Version"] = PARTS.version
    response["headers"]["X-Registration-Function"] = str(getattr(context, "function_version", "local"))
    return response


def route(parts, request):
    # HEAD gets the headers of GET, the HTTP API leaves out the body
    method, path = ("GET" if request.method == "HEAD" else request.method), request.path
    if path == "/healthz":
        return answer(200, "ok", "text/plain; charset=utf-8")
    if path == "/status":
        return status(parts)
    # Another website must not make a browser register or cancel in its name
    if method != "GET" and request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
        return answer(403, {"error": "cross_site"})
    if method == "GET" and (path == "/" or FAMILY_PAGE.fullmatch(path)):
        return page(parts, "index.html")
    if method == "GET" and path[1:] in ASSETS:
        return asset(parts, path[1:])
    if path == "/api/offers" and method == "GET":
        return offers(parts)
    if path == "/api/registrations" and method == "POST":
        return register(parts, request)
    match = FAMILY_API.fullmatch(path)
    if match and method == "GET":
        return family(parts, request, match.group(1))
    match = REGISTRATION_API.fullmatch(path)
    if match and method == "DELETE":
        return cancel(parts, request, *match.groups())
    match = WAITING_API.fullmatch(path)
    if match and parts.waitlist and method == "POST":
        return reply(parts, request, *match.groups())
    if match and parts.waitlist and method == "DELETE":
        return leave(parts, request, *match.groups())
    if path == "/team" or path.startswith("/team/"):
        if not parts.team.accepts(request.headers.get("authorization", "")):
            return answer(401, {"error": "login"}, headers={"WWW-Authenticate": 'Basic realm="Ferienpass", charset="UTF-8"'})
        if path == "/team" and method == "GET":
            return page(parts, "team.html")
        if path == "/team/api/overview" and method == "GET":
            return overview(parts)
        match = OFFER_API.fullmatch(path)
        if match and method == "GET":
            return offer_list(parts, match.group(1))
        match = REPORT_FILE.fullmatch(path)
        if match and method == "GET":
            return report_file(parts, *match.groups())
    return answer(404, {"error": "not_found"})


def page(parts, name):
    data = parts.files.site(name)
    if data is None:
        return answer(503, {"error": "front_end_missing", "file": f"site/{name}"})
    html = data.decode("utf-8").replace("__LANG__", parts.lang).replace("__OWNER__", parts.owner)
    html = html.replace("__VERSION__", parts.version)
    # Every file of the front end gets the start of its hash in the address, so the browser may keep it
    # for an hour and still loads a new upload at once
    for asset_name in ASSETS:
        content = parts.files.site(asset_name)
        if content is not None:
            mark = hashlib.sha256(content).hexdigest()[:10]
            html = html.replace(f'"/{asset_name}"', f'"/{asset_name}?v={mark}"')
    return answer(200, html, TYPES["html"], cache="no-cache")


def asset(parts, name):
    data = parts.files.site(name)
    if data is None:
        return answer(404, {"error": "not_found"})
    return answer(200, data.decode("utf-8"), TYPES[name.rsplit(".", 1)[1]], cache="public, max-age=3600")


def public(offer, lang):
    return {"id": offer["id"], "title": offer["title"][lang], "date": offer["date"], "start": offer["start"],
            "end": offer["end"], "place": offer["place"], "min_age": offer["min_age"], "max_age": offer["max_age"],
            "capacity": offer["capacity"]}


def offers(parts):
    catalogue = parts.files.catalogue()
    counters = parts.store.counters([offer["id"] for offer in catalogue["offers"]])
    listed = [dict(public(offer, parts.lang), free=max(0, offer["capacity"] - counters[offer["id"]]["taken"]),
                   waiting=counters[offer["id"]]["waiting"])
              for offer in catalogue["offers"]]
    return answer(200, {"season": catalogue["season"][parts.lang], "year": catalogue["year"], "offers": listed,
                        "waitlist": parts.waitlist})


def clean_name(value):
    text = " ".join(str(value).split())[:40]
    if not text or not LETTER.search(text) or not all(NAME_SIGN.fullmatch(sign) for sign in text):
        return None
    return text


def validate(data, catalogue):
    if not isinstance(data, dict):
        raise Invalid("json")
    family, token = str(data.get("family", "")), str(data.get("token", ""))
    if not common.FAMILY.fullmatch(family) or not common.TOKEN.fullmatch(token):
        raise Invalid("link")
    email = str(data.get("email", "")).strip()
    if len(email) > 254 or not common.EMAIL.fullmatch(email):
        raise Invalid("email")
    raw = data.get("children")
    if not isinstance(raw, list) or not 1 <= len(raw) <= common.MOST_CHILDREN:
        raise Invalid("children")
    # Children from 4 to 17 years in the summer of the Ferienpass
    youngest, oldest = catalogue["year"] - 17, catalogue["year"] - 4
    children = []
    for child in raw:
        if not isinstance(child, dict):
            raise Invalid("children")
        first, last = clean_name(child.get("first", "")), clean_name(child.get("last", ""))
        if not first or not last:
            raise Invalid("name")
        try:
            year = int(child.get("year"))
        except (TypeError, ValueError):
            raise Invalid("year")
        if not youngest <= year <= oldest:
            raise Invalid("year")
        chosen = child.get("offers")
        if not isinstance(chosen, list) or not 1 <= len(chosen) <= common.MOST_CHOICES:
            raise Invalid("offers")
        chosen = [str(offer) for offer in chosen]
        if len(set(chosen)) != len(chosen) or any(offer not in catalogue["index"] for offer in chosen):
            raise Invalid("offers")
        children.append({"key": common.child_key(first, last, year), "first": first, "last": last, "year": year,
                         "offers": chosen})
    if len({child["key"] for child in children}) != len(children):
        raise Invalid("children")
    return family, token, email, children


def register(parts, request):
    if len(request.body) > MOST_BODY:
        return answer(413, {"error": "too_large"})
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return answer(400, {"error": "json"})
    catalogue = parts.files.catalogue()
    try:
        family_id, token, email, children = validate(data, catalogue)
    except Invalid as problem:
        return answer(400, {"error": str(problem)})
    common.busy(parts.work)
    verdicts = {}
    if parts.release == "1.1":
        # New in 1.1: the server checks the age of every child before it writes anything
        for child in children:
            age = catalogue["year"] - child["year"]
            for offer_id in child["offers"]:
                offer = catalogue["index"][offer_id]
                if age < offer["min_age"]:
                    verdicts[(child["key"], offer_id)] = "too_young"
                elif age > offer["max_age"]:
                    verdicts[(child["key"], offer_id)] = "too_old"
    lang = data["lang"] if isinstance(data.get("lang"), str) and data["lang"] in common.TEXT else parts.lang
    expires = catalogue["expires"]
    if not parts.store.create_family(family_id, common.digest(token), email, lang, expires):
        return answer(409, {"error": "family_taken"})
    # The same request sent again gets the same number, so its confirmation lands in the same file
    request_id = hashlib.sha256(request.body.encode("utf-8")).hexdigest()[:16]
    results = []
    for child in children:
        person = {"first": child["first"], "last": child["last"], "year": child["year"], "email": email}
        for offer_id in child["offers"]:
            result = verdicts.get((child["key"], offer_id)) or enrol(
                parts, family_id, child["key"], offer_id, catalogue["index"][offer_id]["capacity"], person, request_id, expires)
            if result == "already":
                # The same request a second time, after an answer that got lost, finds its own registration
                earlier = parts.store.get(f"family#{family_id}", f"reg#{offer_id}#{child['key']}")
                if earlier and earlier.get("request") == request_id and earlier.get("status") == "registered":
                    result = "registered"
            results.append({"child": child["key"], "first": child["first"], "last": child["last"], "offer": offer_id,
                            "result": result})
    # The message carries the personal link for the e-mail, the queue keeps it encrypted
    link = f"{request.scheme}://{request.host}/f/{family_id}#{token}"
    parts.send({"kind": "registered", "family": family_id, "request": request_id, "email": email, "lang": lang,
                "link": link, "items": results})
    # The log names the family and the courses, but no names and no addresses
    log.info("REGISTER %s %s", family_id, " ".join(f"{item['offer']}:{item['result']}" for item in results))
    return answer(200, {"family": family_id, "results": results, "version": parts.version})


def enrol(parts, family_id, child, offer_id, capacity, person, request_id, expires):
    """Registers one child for one course, with the waiting list a full course puts it on its list"""
    for attempt in range(3):
        result = parts.store.register(family_id, child, offer_id, capacity, person, request_id, expires,
                                      waitlist=parts.waitlist)
        if result != "full" or not parts.waitlist:
            return result
        result = parts.store.join(family_id, child, offer_id, capacity, person, request_id, expires)
        if result != "free":
            return result
        # A place became free between the two transactions, the registration tries it again
    return "full"


def authorized(parts, request, family_id):
    token = request.bearer()
    found = parts.store.get(f"family#{family_id}", "family") if token else None
    if not found or not hmac.compare_digest(found["token"], common.digest(token)):
        return None
    return found


def family(parts, request, family_id):
    found = authorized(parts, request, family_id)
    if not found:
        return answer(404, {"error": "not_found"})
    catalogue = parts.files.catalogue()
    registrations = []
    for item in parts.store.query(f"family#{family_id}", prefix="reg#"):
        offer = catalogue["index"].get(item["offer"])
        registrations.append({
            "child": item["child"], "first": item["first"], "last": item["last"], "year": item["year"],
            "offer": public(offer, parts.lang) if offer else {"id": item["offer"]}, "status": item["status"],
            "registered": item.get("registered"), "confirmed": item.get("confirmed"),
            "cancelled": item.get("cancelled"), "cancel_confirmed": item.get("cancel_confirmed")})
    registrations.sort(key=lambda entry: (entry["child"], entry["offer"].get("date", ""), entry["offer"]["id"]))
    waiting = []
    if parts.waitlist:
        for item in parts.store.waiting_of(family_id):
            offer = catalogue["index"].get(item["offer"])
            entry = {"child": item["child"], "first": item["first"], "last": item["last"], "year": item["year"],
                     "offer": public(offer, parts.lang) if offer else {"id": item["offer"]}, "status": item["status"],
                     "joined": item["joined"], "deadline": item.get("deadline")}
            if item["status"] == "waiting":
                entry["position"] = parts.store.position(item["offer"], item["key"])
            waiting.append(entry)
        waiting.sort(key=lambda entry: (entry["child"], entry["offer"].get("date", ""), entry["offer"]["id"]))
    return answer(200, {"family": family_id, "email": found["email"], "registrations": registrations,
                        "waiting": waiting, "waitlist": parts.waitlist, "version": parts.version})


def cancel(parts, request, family_id, offer_id, child):
    found = authorized(parts, request, family_id)
    if not found:
        return answer(404, {"error": "not_found"})
    registration = parts.store.get(f"family#{family_id}", f"reg#{offer_id}#{child}")
    if not registration or registration["status"] != "registered":
        return answer(409, {"result": "not_registered"})
    catalogue = parts.files.catalogue()
    request_id = "c" + hashlib.sha256(f"{family_id}/{offer_id}/{child}/{registration['registered']}".encode()).hexdigest()[:15]
    result = parts.store.cancel(family_id, registration, request_id, found["email"], catalogue["expires"])
    if result in ("cancelled", "held"):
        link = f"{request.scheme}://{request.host}/f/{family_id}#{request.bearer()}"
        parts.send({"kind": "cancelled", "family": family_id, "request": request_id, "email": found["email"],
                    "lang": found.get("lang", parts.lang), "link": link,
                    "items": [{"child": child, "first": registration["first"], "last": registration["last"],
                               "offer": offer_id, "result": "cancelled"}]})
    log.info("CANCEL %s %s:%s", family_id, offer_id, result)
    if result == "held":
        start_waitlist(parts, offer_id, request_id)
        result = "cancelled"
    return answer(200 if result == "cancelled" else 409, {"result": result})


def start_waitlist(parts, offer_id, request_id):
    """Starts the state machine for the place that the cancellation held for the waiting list. The name
    comes from the cancellation, so a repetition starts nothing twice"""
    try:
        parts.machine.start_execution(stateMachineArn=parts.machine_arn, name=f"{offer_id}-{request_id}",
                                      input=json.dumps({"offer": offer_id, "cancellation": request_id}))
    except common.ClientError as error:
        if common.error_code(error) != "ExecutionAlreadyExists":
            raise
    log.info("WAITLIST %s started for %s", offer_id, request_id)


def waiting_entry(parts, family_id, offer_id, child):
    index = parts.store.get(f"family#{family_id}", f"wait#{offer_id}#{child}")
    return index, (parts.store.get(f"offer#{offer_id}", index["key"]) if index else None)


def reply(parts, request, family_id, offer_id, child):
    """The answer of a family to an offer goes to the waiting execution with its task token"""
    if not authorized(parts, request, family_id):
        return answer(404, {"error": "not_found"})
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return answer(400, {"error": "json"})
    word = data.get("answer") if isinstance(data, dict) else None
    if word not in ("accept", "decline"):
        return answer(400, {"error": "answer"})
    index, entry = waiting_entry(parts, family_id, offer_id, child)
    if not entry or entry["status"] != "offered" or not entry.get("token"):
        return answer(409, {"result": entry["status"] if entry else "not_waiting"})
    try:
        parts.machine.send_task_success(taskToken=entry["token"], output=json.dumps({"answer": word}))
    except common.ClientError as error:
        # After the deadline the token is no longer valid, the place went on to the next child
        if common.error_code(error) in ("TaskTimedOut", "TaskDoesNotExist", "InvalidToken"):
            return answer(409, {"result": "expired"})
        raise
    status = "accepted" if word == "accept" else "declined"
    parts.store.answered(offer_id, index["key"], status)
    log.info("WAITLIST %s %s:%s", family_id, offer_id, status)
    return answer(200, {"result": status})


def leave(parts, request, family_id, offer_id, child):
    """Takes a child that still waits off the waiting list, an offer gets an answer with reply instead"""
    if not authorized(parts, request, family_id):
        return answer(404, {"error": "not_found"})
    index, entry = waiting_entry(parts, family_id, offer_id, child)
    if not entry:
        return answer(409, {"result": "not_waiting"})
    if entry["status"] != "waiting":
        return answer(409, {"result": entry["status"]})
    result = parts.store.leave(family_id, child, offer_id, index["key"])
    log.info("WAITLIST %s %s:%s", family_id, offer_id, result)
    return answer(200 if result == "left" else 409, {"result": result})


def overview(parts):
    catalogue = parts.files.catalogue()
    counters = parts.store.counters([offer["id"] for offer in catalogue["offers"]])
    listed = []
    for offer in catalogue["offers"]:
        counter = counters[offer["id"]]
        # taken shows the registrations, held the places that the waiting list offers right now
        listed.append(dict(public(offer, parts.lang), taken=counter["taken"] - counter["held"], held=counter["held"],
                           waiting=counter["waiting"], free=max(0, offer["capacity"] - counter["taken"])))
    days = {}
    for key in parts.files.keys("reports/"):
        match = re.fullmatch(r"reports/([0-9-]{10})/([a-z]+\.csv)", key)
        if match:
            days.setdefault(match.group(1), []).append(match.group(2))
    reports = [{"day": day, "files": sorted(days[day])} for day in sorted(days, reverse=True)[:14]]
    totals = {"capacity": sum(entry["capacity"] for entry in listed), "taken": sum(entry["taken"] for entry in listed),
              "held": sum(entry["held"] for entry in listed), "waiting": sum(entry["waiting"] for entry in listed),
              "full": sum(1 for entry in listed if entry["free"] == 0)}
    return answer(200, {"season": catalogue["season"][parts.lang], "offers": listed, "totals": totals,
                        "reports": reports, "waitlist": parts.waitlist, "stats": statistics(parts),
                        "version": parts.version})


def statistics(parts):
    """The counts of the function stats per hour, per course and per year of birth, empty without it"""
    hours, offers_counted, years = [], {}, []
    for item in parts.store.query("stats"):
        counts = {kind: item.get(kind, 0) for kind in KINDS}
        group, _, name = item["sk"].partition("#")
        if group == "hour":
            hours.append(dict(counts, hour=name))
        elif group == "offer":
            offers_counted[name] = counts
        elif group == "year":
            years.append(dict(counts, year=int(name)))
    return {"hours": sorted(hours, key=lambda entry: entry["hour"]), "offers": offers_counted,
            "years": sorted(years, key=lambda entry: entry["year"])}


def offer_list(parts, offer_id):
    catalogue = parts.files.catalogue()
    if offer_id not in catalogue["index"]:
        return answer(404, {"error": "not_found"})
    people = [{"first": item["first"], "last": item["last"], "year": item["year"], "email": item["email"],
               "family": item["family"], "registered": item["registered"]}
              for item in parts.store.query(f"offer#{offer_id}", prefix="reg#")]
    people.sort(key=lambda person: person["registered"])
    waiting = [{"first": item["first"], "last": item["last"], "year": item["year"], "email": item["email"],
                "family": item["family"], "joined": item["joined"], "status": item["status"],
                "deadline": item.get("deadline")}
               for item in parts.store.query(f"offer#{offer_id}", prefix="wait#")]
    return answer(200, {"offer": public(catalogue["index"][offer_id], parts.lang), "registrations": people,
                        "waiting": waiting})


def report_file(parts, day, name):
    data = parts.files.read(f"reports/{day}/{name}.csv")
    if data is None:
        return answer(404, {"error": "not_found"})
    return answer(200, data.decode("utf-8"), "text/csv; charset=utf-8",
                  headers={"Content-Disposition": f'attachment; filename="ferienpass-{day}-{name}.csv"'})


def status(parts):
    backends, problems = parts.status()
    healthy = not problems
    return answer(200 if healthy else 503, {
        "status": "ok" if healthy else "degraded", "version": parts.version, "release": parts.release,
        "backends": backends, "problems": problems, "conflicts": parts.store.conflicts, "lang": parts.lang,
        "owner": parts.owner})
