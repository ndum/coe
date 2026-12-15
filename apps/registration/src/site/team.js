"use strict";
// Overview for the Ferienpass team. The browser signs in on /team with Basic authentication and sends
// the same login with every request below it, also for the downloads of the reports.

function longDate(iso) {
  const [year] = iso.split("-");
  return LANG === "de" ? `${shortDate(iso)}${year}` : `${shortDate(iso)}/${year}`;
}

function table(columns, rows) {
  return el("div", {class: "scroll"}, el("table", {},
    el("thead", {}, el("tr", {}, columns.map((column) => el("th", {scope: "col"}, column)))),
    el("tbody", {}, rows)));
}

async function teamOverview(main) {
  const {status, data} = await api("GET", "/team/api/overview");
  if (status !== 200 || !data) {
    main.replaceChildren(el("h1", {}, TEXT.team_title), notice("error", fill(TEXT.team_failed, {status})));
    return;
  }
  document.getElementById("brand").textContent = data.season;
  state.stats = data.stats;
  const rows = data.offers.map((offer) => el("tr", {class: offer.free === 0 ? "full" : null},
    el("td", {}, el("button", {type: "button", class: "link", onclick: () => teamList(main, offer.id)}, offer.title)),
    el("td", {}, shortDate(offer.date)),
    el("td", {}, hours(offer)),
    el("td", {}, offer.place),
    el("td", {}, ages(offer)),
    el("td", {class: "number"}, offer.capacity),
    el("td", {class: "number"}, offer.taken),
    el("td", {class: "number"}, offer.free),
    data.waitlist ? [el("td", {class: "number"}, offer.held), el("td", {class: "number"}, offer.waiting)] : []));
  const reports = data.reports.length ? el("ul", {class: "reports"}, data.reports.map((report) => el("li", {},
    `${longDate(report.day)}: `,
    report.files.map((file, index) => [index ? ", " : "",
      el("a", {href: `/team/reports/${report.day}/${file}`, download: ""}, TEXT.team_files[file] || file)]))))
    : el("p", {}, TEXT.team_no_reports);
  const columns = data.waitlist ? TEXT.team_columns.concat(TEXT.team_columns_waitlist) : TEXT.team_columns;
  main.replaceChildren(el("h1", {}, TEXT.team_title),
    el("p", {}, fill(TEXT.team_totals, {...data.totals, offers: data.offers.length}),
      data.waitlist ? " " + fill(TEXT.team_totals_waitlist, data.totals) : ""),
    el("p", {class: "actions"}, el("button", {type: "button", class: "quiet", onclick: () => teamOverview(main)}, TEXT.refresh)),
    table(columns, rows),
    statistics(data.stats),
    el("h2", {}, TEXT.team_reports), reports);
}

function counts(entry) {
  return [entry.registered, entry.waiting, entry.moved_up, entry.cancelled].map((value) => el("td", {class: "number"}, value));
}

// The counts of the function stats, only where it runs
function statistics(stats) {
  if (!stats || (stats.hours.length === 0 && stats.years.length === 0)) return "";
  const hourRows = stats.hours.map((entry) => {
    const start = Number(entry.hour.slice(11, 13));
    const label = fill(TEXT.hours, {start: clock(`${start}:00`), end: clock(`${(start + 1) % 24}:00`)});
    return el("tr", {}, el("td", {}, `${shortDate(entry.hour.slice(0, 10))} ${label}`), counts(entry));
  });
  const yearRows = stats.years.map((entry) => el("tr", {}, el("td", {}, entry.year), counts(entry)));
  return el("section", {class: "stats"}, el("h2", {}, TEXT.team_stats),
    el("h3", {}, TEXT.team_stats_hours), table([TEXT.team_stats_hour].concat(TEXT.team_stats_columns), hourRows),
    el("h3", {}, TEXT.team_stats_years), table([TEXT.team_stats_year].concat(TEXT.team_stats_columns), yearRows));
}

async function teamList(main, id) {
  const {status, data} = await api("GET", `/team/api/offers/${id}`);
  if (status !== 200 || !data) {
    main.replaceChildren(el("h1", {}, TEXT.team_title), notice("error", fill(TEXT.team_failed, {status})));
    return;
  }
  const offer = data.offer;
  const rows = data.registrations.map((person) => el("tr", {},
    el("td", {}, person.first),
    el("td", {}, person.last),
    el("td", {class: "number"}, person.year),
    el("td", {}, person.email),
    el("td", {}, moment(person.registered))));
  const waiting = (data.waiting || []).map((person) => el("tr", {},
    el("td", {}, person.first),
    el("td", {}, person.last),
    el("td", {class: "number"}, person.year),
    el("td", {}, person.email),
    el("td", {}, moment(person.joined)),
    el("td", {}, fill(TEXT.team_waiting_state[person.status] || person.status,
      {deadline: person.deadline ? deadlineText(person.deadline) : "…"}))));
  const counted = state.stats && state.stats.offers[offer.id];
  main.replaceChildren(el("h1", {}, fill(TEXT.team_list, {title: offer.title, date: shortDate(offer.date)})),
    el("p", {}, `${hours(offer)}, ${offer.place}, ${ages(offer)}, ${data.registrations.length}/${offer.capacity}`),
    counted ? el("p", {}, fill(TEXT.team_stats_course, counted)) : "",
    rows.length ? table(TEXT.team_list_columns, rows) : el("p", {}, TEXT.team_empty),
    waiting.length ? el("section", {class: "waiting"}, el("h2", {}, TEXT.team_waiting), table(TEXT.team_waiting_columns, waiting)) : "",
    el("p", {class: "actions"}, el("button", {type: "button", class: "quiet", onclick: () => teamOverview(main)}, TEXT.team_back)));
}

document.addEventListener("DOMContentLoaded", () => teamOverview(document.getElementById("main")));
