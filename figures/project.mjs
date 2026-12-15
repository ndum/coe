/**
 * Figures of the project pages. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/project.mjs
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { arrow, band, figure, label, line, measure, meta, note, SIZE, strip, tag, tile } from './diagram.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Stops the script when a free text is wider than the room it has */
function fitted(x, y, text, width, anchor = 'start') {
  const needed = measure(text, SIZE.sub);
  if (needed > width) {
    throw new Error(`"${text}" needs about ${Math.ceil(needed)} px but has only ${Math.floor(width)} px. Move or shorten it.`);
  }
  return note(x, y, text, anchor);
}

// Idea D, operation in us-east-1 with copies in us-west-2 and the standby that exists only for a failover

const DR = {
  de: {
    title: 'Betrieb in us-east-1, Kopien und Standby in us-west-2',
    desc:
      'Links liegt us-east-1 mit dem Betrieb, der in jeder Sitzung läuft. Das Portal läuft mit zwei Tasks auf ' +
      'Fargate hinter dem Load Balancer coe-abc-alb. Es hält seine Daten in der Datenbank coe-abc-db mit sieben ' +
      'Tagen Backups, in der Tabelle coe-abc-events mit PITR und im Bucket coe-abc-files-<Konto> mit ' +
      'Versionierung. Sein Image liegt im Repository coe-abc-portal. Rechts liegt us-west-2. Dorthin gehen ' +
      'laufend Kopien. RDS kopiert die Backups der Datenbank mit ihren Transaktionslogs und hält den neusten ' +
      'Zeitpunkt einen Tag lang bereit. Die Tabelle ist eine globale Tabelle, ihre Replik in us-west-2 nimmt ' +
      'jede Änderung auf und schreibt ihre eigenen zurück. S3 repliziert jede neue Datei in den Bucket ' +
      'coe-abc-files-west-<Konto>, ECR jedes neue Image in das Repository coe-abc-portal in us-west-2. Oben ' +
      'rechts liegen gestrichelt Portal und Datenbank des Standby. Sie entstehen nur im Notfall mit tofu apply ' +
      'aus den Kopien. Unten stehen die beiden Wurzelmodule. Das Wurzelmodul primary legt seinen State in den ' +
      'Bucket coe-abc-tfstate-<Konto> in us-east-1, das Wurzelmodul standby in den Bucket ' +
      'coe-abc-tfstate-west-<Konto> in us-west-2. Achte darauf, dass der Standby nichts aus us-east-1 braucht, ' +
      'auch seinen State nicht.',
    east: 'us-east-1, Betrieb',
    eastMeta: 'läuft in jeder Sitzung',
    west: 'us-west-2, Standby',
    westMeta: 'Kopien laufend, Portal nur im Notfall',
    portal: ['Portal auf Fargate', 'zwei Tasks hinter coe-abc-alb'],
    db: ['Datenbank coe-abc-db', 'RDS, Backups 7 Tage'],
    table: ['Tabelle coe-abc-events', 'DynamoDB mit PITR'],
    files: ['Bucket der Dateien', 'coe-abc-files-<Konto>'],
    repo: ['Repository coe-abc-portal', 'Image des Portals'],
    primary: ['Wurzelmodul primary', 'coe-abc-tfstate-<Konto>'],
    standby: ['Portal und Datenbank', 'entstehen im Notfall mit tofu apply'],
    emergency: 'nur im Notfall',
    backups: ['Kopierte Backups', 'neuster Zeitpunkt, 1 Tag'],
    replica: ['Replik coe-abc-events', 'schreibt auch zurück'],
    filesWest: ['Bucket der Kopien', 'coe-abc-files-west-<Konto>'],
    repoWest: ['Repository coe-abc-portal', 'Kopie des Images'],
    standbyCode: ['Wurzelmodul standby', 'coe-abc-tfstate-west-<Konto>'],
    viaBackups: 'Backups mit Logs',
    viaTable: 'globale Tabelle',
    viaS3: 'Replikation S3',
    viaEcr: 'Replikation ECR',
    noState: 'getrennte States',
  },
  en: {
    title: 'Operation in us-east-1, copies and standby in us-west-2',
    desc:
      'On the left is us-east-1 with the operation that runs in every session. The portal runs with two tasks ' +
      'on Fargate behind the load balancer coe-abc-alb. It keeps its data in the database coe-abc-db with seven ' +
      'days of backups, in the table coe-abc-events with PITR and in the bucket coe-abc-files-<account> with ' +
      'versioning. Its image lives in the repository coe-abc-portal. On the right is us-west-2, which receives ' +
      'copies all the time. RDS copies the backups of the database with their transaction logs and keeps the ' +
      'newest restorable time for one day. The table is a global table, and its replica in us-west-2 takes in ' +
      'every change and writes its own changes back. S3 replicates every new file into the bucket ' +
      'coe-abc-files-west-<account>, and ECR replicates every new image into the repository coe-abc-portal in ' +
      'us-west-2. At the top right, drawn dashed, are the portal and the database of the standby. They come ' +
      'from the copies with tofu apply, and only in an emergency. The two root modules are at the bottom. The ' +
      'root module primary keeps its state in the bucket coe-abc-tfstate-<account> in us-east-1, and the root ' +
      'module standby keeps its state in the bucket coe-abc-tfstate-west-<account> in us-west-2. Notice that ' +
      'the standby needs nothing from us-east-1, not even its state.',
    east: 'us-east-1, operation',
    eastMeta: 'runs in every session',
    west: 'us-west-2, standby',
    westMeta: 'copies all the time, portal only in an emergency',
    portal: ['Portal on Fargate', 'two tasks behind coe-abc-alb'],
    db: ['Database coe-abc-db', 'RDS, 7 days of backups'],
    table: ['Table coe-abc-events', 'DynamoDB with PITR'],
    files: ['Bucket of the files', 'coe-abc-files-<account>'],
    repo: ['Repository coe-abc-portal', 'image of the portal'],
    primary: ['Root module primary', 'coe-abc-tfstate-<account>'],
    standby: ['Portal and database', 'come with tofu apply in an emergency'],
    emergency: 'emergency only',
    backups: ['Copied backups', 'newest restorable time, 1 day'],
    replica: ['Replica coe-abc-events', 'also writes back'],
    filesWest: ['Bucket of the copies', 'coe-abc-files-west-<account>'],
    repoWest: ['Repository coe-abc-portal', 'copy of the image'],
    standbyCode: ['Root module standby', 'coe-abc-tfstate-west-<account>'],
    viaBackups: 'backups with logs',
    viaTable: 'global table',
    viaS3: 'S3 replication',
    viaEcr: 'ECR replication',
    noState: 'separate states',
  },
};

