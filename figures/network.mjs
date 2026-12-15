/**
 * Figures of part 2, network and compute. Writes one SVG per language into site/src/assets/figures/<lang>/.
 *
 *   node figures/network.mjs
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

import { arrow, band, figure, label, line, measure, meta, note, SIZE, tile } from './diagram.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

/** Stops the script when a free text is wider than the room it has */
function fitted(x, y, text, width, anchor = 'start', { code = false } = {}) {
  const needed = measure(text, SIZE.sub, { mono: code });
  if (needed > width) {
    throw new Error(`"${text}" needs about ${Math.ceil(needed)} px but has only ${Math.floor(width)} px. Move or shorten it.`);
  }
  return note(x, y, text, anchor, { code });
}

// Chapter 2.1, the VPC of the portal over two zones

const VPC = {
  de: {
    title: 'Die VPC des Portals über zwei Zonen',
    desc:
      'Die VPC coe-abc-vpc mit dem Bereich 10.0.0.0/16 in der Region us-east-1. Links liegt die Zone us-east-1a, ' +
      'rechts us-east-1b, in jeder Zone oben ein öffentliches und unten ein privates Subnetz. Oben verbindet das ' +
      'Internet Gateway die öffentlichen Subnetze mit dem Internet, ihre Routentabelle schickt dafür 0.0.0.0/0 zum ' +
      'Gateway. Die privaten Subnetze haben nur die Route local. Im öffentlichen Subnetz von us-east-1a läuft das ' +
      'Portal, in den privaten Subnetzen ist Platz für die Datenbank ab Teil 3. Gestrichelt ist der Weg vom ' +
      'privaten Subnetz zum NAT-Gateway, das es nur während der Übung in Kapitel 2.4 gibt. Achte darauf, dass ' +
      'allein die Routen ein Subnetz öffentlich oder privat machen.',
    internet: 'Internet',
    igw: ['Internet Gateway', 'kostet nichts'],
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc, 10.0.0.0/16 in us-east-1',
    zone: 'Availability Zone',
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Öffentliches Subnetz',
    privateLabel: 'Privates Subnetz',
    public: ['public1, 10.0.0.0/20', 'public2, 10.0.16.0/20'],
    private: ['private1, 10.0.128.0/20', 'private2, 10.0.144.0/20'],
    routePublic: 'Routen local und 0.0.0.0/0 zum Gateway',
    routePrivate: 'nur die Route local',
    portal: ['Portal', 'EC2 t3.micro'],
    spare: ['frei', 'zweite Zone ab Teil 4'],
    nat: ['NAT-Gateway', 'nur in Übung 2.4'],
    db: ['Datenbank', 'ab Teil 3'],
    dbSpare: ['Datenbank', 'zweite Zone'],
  },
  en: {
    title: 'The VPC of the portal across two zones',
    desc:
      'The VPC coe-abc-vpc with the range 10.0.0.0/16 in the region us-east-1. The zone us-east-1a is on the left, ' +
      'us-east-1b on the right, each with a public subnet at the top and a private subnet below. At the top the ' +
      'internet gateway connects the public subnets to the internet, because their route table sends 0.0.0.0/0 to ' +
      'the gateway. The private subnets have only the route local. The portal runs in the public subnet of ' +
      'us-east-1a, and the private subnets leave room for the database from part 3. The dashed arrow leads from ' +
      'the private subnet to a NAT gateway that exists only during the exercise in chapter 2.4. Notice that the ' +
      'routes alone make a subnet public or private.',
    internet: 'Internet',
    igw: ['Internet gateway', 'free of charge'],
    vpc: 'VPC',
    vpcMeta: 'coe-abc-vpc, 10.0.0.0/16 in us-east-1',
    zone: 'Availability zone',
    zones: ['us-east-1a', 'us-east-1b'],
    publicLabel: 'Public subnet',
    privateLabel: 'Private subnet',
    public: ['public1, 10.0.0.0/20', 'public2, 10.0.16.0/20'],
    private: ['private1, 10.0.128.0/20', 'private2, 10.0.144.0/20'],
    routePublic: 'routes local and 0.0.0.0/0 to the gateway',
    routePrivate: 'only the route local',
    portal: ['Portal', 'EC2 t3.micro'],
    spare: ['free', 'second zone from part 4'],
    nat: ['NAT gateway', 'exercise 2.4 only'],
    db: ['Database', 'from part 3'],
    dbSpare: ['Database', 'second zone'],
  },
};

