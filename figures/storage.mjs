/**
 * Figures of part 3, storage and databases. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/storage.mjs
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { arrow, band, figure, label, measure, meta, note, SIZE, strip, tile } from './diagram.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Stops the script when a free text is wider than the room it has */
function fitted(x, y, text, width, anchor = 'start', { code = false } = {}) {
  const needed = measure(text, SIZE.sub, { mono: code });
  if (needed > width) {
    throw new Error(`"${text}" needs about ${Math.ceil(needed)} px but has only ${Math.floor(width)} px. Move or shorten it.`);
  }
  return note(x, y, text, anchor, { code });
}

// Chapter 3.2, the database in the private subnets

const DATABASE = {
  de: {
    title: 'Die Datenbank in den privaten Subnetzen',
    desc:
      'Die VPC coe-abc-vpc mit den Zonen us-east-1a links und us-east-1b rechts. Oben kommen Anfragen aus dem ' +
      'Internet über HTTP und vom Laptop über Session Manager zum Portal im öffentlichen Subnetz von us-east-1a, ' +
      'das in der Gruppe web liegt. Darunter liegt im privaten Subnetz derselben Zone die Datenbank coe-abc-db mit ' +
      'PostgreSQL in der Gruppe db, die Port 5432 nur aus der Gruppe web annimmt. Im privaten Subnetz von ' +
      'us-east-1b steht die Kopie, die RDS nur mit Multi-AZ betreibt. Ein Band unten zeigt die Subnetzgruppe ' +
      'coe-abc-db aus den beiden privaten Subnetzen. Achte darauf, dass kein Pfeil aus dem Internet direkt zur ' +
      'Datenbank führt.',
    internet: ['Internet', 'HTTP 80'],
    laptop: ['Laptop', 'Session Manager'],
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc, 10.0.0.0/16 in us-east-1',
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Öffentliches Subnetz',
    privateLabel: 'Privates Subnetz',
    public: ['public1', 'public2'],
    private: ['private1', 'private2'],
    portal: ['Portal', 'EC2 in der Gruppe web'],
    spare: ['frei', 'zweite Instanz ab Teil 4'],
    database: ['Datenbank coe-abc-db', 'PostgreSQL in der Gruppe db'],
    standby: ['Kopie mit Multi-AZ', 'nicht im Kurs, kostet mehr'],
    port: 'TCP 5432',
    sync: 'synchron',
    group: 'Subnetzgruppe coe-abc-db aus private1 und private2',
  },
  en: {
    title: 'The database in the private subnets',
    desc:
      'The VPC coe-abc-vpc with the zone us-east-1a on the left and us-east-1b on the right. At the top, requests ' +
      'from the internet over HTTP and from the laptop through Session Manager reach the portal in the public ' +
      'subnet of us-east-1a, which belongs to the group web. Below it, in the private subnet of the same zone, ' +
      'lies the database coe-abc-db with PostgreSQL in the group db, which accepts port 5432 only from the group ' +
      'web. The private subnet of us-east-1b holds the copy that RDS runs only with Multi-AZ. A band at the bottom ' +
      'shows the subnet group coe-abc-db made of the two private subnets. Notice that no arrow leads from the ' +
      'internet straight to the database.',
    internet: ['Internet', 'HTTP 80'],
    laptop: ['Laptop', 'Session Manager'],
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc, 10.0.0.0/16 in us-east-1',
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Public subnet',
    privateLabel: 'Private subnet',
    public: ['public1', 'public2'],
    private: ['private1', 'private2'],
    portal: ['Portal', 'EC2 in the group web'],
    spare: ['free', 'second instance from part 4'],
    database: ['Database coe-abc-db', 'PostgreSQL in the group db'],
    standby: ['Copy with Multi-AZ', 'not in the course, costs more'],
    port: 'TCP 5432',
    sync: 'synchronous',
    group: 'Subnet group coe-abc-db of private1 and private2',
  },
};

