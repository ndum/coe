/**
 * Figures of part 0, the start. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/start.mjs
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { arrow, band, figure, label, measure, meta, note, SIZE, tile } from './diagram.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Stops the script when a free text is wider than the room it has */
function fitted(x, y, text, width, anchor = 'start') {
  const needed = measure(text, SIZE.sub);
  if (needed > width) {
    throw new Error(`"${text}" needs about ${Math.ceil(needed)} px but has only ${Math.floor(width)} px. Move or shorten it.`);
  }
  return note(x, y, text, anchor);
}

// Chapter 0.1, the way through the Praktikum

const COURSE = {
  de: {
    title: 'Der Weg durch das Praktikum',
    desc:
      'Der Weg durch das Praktikum in drei Stufen. Oben steht der Pflichtteil mit acht Teilen von 0 Start bis 7 ' +
      'Betrieb. Jeder Teil schliesst mit einem Auftrag ab, der bestanden oder nicht bestanden ist. Darunter steht ' +
      'das Projekt mit den vier Ideen A bis D und dem eigenen Projekt, das die Lehrperson bewilligt. Das Projekt ' +
      'bekommt eine Note. Zuunterst steht das Resultat besucht, wenn alle Aufträge bestanden sind und die ' +
      'Projektnote mindestens 4,0 beträgt. Achte darauf, dass nur das Projekt eine Note bekommt.',
    mandatory: 'Pflichtteil',
    mandatoryMeta: 'acht Teile, jeder schliesst mit einem Auftrag ab, bestanden oder nicht bestanden',
    parts: [
      ['Teil 0', 'Start'],
      ['Teil 1', 'Grundlagen'],
      ['Teil 2', 'Netzwerk und Compute'],
      ['Teil 3', 'Speicher und Datenbanken'],
      ['Teil 4', 'Skalierung'],
      ['Teil 5', 'Infrastruktur als Code'],
      ['Teil 6', 'Container und Serverless'],
      ['Teil 7', 'Betrieb'],
    ],
    project: 'Projekt',
    projectMeta: 'eine Idee oder ein eigenes Projekt, mit Note',
    ideas: [
      ['Idee A', 'Webshop'],
      ['Idee B', 'Belege'],
      ['Idee C', 'Serverless'],
      ['Idee D', 'zwei Regionen'],
      ['Eigenes', 'mit Bewilligung'],
    ],
    result: ['besucht', 'alle Aufträge bestanden, Projektnote ab 4,0'],
  },
  en: {
    title: 'The way through the Praktikum',
    desc:
      'The way through the Praktikum in three stages. At the top is the mandatory part with eight parts from 0 ' +
      'Getting started to 7 Operations. Each part ends with an assignment that is passed or not passed. Below is the ' +
      'project with the four ideas A to D and an own project that the teacher approves. The project gets a grade. ' +
      'At the bottom is the result besucht, the Swiss term for completed, when all assignments are passed and ' +
      'the project grade is at least 4.0. Notice that only the project gets a grade.',
    mandatory: 'Mandatory part',
    mandatoryMeta: 'eight parts, each ends with an assignment, passed or not passed',
    parts: [
      ['Part 0', 'Getting started'],
      ['Part 1', 'Fundamentals'],
      ['Part 2', 'Network and compute'],
      ['Part 3', 'Storage and databases'],
      ['Part 4', 'Scaling'],
      ['Part 5', 'Infrastructure as code'],
      ['Part 6', 'Containers and serverless'],
      ['Part 7', 'Operations'],
    ],
    project: 'Project',
    projectMeta: 'one idea or an own project, graded',
    ideas: [
      ['Idea A', 'web shop'],
      ['Idea B', 'receipts'],
      ['Idea C', 'serverless'],
      ['Idea D', 'two regions'],
      ['Own', 'with approval'],
    ],
    result: ['besucht', 'all assignments passed, project grade 4.0 or more'],
  },
};

function course(lang) {
  const t = COURSE[lang];
  const id = `p0c1-course-${lang}`;
  const columns = [32, 210, 388, 566];
  const body = [band(16, 16, 728, 196, 1), label(32, 40, t.mandatory), meta(32, 56, t.mandatoryMeta)];
  t.parts.forEach(([title, sub], i) => {
    body.push(tile(columns[i % 4], i < 4 ? 72 : 140, 162, 56, title, sub, { accent: i === 0 }));
  });
  body.push(arrow(id, [[380, 212], [380, 246]], { accent: true }));
  body.push(band(16, 248, 728, 124, 2), label(32, 272, t.project, 'start', { tone: 'blue' }), meta(32, 288, t.projectMeta));
  t.ideas.forEach(([title, sub], i) => body.push(tile(32 + i * 142, 300, 130, 56, title, sub)));
  // Only the project gets a grade, besucht needs both stages
  body.push(arrow(id, [[380, 372], [380, 406]], { accent: true }));
  body.push(tile(220, 408, 320, 56, t.result[0], t.result[1], { accent: true }));
  return figure({ id, width: 760, height: 480, title: t.title, desc: t.desc, body });
}

// Chapter 0.3, the workplace with laptop, Learner Lab, CloudShell and hand-in repo