function vpc(lang) {
  const t = VPC[lang];
  const id = `p2c1-vpc-${lang}`;
  const zoneX = [40, 392];
  const zoneW = 328;
  const body = [
    tile(280, 16, 200, 44, t.internet, '', { icon: 'globe' }),
    arrow(id, [[380, 60], [380, 92]], { accent: true }),
    tile(270, 94, 220, 52, t.igw[0], t.igw[1], { accent: true }),
    // The VPC ends 12 px below its zones, as each zone ends below its subnets
    band(16, 170, 728, 414, 2),
    label(32, 194, t.vpc, 'start', { tone: 'blue' }),
    meta(32, 212, t.vpcMeta),
  ];
  zoneX.forEach((x, i) => {
    body.push(band(x, 226, zoneW, 346, 1), label(x + 14, 248, t.zone), meta(x + 14, 264, t.zones[i]));
    // Public subnet with its route to the internet gateway
    body.push(band(x + 12, 276, zoneW - 24, 136, 4), label(x + 26, 296, t.publicLabel), meta(x + 26, 312, t.public[i]));
    body.push(fitted(x + 26, 328, t.routePublic, zoneW - 52));
    // Private subnet without such a route
    body.push(band(x + 12, 424, zoneW - 24, 136, 3), label(x + 26, 444, t.privateLabel, 'start', { tone: 'violet' }), meta(x + 26, 460, t.private[i]));
    body.push(fitted(x + 26, 476, t.routePrivate, zoneW - 52));
  });
  // The gateway serves the public subnets of both zones. The lines come down right of the names of
  // the VPC and of the zones, so the left one stands further into its zone than the right one
  body.push(line([[380, 146], [380, 160], [zoneX[0] + 210, 160], [zoneX[0] + 210, 274]], { accent: true }));
  body.push(line([[380, 160], [zoneX[1] + 164, 160], [zoneX[1] + 164, 274]], { accent: true }));
  body.push(
    tile(zoneX[0] + 26, 340, 140, 58, t.portal[0], t.portal[1], { icon: 'server', accent: true }),
    tile(zoneX[0] + 178, 340, 124, 58, t.nat[0], t.nat[1]),
    tile(zoneX[1] + 26, 340, 276, 58, t.spare[0], t.spare[1]),
    tile(zoneX[0] + 26, 488, 276, 58, t.db[0], t.db[1], { icon: 'database', tone: 'violet' }),
    tile(zoneX[1] + 26, 488, 276, 58, t.dbSpare[0], t.dbSpare[1], { icon: 'database', tone: 'violet' }),
  );
  // The NAT gateway exists only for a short exercise, the route of the private subnet to it is dashed
  body.push(arrow(id, [[zoneX[0] + 240, 424], [zoneX[0] + 240, 400]], { dashed: true }));
  return figure({ id, width: 760, height: 600, title: t.title, desc: t.desc, body });
}

// Chapter 2.2, the groups web and db

