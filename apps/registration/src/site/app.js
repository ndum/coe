"use strict";
// Front end of the registration for the Ferienpass of Gemeinde Hinterbüel, without libraries.
// The page /f/<family>#<token> shows the registrations of a family. The token after the # never
// reaches a server in the address, the page sends it in the header Authorization.

const LANG = document.documentElement.lang === "en" ? "en" : "de";
const TEXT = {
  de: {
    brand: "Ferienpass Hinterbüel",
    title: "Anmeldung für den Ferienpass",
    intro: "Melden Sie Ihre Kinder für die Kurse des Ferienpasses an. Jedes Kind kann bis zu drei Kurse wählen. " +
      "Die Plätze gehen in der Reihenfolge der Anmeldungen weg.",
    practice: "Übungsumgebung: Bitte tragen Sie nur erfundene Familien ein. Echte Anmeldungen unterstehen dem " +
      "Datenschutzgesetz des Kantons Bern (KDSG) und gehören in eine Region in der Schweiz.",
    privacy: "Die Gemeinde speichert Namen, Jahrgang und E-Mail-Adresse nur für den Ferienpass und löscht sie " +
      "30 Tage nach seinem Ende.",
    email: "E-Mail-Adresse eines Elternteils",
    child: "Kind {n}",
    first: "Vorname",
    last: "Nachname",
    year: "Jahrgang",
    choose: "bitte wählen",
    choice: "{n}. Wahl",
    no_course: "kein Kurs",
    from_age: "ab {min} J.",
    age_range: "{min} bis {max} J.",
    free: "{n} frei",
    full: "ausgebucht",
    full_waitlist: "ausgebucht, Warteliste: {n}",
    waitlist_intro: "Ist ein Kurs ausgebucht, kommt Ihr Kind auf die Warteliste. Wird ein Platz frei, erhalten Sie ein " +
      "E-Mail und können ihn innert einer Frist annehmen.",
    add_child: "Weiteres Kind",
    remove_child: "Kind entfernen",
    submit: "Anmelden",
    sending: "Die Anmeldung läuft …",
    busy: "Gerade melden sich viele an. Neuer Versuch in {s} s ({n}. Wiederholung).",
    failed: "Die Anmeldung hat nicht geklappt (Fehler {status}). Bitte versuchen Sie es in ein paar Minuten nochmals.",
    missing: "Bitte füllen Sie alle Felder aus und wählen Sie für jedes Kind mindestens einen Kurs.",
    errors: {
      json: "Die Anfrage war ungültig.",
      link: "Der Link ist ungültig.",
      email: "Bitte prüfen Sie die E-Mail-Adresse.",
      children: "Bitte melden Sie ein bis drei verschiedene Kinder an.",
      name: "Bitte prüfen Sie Vor- und Nachnamen, erlaubt sind Buchstaben, Leerschläge, Bindestriche und Apostrophe.",
      year: "Bitte prüfen Sie den Jahrgang.",
      offers: "Bitte wählen Sie für jedes Kind einen bis drei verschiedene Kurse.",
      family_taken: "Dieser Link gehört schon einer anderen Familie. Bitte senden Sie die Anmeldung nochmals.",
      too_large: "Die Anmeldung ist zu gross.",
      cross_site: "Die Anfrage kam von einer anderen Website.",
    },
    results_title: "Ergebnis der Anmeldung",
    results: {
      registered: "angemeldet", already: "schon angemeldet", full: "ausgebucht",
      too_young: "zu jung für diesen Kurs", too_old: "zu alt für diesen Kurs", cancelled: "abgemeldet",
      waiting: "auf der Warteliste",
    },
    link_title: "Ihr persönlicher Link",
    link_text: "Mit diesem Link sehen Sie den Stand Ihrer Anmeldungen und können Kinder abmelden. Speichern Sie ihn " +
      "und geben Sie ihn nicht weiter. Die Bestätigung per E-Mail enthält ihn auch.",
    copy: "Link kopieren",
    copied: "Kopiert",
    family_title: "Ihre Anmeldungen",
    columns: ["Kind", "Kurs", "Datum", "Stand", ""],
    status: {
      registered: "angemeldet, Bestätigung folgt", confirmed: "angemeldet und bestätigt",
      cancelled: "abgemeldet", cancel_confirmed: "abgemeldet und bestätigt",
    },
    cancel: "Abmelden",
    cancel_question: "{first} von «{title}» abmelden? Der Platz wird wieder frei.",
    cancel_done: "{first} ist von «{title}» abgemeldet.",
    cancel_failed: "Die Abmeldung hat nicht geklappt (Fehler {status}).",
    more: "Weitere Kurse anmelden",
    refresh: "Aktualisieren",
    none: "Noch keine Anmeldungen.",
    waiting_title: "Warteliste",
    waiting_state: {
      waiting: "Platz {n} auf der Warteliste",
      offered: "Ein Platz ist frei. Bitte bis {deadline} annehmen oder ablehnen.",
      offered_soon: "Ein Platz wird frei, das Angebot folgt in wenigen Sekunden.",
      accepted: "angenommen, die Anmeldung folgt",
      declined: "abgelehnt",
    },
    accept: "Annehmen",
    decline: "Ablehnen",
    leave: "Von der Warteliste nehmen",
    accept_done: "Sie haben den Platz in «{title}» für {first} angenommen.",
    decline_question: "Den freien Platz in «{title}» für {first} ablehnen? Er geht an das nächste Kind auf der Warteliste.",
    leave_question: "{first} von der Warteliste für «{title}» nehmen?",
    too_late: "Die Frist ist abgelaufen, der Platz ging an das nächste Kind auf der Warteliste.",
    answer_failed: "Das hat nicht geklappt (Fehler {status}).",
    invalid: "Dieser Link ist ungültig. Prüfen Sie, ob Sie ihn vollständig kopiert haben.",
    offers_failed: "Die Kurse lassen sich gerade nicht laden (Fehler {status}). Bitte laden Sie die Seite neu.",
    weekdays: ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"],
    hours: "{start}–{end} Uhr",
    at: "{date}, {time} Uhr",
    version: "Version {v}",
    function: "Funktion {f}",
    owner: "Code {owner}",
    team_title: "Übersicht für das Team",
    team_totals: "{taken} von {capacity} Plätzen belegt, {full} von {offers} Kursen ausgebucht.",
    team_totals_waitlist: "Auf Wartelisten: {waiting}, gerade angeboten: {held}.",
    team_columns: ["Kurs", "Datum", "Zeit", "Ort", "Alter", "Plätze", "Belegt", "Frei"],
    team_columns_waitlist: ["Angeboten", "Warteliste"],
    team_waiting: "Warteliste",
    team_waiting_columns: ["Vorname", "Nachname", "Jahrgang", "E-Mail", "Seit", "Stand"],
    team_waiting_state: {waiting: "wartet", offered: "Angebot bis {deadline}", accepted: "angenommen", declined: "abgelehnt"},
    team_stats: "Statistik",
    team_stats_hours: "Pro Stunde",
    team_stats_years: "Pro Jahrgang",
    team_stats_hour: "Stunde",
    team_stats_year: "Jahrgang",
    team_stats_columns: ["Anmeldungen", "Warteliste", "Nachgerückt", "Abmeldungen"],
    team_stats_course: "Seit Beginn: Anmeldungen {registered}, Warteliste {waiting}, nachgerückt {moved_up}, " +
      "Abmeldungen {cancelled}.",
    team_list: "Anmeldungen für «{title}», {date}",
    team_list_columns: ["Vorname", "Nachname", "Jahrgang", "E-Mail", "Angemeldet"],
    team_empty: "Für diesen Kurs gibt es noch keine Anmeldungen.",
    team_back: "Zurück zur Übersicht",
    team_reports: "Tagesberichte",
    team_no_reports: "Noch keine Berichte. Der erste entsteht am nächsten Morgen um 6.00 Uhr.",
    team_files: {"registrations.csv": "Anmeldungen", "occupancy.csv": "Belegung"},
    team_failed: "Die Übersicht lässt sich gerade nicht laden (Fehler {status}).",
  },
  en: {
    brand: "Holiday pass Hinterbüel",
    title: "Registration for the holiday pass",
    intro: "Register your children for the courses of the holiday pass. Each child can choose up to three courses. " +
      "Places go to registrations in the order they arrive.",
    practice: "Practice environment: please enter fictitious families only. Real registrations fall under the data " +
      "protection act of the canton of Bern (KDSG) and belong in a region in Switzerland.",
    privacy: "The municipality keeps names, years of birth and e-mail addresses only for the holiday pass and deletes " +
      "them 30 days after it ends.",
    email: "E-mail address of a parent",
    child: "Child {n}",
    first: "First name",
    last: "Last name",
    year: "Year of birth",
    choose: "please choose",
    choice: "Choice {n}",
    no_course: "no course",
    from_age: "from {min} years",
    age_range: "{min} to {max} years",
    free: "{n} free",
    full: "fully booked",
    full_waitlist: "fully booked, waiting list: {n}",
    waitlist_intro: "If a course is fully booked, your child goes on the waiting list. When a place becomes free, you " +
      "get an e-mail and can accept it within a deadline.",
    add_child: "Another child",
    remove_child: "Remove child",
    submit: "Register",
    sending: "Registering …",
    busy: "Many people are registering right now. Trying again in {s} s (retry {n}).",
    failed: "The registration did not work (error {status}). Please try again in a few minutes.",
    missing: "Please fill in every field and choose at least one course for each child.",
    errors: {
      json: "The request was invalid.",
      link: "The link is invalid.",
      email: "Please check the e-mail address.",
      children: "Please register one to three different children.",
      name: "Please check first and last names, letters, spaces, hyphens and apostrophes are allowed.",
      year: "Please check the year of birth.",
      offers: "Please choose one to three different courses for each child.",
      family_taken: "This link already belongs to another family. Please send the registration again.",
      too_large: "The registration is too large.",
      cross_site: "The request came from another website.",
    },
    results_title: "Result of the registration",
    results: {
      registered: "registered", already: "already registered", full: "fully booked",
      too_young: "too young for this course", too_old: "too old for this course", cancelled: "cancelled",
      waiting: "on the waiting list",
    },
    link_title: "Your personal link",
    link_text: "This link shows the state of your registrations and lets you cancel. Keep it and do not pass it on. " +
      "The confirmation by e-mail contains it too.",
    copy: "Copy link",
    copied: "Copied",
    family_title: "Your registrations",
    columns: ["Child", "Course", "Date", "State", ""],
    status: {
      registered: "registered, confirmation follows", confirmed: "registered and confirmed",
      cancelled: "cancelled", cancel_confirmed: "cancelled and confirmed",
    },
    cancel: "Cancel",
    cancel_question: "Cancel {first} for «{title}»? The place becomes free again.",
    cancel_done: "{first} is cancelled for «{title}».",
    cancel_failed: "The cancellation did not work (error {status}).",
    more: "Register for more courses",
    refresh: "Refresh",
    none: "No registrations yet.",
    waiting_title: "Waiting list",
    waiting_state: {
      waiting: "number {n} on the waiting list",
      offered: "A place is free. Please accept or decline it by {deadline}.",
      offered_soon: "A place is becoming free, the offer follows in a few seconds.",
      accepted: "accepted, the registration follows",
      declined: "declined",
    },
    accept: "Accept",
    decline: "Decline",
    leave: "Leave the waiting list",
    accept_done: "You accepted the place in «{title}» for {first}.",
    decline_question: "Decline the free place in «{title}» for {first}? It goes to the next child on the waiting list.",
    leave_question: "Take {first} off the waiting list for «{title}»?",
    too_late: "The deadline has passed, the place went to the next child on the waiting list.",
    answer_failed: "That did not work (error {status}).",
    invalid: "This link is invalid. Check that you copied all of it.",
    offers_failed: "The courses cannot be loaded right now (error {status}). Please reload the page.",
    weekdays: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    hours: "{start}–{end}",
    at: "{date}, {time}",
    version: "Version {v}",
    function: "function {f}",
    owner: "code {owner}",
    team_title: "Overview for the team",
    team_totals: "{taken} of {capacity} places taken, {full} of {offers} courses fully booked.",
    team_totals_waitlist: "On waiting lists: {waiting}, on offer right now: {held}.",
    team_columns: ["Course", "Date", "Time", "Place", "Age", "Places", "Taken", "Free"],
    team_columns_waitlist: ["Offered", "Waiting list"],
    team_waiting: "Waiting list",
    team_waiting_columns: ["First name", "Last name", "Year", "E-mail", "Since", "State"],
    team_waiting_state: {waiting: "waiting", offered: "offer until {deadline}", accepted: "accepted", declined: "declined"},
    team_stats: "Statistics",
    team_stats_hours: "Per hour",
    team_stats_years: "Per year of birth",
    team_stats_hour: "Hour",
    team_stats_year: "Year",
    team_stats_columns: ["Registrations", "Waiting list", "Moved up", "Cancellations"],
    team_stats_course: "Since the start: registrations {registered}, waiting list {waiting}, moved up {moved_up}, " +
      "cancellations {cancelled}.",
    team_list: "Registrations for «{title}», {date}",
    team_list_columns: ["First name", "Last name", "Year", "E-mail", "Registered"],
    team_empty: "No registrations for this course yet.",
    team_back: "Back to the overview",
    team_reports: "Daily reports",
    team_no_reports: "No reports yet. The first one appears tomorrow morning at 6:00.",
    team_files: {"registrations.csv": "registrations", "occupancy.csv": "occupancy"},
    team_failed: "The overview cannot be loaded right now (error {status}).",
  },
}[LANG];