function architecture(lang) {
  const t = DR[lang];
  const id = `project-d-architecture-${lang}`;
  const w = 360;
  const left = 56;
  const right = 624;
  const h = 52;
  const rows = [92, 164, 236, 308, 380, 452];
  const mid = (row) => rows[row] + h / 2;
  const gap = (left + w + right) / 2;
  const room = right - (left + w) - 16;
  const body = [
    band(16, 16, 440, 504, 2),
    label(32, 40, t.east, 'start', { tone: 'blue' }),
    meta(32, 56, t.eastMeta),
    band(584, 16, 440, 504, 3),
    label(600, 40, t.west, 'start', { tone: 'violet' }),
    meta(600, 56, t.westMeta),
    tile(left, rows[0], w, h, t.portal[0], t.portal[1], { icon: 'container', accent: true }),
    tile(left, rows[1], w, h, t.db[0], t.db[1], { icon: 'database' }),
    tile(left, rows[2], w, h, t.table[0], t.table[1], { icon: 'database' }),
    tile(left, rows[3], w, h, t.files[0], t.files[1], { icon: 'disk', code: true }),
    tile(left, rows[4], w, h, t.repo[0], t.repo[1], { icon: 'repo' }),
    tile(left, rows[5], w, h, t.primary[0], t.primary[1], { icon: 'doc', code: true }),
    // The standby exists only during a failover, so a dashed frame marks it
    line([[right - 12, rows[0] - 10], [right + w + 12, rows[0] - 10], [right + w + 12, rows[0] + h + 10],
      [right - 12, rows[0] + h + 10], [right - 12, rows[0] - 10]], { dashed: true, tone: 'violet' }),
    tile(right, rows[0], w, h, t.standby[0], t.standby[1], { icon: 'container' }),
    tag(right + w - 104, rows[0] - 19, t.emergency, { tone: 'violet' }),
    tile(right, rows[1], w, h, t.backups[0], t.backups[1], { icon: 'clock', accent: true }),
    tile(right, rows[2], w, h, t.replica[0], t.replica[1], { icon: 'database', accent: true }),
    tile(right, rows[3], w, h, t.filesWest[0], t.filesWest[1], { icon: 'disk', accent: true, code: true }),
    tile(right, rows[4], w, h, t.repoWest[0], t.repoWest[1], { icon: 'repo', accent: true }),
    tile(right, rows[5], w, h, t.standbyCode[0], t.standbyCode[1], { icon: 'doc', code: true }),
    // The copies between the regions, the global table in both directions
    fitted(gap, mid(1) - 8, t.viaBackups, room, 'middle'),
    arrow(id, [[left + w, mid(1)], [right - 2, mid(1)]], { accent: true }),
    fitted(gap, mid(2) - 12, t.viaTable, room, 'middle'),
    arrow(id, [[left + w, mid(2) - 4], [right - 2, mid(2) - 4]], { accent: true }),
    arrow(id, [[right, mid(2) + 4], [left + w + 2, mid(2) + 4]], { accent: true }),
    fitted(gap, mid(3) - 8, t.viaS3, room, 'middle'),
    arrow(id, [[left + w, mid(3)], [right - 2, mid(3)]], { accent: true }),
    fitted(gap, mid(4) - 8, t.viaEcr, room, 'middle'),
    arrow(id, [[left + w, mid(4)], [right - 2, mid(4)]], { accent: true }),
    fitted(gap, mid(5) + 4, t.noState, room, 'middle'),
    // The standby takes everything from the copies in its own region, the line from each copy joins
    // the arrow that runs up from the lowest one
    line([[right + w, mid(1)], [1008, mid(1)]], { dashed: true }),
    line([[right + w, mid(2)], [1008, mid(2)]], { dashed: true }),
    line([[right + w, mid(3)], [1008, mid(3)]], { dashed: true }),
    arrow(id, [[right + w, mid(4)], [1008, mid(4)], [1008, mid(0)], [right + w + 14, mid(0)]], { dashed: true }),
  ];
  return figure({ id, width: 1040, height: 536, title: t.title, desc: t.desc, body });
}