function database(lang) {
  const t = DATABASE[lang];
  const id = `p3c2-database-${lang}`;
  const zoneX = [40, 392];
  const zoneW = 328;
  const body = [
    tile(40, 16, 168, 48, t.internet[0], t.internet[1], { icon: 'globe' }),
    tile(232, 16, 188, 48, t.laptop[0], t.laptop[1], { icon: 'client' }),
    band(16, 92, 728, 412, 2),
    label(32, 116, t.vpc, 'start', { tone: 'blue' }),
    meta(32, 134, t.vpcMeta),
  ];
  zoneX.forEach((x, i) => {
    body.push(band(x, 148, zoneW, 302, 1), label(x + 14, 170, 'Availability Zone'), meta(x + 14, 186, t.zones[i]));
    body.push(band(x + 12, 198, zoneW - 24, 112, 4), label(x + 26, 218, t.publicLabel), meta(x + 26, 234, t.public[i]));
    body.push(band(x + 12, 322, zoneW - 24, 116, 3), label(x + 26, 342, t.privateLabel, 'start', { tone: 'violet' }), meta(x + 26, 358, t.private[i]));
  });
  body.push(
    tile(zoneX[0] + 26, 246, 276, 52, t.portal[0], t.portal[1], { icon: 'server', accent: true }),
    tile(zoneX[1] + 26, 246, 276, 52, t.spare[0], t.spare[1]),
    tile(zoneX[0] + 26, 372, 276, 52, t.database[0], t.database[1], { icon: 'database', tone: 'violet' }),
    // The copy leaves room on its left for the label of the arrow, inside its subnet
    tile(zoneX[1] + 88, 372, 214, 52, t.standby[0], t.standby[1], { icon: 'database' }),
    // Requests from the internet and the tunnel of Session Manager end at the portal, both come down
    // right of the names of the VPC, the zone and the subnet
    arrow(id, [[124, 64], [124, 78], [248, 78], [248, 244]], { accent: true }),
    arrow(id, [[326, 64], [326, 244]], { dashed: true }),
    // Only the portal reaches the database, the copy follows every change. The arrow passes right of
    // the name of the private subnet, which is wider in some fonts
    arrow(id, [[220, 298], [220, 370]], { accent: true }),
    fitted(230, 364, t.port, 96, 'start', { code: true }),
    arrow(id, [[342, 398], [zoneX[1] + 86, 398]], { dashed: true }),
    fitted(zoneX[1] + 50, 388, t.sync, 68, 'middle'),
    strip(40, 462, 680, 30, t.group),
  );
  return figure({ id, width: 760, height: 520, title: t.title, desc: t.desc, body });
}

// Assignment 3, where the portal keeps its data

