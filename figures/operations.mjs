/**
 * Figures of part 7, operations. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/operations.mjs
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { arrow, band, figure, label, line, measure, meta, note, SIZE, strip, tile } from './diagram.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Stops the script when a free text is wider than the room it has */
function fitted(x, y, text, width, anchor = 'start', { code = false } = {}) {
  const needed = measure(text, SIZE.sub, { mono: code });
  if (needed > width) {
    throw new Error(`"${text}" needs about ${Math.ceil(needed)} px but has only ${Math.floor(width)} px. Move or shorten it.`);
  }
  return note(x, y, text, anchor, { code });
}

// Chapter 7.1, the logs of the portal with filter and alarm, and the trail of every call

const AUDIT = {
  de: {
    title: 'Logs mit Filter und Alarm, CloudTrail mit Trail',
    desc:
      'Oben liegt CloudWatch Logs. Die Tasks des Portals auf Fargate schreiben jede Anfrage als Zeile in die ' +
      'Log-Gruppe /ecs/coe-abc-portal, die ihre Ereignisse sieben Tage behält. Logs Insights fragt die ' +
      'Gruppe bei Bedarf ab. Ein Metrikfilter zählt jede Zeile mit einem Status 5xx in die Metrik ' +
      'ServerErrors. Sobald in einer Minute ein Fehler auftritt, geht der Alarm coe-abc-errors los und ' +
      'schickt eine Nachricht an das Topic coe-abc-alerts, das sie per Mail weitergibt. Unten liegt ' +
      'CloudTrail. Konsole, CLI und OpenTofu rufen die API von AWS auf. CloudTrail hält jeden Aufruf ' +
      'als Ereignis fest. Der Ereignisverlauf zeigt die Ereignisse der Verwaltung 90 Tage lang ohne Kosten. ' +
      'Der Trail coe-abc-trail gilt für beide Regionen und schreibt die Ereignisse alle paar Minuten als ' +
      'Dateien in den Bucket coe-abc-trail-<Konto>, verschlüsselt mit dem eigenen Schlüssel alias/coe-abc ' +
      'und mit Prüfsummen. Achte darauf, dass Logs zeigen, was eine Anwendung tut. Wer etwas am Konto ' +
      'ändert, zeigt CloudTrail.',
    logs: 'CloudWatch Logs',
    logsMeta: 'was das Portal tut',
    portal: ['Portal auf Fargate', 'eine Zeile pro Anfrage'],
    group: ['Log-Gruppe, 7 Tage', '/ecs/coe-abc-portal'],
    insights: ['Logs Insights', 'Abfragen bei Bedarf'],
    filter: ['Metrikfilter', 'zählt Status 5xx'],
    alarm: ['Alarm coe-abc-errors', 'ab 1 Fehler pro Minute'],
    topic: ['Topic coe-abc-alerts', 'Mail an dich'],
    stdout: 'stdout',
    trail: 'AWS CloudTrail',
    trailMeta: 'wer was am Konto ändert',
    callers: ['Konsole, CLI, OpenTofu', 'rufen die API auf'],
    cloudtrail: ['CloudTrail', 'ein Ereignis pro Aufruf'],
    history: ['Ereignisverlauf', '90 Tage, kostenlos'],
    trailTile: ['Trail coe-abc-trail', 'beide Regionen, Prüfsummen'],
    bucket: ['Bucket für den Trail', 'coe-abc-trail-<Konto>', 'alias/coe-abc'],
  },
  en: {
    title: 'Logs with filter and alarm, CloudTrail with a trail',
    desc:
      'At the top is CloudWatch Logs. The tasks of the portal on Fargate write every request as a line into ' +
      'the log group /ecs/coe-abc-portal, which keeps its events for seven days. Logs Insights queries the ' +
      'group on demand. A metric filter counts every line with a status 5xx into the metric ServerErrors. ' +
      'The alarm coe-abc-errors goes off as soon as an error occurs within a minute and sends a message to ' +
      'the topic coe-abc-alerts, which passes it on by email. At the bottom is CloudTrail. The console, the ' +
      'CLI and OpenTofu call the AWS API, and CloudTrail records every call as an event. The event history ' +
      'shows the management events for 90 days at no cost. The trail coe-abc-trail covers both regions and ' +
      'writes the events every few minutes as files into the bucket coe-abc-trail-<account>, encrypted with ' +
      'your own key alias/coe-abc and with digest files. Notice that logs show what an application does, and ' +
      'CloudTrail shows who changes something in the account.',
    logs: 'CloudWatch Logs',
    logsMeta: 'what the portal does',
    portal: ['Portal on Fargate', 'one line per request'],
    group: ['Log group, 7 days', '/ecs/coe-abc-portal'],
    insights: ['Logs Insights', 'queries on demand'],
    filter: ['Metric filter', 'counts status 5xx'],
    alarm: ['Alarm coe-abc-errors', 'from 1 error per minute'],
    topic: ['Topic coe-abc-alerts', 'email to you'],
    stdout: 'stdout',
    trail: 'AWS CloudTrail',
    trailMeta: 'who changes what in the account',
    callers: ['Console, CLI, OpenTofu', 'call the API'],
    cloudtrail: ['CloudTrail', 'one event per call'],
    history: ['Event history', '90 days, free'],
    trailTile: ['Trail coe-abc-trail', 'both regions, digests'],
    bucket: ['Bucket of the trail', 'coe-abc-trail-<account>', 'alias/coe-abc'],
  },
};