// Repeat a request that the API refused under load, with exponential backoff and full jitter
const RETRIES = 6;
const FIRST_WAIT = 500;
const LONGEST_WAIT = 8000;

function fill(text, values) {
  return text.replace(/\{(\w+)\}/g, (match, key) => (key in values ? String(values[key]) : match));
}

function el(tag, attributes, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function sleep(millis) {
  return new Promise((resolve) => setTimeout(resolve, millis));
}

function randomHex(bytes) {
  const values = new Uint8Array(bytes);
  crypto.getRandomValues(values);
  return Array.from(values, (value) => value.toString(16).padStart(2, "0")).join("");
}

const footer = {version: document.body.dataset.version, function: ""};

function showFooter() {
  const parts = [fill(TEXT.version, {v: footer.version})];
  if (footer.function) parts.push(fill(TEXT.function, {f: footer.function}));
  if (document.body.dataset.owner) parts.push(fill(TEXT.owner, {owner: document.body.dataset.owner}));
  const foot = document.getElementById("foot");
  foot.replaceChildren(el("p", {}, parts.join(" · ")), el("p", {class: "small"}, TEXT.practice));
}

async function api(method, path, options) {
  const settings = options || {};
  const headers = {Accept: "application/json"};
  if (settings.token) headers.Authorization = "Bearer " + settings.token;
  if (settings.body !== undefined) headers["Content-Type"] = "application/json";
  for (let attempt = 0; ; attempt += 1) {
    let response = null;
    try {
      // The origin keeps a login out of the address, fetch refuses an address with user and password
      response = await fetch(location.origin + path, {method, headers, body: settings.body, credentials: "same-origin",
        cache: "no-store"});
    } catch (error) {
      response = null;
    }
    const status = response ? response.status : 0;
    // 429 comes from the throttle of the API, 503 from Lambda without a free environment, 0 from the network.
    // A registration may be sent again, the same family with the same token changes nothing twice
    if ((status === 429 || status === 503 || status === 0) && attempt < RETRIES) {
      const wait = Math.random() * Math.min(LONGEST_WAIT, FIRST_WAIT * 2 ** attempt);
      if (settings.onWait) settings.onWait(Math.max(1, Math.round(wait / 1000)), attempt + 1);
      await sleep(wait);
      continue;
    }
    if (response && response.headers.get("X-Registration-Version")) {
      footer.version = response.headers.get("X-Registration-Version");
      footer.function = response.headers.get("X-Registration-Function") || "";
      showFooter();
    }
    let data = null;
    try {
      data = response ? await response.json() : null;
    } catch (error) {
      data = null;
    }
    return {status, data};
  }
}

function clock(value) {
  const [hours, minutes] = value.split(":");
  return LANG === "de" ? `${Number(hours)}.${minutes}` : `${Number(hours)}:${minutes}`;
}

function shortDate(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  const weekday = TEXT.weekdays[(new Date(Date.UTC(year, month - 1, day)).getUTCDay() + 6) % 7];
  return LANG === "de" ? `${weekday} ${day}.${month}.` : `${weekday} ${month}/${day}`;
}

function hours(offer) {
  return fill(TEXT.hours, {start: clock(offer.start), end: clock(offer.end)});
}

function ages(offer) {
  return offer.max_age === null ? fill(TEXT.from_age, {min: offer.min_age})
    : fill(TEXT.age_range, {min: offer.min_age, max: offer.max_age});
}

function moment(stamp) {
  return new Date(stamp).toLocaleString(LANG === "de" ? "de-CH" : "en-US", {
    timeZone: "Europe/Zurich", day: "numeric", month: "numeric", hour: "2-digit", minute: "2-digit"});
}

function notice(kind, text) {
  return el("p", {class: "notice " + kind, role: kind === "error" ? "alert" : "status"}, text);
}

// Registration

const state = {offers: [], year: 0, index: {}, family: null, email: "", pending: null, results: null, waitlist: false,
  refreshes: 0};

async function loadOffers(main) {
  const {status, data} = await api("GET", "/api/offers");
  if (status !== 200 || !data) {
    main.append(notice("error", fill(TEXT.offers_failed, {status})));
    return false;
  }
  state.offers = data.offers;
  state.year = data.year;
  state.waitlist = Boolean(data.waitlist);
  state.index = Object.fromEntries(data.offers.map((offer) => [offer.id, offer]));
  document.getElementById("brand").textContent = data.season;
  return true;
}

function fits(offer, birth) {
  if (!birth) return true;
  const age = state.year - birth;
  return age >= offer.min_age && (offer.max_age === null || age <= offer.max_age);
}

function courseOptions(select, birth) {
  const chosen = select.value;
  const options = [el("option", {value: ""}, TEXT.no_course)];
  for (const offer of state.offers) {
    if (!fits(offer, birth)) continue;
    // With the waiting list a full course stays selectable, the child then goes on its list
    const free = offer.free > 0 ? fill(TEXT.free, {n: offer.free})
      : state.waitlist ? fill(TEXT.full_waitlist, {n: offer.waiting || 0}) : TEXT.full;
    options.push(el("option", {value: offer.id, disabled: offer.free <= 0 && !state.waitlist},
      `${shortDate(offer.date)} ${offer.title} (${ages(offer)}, ${free})`));
  }
  select.replaceChildren(...options);
  if (options.some((option) => option.value === chosen && !option.disabled)) select.value = chosen;
}

function childBlock(list, number) {
  const id = randomHex(4);
  const years = [];
  for (let year = state.year - 4; year >= state.year - 17; year -= 1) years.push(el("option", {value: year}, year));
  const year = el("select", {id: "year-" + id, name: "year", required: true},
    el("option", {value: ""}, TEXT.choose), years);
  const selects = [1, 2, 3].map((n) => el("select", {id: `course-${id}-${n}`, name: "course"}));
  const block = el("fieldset", {class: "child"},
    el("legend", {}, fill(TEXT.child, {n: number})),
    el("div", {class: "row"},
      el("label", {for: "first-" + id}, TEXT.first,
        el("input", {id: "first-" + id, name: "first", required: true, maxlength: 40, autocomplete: "off"})),
      el("label", {for: "last-" + id}, TEXT.last,
        el("input", {id: "last-" + id, name: "last", required: true, maxlength: 40, autocomplete: "off"})),
      el("label", {for: "year-" + id}, TEXT.year, year)),
    el("div", {class: "row courses"},
      selects.map((select, index) => el("label", {for: select.id}, fill(TEXT.choice, {n: index + 1}), select))));
  for (const select of selects) courseOptions(select, 0);
  year.addEventListener("change", () => selects.forEach((select) => courseOptions(select, Number(year.value))));
  if (number > 1) {
    block.append(el("button", {type: "button", class: "quiet", onclick: () => {
      block.remove();
      renumber(list);
    }}, TEXT.remove_child));
  }
  return block;
}

function renumber(list) {
  list.querySelectorAll("fieldset.child").forEach((block, index) => {
    block.querySelector("legend").textContent = fill(TEXT.child, {n: index + 1});
  });
  const add = document.getElementById("add-child");
  if (add) add.hidden = list.children.length >= 3;
}

function registrationForm(main) {
  const message = el("div", {id: "message", "aria-live": "polite"});
  const email = el("input", {id: "email", name: "email", type: "email", required: true, maxlength: 254,
    autocomplete: "email", value: state.email});
  const list = el("div", {id: "children"});
  list.append(childBlock(list, 1));
  const add = el("button", {type: "button", id: "add-child", class: "quiet", onclick: () => {
    list.append(childBlock(list, list.children.length + 1));
    renumber(list);
  }}, TEXT.add_child);
  const submit = el("button", {type: "submit", class: "primary"}, TEXT.submit);
  const form = el("form", {id: "registration", novalidate: true},
    el("label", {for: "email", class: "wide"}, TEXT.email, email), list, add,
    el("p", {class: "small"}, TEXT.privacy), submit, message);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const children = [];
    let complete = email.value.trim() !== "";
    for (const block of list.querySelectorAll("fieldset.child")) {
      const value = (name) => block.querySelector(`[name="${name}"]`).value.trim();
      const offers = [...block.querySelectorAll('select[name="course"]')].map((select) => select.value)
        .filter((offer, index, all) => offer && all.indexOf(offer) === index);
      if (!value("first") || !value("last") || !value("year") || offers.length === 0) complete = false;
      children.push({first: value("first"), last: value("last"), year: Number(value("year")), offers});
    }
    if (!complete) {
      message.replaceChildren(notice("error", TEXT.missing));
      return;
    }
    // Family and token stay the same for every retry of this form, so a retry changes nothing twice
    state.pending = state.pending || state.family || {id: randomHex(8), token: randomHex(16)};
    const family = state.pending;
    const body = JSON.stringify({family: family.id, token: family.token, email: email.value.trim(), lang: LANG, children});
    submit.disabled = true;
    message.replaceChildren(notice("info", TEXT.sending));
    const {status, data} = await api("POST", "/api/registrations", {
      body, onWait: (seconds, n) => message.replaceChildren(notice("info", fill(TEXT.busy, {s: seconds, n})))});
    submit.disabled = false;
    if (status === 200 && data) {
      state.family = family;
      state.pending = null;
      state.waited = false;
      state.email = email.value.trim();
      state.results = data.results;
      history.replaceState(null, "", `/f/${family.id}#${family.token}`);
      await familyPage(main);
      return;
    }
    if (status === 409) state.pending = null;
    const code = data && data.error;
    message.replaceChildren(notice("error", (code && TEXT.errors[code]) || fill(TEXT.failed, {status})));
  });
  return form;
}