const GROUPS = {
  de: {
    title: 'Die Security Groups web und db',
    desc:
      'Zwei Security Groups in der VPC. Links steht das Internet, aus dem Anfragen an Port 80 durch die Gruppe web ' +
      'zur Instanz mit dem Portal gehen. Rechts steht die Gruppe db, die Verbindungen an Port 5432 nur von ' +
      'Mitgliedern der Gruppe web annimmt. Eine Anfrage aus dem Internet an Port 5432 und eine Anfrage an Port 22 ' +
      'enden an den Gruppen. Achte darauf, dass die Regel von db keine Adresse nennt, sondern die Gruppe web.',
    internet: 'Internet',
    group: 'Security Group',
    webRule: 'web, erlaubt TCP 80 aus 0.0.0.0/0',
    dbRule: 'db, erlaubt TCP 5432 aus web',
    portal: ['Portal', 'EC2 t3.micro'],
    database: ['Datenbank', 'PostgreSQL ab Teil 3'],
    http: 'HTTP 80',
    pg: '5432',
    ssh: 'SSH 22, keine Regel',
    direct: '5432 aus dem Internet, keine Regel',
  },
  en: {
    title: 'The security groups web and db',
    desc:
      'Two security groups in the VPC. On the left is the internet, from where requests to port 80 pass the group ' +
      'web to the instance with the portal. On the right is the group db, which accepts connections to port 5432 ' +
      'only from members of the group web. A request from the internet to port 5432 and a request to port 22 end ' +
      'at the groups. Notice that the rule of db names no address but the group web.',
    internet: 'Internet',
    group: 'Security group',
    webRule: 'web, allows TCP 80 from 0.0.0.0/0',
    dbRule: 'db, allows TCP 5432 from web',
    portal: ['Portal', 'EC2 t3.micro'],
    database: ['Database', 'PostgreSQL from part 3'],
    http: 'HTTP 80',
    pg: '5432',
    ssh: 'SSH 22, no rule',
    direct: '5432 from the internet, no rule',
  },
};

function groups(lang) {
  const t = GROUPS[lang];
  const id = `p2c2-groups-${lang}`;
  const body = [
    tile(16, 74, 150, 52, t.internet, '', { icon: 'globe' }),
    band(232, 24, 236, 184, 4),
    label(248, 48, t.group),
    fitted(248, 66, t.webRule, 210),
    tile(260, 92, 180, 60, t.portal[0], t.portal[1], { icon: 'server', accent: true }),
    band(520, 24, 224, 184, 3),
    label(536, 48, t.group, 'start', { tone: 'violet' }),
    fitted(536, 66, t.dbRule, 200),
    tile(536, 92, 192, 60, t.database[0], t.database[1], { icon: 'database', tone: 'violet' }),
    // Allowed connections, the label stands in the gap before the border of the group
    arrow(id, [[166, 100], [258, 100]], { accent: true }),
    fitted(199, 92, t.http, 58, 'middle'),
    arrow(id, [[440, 122], [534, 122]], { accent: true }),
    fitted(487, 114, t.pg, 40, 'middle'),
    // Refused connections end at the border of the group
    line([[166, 116], [200, 116], [200, 176], [230, 176]], { dashed: true }),
    fitted(240, 196, t.ssh, 220),
    line([[90, 126], [90, 240], [518, 240], [518, 196]], { dashed: true }),
    fitted(304, 258, t.direct, 300, 'middle'),
  ];
  return figure({ id, width: 760, height: 276, title: t.title, desc: t.desc, body });
}

// Chapter 2.4, the paths of Session Manager

const SSM = {
  de: {
    title: 'Der Weg einer Sitzung von Session Manager',
    desc:
      'Der Weg einer Sitzung von Session Manager. Links öffnest du eine Sitzung auf dem Laptop mit der AWS CLI und ' +
      'dem Plugin von Session Manager oder im Browser in der Konsole. Beide erreichen die Endpunkte von Systems ' +
      'Manager in der Region. Rechts in der VPC baut der SSM Agent auf der Instanz eine ausgehende Verbindung über ' +
      'HTTPS zu denselben Endpunkten auf. Er hat drei mögliche Wege dorthin, über seine öffentliche Adresse und das ' +
      'Internet Gateway, aus einem privaten Subnetz über ein NAT-Gateway oder über Interface-Endpunkte in der VPC. ' +
      'Achte darauf, dass jeder Pfeil eines Agenten aus der VPC hinaus zeigt und die Instanz keinen eingehenden ' +
      'Port braucht.',
    laptop: ['Laptop', 'AWS CLI mit Plugin'],
    console: ['Konsole', 'Connect im Browser'],
    region: 'Region',
    ssm: ['Systems Manager', 'ssm, ssmmessages'],
    vpc: 'VPC',
    igw: 'Internet Gateway',
    public: 'öffentliches Subnetz',
    private: 'privates Subnetz',
    portal: ['Portal', 'SSM Agent'],
    nat: ['NAT-Gateway', 'kostet pro Stunde'],
    inner: ['Private Instanz', 'SSM Agent'],
    endpoints: ['Interface-Endpunkte', 'kosten pro Stunde'],
    https: 'HTTPS 443, ausgehend',
  },
  en: {
    title: 'The path of a Session Manager session',
    desc:
      'The path of a Session Manager session. On the left you open a session on your laptop with the AWS CLI and ' +
      'the Session Manager plugin, or in the console in your browser. Both reach the Systems Manager endpoints of ' +
      'the region. On the right, inside the VPC, the SSM Agent on the instance opens an outbound HTTPS connection ' +
      'to the same endpoints. It can take three paths there, through its public address and the internet ' +
      'gateway, from a private subnet through a NAT gateway, or through interface endpoints in the VPC. Notice ' +
      'that every arrow of an agent points out of the VPC and that the instance needs no inbound port.',
    laptop: ['Laptop', 'AWS CLI with plugin'],
    console: ['Console', 'Connect in the browser'],
    region: 'Region',
    ssm: ['Systems Manager', 'ssm, ssmmessages'],
    vpc: 'VPC',
    igw: 'Internet gateway',
    public: 'public subnet',
    private: 'private subnet',
    portal: ['Portal', 'SSM Agent'],
    nat: ['NAT gateway', 'costs by the hour'],
    inner: ['Private instance', 'SSM Agent'],
    endpoints: ['Interface endpoints', 'cost by the hour'],
    https: 'HTTPS 443, outbound',
  },
};

