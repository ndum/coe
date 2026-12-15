/**
 * Figures of part 1, the fundamentals. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/basics.mjs
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { band, figure, label, meta, strip, tile } from './diagram.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

// Chapter 1.1, a region with its Availability Zones

const REGION = {
  de: {
    title: 'Eine Region mit drei Availability Zones',
    desc:
      'Die Region us-east-1 in Nord-Virginia mit drei ihrer sechs Availability Zones us-east-1a, us-east-1b und ' +
      'us-east-1c. Jede Zone besteht aus einem oder mehreren Rechenzentren mit eigener Stromversorgung und ' +
      'Kühlung. Ein Netz mit geringer Latenz verbindet die Zonen, die Daten bleiben in der Region. Ab Teil 4 ' +
      'läuft das Portal in zwei Zonen, damit es den Ausfall einer Zone übersteht. Achte darauf, dass eine ' +
      'Zone mehr als ein Rechenzentrum sein kann.',
    region: 'Region us-east-1',
    regionMeta: 'Nord-Virginia, sechs Availability Zones, drei davon im Bild',
    zoneMeta: 'eigener Strom, eigene Kühlung',
    center: 'Rechenzentrum',
    portal: ['Portal', 'ab Teil 4 in zwei Zonen'],
    spare: ['weitere Server', 'nach Bedarf'],
    network: 'Netz mit geringer Latenz zwischen den Zonen, die Daten bleiben in der Region',
  },
  en: {
    title: 'A region with three Availability Zones',
    desc:
      'The region us-east-1 in Northern Virginia with three of its six Availability Zones us-east-1a, ' +
      'us-east-1b and us-east-1c. Each zone consists of one or more data centers with their own power and ' +
      'cooling. A low-latency network connects the zones, and the data stays in the region. From part 4 on the ' +
      'portal runs in two zones, so it survives the loss of one zone. Notice that a zone can be more than one ' +
      'data center.',
    region: 'Region us-east-1',
    regionMeta: 'Northern Virginia, six Availability Zones, three of them shown',
    zoneMeta: 'own power, own cooling',
    center: 'Data center',
    portal: ['Portal', 'in two zones from part 4'],
    spare: ['More servers', 'as needed'],
    network: 'Low-latency network between the zones, the data stays in the region',
  },
};

function region(lang) {
  const t = REGION[lang];
  const id = `p1c1-regions-${lang}`;
  const body = [band(16, 16, 728, 340, 1), label(32, 40, t.region), meta(32, 56, t.regionMeta)];
  ['a', 'b', 'c'].forEach((zone, i) => {
    const x = 32 + i * 240;
    body.push(band(x, 72, 216, 220, 2), label(x + 16, 96, `us-east-1${zone}`, 'start', { tone: 'blue' }));
    body.push(meta(x + 16, 112, t.zoneMeta));
    body.push(tile(x + 16, 124, 184, 40, t.center), tile(x + 16, 172, 184, 40, t.center));
    // The portal uses two of the zones, the third one shows that a region has room for more
    const [title, sub] = i < 2 ? t.portal : t.spare;
    body.push(tile(x + 16, 224, 184, 52, title, sub, { accent: i < 2, icon: i < 2 ? 'server' : '' }));
  });
  body.push(strip(32, 304, 696, 36, t.network));
  return figure({ id, width: 760, height: 372, title: t.title, desc: t.desc, body });
}

// Chapter 1.2, the shared responsibility for EC2, RDS and Lambda

const SHARED = {
  de: {
    title: 'Wer wofür verantwortlich ist',
    desc:
      'Die geteilte Verantwortung bei drei Diensten in sechs Schichten von den Daten oben bis zu den ' +
      'Rechenzentren unten. Bei EC2 bist du für Daten und Zugriffe, den Code der Anwendung, die installierte ' +
      'Software und das Betriebssystem verantwortlich, AWS für Virtualisierung und Rechenzentren. Bei RDS ' +
      'bist du für Daten und Zugriffe und für Tabellen und Abfragen verantwortlich. AWS aktualisiert die ' +
      'Datenbank-Software in einem Wartungsfenster nach deiner Wahl und betreut alles darunter. Bei Lambda bist du ' +
      'für Daten und Zugriffe und den Code der Funktion verantwortlich, AWS für Laufzeit, Betriebssystem, ' +
      'Virtualisierung und Rechenzentren. Achte darauf, dass Daten und Zugriffe bei jedem Dienst bei dir bleiben.',
    you: 'du',
    aws: 'AWS',
    columns: [
      ['EC2', 'eine virtuelle Maschine', [
        ['Daten und Zugriffe', 'you'], ['Code der Anwendung', 'you'], ['Installierte Software', 'you'],
        ['Betriebssystem', 'you'], ['Virtualisierung', 'aws'], ['Rechenzentren', 'aws']]],
      ['RDS', 'eine verwaltete Datenbank', [
        ['Daten und Zugriffe', 'you'], ['Tabellen und Abfragen', 'you'], ['Datenbank-Software', 'window'],
        ['Betriebssystem', 'aws'], ['Virtualisierung', 'aws'], ['Rechenzentren', 'aws']]],
      ['Lambda', 'eine Funktion ohne Server', [
        ['Daten und Zugriffe', 'you'], ['Code der Funktion', 'you'], ['Laufzeit', 'aws'],
        ['Betriebssystem', 'aws'], ['Virtualisierung', 'aws'], ['Rechenzentren', 'aws']]],
    ],
    window: 'AWS, Wartungsfenster wählst du',
  },
  en: {
    title: 'Who is responsible for what',
    desc:
      'The shared responsibility for three services in six layers, from the data at the top to the data ' +
      'centers at the bottom. With EC2 you are responsible for data and access, the code of the application, ' +
      'the installed software and the operating system, AWS for virtualization and data centers. With RDS you ' +
      'are responsible for data and access and for tables and queries, AWS updates the database software in ' +
      'the maintenance window you choose and takes care of everything below. With Lambda you are responsible ' +
      'for data and access and the code of the function, AWS for runtime, operating system, virtualization and ' +
      'data centers. Notice that data and access stay with you for every service.',
    you: 'you',
    aws: 'AWS',
    columns: [
      ['EC2', 'a virtual machine', [
        ['Data and access', 'you'], ['Application code', 'you'], ['Installed software', 'you'],
        ['Operating system', 'you'], ['Virtualization', 'aws'], ['Data centers', 'aws']]],
      ['RDS', 'a managed database', [
        ['Data and access', 'you'], ['Tables and queries', 'you'], ['Database software', 'window'],
        ['Operating system', 'aws'], ['Virtualization', 'aws'], ['Data centers', 'aws']]],
      ['Lambda', 'a function without servers', [
        ['Data and access', 'you'], ['Function code', 'you'], ['Runtime', 'aws'],
        ['Operating system', 'aws'], ['Virtualization', 'aws'], ['Data centers', 'aws']]],
    ],
    window: 'AWS, you pick the window',
  },
};

function shared(lang) {
  const t = SHARED[lang];
  const id = `p1c2-responsibility-${lang}`;
  const body = [];
  t.columns.forEach(([name, kind, layers], i) => {
    const x = 16 + i * 248;
    body.push(band(x, 16, 232, 352, 1), label(x + 16, 40, name), meta(x + 16, 56, kind));
    layers.forEach(([layer, who], row) => {
      // Your share gets the blue border, so the line between you and AWS shows in every column
      const sub = who === 'you' ? t.you : who === 'aws' ? t.aws : t.window;
      body.push(tile(x + 16, 72 + row * 48, 200, 40, layer, sub, { accent: who === 'you' }));
    });
  });
  return figure({ id, width: 760, height: 384, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'p1c1-regions': region,
  'p1c2-responsibility': shared,
};

for (const lang of ['de', 'en']) {
  const dir = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(dir, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) writeFileSync(join(dir, `${name}.svg`), draw(lang));
}