async function startPage(main) {
  main.replaceChildren(el("h1", {}, TEXT.title), el("p", {}, TEXT.intro));
  if (!(await loadOffers(main))) return;
  if (state.waitlist) main.append(el("p", {}, TEXT.waitlist_intro));
  main.append(registrationForm(main));
}

// Page of a family

function linkBox() {
  const link = location.href;
  const button = el("button", {type: "button", class: "quiet"}, TEXT.copy);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(link);
      button.textContent = TEXT.copied;
    } catch (error) {
      window.getSelection().selectAllChildren(document.getElementById("link"));
    }
  });
  return el("section", {class: "box"}, el("h2", {}, TEXT.link_title), el("p", {}, TEXT.link_text),
    el("p", {}, el("code", {id: "link"}, link)), button);
}

function resultList(results) {
  return el("section", {class: "box"}, el("h2", {}, TEXT.results_title),
    el("ul", {class: "results"}, results.map((item) => {
      const offer = state.index[item.offer];
      const course = offer ? `${offer.title}, ${shortDate(offer.date)}` : item.offer;
      return el("li", {class: "result-" + item.result},
        `${item.first} ${item.last}: ${course}: `, el("strong", {}, TEXT.results[item.result] || item.result));
    })));
}

// A deadline in Zurich, written like the other dates and times of the page
function deadlineText(stamp) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {timeZone: "Europe/Zurich", year: "numeric",
    month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23"}).formatToParts(new Date(stamp))
    .map((part) => [part.type, part.value]));
  return fill(TEXT.at, {date: shortDate(`${parts.year}-${parts.month}-${parts.day}`), time: clock(`${parts.hour}:${parts.minute}`)});
}