const DATA = {
  de: {
    title: 'Wo das Portal seine Daten ablegt',
    desc:
      'Das Portal in der Mitte läuft auf EC2 und liest seine Einstellungen aus /etc/portal.env. Oben rufen die ' +
      'Mitglieder es im Browser über HTTP auf. Links holt es mit PORTAL_DB_SECRET das Passwort aus Secrets Manager ' +
      'und verbindet sich mit PORTAL_DB_HOST mit der Datenbank auf RDS, die Mitglieder und Mitteilungen enthält. ' +
      'Rechts legt es mit PORTAL_BUCKET Dateien unter uploads/ in S3 ab und schreibt mit PORTAL_EVENTS_TABLE ' +
      'Ereignisse in DynamoDB. Gestrichelt holt der Browser eine Datei mit einer Presigned URL direkt aus S3. ' +
      'Achte darauf, dass in den Einstellungen nur Namen und Adressen stehen, das Passwort bleibt in Secrets Manager.',
    browser: ['Mitglieder', 'im Browser'],
    portal: ['Portal', 'EC2 mit /etc/portal.env'],
    secret: ['Secrets Manager', 'Passwort der Datenbank'],
    rds: ['RDS mit PostgreSQL', 'Mitglieder, Mitteilungen'],
    s3: ['S3', 'Dateien unter uploads/'],
    dynamodb: ['DynamoDB', 'Ereignisse nach Tag'],
    http: 'HTTP',
    presigned: 'Download mit Presigned URL',
    footer: 'Nur die Datenbank liegt in der VPC, die anderen Dienste erreicht das Portal über HTTPS',
  },
  en: {
    title: 'Where the portal keeps its data',
    desc:
      'The portal in the middle runs on EC2 and reads its settings from /etc/portal.env. At the top, members open ' +
      'it in the browser over HTTP. On the left, it fetches the password from Secrets Manager with ' +
      'PORTAL_DB_SECRET and connects with PORTAL_DB_HOST to the database on RDS, which holds members and ' +
      'announcements. On the right, it stores files under uploads/ in S3 with PORTAL_BUCKET and writes events into ' +
      'DynamoDB with PORTAL_EVENTS_TABLE. A dashed arrow shows the browser fetching a file straight from S3 with a ' +
      'presigned URL. Notice that the settings hold only names and addresses, the password stays in Secrets Manager.',
    browser: ['Members', 'in the browser'],
    portal: ['Portal', 'EC2 with /etc/portal.env'],
    secret: ['Secrets Manager', 'password of the database'],
    rds: ['RDS with PostgreSQL', 'members, announcements'],
    s3: ['S3', 'files under uploads/'],
    dynamodb: ['DynamoDB', 'events by day'],
    http: 'HTTP',
    presigned: 'download with a presigned URL',
    footer: 'Only the database lies in the VPC, the portal reaches the other services over HTTPS',
  },
};

function data(lang) {
  const t = DATA[lang];
  const id = `p3c5-portal-data-${lang}`;
  const body = [
    tile(286, 16, 188, 48, t.browser[0], t.browser[1], { icon: 'group' }),
    tile(262, 168, 236, 60, t.portal[0], t.portal[1], { icon: 'server', accent: true }),
    tile(24, 104, 210, 56, t.secret[0], t.secret[1], { icon: 'lock' }),
    tile(24, 260, 210, 56, t.rds[0], t.rds[1], { icon: 'database', tone: 'violet' }),
    tile(526, 104, 210, 56, t.s3[0], t.s3[1], { icon: 'disk' }),
    tile(526, 260, 210, 56, t.dynamodb[0], t.dynamodb[1], { icon: 'database' }),
    arrow(id, [[380, 64], [380, 166]], { accent: true }),
    fitted(390, 118, t.http, 60),
    // The four settings of the portal, each leads to one service
    arrow(id, [[262, 186], [248, 186], [248, 132], [236, 132]]),
    arrow(id, [[262, 210], [248, 210], [248, 288], [236, 288]], { accent: true }),
    arrow(id, [[498, 186], [512, 186], [512, 132], [524, 132]]),
    arrow(id, [[498, 210], [512, 210], [512, 288], [524, 288]]),
    fitted(24, 180, 'PORTAL_DB_SECRET', 210, 'start', { code: true }),
    fitted(24, 336, 'PORTAL_DB_HOST', 210, 'start', { code: true }),
    fitted(526, 180, 'PORTAL_BUCKET', 210, 'start', { code: true }),
    fitted(526, 336, 'PORTAL_EVENTS_TABLE', 210, 'start', { code: true }),
    // Downloads skip the portal
    arrow(id, [[474, 40], [631, 40], [631, 102]], { dashed: true }),
    fitted(486, 32, t.presigned, 236),
    strip(24, 362, 712, 30, t.footer),
  ];
  return figure({ id, width: 760, height: 408, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'p3c2-database': database,
  'p3c5-portal-data': data,
};

for (const lang of ['de', 'en']) {
  const dir = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(dir, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) writeFileSync(join(dir, `${name}.svg`), draw(lang));
}
