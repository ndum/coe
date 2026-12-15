/**
 * Figures of part 4, scaling and availability. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/scaling.mjs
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

// Chapter 4.1 and assignment 4, the load balancer in front of the instances of the group

const BALANCER = {
  de: {
    title: 'Der Load Balancer vor den Instanzen der Gruppe',
    desc:
      'Oben rufen die Mitglieder das Portal über HTTP auf Port 80 auf. In der VPC coe-abc-vpc nimmt der ' +
      'Application Load Balancer coe-abc-alb in der Gruppe alb die Anfragen an, sein Listener leitet sie an die ' +
      'Zielgruppe coe-abc-portal weiter. Darunter liegen die Zonen us-east-1a links und us-east-1b rechts. In ' +
      'jedem öffentlichen Subnetz läuft eine Instanz mit dem Portal in der Gruppe web, die Port 80 nur aus der ' +
      'Gruppe alb annimmt. Der Load Balancer fragt bei beiden /healthz ab. Beide Instanzen verbinden sich mit ' +
      'der Datenbank coe-abc-db im privaten Subnetz von us-east-1a, die aus dem Snapshot von Teil 3 entstand. ' +
      'Das private Subnetz von us-east-1b bleibt frei, eine Kopie gäbe es nur mit Multi-AZ. Ein Band unten ' +
      'nennt die Auto Scaling Group coe-abc-portal, die zwei bis vier Instanzen in beiden öffentlichen ' +
      'Subnetzen startet. Achte darauf, dass jede Instanz in beiden Zonen dieselbe Datenbank nutzt.',
    members: ['Mitglieder', 'im Browser'],
    http: 'HTTP 80',
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc in us-east-1',
    balancer: ['Load Balancer coe-abc-alb', 'Listener HTTP 80 › Zielgruppe coe-abc-portal, Gruppe alb'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Öffentliches Subnetz',
    privateLabel: 'Privates Subnetz',
    public: ['public1', 'public2'],
    private: ['private1', 'private2'],
    portal: ['Portal', 'Instanz in der Gruppe web'],
    health: '/healthz',
    database: ['Datenbank coe-abc-db', 'aus dem Snapshot, Gruppe db'],
    spare: ['frei', 'Kopie nur mit Multi-AZ'],
    port: 'TCP 5432',
    group: 'Auto Scaling Group coe-abc-portal mit 2 bis 4 Instanzen in public1 und public2',
  },
  en: {
    title: 'The load balancer in front of the instances of the group',
    desc:
      'At the top, members open the portal over HTTP on port 80. In the VPC coe-abc-vpc, the Application Load ' +
      'Balancer coe-abc-alb in the group alb takes the requests, and its listener forwards them to the target ' +
      'group coe-abc-portal. Below are the zones us-east-1a on the left and us-east-1b on the right. Each ' +
      'public subnet runs an instance with the portal in the group web, which accepts port 80 only from the ' +
      'group alb. The load balancer asks both for /healthz. Both instances connect to the database coe-abc-db ' +
      'in the private subnet of us-east-1a, restored from the snapshot of part 3. The private subnet of ' +
      'us-east-1b stays empty, a copy would exist only with Multi-AZ. A band at the bottom names the Auto ' +
      'Scaling group coe-abc-portal, which launches two to four instances in both public subnets. Notice that ' +
      'the instances in both zones use the same database.',
    members: ['Members', 'in the browser'],
    http: 'HTTP 80',
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc in us-east-1',
    balancer: ['Load balancer coe-abc-alb', 'listener HTTP 80 › target group coe-abc-portal, group alb'],
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Public subnet',
    privateLabel: 'Private subnet',
    public: ['public1', 'public2'],
    private: ['private1', 'private2'],
    portal: ['Portal', 'instance in the group web'],
    health: '/healthz',
    database: ['Database coe-abc-db', 'from the snapshot, group db'],
    spare: ['empty', 'a copy only with Multi-AZ'],
    port: 'TCP 5432',
    group: 'Auto Scaling group coe-abc-portal with 2 to 4 instances in public1 and public2',
  },
};

function balancer(lang) {
  const t = BALANCER[lang];
  const id = `p4c1-load-balancer-${lang}`;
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
    body.push(tile(x + 26, 318, 276, 52, t.portal[0], t.portal[1], { icon: 'server' }));
    // Every node of the load balancer forwards to the targets and asks them for /healthz, the arrow
    // runs right of the labels of the subnets
    body.push(arrow(id, [[x + 250, 200], [x + 250, 316]], { accent: true }));
    body.push(fitted(x + 258, 262, t.health, 66, 'start', { code: true }));
  });
  body.push(
    tile(zoneX[0] + 26, 446, 276, 52, t.database[0], t.database[1], { icon: 'database', tone: 'violet' }),
    tile(zoneX[1] + 26, 446, 276, 52, t.spare[0], t.spare[1]),
    // Both instances reach the one database, the second one across the border of the zones. The port
    // stands beside the shaft of the first arrow, above its head
    arrow(id, [[zoneX[0] + 230, 370], [zoneX[0] + 230, 444]], { accent: true }),
    fitted(zoneX[0] + 220, 428, t.port, 60, 'end', { code: true }),
    arrow(id, [[zoneX[1] + 60, 370], [zoneX[1] + 60, 388], [zoneX[0] + 290, 388], [zoneX[0] + 290, 444]]),
    strip(40, 542, 680, 30, t.group),
  );
  return figure({ id, width: 760, height: 604, title: t.title, desc: t.desc, body });
}

// Chapter 4.2, the two loops that keep the portal running

const LOOPS = {
  de: {
    title: 'Wie die Gruppe wächst, Instanzen ersetzt und Alarm schlägt',
    desc:
      'Oben links liefern die Instanzen der Gruppe jede Minute ihre CPU an CloudWatch. Daraus entscheiden die ' +
      'beiden Alarme der Richtlinie, AlarmHigh und AlarmLow. Sie lösen die Richtlinie cpu-50 mit Target ' +
      'Tracking und dem Ziel von 50 Prozent aus, die den Wunsch der Auto Scaling Group setzt. Die Gruppe in ' +
      'der Mitte startet Instanzen aus der Startvorlage und ersetzt kranke, zwischen Minimum 2 und Maximum 4. ' +
      'Links in der Mitte fragt die Zielgruppe die Instanzen mit /healthz ab und meldet kranke Instanzen an ' +
      'die Gruppe. Unten zählt der Alarm coe-abc-unhealthy die kranken Ziele und benachrichtigt das Topic ' +
      'coe-abc-alerts von SNS, das eine Mail an dich schickt. Achte darauf, dass die Gruppe kranke Instanzen ' +
      'ohne den Alarm ersetzt, der Alarm meldet nur, dass es geschehen ist.',
    instances: ['Instanzen', '2 bis 4 mit dem Portal'],
    cloudwatch: ['CloudWatch', 'mittlere CPU pro Minute'],
    alarms: ['Alarme der Richtlinie', 'AlarmHigh und AlarmLow'],
    policy: ['Richtlinie cpu-50', 'Target Tracking, Ziel 50 %'],
    group: ['Auto Scaling Group', 'Minimum 2, Maximum 4'],
    target: ['Zielgruppe', 'Health Check /healthz'],
    unhealthy: ['Alarm', 'coe-abc-unhealthy'],
    topic: ['Topic von SNS', 'coe-abc-alerts'],
    mail: ['Mail', 'an dich'],
    cpu: 'CPU',
    fires: 'löst aus',
    desired: 'setzt Wunsch',
    launches: 'startet und ersetzt',
    sick: 'meldet krank',
    count: 'zählt kranke Ziele',
    footer: 'Oben passt Target Tracking die Zahl der Instanzen an die Last an, unten meldet ein Alarm kranke Ziele',
  },
  en: {
    title: 'How the group grows, replaces instances and raises an alarm',
    desc:
      'At the top left, the instances of the group deliver their CPU to CloudWatch every minute. From it, the ' +
      'two alarms of the policy, AlarmHigh and AlarmLow, decide. They trigger the policy cpu-50 with target ' +
      'tracking and a target of 50 percent, which sets the desired capacity of the Auto Scaling group. The ' +
      'group in the middle launches instances from the launch template and replaces unhealthy ones, between a ' +
      'minimum of 2 and a maximum of 4. In the middle on the left, the target group asks the instances for ' +
      '/healthz and reports unhealthy instances to the group. At the bottom, the alarm coe-abc-unhealthy counts ' +
      'the unhealthy targets and notifies the SNS topic coe-abc-alerts, which sends you an e-mail. Notice that ' +
      'the group replaces unhealthy instances without the alarm, the alarm only reports that it happened.',
    instances: ['Instances', '2 to 4 with the portal'],
    cloudwatch: ['CloudWatch', 'average CPU per minute'],
    alarms: ['Alarms of the policy', 'AlarmHigh and AlarmLow'],
    policy: ['Policy cpu-50', 'target tracking, target 50 %'],
    group: ['Auto Scaling group', 'minimum 2, maximum 4'],
    target: ['Target group', 'health check /healthz'],
    unhealthy: ['Alarm', 'coe-abc-unhealthy'],
    topic: ['SNS topic', 'coe-abc-alerts'],
    mail: ['E-mail', 'to you'],
    cpu: 'CPU',
    fires: 'triggers',
    desired: 'sets desired',
    launches: 'launches and replaces',
    sick: 'reports unhealthy',
    count: 'counts unhealthy targets',
    footer: 'Target tracking at the top fits the number of instances to the load, and the alarm below reports unhealthy targets',
  },
};

function loops(lang) {
  const t = LOOPS[lang];
  const id = `p4c2-scaling-${lang}`;
  const col = [24, 275, 526];
  const w = 210;
  const row = [24, 150, 276];
  const h = 56;
  const body = [
    tile(col[0], row[0], w, h, t.instances[0], t.instances[1], { icon: 'server', accent: true }),
    tile(col[1], row[0], w, h, t.cloudwatch[0], t.cloudwatch[1], { icon: 'chart' }),
    tile(col[2], row[0], w, h, t.alarms[0], t.alarms[1], { icon: 'bell' }),
    tile(col[2], row[1], w, h, t.policy[0], t.policy[1], { icon: 'cog' }),
    tile(col[1], row[1], w, h, t.group[0], t.group[1], { icon: 'sync', accent: true }),
    tile(col[0], row[1], w, h, t.target[0], t.target[1], { icon: 'network' }),
    tile(col[0], row[2], w, h, t.unhealthy[0], t.unhealthy[1], { icon: 'bell' }),
    tile(col[1], row[2], w, h, t.topic[0], t.topic[1], { icon: 'sync' }),
    tile(col[2], row[2], w, h, t.mail[0], t.mail[1], { icon: 'user' }),
    // The loop of target tracking. The gap is narrow, so the label stands a little higher, clear of
    // the arrowhead below it
    arrow(id, [[col[0] + w, 52], [col[1] - 2, 52]], { accent: true }),
    fitted(col[0] + w + 8, 42, t.cpu, 34),
    arrow(id, [[col[1] + w, 52], [col[2] - 2, 52]], { accent: true }),
    arrow(id, [[col[2] + 105, row[0] + h], [col[2] + 105, row[1] - 2]], { accent: true }),
    fitted(col[2] + 115, 118, t.fires, 90),
    // The gaps between the columns are too narrow for a label, so the policy reaches the group
    // from below, through the space between the rows. The labels stand 8 px above their lines, so
    // descenders such as p and y keep clear of them
    arrow(id, [[col[2] + 60, row[1] + h], [col[2] + 60, 238], [col[1] + 150, 238], [col[1] + 150, row[1] + h + 2]], { accent: true }),
    fitted(col[1] + 158, 230, t.desired, col[2] + 52 - col[1] - 158),
    arrow(id, [[col[1] + 105, row[1]], [col[1] + 105, 112], [col[0] + 150, 112], [col[0] + 150, row[0] + h + 2]], { accent: true }),
    fitted(col[0] + 160, 104, t.launches, 200),
    // The health check, the group replaces what the target group reports
    arrow(id, [[col[0] + 40, row[1]], [col[0] + 40, row[0] + h + 2]], { dashed: true }),
    arrow(id, [[col[0] + 190, row[1] + h], [col[0] + 190, 238], [col[1] + 60, 238], [col[1] + 60, row[1] + h + 2]]),
    fitted(col[0] + 198, 230, t.sick, col[1] + 52 - col[0] - 198),
    // The alarm on unhealthy targets
    arrow(id, [[col[0] + 60, row[1] + h], [col[0] + 60, row[2] - 2]]),
    fitted(col[0] + 70, 262, t.count, 140),
    arrow(id, [[col[0] + w, 304], [col[1] - 2, 304]]),
    arrow(id, [[col[1] + w, 304], [col[2] - 2, 304]]),
    strip(24, 352, 712, 30, t.footer),
  ];
  return figure({ id, width: 760, height: 398, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'p4c1-load-balancer': balancer,
  'p4c2-scaling': loops,
};

for (const lang of ['de', 'en']) {
  const dir = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(dir, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) writeFileSync(join(dir, `${name}.svg`), draw(lang));
}