function audit(lang) {
  const t = AUDIT[lang];
  const id = `p7c1-audit-${lang}`;
  const col = [32, 288, 544, 800];
  const w = 208;
  const body = [
    band(16, 16, 1008, 196, 2),
    label(32, 40, t.logs, 'start', { tone: 'blue' }),
    meta(32, 56, t.logsMeta),
    tile(col[0], 68, w, 52, t.portal[0], t.portal[1], { icon: 'container' }),
    tile(col[1], 68, w, 52, t.group[0], t.group[1], { icon: 'logs', accent: true, code: true }),
    tile(col[2], 68, w, 52, t.insights[0], t.insights[1], { icon: 'chart' }),
    tile(col[1], 144, w, 52, t.filter[0], t.filter[1], { icon: 'cog' }),
    tile(col[2], 144, w, 52, t.alarm[0], t.alarm[1], { icon: 'bell', accent: true }),
    tile(col[3], 144, w, 52, t.topic[0], t.topic[1], { icon: 'user' }),
    // The gap is narrow, so the label stands a little higher, clear of the arrowhead below it
    arrow(id, [[col[0] + w, 94], [col[1] - 2, 94]], { accent: true }),
    fitted(col[0] + w + 24, 84, t.stdout, 44, 'middle', { code: true }),
    arrow(id, [[col[1] + w, 94], [col[2] - 2, 94]]),
    arrow(id, [[col[1] + w / 2, 120], [col[1] + w / 2, 142]]),
    arrow(id, [[col[1] + w, 170], [col[2] - 2, 170]], { accent: true }),
    arrow(id, [[col[2] + w, 170], [col[3] - 2, 170]], { accent: true }),
    band(16, 228, 1008, 196, 1),
    label(32, 252, t.trail),
    meta(32, 268, t.trailMeta),
    tile(col[0], 280, w, 52, t.callers[0], t.callers[1], { icon: 'user' }),
    tile(col[1], 280, w, 52, t.cloudtrail[0], t.cloudtrail[1], { icon: 'shield', accent: true }),
    tile(col[2], 280, w, 52, t.history[0], t.history[1], { icon: 'clock' }),
    tile(col[2], 352, w, 56, t.trailTile[0], t.trailTile[1], { icon: 'doc', accent: true }),
    tile(col[3], 352, w, 56, t.bucket[0], t.bucket[1], { icon: 'disk', code: true, detail: t.bucket[2] }),
    arrow(id, [[col[0] + w, 306], [col[1] - 2, 306]], { accent: true }),
    arrow(id, [[col[1] + w, 306], [col[2] - 2, 306]]),
    arrow(id, [[col[1] + w / 2, 332], [col[1] + w / 2, 380], [col[2] - 2, 380]], { accent: true }),
    arrow(id, [[col[2] + w, 380], [col[3] - 2, 380]], { accent: true }),
  ];
  return figure({ id, width: 1040, height: 440, title: t.title, desc: t.desc, body });
}

