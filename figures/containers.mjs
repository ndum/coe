/**
 * Figures of part 6, containers and serverless. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/containers.mjs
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

// Chapter 6.1, from the Dockerfile to the image in ECR and to the task

const IMAGE = {
  de: {
    title: 'Vom Dockerfile über ECR zum Task',
    desc:
      'Links steht CloudShell. Dort liegt das Dockerfile des Portals im Kursrepo unter apps/portal. Der ' +
      'Befehl docker build macht daraus das Image coe-abc-portal:1.0.0. Das Image besteht aus Schichten, von unten ' +
      'nach oben das Basis-Image python:3.14-slim, die Pakete aus requirements.txt, die Zertifikate von RDS ' +
      'und der Code des Portals. Obenauf liegen die Einstellungen, Benutzer 10001, Port 8080 und der Befehl ' +
      'gunicorn. In der Mitte nimmt das Repository coe-abc-portal in ECR das Image mit docker push an. Seine ' +
      'Tags sind unveränderlich. Jedes neue Image prüft ein Scan, alte Images räumt eine Lifecycle Policy ' +
      'weg. Rechts holt ein Task auf Fargate das Image über seine öffentliche Adresse und startet daraus ' +
      'einen Container. Achte darauf, dass in ECR nur Schichten landen, die das Repository noch nicht hat.',
    shell: 'CloudShell',
    shellMeta: 'oder dein Laptop mit Docker',
    dockerfile: ['Dockerfile', 'coe/apps/portal'],
    build: 'docker build',
    image: 'Image coe-abc-portal:1.0.0',
    layers: ['Basis-Image python:3.14-slim', 'Pakete aus requirements.txt', 'Zertifikate von RDS', 'Code des Portals'],
    config: 'USER 10001, Port 8080, gunicorn',
    push: 'docker push',
    ecr: 'Amazon ECR',
    ecrMeta: 'privates Repository',
    repository: ['Repository coe-abc-portal', 'Tags unveränderlich'],
    scan: ['Scan beim Push', 'Befunde nach Schweregrad'],
    lifecycle: ['Lifecycle Policy', 'höchstens fünf Images'],
    pull: 'pull',
    fargate: 'AWS Fargate',
    fargateMeta: 'im Subnetz public1',
    task: ['Task', 'Container aus dem Image'],
    address: ['öffentliche Adresse', 'für den Pull ohne NAT'],
  },
  en: {
    title: 'From the Dockerfile through ECR to the task',
    desc:
      'On the left is CloudShell. The Dockerfile of the portal lies there in the course repo under apps/portal, ' +
      'and docker build turns it into the image coe-abc-portal:1.0.0. The image consists of layers, from the ' +
      'bottom up the base image python:3.14-slim, the packages from requirements.txt, the certificates of RDS ' +
      'and the code of the portal. On top are the settings, user 10001, port 8080 and the command gunicorn. In ' +
      'the middle, the repository coe-abc-portal in ECR takes the image with docker push. Its tags are ' +
      'immutable, a scan checks every new image, and a lifecycle policy removes old images. On the right, a ' +
      'task on Fargate pulls the image through its public address and starts a container from it. Notice that ' +
      'only layers the repository does not have yet travel to ECR.',
    shell: 'CloudShell',
    shellMeta: 'or your laptop with Docker',
    dockerfile: ['Dockerfile', 'coe/apps/portal'],
    build: 'docker build',
    image: 'Image coe-abc-portal:1.0.0',
    layers: ['base image python:3.14-slim', 'packages from requirements.txt', 'certificates of RDS', 'code of the portal'],
    config: 'USER 10001, port 8080, gunicorn',
    push: 'docker push',
    ecr: 'Amazon ECR',
    ecrMeta: 'private repository',
    repository: ['Repository coe-abc-portal', 'immutable tags'],
    scan: ['Scan on push', 'findings by severity'],
    lifecycle: ['Lifecycle policy', 'at most five images'],
    pull: 'pull',
    fargate: 'AWS Fargate',
    fargateMeta: 'in the subnet public1',
    task: ['Task', 'container from the image'],
    address: ['public address', 'for the pull without NAT'],
  },
};

function image(lang) {
  const t = IMAGE[lang];
  const id = `p6c1-image-${lang}`;
  const body = [
    band(16, 16, 296, 392, 1),
    label(32, 40, t.shell),
    meta(32, 56, t.shellMeta),
    tile(40, 72, 248, 52, t.dockerfile[0], t.dockerfile[1], { icon: 'doc', code: true }),
    arrow(id, [[164, 124], [164, 162]]),
    fitted(174, 148, t.build, 110, 'start', { code: true }),
    band(40, 166, 248, 226, 2),
    label(54, 188, t.image, 'start', { tone: 'blue' }),
  ];
  // The settings lie on top, the base image at the bottom, as Docker stacks the layers
  body.push(strip(54, 200, 220, 30, t.config));
  t.layers.slice().reverse().forEach((layer, i) => {
    body.push(strip(54, 238 + i * 37, 220, 30, layer));
  });
  // The gap before ECR is wider than the one after it, so docker push fits between the bands
  const ecr = 400;
  body.push(
    arrow(id, [[288, 278], [ecr - 4, 278]], { accent: true }),
    fitted((312 + ecr) / 2, 268, t.push, ecr - 312 - 12, 'middle', { code: true }),
    band(ecr, 16, 296, 392, 2),
    label(ecr + 16, 40, t.ecr, 'start', { tone: 'blue' }),
    meta(ecr + 16, 56, t.ecrMeta),
    tile(ecr + 24, 72, 248, 52, t.repository[0], t.repository[1], { icon: 'repo', accent: true }),
    tile(ecr + 24, 252, 248, 52, t.scan[0], t.scan[1], { icon: 'shield' }),
    tile(ecr + 24, 320, 248, 52, t.lifecycle[0], t.lifecycle[1], { icon: 'clock' }),
    band(ecr + 24, 140, 248, 96, 1),
    note(ecr + 148, 172, 'sha256:fb1c2d3b…', 'middle', { code: true }),
    note(ecr + 148, 194, '1.0.0', 'middle', { code: true }),
    note(ecr + 148, 216, '78.9 MB', 'middle'),
    arrow(id, [[ecr + 296, 278], [740, 278]], { accent: true }),
    fitted((ecr + 296 + 744) / 2, 268, t.pull, 744 - ecr - 296 - 12, 'middle', { code: true }),
    band(744, 16, 296, 392, 4),
    label(760, 40, t.fargate),
    meta(760, 56, t.fargateMeta),
    tile(768, 252, 248, 52, t.task[0], t.task[1], { icon: 'container', accent: true }),
    tile(768, 320, 248, 52, t.address[0], t.address[1], { icon: 'globe' }),
  );
  return figure({ id, width: 1056, height: 424, title: t.title, desc: t.desc, body });
}

// Chapter 6.2 and assignment 6, the service with its tasks behind the load balancer

const SERVICE = {
  de: {
    title: 'Der Service mit zwei Tasks hinter dem Load Balancer',
    desc:
      'Oben rufen die Mitglieder das Portal über HTTP auf Port 80 auf. In der VPC coe-abc-vpc nimmt der Load ' +
      'Balancer coe-abc-alb die Anfragen an. Sein Listener leitet sie an die Zielgruppe coe-abc-portal vom Typ ' +
      'ip weiter, die Port 8080 der Tasks anspricht. Darunter liegen die Zonen us-east-1a links und us-east-1b ' +
      'rechts. In jedem öffentlichen Subnetz läuft ein Task des Portals mit 0,25 vCPU und 0,5 GB. Er hat eine ' +
      'eigene Netzwerkschnittstelle in der Gruppe web mit einer privaten und einer öffentlichen Adresse. Der ' +
      'Load Balancer fragt bei beiden /healthz auf Port 8080 ab. Beide Tasks verbinden sich mit der Datenbank ' +
      'coe-abc-db im privaten Subnetz von us-east-1a. Rechts ausserhalb der VPC liegen die Dienste, welche die ' +
      'Tasks mit LabRole nutzen, nämlich ECR für das Image, CloudWatch Logs für die Ausgabe des Portals und ' +
      'S3, DynamoDB und Secrets Manager für Dateien, Ereignisse und Passwort. Ein Band unten nennt den Service ' +
      'coe-abc-portal im Cluster coe-abc, der zwei Tasks am Laufen hält und neue Versionen nacheinander ' +
      'startet. Achte darauf, dass an der Stelle der Instanzen aus Teil 5 jetzt Tasks stehen.',
    members: ['Mitglieder', 'im Browser'],
    http: 'HTTP 80',
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc in us-east-1',
    balancer: ['Load Balancer coe-abc-alb', 'Zielgruppe coe-abc-portal, Typ ip, Port 8080'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Öffentliches Subnetz',
    privateLabel: 'Privates Subnetz',
    public: ['public1', 'public2'],
    private: ['private1', 'private2'],
    task: ['Task portal', '0,25 vCPU, 0,5 GB, Gruppe web'],
    health: '/healthz',
    database: ['Datenbank coe-abc-db', 'aus dem Snapshot, Gruppe db'],
    spare: ['frei', 'Kopie nur mit Multi-AZ'],
    port: 'TCP 5432',
    aws: 'Dienste von AWS',
    awsMeta: 'mit LabRole',
    ecr: ['ECR', 'Image coe-abc-portal'],
    logs: ['CloudWatch Logs', '/ecs/coe-abc-portal'],
    data: ['S3, DynamoDB', 'Dateien und Ereignisse'],
    secret: ['Secrets Manager', 'Passwort der Datenbank'],
    service: 'Service coe-abc-portal im Cluster coe-abc: 2 Tasks, neue Versionen nacheinander, Circuit Breaker',
  },
  en: {
    title: 'The service with two tasks behind the load balancer',
    desc:
      'At the top, members open the portal over HTTP on port 80. In the VPC coe-abc-vpc, the load balancer ' +
      'coe-abc-alb takes the requests. Its listener forwards them to the target group coe-abc-portal of type ' +
      'ip, which addresses port 8080 of the tasks. Below are the zones us-east-1a on the left and us-east-1b on ' +
      'the right. Each public subnet runs a task of the portal with 0.25 vCPU and 0.5 GB. It has a network ' +
      'interface of its own in the group web with a private and a public address. The load balancer asks both ' +
      'for /healthz on port 8080. Both tasks connect to the database coe-abc-db in the private subnet of ' +
      'us-east-1a. On the right, outside the VPC, are the services the tasks use with LabRole, namely ECR for the ' +
      'image, CloudWatch Logs for the output of the portal, and S3, DynamoDB and Secrets Manager for files, ' +
      'events and password. A band at the bottom names the service coe-abc-portal in the cluster coe-abc, ' +
      'which keeps two tasks running and starts new versions one after the other. Notice that tasks now stand ' +
      'where the instances of part 5 stood.',
    members: ['Members', 'in the browser'],
    http: 'HTTP 80',
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc in us-east-1',
    balancer: ['Load balancer coe-abc-alb', 'target group coe-abc-portal, type ip, port 8080'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Public subnet',
    privateLabel: 'Private subnet',
    public: ['public1', 'public2'],
    private: ['private1', 'private2'],
    task: ['Task portal', '0.25 vCPU, 0.5 GB, group web'],
    health: '/healthz',
    database: ['Database coe-abc-db', 'from the snapshot, group db'],
    spare: ['empty', 'a copy only with Multi-AZ'],
    port: 'TCP 5432',
    aws: 'AWS services',
    awsMeta: 'with LabRole',
    ecr: ['ECR', 'image coe-abc-portal'],
    logs: ['CloudWatch Logs', '/ecs/coe-abc-portal'],
    data: ['S3, DynamoDB', 'files and events'],
    secret: ['Secrets Manager', 'password of the database'],
    service: 'Service coe-abc-portal in the cluster coe-abc: 2 tasks, new versions one by one, circuit breaker',
  },
};

function service(lang) {
  const t = SERVICE[lang];
  const id = `p6c2-service-${lang}`;
  const zoneX = [40, 392];
  const zoneW = 328;
  const body = [
    tile(286, 16, 188, 48, t.members[0], t.members[1], { icon: 'group' }),
    band(16, 92, 728, 496, 2),
    label(32, 116, t.vpc, 'start', { tone: 'blue' }),
    meta(32, 134, t.vpcMeta),
    tile(40, 148, 680, 52, t.balancer[0], t.balancer[1], { icon: 'network', accent: true }),
    arrow(id, [[380, 64], [380, 146]], { accent: true }),
    fitted(390, 112, t.http, 80),
  ];
  zoneX.forEach((x, i) => {
    body.push(band(x, 220, zoneW, 308, 1), label(x + 14, 242, 'Availability Zone'), meta(x + 14, 258, t.zones[i]));
    body.push(band(x + 12, 270, zoneW - 24, 112, 4), label(x + 26, 290, t.publicLabel), meta(x + 26, 306, t.public[i]));
    body.push(band(x + 12, 394, zoneW - 24, 122, 3), label(x + 26, 414, t.privateLabel, 'start', { tone: 'violet' }), meta(x + 26, 430, t.private[i]));
    body.push(tile(x + 26, 318, 276, 52, t.task[0], t.task[1], { icon: 'container', accent: true }));
    body.push(arrow(id, [[x + 250, 200], [x + 250, 316]], { accent: true }));
    body.push(fitted(x + 258, 262, t.health, 66, 'start', { code: true }));
  });
  body.push(
    tile(zoneX[0] + 26, 446, 276, 52, t.database[0], t.database[1], { icon: 'database', tone: 'violet' }),
    tile(zoneX[1] + 26, 446, 276, 52, t.spare[0], t.spare[1]),
    // The port stands beside the shaft of the arrow, above its head
    arrow(id, [[zoneX[0] + 230, 370], [zoneX[0] + 230, 444]], { accent: true }),
    fitted(zoneX[0] + 220, 428, t.port, 60, 'end', { code: true }),
    arrow(id, [[zoneX[1] + 60, 370], [zoneX[1] + 60, 388], [zoneX[0] + 290, 388], [zoneX[0] + 290, 444]]),
    strip(40, 542, 680, 30, t.service),
    band(760, 92, 232, 496, 1),
    label(776, 116, t.aws),
    meta(776, 134, t.awsMeta),
    tile(776, 148, 200, 52, t.ecr[0], t.ecr[1], { icon: 'repo' }),
    tile(776, 216, 200, 52, t.logs[0], t.logs[1], { icon: 'logs', code: true }),
    tile(776, 284, 200, 52, t.data[0], t.data[1], { icon: 'database' }),
    tile(776, 352, 200, 52, t.secret[0], t.secret[1], { icon: 'lock' }),
    // The tasks reach the services through their public addresses, without a NAT gateway
    arrow(id, [[742, 344], [774, 344]]),
  );
  return figure({ id, width: 1008, height: 604, title: t.title, desc: t.desc, body });
}

// Chapters 6.3 and 6.4, the two functions with their triggers

const FUNCTIONS = {
  de: {
    title: 'Zwei Funktionen mit ihren Auslösern',
    desc:
      'Oben lädt ein Mitglied über einen Task des Portals eine Datei hoch. Der Task legt sie im Bucket ' +
      'coe-abc-files unter uploads/ ab. S3 meldet das neue Objekt und ruft die Funktion coe-abc-files ' +
      'asynchron auf. Sie liest die Datei, berechnet ihre Prüfsumme SHA-256 und schreibt einen Eintrag vom Typ ' +
      'file in die Tabelle coe-abc-events rechts. Unten ruft eine Seite des Portals im Browser GET /stats bei ' +
      'der HTTP API coe-abc-api auf, mit der Adresse des Portals als Origin. Die API prüft CORS und lässt ' +
      'höchstens 5 Anfragen pro Sekunde mit Spitzen bis 10 durch, weitere erhalten die Antwort 429. Sie ruft ' +
      'die Funktion coe-abc-stats synchron auf und wartet auf deren Antwort. Die Funktion fragt für jeden der ' +
      'letzten sieben Tage eine Partition der Tabelle ab und zählt die Ereignisse. Beide Funktionen laufen ' +
      'mit LabRole und reservieren je 3 der 10 gleichzeitigen Umgebungen, die das Lab erlaubt. Achte darauf, ' +
      'dass S3 nicht auf die Funktion wartet, die API aber schon.',
    upload: 'Upload',
    portal: ['Task des Portals', 'POST /files'],
    bucket: ['Bucket coe-abc-files', 'Präfix uploads/'],
    event: 'ObjectCreated',
    async: 'asynchron',
    files: ['Funktion coe-abc-files', 'liest die Datei, SHA-256'],
    put: 'PutItem',
    table: ['Tabelle', 'coe-abc-events'],
    items: ['Typ file mit Grösse und', 'Prüfsumme, Ereignisse', 'des Portals'],
    api: 'API',
    browser: ['Seite des Portals', 'fetch im Browser'],
    get: 'GET /stats',
    gateway: ['HTTP API coe-abc-api', 'CORS, 5 pro Sekunde'],
    sync: 'synchron',
    stats: ['Funktion coe-abc-stats', 'zählt sieben Tage'],
    query: 'Query je Tag',
    lab: 'Je 3 von 10 gleichzeitigen Umgebungen des Labs reserviert, beide Funktionen mit LabRole',
  },
  en: {
    title: 'Two functions with their triggers',
    desc:
      'At the top, a member uploads a file through a task of the portal. The task stores it in the bucket ' +
      'coe-abc-files under uploads/. S3 reports the new object and calls the function coe-abc-files ' +
      'asynchronously. It reads the file, computes its SHA-256 checksum and writes an item of the type file ' +
      'into the table coe-abc-events on the right. At the bottom, a page of the portal in the browser calls ' +
      'GET /stats at the HTTP API coe-abc-api, with the address of the portal as its origin. The API checks ' +
      'CORS and lets through at most 5 requests per second with bursts up to 10, more get the answer 429. It ' +
      'calls the function coe-abc-stats synchronously and waits for its answer. The function queries one ' +
      'partition of the table for each of the last seven days and counts the events. Both functions run with ' +
      'LabRole and reserve 3 of the 10 concurrent environments that the lab allows. Notice that S3 does not ' +
      'wait for the function, while the API does.',
    upload: 'Upload',
    portal: ['Task of the portal', 'POST /files'],
    bucket: ['Bucket coe-abc-files', 'prefix uploads/'],
    event: 'ObjectCreated',
    async: 'asynchronous',
    files: ['Function coe-abc-files', 'reads the file, SHA-256'],
    put: 'PutItem',
    table: ['Table', 'coe-abc-events'],
    items: ['type file with size and', 'checksum, events of', 'the portal'],
    api: 'API',
    browser: ['Page of the portal', 'fetch in the browser'],
    get: 'GET /stats',
    gateway: ['HTTP API coe-abc-api', 'CORS, 5 per second'],
    sync: 'synchronous',
    stats: ['Function coe-abc-stats', 'counts seven days'],
    query: 'Query per day',
    lab: 'Each reserves 3 of the 10 concurrent environments of the lab, both functions with LabRole',
  },
};

function functions(lang) {
  const t = FUNCTIONS[lang];
  const id = `p6c3-functions-${lang}`;
  // Each column is as wide as its tiles need, so the gaps between them hold the labels of the arrows,
  // the widest one ObjectCreated in the second gap
  const col = [32, 280, 588];
  const w = [164, 202, 204];
  const end = (i) => col[i] + w[i];
  const gap = (i) => (end(i) + col[i + 1]) / 2;
  const room = (i) => col[i + 1] - end(i) - 16;
  // The arrows to the table run down a channel between the bands
  const channel = 816;
  const table = 840;
  const body = [
    band(16, 16, 792, 128, 4),
    label(32, 40, t.upload),
    tile(col[0], 60, w[0], 56, t.portal[0], t.portal[1], { icon: 'container' }),
    tile(col[1], 60, w[1], 56, t.bucket[0], t.bucket[1], { icon: 'disk' }),
    tile(col[2], 60, w[2], 56, t.files[0], t.files[1], { icon: 'cog', accent: true }),
    arrow(id, [[end(0), 88], [col[1] - 2, 88]]),
    arrow(id, [[end(1), 88], [col[2] - 2, 88]], { accent: true }),
    // The event name reaches over the arrowhead, so it stands 2 px higher than other labels
    fitted(gap(1), 78, t.event, room(1), 'middle', { code: true }),
    fitted(gap(1), 106, t.async, room(1), 'middle'),
    band(16, 160, 792, 128, 2),
    label(32, 184, t.api, 'start', { tone: 'blue' }),
    tile(col[0], 204, w[0], 56, t.browser[0], t.browser[1], { icon: 'client' }),
    tile(col[1], 204, w[1], 56, t.gateway[0], t.gateway[1], { icon: 'network' }),
    tile(col[2], 204, w[2], 56, t.stats[0], t.stats[1], { icon: 'chart', accent: true }),
    arrow(id, [[end(0), 232], [col[1] - 2, 232]]),
    fitted(gap(0), 222, t.get, room(0), 'middle', { code: true }),
    arrow(id, [[end(1), 232], [col[2] - 2, 232]], { accent: true }),
    fitted(gap(1), 250, t.sync, room(1), 'middle'),
    band(824, 16, 200, 272, 3),
    tile(table, 112, 168, 56, t.table[0], t.table[1], { icon: 'database', tone: 'violet', code: true }),
    fitted(924, 196, t.items[0], 168, 'middle'),
    fitted(924, 212, t.items[1], 168, 'middle'),
    fitted(924, 228, t.items[2], 168, 'middle'),
    // The calls to the table stand next to the part of their arrow that leads to it, PutItem below
    // the function that writes and the query above the function that reads
    arrow(id, [[end(2), 88], [channel, 88], [channel, 126], [table - 2, 126]], { accent: true }),
    fitted(end(2), 132, t.put, w[2], 'end', { code: true }),
    arrow(id, [[end(2), 232], [channel, 232], [channel, 154], [table - 2, 154]]),
    fitted(end(2), 196, t.query, w[2], 'end', { code: true }),
    strip(32, 304, 976, 30, t.lab),
  ];
  return figure({ id, width: 1040, height: 350, title: t.title, desc: t.desc, body });
}

const FIGURES = { 'p6c1-image': image, 'p6c2-service': service, 'p6c3-functions': functions };

for (const lang of ['de', 'en']) {
  const folder = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(folder, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) {
    writeFileSync(join(folder, `${name}.svg`), draw(lang));
  }
}