const PLACE = {
  de: {
    title: 'Dein Arbeitsplatz',
    desc:
      'Dein Arbeitsplatz mit drei Orten. Links ist der Laptop mit VS Code und den Werkzeugen des Kurses. Das ' +
      'Hilfsskript coe-creds.py schreibt die Schlüssel aus AWS Details als Profil coe, mit dem die AWS CLI und ' +
      'OpenTofu arbeiten. Rechts ist das Learner Lab mit deinem AWS-Konto in ' +
      'us-east-1 und CloudShell, in dem das Kursrepo und die Checks liegen. Den Bericht eines Checks lädst du ' +
      'auf den Laptop und gibst ihn mit Git in deinem Abgabe-Repo ab, das unten liegt. Achte darauf, dass die ' +
      'Schlüssel nur bis zum Ende der Sitzung gelten.',
    laptop: 'Laptop',
    laptopMeta: 'VS Code, unter Windows Git Bash',
    creds: ['coe-creds.py', 'schreibt das Profil coe'],
    cli: ['AWS CLI', 'mit dem Profil coe'],
    tofu: ['OpenTofu', 'ab Teil 5'],
    plugin: ['Session Manager', 'Plugin, ab Teil 2'],
    git: ['Git', 'für jede Abgabe'],
    lab: 'Learner Lab',
    labMeta: 'dein AWS-Konto mit Budget',
    details: ['AWS Details', 'Schlüssel der Sitzung, 4 Stunden'],
    account: ['AWS-Konto', 'us-east-1, Rolle voclabs'],
    shell: ['CloudShell', 'Kursrepo ~/coe und Checks'],
    repo: ['Abgabe-Repo coe-abc', 'GitLab der Schule oder GitHub'],
    copy: 'kopieren',
    api: 'API',
    report: 'Bericht',
    push: 'git push mit Tag',
  },
  en: {
    title: 'Your workplace',
    desc:
      'Your workplace in three places. On the left is the laptop with VS Code and the tools of the course. The ' +
      'helper script coe-creds.py writes the keys from AWS Details into the profile coe, which the AWS CLI and ' +
      'OpenTofu use. On the right is the Learner Lab with your AWS account in ' +
      'us-east-1 and CloudShell, which holds the course repo and the checks. You download the report of a check ' +
      'to the laptop and hand it in with Git in your hand-in repo at the bottom. Notice that the keys are valid ' +
      'only until the session ends.',
    laptop: 'Laptop',
    laptopMeta: 'VS Code, Git Bash on Windows',
    creds: ['coe-creds.py', 'writes the profile coe'],
    cli: ['AWS CLI', 'with the profile coe'],
    tofu: ['OpenTofu', 'from part 5'],
    plugin: ['Session Manager', 'plugin, from part 2'],
    git: ['Git', 'for every hand-in'],
    lab: 'Learner Lab',
    labMeta: 'your AWS account with a budget',
    details: ['AWS Details', 'keys of the session, 4 hours'],
    account: ['AWS account', 'us-east-1, role voclabs'],
    shell: ['CloudShell', 'course repo ~/coe and checks'],
    repo: ['Hand-in repo coe-abc', 'school GitLab or GitHub'],
    copy: 'copy',
    api: 'API',
    report: 'report',
    push: 'git push with a tag',
  },
};

function place(lang) {
  const t = PLACE[lang];
  const id = `p0c3-workplace-${lang}`;
  const body = [
    band(16, 16, 364, 252, 2),
    label(32, 40, t.laptop, 'start', { tone: 'blue' }),
    meta(32, 56, t.laptopMeta),
    tile(32, 72, 332, 52, t.creds[0], t.creds[1], { code: true, icon: 'doc' }),
    tile(32, 136, 162, 52, t.cli[0], t.cli[1], { icon: 'client' }),
    tile(202, 136, 162, 52, t.tofu[0], t.tofu[1], { icon: 'cog' }),
    tile(32, 200, 162, 52, t.plugin[0], t.plugin[1], { icon: 'lock' }),
    tile(202, 200, 162, 52, t.git[0], t.git[1], { icon: 'repo' }),
    band(440, 16, 304, 252, 1),
    label(456, 40, t.lab),
    meta(456, 56, t.labMeta),
    tile(456, 72, 272, 52, t.details[0], t.details[1], { icon: 'lock' }),
    tile(456, 136, 272, 52, t.account[0], t.account[1], { icon: 'globe', accent: true }),
    tile(456, 200, 272, 52, t.shell[0], t.shell[1], { icon: 'logs' }),
    tile(123, 312, 320, 52, t.repo[0], t.repo[1], { icon: 'repo', accent: true }),
    // The keys travel by copy and paste, the commands of the laptop reach the account through its API
    arrow(id, [[456, 98], [366, 98]], { dashed: true }),
    fitted(411, 90, t.copy, 86, 'middle'),
    arrow(id, [[380, 162], [454, 162]], { accent: true }),
    fitted(417, 154, t.api, 70, 'middle'),
    arrow(id, [[456, 226], [382, 226]]),
    fitted(419, 218, t.report, 70, 'middle'),
    arrow(id, [[283, 252], [283, 310]], { accent: true }),
    fitted(293, 290, t.push, 140),
  ];
  return figure({ id, width: 760, height: 380, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'p0c1-course': course,
  'p0c3-workplace': place,
};

for (const lang of ['de', 'en']) {
  const dir = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(dir, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) writeFileSync(join(dir, `${name}.svg`), draw(lang));
}