// Idea A, the web shop in two zones with three layers of subnets and the groups blue and green

const SHOP = {
  de: {
    title: 'Der Webshop in zwei Zonen',
    desc:
      'Oben stehen die Kundinnen und Kunden mit ihren Browsern und der Lastgenerator load.py. Sie erreichen den ' +
      'Load Balancer coe-abc-shop. Sein Listener verteilt die Anfragen nach den Gewichten der Gruppen blue und ' +
      'green. Darunter liegen die Zonen us-east-1a und us-east-1b, jede mit drei Subnetzen. Im öffentlichen ' +
      'Subnetz steht das NAT-Gateway der Zone, darüber laden die Server Pakete und den Shop. Im Subnetz des ' +
      'Shops laufen die Server der Gruppe blue mit Version 1.0. Die Gruppe green hat bis zum nächsten Release ' +
      'keine Server, sie ist gestrichelt. Auf dem Subnetz des Shops in us-east-1a liegt im Ausfalltest eine ' +
      'Network ACL, die allen Verkehr sperrt. Im Subnetz der Datenbank von us-east-1a läuft die Datenbank ' +
      'coe-abc-shop, die Server beider Zonen schreiben in sie. In us-east-1b bleibt das Subnetz der Datenbank ' +
      'frei für den Standby der Erweiterung Multi-AZ. Rechts liegt, was für die ganze Region gilt. Das sind Auto Scaling ' +
      'mit dem Zeitplan für den Samstag und Target Tracking, CloudWatch mit drei Alarmen, Dashboard und Logs, ' +
      'Secrets Manager mit dem Passwort der Datenbank und der State im Bucket coe-abc-tfstate-<Konto>.',
    customers: ['Kundschaft', 'Browser und load.py'],
    alb: ['Load Balancer coe-abc-shop', 'verteilt nach den Gewichten von blue und green'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicNet: ['öffentlich 10.0.0.0/24', 'öffentlich 10.0.1.0/24'],
    shopNet: ['Shop 10.0.10.0/24', 'Shop 10.0.11.0/24'],
    dbNet: ['Datenbank 10.0.20.0/24', 'Datenbank 10.0.21.0/24'],
    nat: ['NAT-Gateway', 'einer pro Zone'],
    blue: ['Server blue', 'Version 1.0'],
    green: ['Server green', '0 bis zum Release'],
    db: ['Datenbank coe-abc-shop', 'RDS PostgreSQL, Backups 7 Tage'],
    standby: 'frei für den Standby von Multi-AZ',
    acl: 'Network ACL im Ausfalltest',
    region: 'us-east-1',
    regionMeta: 'für beide Zonen',
    scaling: ['Auto Scaling', 'Samstag ab 9.45 drei Server, Ziel 50 % CPU'],
    watch: ['CloudWatch', 'drei Alarme, Dashboard, Logs 14 Tage'],
    secret: ['Secrets Manager', 'Passwort der Datenbank'],
    state: ['State in S3', 'coe-abc-tfstate-<Konto>'],
  },
  en: {
    title: 'The web shop in two zones',
    desc:
      'At the top are the customers with their browsers and the load generator load.py. They reach the load ' +
      'balancer coe-abc-shop, whose listener spreads the requests by the weights of the groups blue and green. ' +
      'Below are the zones us-east-1a and us-east-1b, each with three subnets. The public subnet holds the NAT ' +
      'gateway of the zone, through which the servers download packages and the shop. The subnet of the shop ' +
      'runs the servers of the group blue with version 1.0. The group green has no servers until the next ' +
      'release and is drawn dashed. During the outage test, a network ACL that blocks all traffic sits on the ' +
      'subnet of the shop in us-east-1a. The database subnet of us-east-1a runs the database coe-abc-shop, and ' +
      'the servers of both zones write to it. In us-east-1b the database subnet stays free for the standby of ' +
      'the Multi-AZ extension. On the right is what applies to the whole region. That is Auto Scaling with the schedule ' +
      'for the Saturday and target tracking, CloudWatch with three alarms, a dashboard and logs, Secrets ' +
      'Manager with the password of the database and the state in the bucket coe-abc-tfstate-<account>.',
    customers: ['Customers', 'browsers and load.py'],
    alb: ['Load balancer coe-abc-shop', 'spreads requests by the weights of blue and green'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicNet: ['public 10.0.0.0/24', 'public 10.0.1.0/24'],
    shopNet: ['shop 10.0.10.0/24', 'shop 10.0.11.0/24'],
    dbNet: ['database 10.0.20.0/24', 'database 10.0.21.0/24'],
    nat: ['NAT gateway', 'one per zone'],
    blue: ['Server blue', 'version 1.0'],
    green: ['Server green', '0 until the release'],
    db: ['Database coe-abc-shop', 'RDS PostgreSQL, 7 days of backups'],
    standby: 'free for the standby of Multi-AZ',
    acl: 'network ACL in the outage test',
    region: 'us-east-1',
    regionMeta: 'for both zones',
    scaling: ['Auto Scaling', 'Saturday from 9.45 three servers, 50 % CPU'],
    watch: ['CloudWatch', 'three alarms, dashboard, logs for 14 days'],
    secret: ['Secrets Manager', 'password of the database'],
    state: ['State in S3', 'coe-abc-tfstate-<account>'],
  },
};

function shop(lang) {
  const t = SHOP[lang];
  const id = `project-a-architecture-${lang}`;
  const zones = [16, 352];
  const zw = 320;
  const inner = 272;
  const half = 132;
  const rows = { nat: 222, shop: 316, db: 430 };
  const h = 48;
  // The load balancer reaches the servers right of the names of the subnets
  const down = 112;
  const body = [
    tile(200, 16, 272, h, t.customers[0], t.customers[1], { icon: 'group' }),
    arrow(id, [[336, 16 + h], [336, 90]]),
    tile(32, 92, 624, 52, t.alb[0], t.alb[1], { icon: 'network', accent: true }),
  ];
  zones.forEach((x0, index) => {
    const x = x0 + 24;
    body.push(
      band(x0, 164, zw, 336, 2),
      label(x0 + 16, 188, t.zones[index], 'start', { tone: 'blue' }),
      meta(x0 + 16, 212, t.publicNet[index]),
      tile(x + half + 8, rows.nat, half, h, t.nat[0], t.nat[1]),
      meta(x0 + 16, rows.shop - 10, t.shopNet[index]),
      tile(x, rows.shop, half, h, t.blue[0], t.blue[1], { accent: true }),
      // Green waits for the next release, a dashed frame marks it
      line([[x + half + 2, rows.shop - 6], [x + inner + 6, rows.shop - 6], [x + inner + 6, rows.shop + h + 6],
        [x + half + 2, rows.shop + h + 6], [x + half + 2, rows.shop - 6]], { dashed: true, tone: 'violet' }),
      tile(x + half + 8, rows.shop, half, h, t.green[0], t.green[1], { tone: 'violet' }),
      arrow(id, [[x + down, 144], [x + down, rows.shop - 2]], { accent: true }),
      // The arrows to the database run left of these names, so they stand at the right
      meta(x0 + zw - 16, rows.db - 10, t.dbNet[index], 'end'),
    );
    if (index === 0) {
      body.push(
        // The tag ends at the right edge of the frame of green, so its longer English text stays
        // inside the zone
        tag(x + inner + 6, rows.shop + h + 14, t.acl, { tone: 'violet', anchor: 'end' }),
        tile(x, rows.db, inner, h, t.db[0], t.db[1], { icon: 'database' }),
        arrow(id, [[x + half / 2, rows.shop + h], [x + half / 2, rows.db - 2]]),
      );
    } else {
      body.push(
        fitted(x0 + zw - 16, rows.db + h / 2 + 4, t.standby, inner - half / 2 - 24, 'end'),
        // The servers of us-east-1b reach the database in us-east-1a from the side
        arrow(id, [[x + half / 2, rows.shop + h], [x + half / 2, rows.db + h / 2], [zones[0] + 24 + inner + 2, rows.db + h / 2]]),
      );
    }
  });
  const rx = 704;
  body.push(
    band(688, 164, 336, 336, 3),
    label(rx, 188, t.region, 'start', { tone: 'violet' }),
    meta(rx, 212, t.regionMeta),
    tile(rx, 222, 304, h, t.scaling[0], t.scaling[1], { icon: 'clock' }),
    tile(rx, 291, 304, h, t.watch[0], t.watch[1], { icon: 'bell' }),
    tile(rx, 360, 304, h, t.secret[0], t.secret[1], { icon: 'key' }),
    tile(rx, 430, 304, h, t.state[0], t.state[1], { icon: 'doc', code: true }),
  );
  return figure({ id, width: 1040, height: 516, title: t.title, desc: t.desc, body });
}

// Idea B, API and workers in private subnets of two zones that reach the services only through endpoints

const RECEIPTS = {
  de: {
    title: 'Die Belegverarbeitung in zwei Zonen',
    desc:
      'Oben stehen die Kundschaft und die Treuhand mit ihren Browsern und der Lastgenerator load.py. Sie ' +
      'erreichen den Load Balancer coe-abc-alb über HTTPS mit einem importierten Zertifikat, Anfragen über HTTP ' +
      'leitet er mit 301 auf HTTPS um. Darunter liegen die Zonen us-east-1a und us-east-1b. Im öffentlichen ' +
      'Subnetz jeder Zone steht nur der Load Balancer. Im privaten Subnetz läuft je ein Task der API auf ' +
      'Fargate, der Load Balancer verteilt die Anfragen auf beide. Neben der API läuft in us-east-1a der erste ' +
      'Worker auf Fargate. Am Monatsende kommen bis zu sieben Worker auf Fargate Spot dazu, die ECS auf beide ' +
      'Zonen verteilt. Das Bild zeigt sie gestrichelt in us-east-1b. Die Tasks erreichen die Dienste von AWS ' +
      'über VPC-Endpunkte. In jeder Zone liegen Interface-Endpunkte für ecr.api, ecr.dkr, logs, sqs und ' +
      'secretsmanager, in der Routentabelle stehen Gateway-Endpunkte für S3 und DynamoDB und keine Route ins ' +
      'Internet. Rechts liegt, was für die ganze Region gilt. Das sind der Bucket coe-abc-receipts-<Konto> mit ' +
      'Versionierung, der Belege nach elf Jahren löscht, die Tabelle coe-abc-receipts mit PITR, die Queue ' +
      'coe-abc-receipts mit ihrer Dead-Letter-Queue nach drei Versuchen, das Repository coe-abc-receipts mit dem ' +
      'Image für API und Worker, Secrets Manager mit dem Passwort der Übersicht, Auto Scaling mit dem Ziel von ' +
      '20 wartenden Belegen pro Worker, CloudWatch mit drei Alarmen, Dashboard und Logs und der State im Bucket ' +
      'coe-abc-tfstate-<Konto>. Achte darauf, dass kein Task eine öffentliche Adresse hat und jeder Weg zu ' +
      'einem Dienst über einen Endpunkt führt.',
    customers: ['Kundschaft und Treuhand', 'Browser und load.py'],
    alb: ['Load Balancer coe-abc-alb', 'HTTPS mit importiertem Zertifikat, HTTP leitet mit 301 um'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicNet: ['öffentlich 10.0.0.0/24', 'öffentlich 10.0.1.0/24'],
    privateNet: ['privat 10.0.10.0/24', 'privat 10.0.11.0/24'],
    api: ['API', 'Fargate'],
    worker: ['Worker', 'Fargate, immer einer'],
    spot: ['Worker auf Spot', 'bis 7 am Monatsende'],
    endpoints: 'Endpunkte',
    interface: 'ecr.api, ecr.dkr, logs, sqs, secretsmanager',
    gateway: 'Gateway-Endpunkte für S3 und DynamoDB',
    noInternet: 'keine Route ins Internet',
    region: 'us-east-1',
    regionMeta: 'über die Endpunkte erreichbar',
    services: [
      ['Bucket coe-abc-receipts-<Konto>', 'S3, Versionierung, löscht nach 11 Jahren'],
      ['Tabelle coe-abc-receipts', 'DynamoDB mit PITR'],
      ['Queue coe-abc-receipts', 'SQS, Dead-Letter-Queue nach 3 Versuchen'],
      ['Repository coe-abc-receipts', 'ECR, ein Image für API und Worker'],
      ['Secrets Manager', 'Passwort der Übersicht'],
      ['Auto Scaling der Worker', '20 wartende Belege pro Worker, 1 bis 8'],
      ['CloudWatch', 'drei Alarme, Dashboard, Logs 7 Tage'],
      ['State in S3', 'coe-abc-tfstate-<Konto>'],
    ],
  },
  en: {
    title: 'Receipt processing in two zones',
    desc:
      'At the top are the clients and the Treuhand with their browsers and the load generator load.py. They ' +
      'reach the load balancer coe-abc-alb over HTTPS with an imported certificate, and it redirects requests ' +
      'over HTTP to HTTPS with 301. Below are the zones us-east-1a and us-east-1b. The public subnet of each ' +
      'zone holds only the load balancer. The private subnet of each zone runs one task of the API on Fargate, ' +
      'and the load balancer spreads the requests across both. Next to the API in us-east-1a, the first worker ' +
      'runs on Fargate. At the end of the month up to seven workers on Fargate Spot join, which ECS spreads ' +
      'across both zones. The figure draws them dashed in us-east-1b. The tasks reach the AWS services through ' +
      'VPC endpoints. Each zone has interface endpoints for ecr.api, ecr.dkr, logs, sqs and secretsmanager, and ' +
      'the route table holds gateway endpoints for S3 and DynamoDB and no route to the internet. On the right ' +
      'is what applies to the whole region. That is the bucket coe-abc-receipts-<account> with versioning, which ' +
      'deletes receipts after eleven years, the table coe-abc-receipts with PITR, the queue coe-abc-receipts with ' +
      'its dead-letter queue after three attempts, the repository coe-abc-receipts with the image for API and ' +
      'worker, Secrets Manager with the password of the overview, Auto Scaling with a target of 20 waiting ' +
      'receipts per worker, CloudWatch with three alarms, a dashboard and logs, and the state in the bucket ' +
      'coe-abc-tfstate-<account>. Notice that no task has a public address and every way to a service leads ' +
      'through an endpoint.',
    customers: ['Clients and Treuhand', 'browsers and load.py'],
    alb: ['Load balancer coe-abc-alb', 'HTTPS with an imported certificate, HTTP redirects with 301'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicNet: ['public 10.0.0.0/24', 'public 10.0.1.0/24'],
    privateNet: ['private 10.0.10.0/24', 'private 10.0.11.0/24'],
    api: ['API', 'Fargate'],
    worker: ['Worker', 'Fargate, always one'],
    spot: ['Workers on Spot', 'up to 7 at month end'],
    endpoints: 'Endpoints',
    interface: 'ecr.api, ecr.dkr, logs, sqs, secretsmanager',
    gateway: 'Gateway endpoints for S3 and DynamoDB',
    noInternet: 'no route to the internet',
    region: 'us-east-1',
    regionMeta: 'reached through the endpoints',
    services: [
      ['Bucket coe-abc-receipts-<account>', 'S3, versioning, deletes after 11 years'],
      ['Table coe-abc-receipts', 'DynamoDB with PITR'],
      ['Queue coe-abc-receipts', 'SQS, dead-letter queue after 3 attempts'],
      ['Repository coe-abc-receipts', 'ECR, one image for API and worker'],
      ['Secrets Manager', 'password of the overview'],
      ['Auto Scaling of the workers', '20 waiting receipts per worker, 1 to 8'],
      ['CloudWatch', 'three alarms, dashboard, logs for 7 days'],
      ['State in S3', 'coe-abc-tfstate-<account>'],
    ],
  },
};

const SERVICE_ICONS = ['disk', 'database', 'queue', 'repo', 'key', 'chart', 'bell', 'doc'];

function receipts(lang) {
  const t = RECEIPTS[lang];
  const id = `project-b-architecture-${lang}`;
  const zones = [16, 352];
  const zw = 320;
  const half = 136;
  const h = 48;
  const top = 164;
  const height = 432;
  const tasks = 262;
  const strips = [456, 496];
  const body = [
    tile(200, 16, 272, h, t.customers[0], t.customers[1], { icon: 'group' }),
    arrow(id, [[336, 16 + h], [336, 90]]),
    tile(32, 92, 624, 52, t.alb[0], t.alb[1], { icon: 'network', accent: true }),
  ];
  zones.forEach((x0, index) => {
    const x = x0 + 24;
    const api = x + half + 8;
    body.push(
      band(x0, top, zw, height, 2),
      label(x0 + 16, 188, t.zones[index], 'start', { tone: 'blue' }),
      meta(x0 + 16, 212, t.publicNet[index]),
      meta(x0 + 16, 236, t.privateNet[index]),
      tile(api, tasks, half, h, t.api[0], t.api[1], { accent: true }),
      // The load balancer reaches the API right of the names of the subnets
      arrow(id, [[api + half / 2, 144], [api + half / 2, tasks - 2]], { accent: true }),
      // Every way out of the private subnet leads through the endpoints of the zone
      arrow(id, [[x + half / 2, tasks + h], [x + half / 2, strips[0] - 2]], { dashed: index === 1 }),
      arrow(id, [[api + half / 2, tasks + h], [api + half / 2, strips[0] - 2]]),
      fitted(x + half + 4, strips[0] - 12, t.endpoints, half - 16, 'middle'),
      strip(x, strips[0], 2 * half + 8, 28, t.interface),
      strip(x, strips[1], 2 * half + 8, 28, t.gateway),
      meta(x0 + 16, 552, t.noInternet),
    );
    if (index === 0) {
      body.push(tile(x, tasks, half, h, t.worker[0], t.worker[1]));
    } else {
      // The workers on Spot exist only while receipts wait, a dashed frame marks them
      body.push(
        line([[x - 6, tasks - 6], [x + half + 2, tasks - 6], [x + half + 2, tasks + h + 6], [x - 6, tasks + h + 6],
          [x - 6, tasks - 6]], { dashed: true, tone: 'violet' }),
        tile(x, tasks, half, h, t.spot[0], t.spot[1], { tone: 'violet' }),
      );
    }
  });
  const rx = 704;
  body.push(
    band(688, top, 336, height, 3),
    label(rx, 188, t.region, 'start', { tone: 'violet' }),
    meta(rx, 212, t.regionMeta),
    ...t.services.map(([name, sub], index) =>
      tile(rx, 222 + index * 46, 304, 40, name, sub, { icon: SERVICE_ICONS[index], code: index === 7 })),
  );
  return figure({ id, width: 1040, height: top + height + 16, title: t.title, desc: t.desc, body });
}

// Idea C, the registration of the Ferienpass in functions without servers

const REGISTRATION = {
  de: {
    title: 'Die Anmeldung mit Funktionen ohne Server',
    desc:
      'Oben stehen die Familien und das Ferienpass-Team mit ihren Browsern und der Lastgenerator load.py. Sie ' +
      'erreichen die HTTP API coe-abc-registration über HTTPS. Ihre Stage $default lässt 15 Anfragen pro Sekunde ' +
      'mit einem Burst von 6 durch und antwortet darüber mit 429. Darunter liegt Lambda ohne VPC. Die API ruft ' +
      'den Alias live auf, der auf eine Version der Funktion web zeigt. web liefert Seiten und API und ' +
      'reserviert sechs Umgebungen. Darunter stehen drei weitere Funktionen. confirm holt die Bestätigungen in ' +
      'höchstens zwei Umgebungen aus der Queue. report schreibt den Tagesbericht, wenn der Scheduler die ' +
      'Funktion jeden Morgen um 6.00 Uhr in Europe/Zurich aufruft. stats zählt als Erweiterung die neuen ' +
      'Einträge des Tageslogs aus dem Stream der Tabelle. Gestrichelt stehen die beiden anderen Erweiterungen, ' +
      'die State Machine der Warteliste in Step Functions und der Canary, für den der Alias einen Teil der ' +
      'Aufrufe an eine zweite Version gibt. Rechts liegt, was die Funktionen über die öffentlichen Endpunkte ' +
      'von AWS erreichen. Das sind der private Bucket coe-abc-registration-<Konto> mit Frontend, Kursen, ' +
      'Bestätigungen und Berichten, die Tabelle coe-abc-registration mit PITR und TTL, die Queue ' +
      'coe-abc-registration mit ihrer Dead-Letter-Queue nach drei Versuchen, Secrets Manager mit dem Passwort des ' +
      'Teams, EventBridge Scheduler, SNS für Alarme und Bericht, CloudWatch mit vier Alarmen, Dashboard und ' +
      'Logs und der State im Bucket coe-abc-tfstate-<Konto>. Achte darauf, dass kein Bucket öffentlich ist und ' +
      'die API nur den Alias aufruft.',
    customers: ['Familien und Team', 'Browser und load.py'],
    api: ['HTTP API coe-abc-registration', 'HTTPS, die Stage lässt 15 pro Sekunde durch, Burst 6, darüber 429'],
    lambda: 'Lambda ohne VPC',
    lambdaMeta: 'zusammen 10 reservierte Umgebungen',
    alias: ['Alias live', 'zeigt auf eine Version von web'],
    web: ['web', 'Seiten und API, 6 Umgebungen'],
    triggers: ['aus der Queue, je 10', 'Scheduler 6.00 Uhr', 'Stream, nur day#'],
    functions: [['confirm', 'Bestätigungen, 2'], ['report', 'Tagesbericht, 1'], ['stats', 'Statistik, 1']],
    machine: ['Warteliste', 'Step Functions mit Task-Token'],
    canary: ['Canary', 'live gibt 10 % an eine neue Version'],
    dashed: 'gestrichelt die Erweiterungen',
    region: 'us-east-1',
    regionMeta: 'über öffentliche Endpunkte von AWS',
    services: [
      ['Bucket coe-abc-registration-<Konto>', 'S3 privat: Frontend, Kurse, Outbox, Berichte'],
      ['Tabelle coe-abc-registration', 'DynamoDB mit PITR und TTL'],
      ['Queue coe-abc-registration', 'SQS, Dead-Letter-Queue nach 3 Versuchen'],
      ['Secrets Manager', 'Passwort des Teams'],
      ['EventBridge Scheduler', 'täglich 6.00 Uhr in Europe/Zurich'],
      ['SNS', 'Alarme und Tagesbericht'],
      ['CloudWatch', 'vier Alarme, Dashboard, Logs 7 Tage'],
      ['State in S3', 'coe-abc-tfstate-<Konto>'],
    ],
  },
  en: {
    title: 'The registration in functions without servers',
    desc:
      'At the top are the families and the Ferienpass team with their browsers and the load generator load.py. ' +
      'They reach the HTTP API coe-abc-registration over HTTPS. Its stage $default lets 15 requests per second ' +
      'through with a burst of 6 and answers 429 above that. Below is Lambda without a VPC. The API calls the ' +
      'alias live, which points to a version of the function web. web delivers the pages and the API and ' +
      'reserves six environments. Below it are three more functions. confirm takes the confirmations from the ' +
      'queue in at most two environments. report writes the daily report when the scheduler calls it every ' +
      'morning at 6:00 in Europe/Zurich. stats, an extension, counts the new entries of the day log from the ' +
      'stream of the table. The two other extensions are dashed, the state machine of the waiting list in Step ' +
      'Functions and the canary, for which the alias sends a share of the calls to a second version. On the ' +
      'right is what the functions reach through the public endpoints of AWS. That is the private bucket ' +
      'coe-abc-registration-<account> with the front end, the courses, the confirmations and the reports, the ' +
      'table coe-abc-registration with PITR and TTL, the queue coe-abc-registration with its dead-letter queue after ' +
      'three attempts, Secrets Manager with the password of the team, EventBridge Scheduler, SNS for the alarms ' +
      'and the report, CloudWatch with four alarms, a dashboard and logs, and the state in the bucket ' +
      'coe-abc-tfstate-<account>. Notice that no bucket is public and the API calls only the alias.',
    customers: ['Families and team', 'browsers and load.py'],
    api: ['HTTP API coe-abc-registration', 'HTTPS, the stage lets 15 per second through, burst 6, 429 above'],
    lambda: 'Lambda without a VPC',
    lambdaMeta: '10 reserved environments in all',
    alias: ['Alias live', 'points to a version of web'],
    web: ['web', 'pages and API, 6 environments'],
    triggers: ['from the queue, 10 at a time', 'scheduler at 6:00', 'stream, only day#'],
    functions: [['confirm', 'confirmations, 2'], ['report', 'daily report, 1'], ['stats', 'statistics, 1']],
    machine: ['Waiting list', 'Step Functions with a task token'],
    canary: ['Canary', 'live sends 10 % to a new version'],
    dashed: 'dashed: the extensions',
    region: 'us-east-1',
    regionMeta: 'through public endpoints of AWS',
    services: [
      ['Bucket coe-abc-registration-<account>', 'private S3: front end, courses, outbox, reports'],
      ['Table coe-abc-registration', 'DynamoDB with PITR and TTL'],
      ['Queue coe-abc-registration', 'SQS, dead-letter queue after 3 attempts'],
      ['Secrets Manager', 'password of the team'],
      ['EventBridge Scheduler', 'daily at 6:00 in Europe/Zurich'],
      ['SNS', 'alarms and daily report'],
      ['CloudWatch', 'four alarms, dashboard, logs for 7 days'],
      ['State in S3', 'coe-abc-tfstate-<account>'],
    ],
  },
};

const REGISTRATION_ICONS = ['disk', 'database', 'queue', 'key', 'clock', 'bell', 'chart', 'doc'];

/** A dashed frame around a tile, as for the things that only an extension adds */
function dashedFrame(x, y, w, h) {
  return line([[x - 6, y - 6], [x + w + 6, y - 6], [x + w + 6, y + h + 6], [x - 6, y + h + 6], [x - 6, y - 6]],
    { dashed: true, tone: 'violet' });
}

function registration(lang) {
  const t = REGISTRATION[lang];
  const id = `project-c-architecture-${lang}`;
  const top = 164;
  const height = 432;
  const h = 48;
  const row = 420;
  const columns = [40, 248, 456];
  const w = 192;
  const body = [
    tile(200, 16, 272, h, t.customers[0], t.customers[1], { icon: 'group' }),
    arrow(id, [[336, 16 + h], [336, 90]]),
    tile(32, 92, 624, 52, t.api[0], t.api[1], { icon: 'network', accent: true }),
    band(16, top, 656, height, 2),
    label(32, 188, t.lambda, 'start', { tone: 'blue' }),
    meta(32, 212, t.lambdaMeta),
    arrow(id, [[336, 144], [336, 226]], { accent: true }),
    tile(232, 228, 208, h, t.alias[0], t.alias[1], { accent: true }),
    arrow(id, [[336, 228 + h], [336, 298]], { accent: true }),
    tile(232, 300, 208, h, t.web[0], t.web[1], { accent: true }),
  ];
  columns.forEach((x, index) => {
    const extension = index === 2;
    body.push(
      strip(x, 368, w, 28, t.triggers[index]),
      arrow(id, [[x + w / 2, 396], [x + w / 2, row - 2]], { dashed: extension }),
      tile(x, row, w, h, t.functions[index][0], t.functions[index][1], extension ? { tone: 'violet' } : {}),
    );
    if (extension) body.push(dashedFrame(x, row, w, h));
  });
  // The two extensions keep a gap between their frames, so the dashed lines do not run together
  body.push(
    dashedFrame(40, 500, 290, h),
    tile(40, 500, 290, h, t.machine[0], t.machine[1], { tone: 'violet' }),
    dashedFrame(358, 500, 290, h),
    tile(358, 500, 290, h, t.canary[0], t.canary[1], { tone: 'violet' }),
    meta(32, 580, t.dashed),
  );
  const rx = 704;
  body.push(
    band(688, top, 336, height, 3),
    label(rx, 188, t.region, 'start', { tone: 'violet' }),
    meta(rx, 212, t.regionMeta),
    ...t.services.map(([name, sub], index) =>
      tile(rx, 222 + index * 46, 304, 40, name, sub, { icon: REGISTRATION_ICONS[index], code: index === 7 })),
  );
  return figure({ id, width: 1040, height: top + height + 16, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'project-a-architecture': shop,
  'project-b-architecture': receipts,
  'project-c-architecture': registration,
  'project-d-architecture': architecture,
};

for (const lang of ['de', 'en']) {
  const folder = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(folder, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) {
    writeFileSync(join(folder, `${name}.svg`), draw(lang));
  }
}