// Chapter 7.2, how S3 encrypts a file with a data key from KMS

const KEYS = {
  de: {
    title: 'Wie S3 eine Datei mit einem Schlüssel aus KMS verschlüsselt',
    desc:
      'Links stehen das Portal und die Funktion coe-abc-files. Das Portal lädt eine Datei hoch, die Funktion ' +
      'liest jede neue Datei. Beide arbeiten mit LabRole. In der Mitte liegt der Bucket coe-abc-files in S3 mit der ' +
      'Standardverschlüsselung SSE-KMS und einem Bucket Key. Lädt das Portal mit PutObject eine Datei hoch, ' +
      'holt S3 bei KMS mit GenerateDataKey einen Datenschlüssel. KMS gibt ihn einmal im Klartext und einmal ' +
      'verschlüsselt zurück. S3 verschlüsselt den Inhalt mit dem Datenschlüssel und legt den verschlüsselten ' +
      'Datenschlüssel neben das Objekt. Den Klartext vergisst S3. Liest die Funktion die Datei mit GetObject, ' +
      'schickt S3 den verschlüsselten Datenschlüssel mit Decrypt an KMS. KMS prüft die Rechte und gibt den ' +
      'Datenschlüssel nur dann zurück. Rechts liegt der KMS-Schlüssel alias/coe-abc. Er verlässt KMS nie. ' +
      'Seine Key Policy erlaubt dem Konto und CloudTrail den Zugriff, sein Material wechselt einmal im Jahr ' +
      'und er kostet pro Monat. KMS löscht ihn erst nach einer Wartezeit von 7 bis 30 Tagen. Achte ' +
      'darauf, dass der Bucket Key viele Anfragen an KMS spart, weil S3 einen Zwischenschlüssel für viele ' +
      'Objekte verwendet.',
    programs: 'Programme',
    programsMeta: 'mit LabRole',
    portal: ['Portal', 'lädt eine Datei hoch'],
    function: ['Funktion coe-abc-files', 'liest die neue Datei'],
    s3: 'Amazon S3',
    s3Meta: 'Bucket coe-abc-files',
    sse: ['Standardverschlüsselung SSE-KMS', 'mit Bucket Key, gilt für neue Objekte'],
    object: 'Objekt uploads/protokoll.pdf',
    content: 'Inhalt, verschlüsselt mit dem Datenschlüssel',
    dataKey: 'Datenschlüssel, verschlüsselt mit dem KMS-Schlüssel',
    bucketKey: 'Bucket Key: ein Zwischenschlüssel, weniger Anfragen an KMS',
    kms: 'AWS KMS',
    kmsMeta: 'us-east-1',
    key: ['KMS-Schlüssel', 'alias/coe-abc'],
    never: 'verlässt KMS nie',
    facts: ['Key Policy: Konto und CloudTrail', 'Rotation einmal im Jahr', 'kostet pro Monat', 'Löschen nach 7 bis 30 Tagen'],
  },
  en: {
    title: 'How S3 encrypts a file with a key from KMS',
    desc:
      'On the left are the portal, which uploads a file, and the function coe-abc-files, which reads every ' +
      'new file. Both work with LabRole. In the middle is the bucket coe-abc-files in S3 with the default ' +
      'encryption SSE-KMS and a bucket key. When the portal uploads a file with PutObject, S3 gets a data key ' +
      'from KMS with GenerateDataKey. KMS returns it once in plaintext and once encrypted. S3 encrypts the ' +
      'content with the data key and stores the encrypted data key next to the object. S3 forgets the ' +
      'plaintext. When the function reads the file with GetObject, S3 sends the encrypted data key to KMS ' +
      'with Decrypt. KMS checks the permissions and only then returns the data key. On the right is the KMS ' +
      'key alias/coe-abc. It never leaves KMS. Its key policy gives access to the account and to CloudTrail, ' +
      'its material rotates once a year, it is billed by the month, and KMS deletes it only after a waiting ' +
      'period of 7 to 30 days. Notice that the bucket key saves many requests to KMS, because S3 uses one ' +
      'intermediate key for many objects.',
    programs: 'Programs',
    programsMeta: 'with LabRole',
    portal: ['Portal', 'uploads a file'],
    function: ['Function coe-abc-files', 'reads the new file'],
    s3: 'Amazon S3',
    s3Meta: 'bucket coe-abc-files',
    sse: ['Default encryption SSE-KMS', 'with bucket key, applies to new objects'],
    object: 'Object uploads/minutes.pdf',
    content: 'Content, encrypted with the data key',
    dataKey: 'Data key, encrypted with the KMS key',
    bucketKey: 'Bucket key: one intermediate key, fewer requests to KMS',
    kms: 'AWS KMS',
    kmsMeta: 'us-east-1',
    key: ['KMS key', 'alias/coe-abc'],
    never: 'never leaves KMS',
    facts: ['Key policy: account and CloudTrail', 'Rotation once a year', 'billed by the month', 'Deletion after 7 to 30 days'],
  },
};