function sessionManager(lang) {
  const t = SSM[lang];
  const id = `p2c4-session-manager-${lang}`;
  const body = [
    tile(16, 40, 176, 56, t.laptop[0], t.laptop[1], { icon: 'client' }),
    tile(16, 120, 176, 56, t.console[0], t.console[1], { icon: 'client' }),
    band(224, 16, 520, 120, 1),
    label(240, 40, t.region),
    meta(240, 56, 'us-east-1'),
    tile(368, 56, 232, 60, t.ssm[0], t.ssm[1], { icon: 'cog', accent: true }),
    arrow(id, [[192, 72], [366, 72]], { accent: true }),
    arrow(id, [[192, 148], [280, 148], [280, 104], [366, 104]], { accent: true }),
    band(224, 168, 520, 336, 2),
    label(240, 192, t.vpc, 'start', { tone: 'blue' }),
    meta(276, 192, 'coe-abc-vpc'),
    tile(408, 156, 164, 32, t.igw),
    band(240, 208, 488, 96, 4),
    label(256, 228, t.public),
    tile(256, 236, 172, 56, t.portal[0], t.portal[1], { icon: 'server', accent: true }),
    tile(452, 236, 172, 56, t.nat[0], t.nat[1]),
    band(240, 320, 488, 168, 3),
    label(256, 340, t.private, 'start', { tone: 'violet' }),
    tile(256, 352, 172, 56, t.inner[0], t.inner[1], { icon: 'server', tone: 'violet' }),
    tile(256, 420, 196, 56, t.endpoints[0], t.endpoints[1], { icon: 'network' }),
    // Every path starts at an agent and leads out to the endpoints. The portal leaves on its right
    // side, so its path passes the name of the subnet instead of crossing it
    arrow(id, [[428, 264], [440, 264], [440, 190]], { accent: true }),
    arrow(id, [[428, 380], [538, 380], [538, 294]]),
    arrow(id, [[538, 236], [538, 190]]),
    arrow(id, [[490, 156], [490, 118]], { accent: true }),
    fitted(500, 150, t.https, 196),
    arrow(id, [[342, 408], [342, 418]], { dashed: true }),
    arrow(id, [[452, 448], [700, 448], [700, 100], [602, 100]], { dashed: true }),
  ];
  return figure({ id, width: 760, height: 520, title: t.title, desc: t.desc, body });
}

const FIGURES = {
  'p2c1-vpc': vpc,
  'p2c2-groups': groups,
  'p2c4-session-manager': sessionManager,
};

for (const lang of ['de', 'en']) {
  const dir = join(ROOT, 'site', 'src', 'assets', 'figures', lang);
  mkdirSync(dir, { recursive: true });
  for (const [name, draw] of Object.entries(FIGURES)) writeFileSync(join(dir, `${name}.svg`), draw(lang));
}