function waitingState(entry) {
  if (entry.status === "waiting") return fill(TEXT.waiting_state.waiting, {n: entry.position});
  if (entry.status === "offered") {
    return entry.deadline ? fill(TEXT.waiting_state.offered, {deadline: deadlineText(entry.deadline)})
      : TEXT.waiting_state.offered_soon;
  }
  return TEXT.waiting_state[entry.status] || entry.status;
}

function waitingTable(main, family, token, entries, message) {
  const act = async (entry, method, body, done) => {
    const path = `/api/families/${family}/waiting/${entry.offer.id}/${entry.child}`;
    const answer = await api(method, path, {token, body: body === undefined ? undefined : JSON.stringify(body)});
    state.results = null;
    if (answer.status === 200 || answer.status === 409) {
      await familyPage(main);
      const note = answer.status === 200 ? done : answer.data && answer.data.result === "expired" ? TEXT.too_late : "";
      if (note) document.getElementById("message").replaceChildren(notice(answer.status === 200 ? "info" : "error", note));
    } else {
      message.replaceChildren(notice("error", fill(TEXT.answer_failed, {status: answer.status})));
    }
  };
  const rows = entries.map((entry) => {
    const offer = entry.offer;
    const names = {first: entry.first, title: offer.title || offer.id};
    const buttons = [];
    if (entry.status === "offered" && entry.deadline) {
      buttons.push(el("button", {type: "button", class: "primary", onclick: () =>
        act(entry, "POST", {answer: "accept"}, fill(TEXT.accept_done, names))}, TEXT.accept));
      buttons.push(el("button", {type: "button", class: "quiet", onclick: () => {
        if (window.confirm(fill(TEXT.decline_question, names))) act(entry, "POST", {answer: "decline"}, "");
      }}, TEXT.decline));
    } else if (entry.status === "waiting") {
      buttons.push(el("button", {type: "button", class: "quiet", onclick: () => {
        if (window.confirm(fill(TEXT.leave_question, names))) act(entry, "DELETE", undefined, "");
      }}, TEXT.leave));
    }
    return el("tr", {class: "wait-" + entry.status},
      el("td", {}, `${entry.first} ${entry.last}`),
      el("td", {}, offer.title || offer.id),
      el("td", {}, offer.date ? `${shortDate(offer.date)} ${hours(offer)}` : ""),
      el("td", {}, waitingState(entry)),
      el("td", {class: "buttons"}, buttons));
  });
  return el("section", {class: "waiting"}, el("h2", {}, TEXT.waiting_title), el("div", {class: "scroll"}, el("table", {},
    el("thead", {}, el("tr", {}, TEXT.columns.map((column) => el("th", {scope: "col"}, column)))),
    el("tbody", {}, rows))));
}

