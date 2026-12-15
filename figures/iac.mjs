/**
 * Figures of part 5, infrastructure as code. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/iac.mjs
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

// Chapter 5.2, code, state and the resources at AWS

const STATE = {
  de: {
    title: 'Wie OpenTofu Code, State und AWS abgleicht',
    desc:
      'Links steht der Code, die Dateien mit der Endung .tf im Abgabe-Repo. Er beschreibt den Soll-Zustand. ' +
      'In der Mitte liest OpenTofu auf dem Laptop den Code und plant mit plan, was zu tun ist. Rechts liegen ' +
      'die Ressourcen in us-east-1. OpenTofu ruft dort die APIs von AWS auf und liest den Ist-Zustand zurück. ' +
      'Unter OpenTofu liegt der Bucket coe-abc-tfstate mit deiner Konto-ID. Er hält den State mit allen ' +
      'Versionen, OpenTofu liest ihn vor jedem Lauf und schreibt ihn danach neu. Während eines Laufs sperrt ' +
      'die Datei .tflock den State für andere Läufe. Eine gestrichelte Linie verbindet den State mit den ' +
      'Ressourcen, denn er kennt zu jeder Adresse im Code die ID bei AWS. Achte darauf, dass der State nicht ' +
      'im Git-Repo liegt, sondern im Bucket.',
    code: ['Code', '*.tf im Abgabe-Repo'],
    tofu: ['OpenTofu', 'plan und apply'],
    aws: ['AWS in us-east-1', 'Ressourcen mit IDs'],
    wanted: 'Soll',
    calls: 'ruft APIs auf',
    actual: 'Ist',
    bucket: ['Bucket für den State', 'Versionen, Sperre .tflock', 'coe-abc-tfstate-<Konto-ID>'],
    reads: 'liest den State',
    writes: 'schreibt ihn neu',
    ids: 'Adresse › ID',
    footer: 'plan vergleicht Soll, State und Ist, apply gleicht die Ressourcen an und schreibt den State neu',
  },
  en: {
    title: 'How OpenTofu compares code, state and AWS',
    desc:
      'On the left is the code, the files ending in .tf in the hand-in repo. It describes the desired state. ' +
      'In the middle, OpenTofu on the laptop reads the code and plans with plan what to do. On the right are ' +
      'the resources in us-east-1. OpenTofu calls the APIs of AWS there and reads the actual state back. ' +
      'Below OpenTofu is the bucket coe-abc-tfstate with your account ID. It holds the state with all its ' +
      'versions, OpenTofu reads it before every run and writes it again afterwards. During a run, the file ' +
      '.tflock locks the state against other runs. A dashed line connects the state with the resources, ' +
      'because it knows the ID at AWS for every address in the code. Notice that the state lives in the ' +
      'bucket, not in the Git repo.',
    code: ['Code', '*.tf in the hand-in repo'],
    tofu: ['OpenTofu', 'plan and apply'],
    aws: ['AWS in us-east-1', 'resources with IDs'],
    wanted: 'desired',
    calls: 'calls APIs',
    actual: 'actual',
    bucket: ['Bucket for the state', 'versions, lock .tflock', 'coe-abc-tfstate-<account ID>'],
    reads: 'reads the state',
    writes: 'writes it again',
    ids: 'address › ID',
    footer: 'plan compares desired, state and actual, apply brings the resources in line and writes the state again',
  },
};

function state(lang) {
  const t = STATE[lang];
  const id = `p5c2-state-${lang}`;
  const col = [24, 290, 556];
  const w = 180;
  const body = [
    tile(col[0], 40, w, 56, t.code[0], t.code[1], { icon: 'doc' }),
    tile(col[1], 40, w, 56, t.tofu[0], t.tofu[1], { icon: 'cog', accent: true }),
    tile(col[2], 40, w, 56, t.aws[0], t.aws[1], { icon: 'network' }),
    arrow(id, [[col[0] + w, 68], [col[1] - 2, 68]], { accent: true }),
    fitted(col[0] + w + 43, 60, t.wanted, 80, 'middle'),
    // This label reaches over the arrowhead, so it stands 2 px higher than the others
    arrow(id, [[col[1] + w, 58], [col[2] - 2, 58]], { accent: true }),
    fitted(col[1] + w + 43, 48, t.calls, 84, 'middle'),
    arrow(id, [[col[2], 82], [col[1] + w + 2, 82]]),
    fitted(col[1] + w + 43, 98, t.actual, 84, 'middle'),
    tile(250, 170, 260, 64, t.bucket[0], t.bucket[1], { icon: 'disk', detail: t.bucket[2] }),
    // OpenTofu reads the state before a run and writes it after
    arrow(id, [[350, 96], [350, 168]]),
    fitted(342, 138, t.reads, 120, 'end'),
    arrow(id, [[410, 170], [410, 98]], { accent: true }),
    fitted(418, 138, t.writes, 120),
    line([[510, 202], [646, 202], [646, 96]], { dashed: true }),
    fitted(578, 196, t.ids, 120, 'middle'),
    strip(24, 258, 712, 30, t.footer),
  ];
  return figure({ id, width: 760, height: 304, title: t.title, desc: t.desc, body });
}

// Chapter 5.3, the root module and its three modules

const MODULES = {
  de: {
    title: 'Das Wurzelmodul und seine drei Module',
    desc:
      'Oben steht das Wurzelmodul im Ordner tofu mit dem Provider und seinen default_tags, dem Backend und ' +
      'den Variablen code und lang. Es ruft drei Module auf. Links baut das Modul network die VPC mit ' +
      'Internet Gateway, vier Subnetzen, zwei Routentabellen und den Gruppen alb, web und db. In der Mitte ' +
      'legt das Modul data die Subnetzgruppe und die Datenbank aus dem neusten Snapshot an, verwaltet die ' +
      'Tabelle coe-abc-events und liest den Bucket coe-abc-files. Rechts baut das Modul app Load Balancer, ' +
      'Zielgruppe, Listener, Startvorlage, Auto Scaling Group und Richtlinie. Unten verbinden Pfeile die ' +
      'Module. Das Modul network gibt die privaten Subnetze und die Gruppe db an data, die VPC, die ' +
      'öffentlichen Subnetze und die Gruppen alb und web an app. Das Modul data gibt Datenbank, Geheimnis, ' +
      'Bucket und Tabelle an app. Achte darauf, dass die Outputs eines Moduls zu Variablen des nächsten werden.',
    root: ['Wurzelmodul tofu/', 'Provider mit default_tags, Backend, Variablen code und lang'],
    modules: [
      ['Modul network', ['VPC, Internet Gateway', 'vier Subnetze', 'zwei Routentabellen', 'Gruppen alb, web, db']],
      ['Modul data', ['Subnetzgruppe', 'Datenbank aus Snapshot', 'Tabelle coe-abc-events', 'liest Bucket coe-abc-files']],
      ['Modul app', ['Load Balancer, Zielgruppe', 'Listener, Startvorlage', 'Auto Scaling Group', 'Richtlinie cpu-50']],
    ],
    calls: 'ruft auf',
    toData: 'private Subnetze, Gruppe db',
    toAppFromData: 'Datenbank, Geheimnis, Bucket, Tabelle',
    toApp: 'VPC, öffentliche Subnetze, Gruppen alb und web',
    footer: 'Die Outputs eines Moduls werden zu Variablen des nächsten, daraus kennt OpenTofu die Reihenfolge',
  },
  en: {
    title: 'The root module and its three modules',
    desc:
      'At the top is the root module in the folder tofu with the provider and its default_tags, the backend ' +
      'and the variables code and lang. It calls three modules. On the left, the module network builds the ' +
      'VPC with an internet gateway, four subnets, two route tables and the groups alb, web and db. In the ' +
      'middle, the module data creates the subnet group and the database from the newest snapshot, manages ' +
      'the table coe-abc-events and reads the bucket coe-abc-files. On the right, the module app builds the ' +
      'load balancer, target group, listener, launch template, Auto Scaling group and policy. At the bottom, ' +
      'arrows connect the modules. The module network gives the private subnets and the group db to data, ' +
      'and the VPC, the public subnets and the groups alb and web to app. The module data gives database, ' +
      'secret, bucket and table to app. Notice that the outputs of one module become variables of the next.',
    root: ['Root module tofu/', 'provider with default_tags, backend, variables code and lang'],
    modules: [
      ['Module network', ['VPC, internet gateway', 'four subnets', 'two route tables', 'groups alb, web, db']],
      ['Module data', ['subnet group', 'database from a snapshot', 'table coe-abc-events', 'reads bucket coe-abc-files']],
      ['Module app', ['load balancer, target group', 'listener, launch template', 'Auto Scaling group', 'policy cpu-50']],
    ],
    calls: 'calls',
    toData: 'private subnets, group db',
    toAppFromData: 'database, secret, bucket, table',
    toApp: 'VPC, public subnets, groups alb and web',
    footer: 'The outputs of one module become variables of the next, which tells OpenTofu the order',
  },
};

function modules(lang) {
  const t = MODULES[lang];
  const id = `p5c3-modules-${lang}`;
  const col = [24, 275, 526];
  const w = 210;
  const top = 120;
  const height = 136;
  const body = [tile(24, 24, 712, 52, t.root[0], t.root[1], { icon: 'repo', accent: true })];
  t.modules.forEach(([name, items], i) => {
    const x = col[i];
    body.push(arrow(id, [[x + w / 2, 76], [x + w / 2, top - 2]], { accent: true }));
    body.push(band(x, top, w, height, 2), label(x + 14, top + 24, name, 'start', { tone: 'blue' }));
    items.forEach((item, j) => body.push(fitted(x + 14, top + 52 + j * 20, item, w - 28)));
  });
  body.push(fitted(col[0] + w / 2 + 8, 100, t.calls, 80));
  const bottom = top + height;
  // The labels stand 8 px above their lines, so descenders such as p and g keep clear of them
  body.push(
    // network to data, the private subnets and the group of the database
    arrow(id, [[col[0] + 150, bottom], [col[0] + 150, bottom + 26], [col[1] + 60, bottom + 26], [col[1] + 60, bottom + 2]]),
    fitted(col[0] + 158, bottom + 18, t.toData, col[1] + 52 - col[0] - 158),
    // data to app, what the user data of the instances needs
    arrow(id, [[col[1] + 120, bottom], [col[1] + 120, bottom + 56], [col[2] + 120, bottom + 56], [col[2] + 120, bottom + 2]]),
    fitted(col[1] + 128, bottom + 48, t.toAppFromData, col[2] + 112 - col[1] - 128),
    // network to app, below the other two
    arrow(id, [[col[0] + 60, bottom], [col[0] + 60, bottom + 86], [col[2] + 170, bottom + 86], [col[2] + 170, bottom + 2]]),
    fitted(col[0] + 68, bottom + 78, t.toApp, col[2] + 162 - col[0] - 68),
    strip(24, bottom + 110, 712, 30, t.footer),
  );
  return figure({ id, width: 760, height: bottom + 156, title: t.title, desc: t.desc, body });
}

// Chapter 5.4, what tofu destroy removes and what stays for the next session

const TEARDOWN = {
  de: {
    title: 'Was tofu destroy abbaut und was bleibt',
    desc:
      'Links stehen die Ressourcen, die tofu destroy am Ende einer Sitzung abbaut. Das sind die VPC mit ' +
      'Subnetzen und Gruppen, Load Balancer, Auto Scaling Group und Instanzen, die Datenbank, die Tabelle ' +
      'coe-abc-events mit allen Einträgen sowie Alarm, Topic und Abonnement. Rechts steht, was bleibt. Das ' +
      'sind der Bucket für den ' +
      'State mit allen Versionen, der Bucket coe-abc-files mit den Dateien der Mitglieder, die Snapshots der ' +
      'Datenbank und der Code im Abgabe-Repo. Ein Pfeil führt von der Datenbank zu den Snapshots, denn vor ' +
      'dem Löschen legt RDS einen letzten Snapshot mit Datum und Uhrzeit im Namen an. Ein zweiter Pfeil führt ' +
      'von den Snapshots zurück, denn das nächste tofu apply startet die Datenbank aus dem neusten. Achte ' +
      'darauf, dass die Einträge der Tabelle keinen solchen Weg haben.',
    gone: 'tofu destroy baut ab',
    goneMeta: 'kostet, solange es läuft',
    stays: 'Bleibt stehen',
    staysMeta: 'kostet wenig oder nichts',
    left: [
      ['VPC', 'Subnetze, Routen, Gruppen', 'network'],
      ['Load Balancer und Gruppe', 'mit den Instanzen', 'server'],
      ['Datenbank coe-abc-db', 'mit verwaltetem Geheimnis', 'database'],
      ['Tabelle coe-abc-events', 'mit allen Einträgen', 'database'],
      ['Alarm und Topic', 'mit dem Abonnement', 'bell'],
    ],
    right: [
      ['Bucket für den State', 'mit allen Versionen', 'disk'],
      ['Bucket coe-abc-files', 'mit den Dateien', 'disk'],
      ['Snapshots der Datenbank', 'coe-abc-db-<Datum>', 'clock'],
      ['Code im Abgabe-Repo', 'mit .terraform.lock.hcl', 'repo'],
    ],
    snapshot: 'letzter Snapshot',
    restore: 'nächstes apply',
    footer: 'Am Morgen baut tofu apply alles links wieder auf, die Datenbank aus dem neusten Snapshot',
  },
  en: {
    title: 'What tofu destroy removes and what stays',
    desc:
      'On the left are the resources that tofu destroy removes at the end of a session. They are the VPC with ' +
      'subnets and groups, the load balancer, the Auto Scaling group and its instances, the database, the ' +
      'table coe-abc-events with all its items, and the alarm, topic and subscription. On the right is what ' +
      'stays. That is the bucket for the ' +
      'state with all its versions, the bucket coe-abc-files with the files of the members, the snapshots of ' +
      'the database and the code in the hand-in repo. An arrow leads from the database to the snapshots, ' +
      'because RDS takes a final snapshot with date and time in its name before the deletion. A second arrow ' +
      'leads back from the snapshots, because the next tofu apply starts the database from the newest one. ' +
      'Notice that the items of the table have no such path.',
    gone: 'tofu destroy removes',
    goneMeta: 'costs while it runs',
    stays: 'Stays',
    staysMeta: 'costs little or nothing',
    left: [
      ['VPC', 'subnets, routes, groups', 'network'],
      ['Load balancer and group', 'with the instances', 'server'],
      ['Database coe-abc-db', 'with its managed secret', 'database'],
      ['Table coe-abc-events', 'with all its items', 'database'],
      ['Alarm and topic', 'with the subscription', 'bell'],
    ],
    right: [
      ['Bucket for the state', 'with all its versions', 'disk'],
      ['Bucket coe-abc-files', 'with the files', 'disk'],
      ['Snapshots of the database', 'coe-abc-db-<date>', 'clock'],
      ['Code in the hand-in repo', 'with .terraform.lock.hcl', 'repo'],
    ],
    snapshot: 'final snapshot',
    restore: 'next apply',
    footer: 'In the morning tofu apply builds everything on the left again, the database from the newest snapshot',
  },
};

function teardown(lang) {
  const t = TEARDOWN[lang];
  const id = `p5c4-teardown-${lang}`;
  const row = (i) => 72 + i * 64;
  const body = [
    band(16, 16, 300, 400, 2),
    label(32, 40, t.gone, 'start', { tone: 'blue' }),
    meta(32, 58, t.goneMeta),
    band(444, 16, 300, 400, 1),
    label(460, 40, t.stays),
    meta(460, 58, t.staysMeta),
  ];
  t.left.forEach(([title, sub, name], i) => body.push(tile(32, row(i), 268, 52, title, sub, { icon: name, accent: i === 2 })));
  t.right.forEach(([title, sub, name], i) => body.push(tile(460, row(i), 268, 52, title, sub, { icon: name, accent: i === 2 })));
  body.push(
    // The final snapshot goes out of the database, the next apply comes back from the newest snapshot
    arrow(id, [[300, row(2) + 18], [458, row(2) + 18]], { accent: true }),
    fitted(380, row(2) + 10, t.snapshot, 140, 'middle'),
    arrow(id, [[460, row(2) + 38], [302, row(2) + 38]], { dashed: true }),
    fitted(380, row(2) + 56, t.restore, 140, 'middle'),
    strip(24, 428, 712, 30, t.footer),
  );
  return figure({ id, width: 760, height: 474, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'p5c2-state': state,
  'p5c3-modules': modules,
  'p5c4-teardown': teardown,
};

for (const lang of ['de', 'en']) {
  const dir = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(dir, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) writeFileSync(join(dir, `${name}.svg`), draw(lang));
}