function keys(lang) {
  const t = KEYS[lang];
  const id = `p7c2-keys-${lang}`;
  // The bands of the programs and of S3 are only as wide as their content needs, so the gap before
  // KMS holds GenerateDataKey between the borders of the bands
  const s3 = 328;
  const body = [
    band(16, 16, 232, 332, 1),
    label(32, 40, t.programs),
    meta(32, 56, t.programsMeta),
    tile(32, 80, 200, 52, t.portal[0], t.portal[1], { icon: 'container' }),
    tile(32, 236, 200, 52, t.function[0], t.function[1], { icon: 'cog' }),
    band(s3, 16, 384, 332, 2),
    label(s3 + 16, 40, t.s3, 'start', { tone: 'blue' }),
    meta(s3 + 16, 56, t.s3Meta),
    tile(s3 + 16, 80, 352, 52, t.sse[0], t.sse[1], { icon: 'disk', accent: true }),
    band(s3 + 16, 148, 352, 140, 1),
    label(s3 + 32, 172, t.object),
    strip(s3 + 32, 188, 320, 30, t.content),
    strip(s3 + 32, 228, 320, 30, t.dataKey),
    strip(s3 + 16, 302, 352, 30, t.bucketKey),
    band(824, 16, 240, 332, 3),
    label(840, 40, t.kms, 'start', { tone: 'violet' }),
    meta(840, 56, t.kmsMeta),
    tile(840, 80, 208, 52, t.key[0], t.key[1], { icon: 'key', tone: 'violet', code: true }),
    fitted(944, 150, t.never, 200, 'middle'),
  ];
  t.facts.forEach((fact, i) => body.push(strip(840, 164 + i * 40, 208, 30, fact)));
  // The labels of the calls stand in the gaps between the bands, Decrypt above the corner of its arrow
  const kms = 824;
  const right = s3 + 384;
  body.push(
    arrow(id, [[232, 106], [s3 + 14, 106]], { accent: true }),
    fitted((248 + s3) / 2, 98, 'PutObject', s3 - 248 - 12, 'middle', { code: true }),
    arrow(id, [[232, 262], [s3 + 14, 262]]),
    fitted((248 + s3) / 2, 254, 'GetObject', s3 - 248 - 12, 'middle', { code: true }),
    arrow(id, [[right - 16, 106], [kms + 14, 106]], { accent: true }),
    fitted((right + kms) / 2, 98, 'GenerateDataKey', kms - right - 12, 'middle', { code: true }),
    arrow(id, [[right - 16, 243], [right + 72, 243], [right + 72, 124], [kms + 14, 124]]),
    fitted(right + 64, 235, 'Decrypt', 56, 'end', { code: true }),
  );
  return figure({ id, width: 1080, height: 364, title: t.title, desc: t.desc, body });
}

// Chapter 7.3, RPO and RTO on a time line, and the two ways back for the table