function stateOf(registration) {
  if (registration.status === "cancelled") return registration.cancel_confirmed ? "cancel_confirmed" : "cancelled";
  return registration.confirmed ? "confirmed" : "registered";
}

async function familyPage(main) {
  const [, family] = location.pathname.match(/^\/f\/([0-9a-f]{16})$/) || [];
  const token = location.hash.slice(1);
  if (!family || !/^[0-9a-f]{32}$/.test(token)) {
    main.replaceChildren(el("h1", {}, TEXT.title), notice("error", TEXT.invalid));
    return;
  }
  state.family = {id: family, token};
  if (state.offers.length === 0) {
    main.replaceChildren();
    if (!(await loadOffers(main))) return;
  }
  const {status, data} = await api("GET", `/api/families/${family}`, {token});
  if (status !== 200 || !data) {
    main.replaceChildren(el("h1", {}, TEXT.title), notice("error", status === 404 ? TEXT.invalid : fill(TEXT.failed, {status})));
    return;
  }
  state.email = data.email;
  const message = el("div", {id: "message", "aria-live": "polite"});
  const rows = data.registrations.map((registration) => {
    const offer = registration.offer;
    const cancel = registration.status === "registered" ? el("button", {type: "button", class: "quiet", onclick: async () => {
      if (!window.confirm(fill(TEXT.cancel_question, {first: registration.first, title: offer.title}))) return;
      const path = `/api/families/${family}/registrations/${offer.id}/${registration.child}`;
      const answer = await api("DELETE", path, {token});
      state.results = null;
      if (answer.status === 200) {
        await familyPage(main);
        document.getElementById("message").replaceChildren(
          notice("info", fill(TEXT.cancel_done, {first: registration.first, title: offer.title})));
      } else if (answer.status === 409) {
        await familyPage(main);
      } else {
        message.replaceChildren(notice("error", fill(TEXT.cancel_failed, {status: answer.status})));
      }
    }}, TEXT.cancel) : "";
    return el("tr", {class: registration.status},
      el("td", {}, `${registration.first} ${registration.last}`),
      el("td", {}, offer.title || offer.id),
      el("td", {}, offer.date ? `${shortDate(offer.date)} ${hours(offer)}` : ""),
      el("td", {}, TEXT.status[stateOf(registration)]),
      el("td", {}, cancel));
  });
  const table = rows.length ? el("div", {class: "scroll"}, el("table", {},
    el("thead", {}, el("tr", {}, TEXT.columns.map((column) => el("th", {scope: "col"}, column)))),
    el("tbody", {}, rows))) : el("p", {}, TEXT.none);
  const more = el("button", {type: "button", class: "primary"}, TEXT.more);
  const again = el("button", {type: "button", class: "quiet", onclick: () => familyPage(main)}, TEXT.refresh);
  const waiting = data.waiting && data.waiting.length ? waitingTable(main, family, token, data.waiting, message) : "";
  main.replaceChildren(el("h1", {}, TEXT.family_title), message, state.results ? resultList(state.results) : "",
    linkBox(), table, waiting, el("p", {class: "actions"}, more, again));
  more.addEventListener("click", async () => {
    state.results = null;
    await loadOffers(el("div"));
    more.replaceWith(registrationForm(main));
  });
  // The confirmations arrive within seconds, so right after a registration the page looks once more
  if (state.results && !state.waited && data.registrations.some((registration) => stateOf(registration) === "registered")) {
    state.waited = true;
    setTimeout(() => {
      if (!document.getElementById("registration")) familyPage(main);
    }, 6000);
  }
  // An offer on its way or an accepted place turns into its next state within seconds as well
  const moving = (data.waiting || []).some((entry) => entry.status === "accepted" || (entry.status === "offered" && !entry.deadline));
  if (moving && state.refreshes < 5) {
    state.refreshes += 1;
    setTimeout(() => {
      if (!document.getElementById("registration")) familyPage(main);
    }, 4000);
  }
}

function start() {
  showFooter();
  const main = document.getElementById("main");
  if (document.body.dataset.page === "team") return;
  if (location.pathname.startsWith("/f/")) familyPage(main);
  else startPage(main);
}

document.addEventListener("DOMContentLoaded", start);