const BACKUP = {
  de: {
    title: 'RPO und RTO und zwei Wege zurück für die Tabelle',
    desc:
      'Oben läuft eine Zeitachse von links nach rechts, nicht massstäblich. Um 5 Uhr UTC sichert der Plan ' +
      'die Tabelle. Um 14.10 Uhr löscht ein Fehler Einträge, um 14.40 Uhr läuft das Portal wieder. ' +
      'Unter der Achse stehen drei Spannen. Mit der täglichen Sicherung allein gehen die Daten von 5 bis ' +
      '14.10 Uhr verloren, das RPO beträgt also 9 Stunden und 10 Minuten. Mit PITR stellst du die Tabelle ' +
      'auf eine Sekunde vor dem Fehler her, das RPO schrumpft auf Sekunden. Die 30 Minuten vom Fehler bis ' +
      'zum Betrieb sind das RTO. Unten stehen zwei Wege zurück. Im ersten hält PITR jede Änderung der Tabelle ' +
      'coe-abc-events 35 Tage lang fest. Der Befehl restore-table-to-point-in-time legt daraus die neue ' +
      'Tabelle coe-abc-events-restored an. Im zweiten sichert der Plan coe-abc die Tabelle täglich um 5 Uhr ' +
      'UTC in den Tresor coe-abc, der aus der CLI stammt und jeden tofu destroy übersteht. Jeder ' +
      'Wiederherstellungspunkt bleibt dort sieben Tage. Achte darauf, dass jede Wiederherstellung eine neue ' +
      'Tabelle anlegt und die alte stehen lässt.',
    timeline: 'Zeitachse eines Fehlers',
    timelineMeta: 'nicht massstäblich',
    moments: [['5 Uhr UTC', 'tägliche Sicherung'], ['14.10 Uhr', 'Fehler löscht Einträge'], ['14.40 Uhr', 'Portal läuft wieder']],
    rpoDaily: 'RPO mit der täglichen Sicherung: 9 h 10 min',
    rpoPitr: 'RPO mit PITR: Sekunden',
    rto: 'RTO: 30 min',
    ways: 'Zwei Wege zurück',
    waysMeta: 'beide legen eine neue Tabelle an',
    table: ['Tabelle', 'coe-abc-events'],
    pitr: ['PITR', 'jede Sekunde, 35 Tage'],
    restore: ['Wiederherstellung', 'auf eine Sekunde genau'],
    restored: ['Neue Tabelle', 'coe-abc-events-restored'],
    plan: ['Plan coe-abc', 'täglich 5 Uhr UTC'],
    vault: ['Tresor coe-abc', 'aus der CLI, bleibt'],
    point: ['Wiederherstellungspunkt', 'bleibt 7 Tage'],
  },
  en: {
    title: 'RPO and RTO, and two ways back for the table',
    desc:
      'At the top, a time line runs from left to right, not to scale. At 5 a.m. UTC the plan backs up the ' +
      'table. At 2:10 p.m. an error deletes items, at 2:40 p.m. the portal runs again. Three spans sit below ' +
      'the line. With the daily backup alone, the data from 5 a.m. to 2:10 p.m. is lost, so the RPO is 9 hours and 10 ' +
      'minutes. With PITR you restore the table to one second before the error, and the RPO shrinks to ' +
      'seconds. The 30 minutes from the error to normal operation are the RTO. At the bottom are two ways ' +
      'back. In the first, PITR keeps every change of the table coe-abc-events for 35 days, and the command ' +
      'restore-table-to-point-in-time creates the new table coe-abc-events-restored from it. In the second, ' +
      'the plan coe-abc backs up the table daily at 5 a.m. UTC into the vault coe-abc, which comes from the ' +
      'CLI and outlives every tofu destroy. Each recovery point stays there for seven days. Notice that ' +
      'every restore creates a new table and leaves the old one as it is.',
    timeline: 'Time line of an error',
    timelineMeta: 'not to scale',
    moments: [['5 a.m. UTC', 'daily backup'], ['2:10 p.m.', 'an error deletes items'], ['2:40 p.m.', 'portal runs again']],
    rpoDaily: 'RPO with the daily backup: 9 h 10 min',
    rpoPitr: 'RPO with PITR: seconds',
    rto: 'RTO: 30 min',
    ways: 'Two ways back',
    waysMeta: 'both create a new table',
    table: ['Table', 'coe-abc-events'],
    pitr: ['PITR', 'every second, 35 days'],
    restore: ['Restore', 'to the second'],
    restored: ['New table', 'coe-abc-events-restored'],
    plan: ['Plan coe-abc', 'daily at 5 a.m. UTC'],
    vault: ['Vault coe-abc', 'from the CLI, stays'],
    point: ['Recovery point', 'stays 7 days'],
  },
};

function backup(lang) {
  const t = BACKUP[lang];
  const id = `p7c3-backup-${lang}`;
  const col = [32, 288, 544, 800];
  const w = 208;
  const axis = 116;
  const at = [96, 600, 864];
  const body = [
    band(16, 16, 1008, 196, 1),
    label(32, 40, t.timeline),
    meta(32, 56, t.timelineMeta),
    arrow(id, [[48, axis], [1000, axis]]),
  ];
  t.moments.forEach(([time, text], i) => {
    body.push(line([[at[i], axis - 8], [at[i], axis + 8]], { accent: i === 1 }));
    body.push(fitted(at[i], axis - 30, time, 120, 'middle'));
    body.push(fitted(at[i], axis - 16, text, 220, 'middle'));
  });
  // Brackets under the axis, each ends in two short ticks
  const bracket = (x1, x2, y) => line([[x1, y - 6], [x1, y], [x2, y], [x2, y - 6]], { accent: true });
  body.push(
    bracket(at[0], at[1], 148),
    fitted((at[0] + at[1]) / 2, 166, t.rpoDaily, at[1] - at[0], 'middle'),
    bracket(at[1] - 14, at[1], 182),
    fitted(at[1] - 20, 196, t.rpoPitr, 200, 'end'),
    bracket(at[1], at[2], 148),
    fitted((at[1] + at[2]) / 2, 166, t.rto, at[2] - at[1], 'middle'),
    band(16, 228, 1008, 196, 2),
    label(32, 252, t.ways, 'start', { tone: 'blue' }),
    meta(32, 268, t.waysMeta),
    tile(col[0], 280, w, 52, t.table[0], t.table[1], { icon: 'database', tone: 'violet', code: true }),
    tile(col[1], 280, w, 52, t.pitr[0], t.pitr[1], { icon: 'clock', accent: true }),
    tile(col[2], 280, w, 52, t.restore[0], t.restore[1], { icon: 'sync' }),
    tile(col[3], 280, w, 52, t.restored[0], t.restored[1], { icon: 'database', tone: 'violet', code: true }),
    tile(col[1], 356, w, 52, t.plan[0], t.plan[1], { icon: 'clock' }),
    tile(col[2], 356, w, 52, t.vault[0], t.vault[1], { icon: 'shield', accent: true }),
    tile(col[3], 356, w, 52, t.point[0], t.point[1], { icon: 'disk' }),
    arrow(id, [[col[0] + w, 306], [col[1] - 2, 306]], { accent: true }),
    arrow(id, [[col[1] + w, 306], [col[2] - 2, 306]], { accent: true }),
    arrow(id, [[col[2] + w, 306], [col[3] - 2, 306]], { accent: true }),
    arrow(id, [[col[0] + w / 2, 332], [col[0] + w / 2, 382], [col[1] - 2, 382]]),
    arrow(id, [[col[1] + w, 382], [col[2] - 2, 382]]),
    arrow(id, [[col[2] + w, 382], [col[3] - 2, 382]]),
  );
  return figure({ id, width: 1040, height: 440, title: t.title, desc: t.desc, body });
}

const FIGURES = { 'p7c1-audit': audit, 'p7c2-keys': keys, 'p7c3-backup': backup };

for (const lang of ['de', 'en']) {
  const folder = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(folder, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) {
    writeFileSync(join(folder, `${name}.svg`), draw(lang));
  }
}
