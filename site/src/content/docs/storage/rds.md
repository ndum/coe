---
title: RDS
description: PostgreSQL als verwaltete Datenbank auf RDS, die Subnetzgruppe in den privaten Subnetzen, Zugriff nur aus der Gruppe web, Instanzklassen und Speicher des Learner Labs, Backups, Multi-AZ und der Weg zur Datenbank über Session Manager.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«Die Mitglieder und die Mitteilungen liegen in einer Datei auf dem Server des Portals. Ich will eine richtige Datenbank, um deren Updates und Backups sich jemand kümmert. Aus dem Internet soll sie niemand erreichen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, was RDS dir abnimmt und was bei dir bleibt
- Eine Datenbank in den privaten Subnetzen deiner VPC anlegen
- Instanzklasse, Speicher und Backups im Rahmen des Learner Labs wählen
- Multi-AZ als Schutz vor dem Ausfall einer Zone erklären
- Eine private Datenbank über Session Manager erreichen
:::

## Eine verwaltete Datenbank

RDS betreibt eine Datenbank-Engine wie PostgreSQL, MySQL, MariaDB, Oracle oder SQL Server auf einer Instanz, die AWS für dich verwaltet. AWS installiert die Engine, spielt Updates von Betriebssystem und Engine im Wartungsfenster ein, sichert die Datenbank und schaltet mit Multi-AZ bei einem Ausfall auf eine Kopie um. Du erhältst einen Endpunkt aus DNS-Name und Port, aber keine Shell auf dem Server. Bei dir bleiben die Daten, die Benutzer und Rechte in der Datenbank, die Tabellen und Abfragen und die Einstellungen, wie die Abbildung zur [geteilten Verantwortung](../../basics/security/#geteilte-verantwortung) in [Kapitel 1.2](../../basics/security/) zeigt.

## Im Learner Lab

Das Learner Lab erlaubt für RDS nur Instanzklassen der Familie T in den Grössen nano bis medium, Speicher vom Typ gp2 bis 100 GB und nur On-Demand. Enhanced Monitoring braucht eine Rolle, die du im Lab nicht anlegen kannst. In der Konsole schaltest du es deshalb aus, die CLI lässt es von sich aus weg. Für das Portal reicht `db.t4g.micro` mit zwei vCPUs auf einem Graviton-Prozessor und 1 GiB Arbeitsspeicher. Die Klasse kostet pro Stunde, der Speicher pro GB und Monat.

Am Ende einer Sitzung stoppt das Learner Lab die Instanzen von EC2, eine Datenbank aber unter Umständen nicht. Sie läuft dann weiter und kostet weiter. Nach der Abgabe löschst du sie deshalb mit einem letzten Snapshot, wie es Auftrag 3 zeigt. Bleibt der Auftrag über das Ende einer Sitzung hinaus offen, stoppst du sie wie im nächsten Abschnitt.

## Datenbank stoppen und starten

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Verteilst du die Arbeit auf mehrere Sitzungen, stoppst du die Datenbank am Ende jeder Sitzung selbst und startest sie zu Beginn der nächsten wieder. Im Test vom 9.12.2026 dauerte das Stoppen rund viereinhalb Minuten, das Starten rund dreieinhalb. Solange die Datenbank gestoppt ist, meldet das Portal unter `/status` den Zustand `degraded`. Eine gestoppte Datenbank kostet nur noch ihren Speicher. Nach sieben Tagen startet AWS sie von selbst wieder.

```bash
aws rds stop-db-instance --db-instance-identifier coe-abc-db
aws rds start-db-instance --db-instance-identifier coe-abc-db
```

## Die Subnetzgruppe

RDS legt eine Datenbank in die Subnetze einer Subnetzgruppe. Die Gruppe braucht Subnetze in mindestens zwei Zonen, auch wenn die Datenbank nur in einer läuft. Damit niemand die Datenbank aus dem Internet erreicht, enthält die Gruppe nur die privaten Subnetze aus Teil 2. Die ersten zwei Befehle suchen deine VPC und ihre privaten Subnetze über die Namen, die der Assistent in [Kapitel 2.1](../../network/vpc/) vergeben hat.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
PRIVATE=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*private*" \
  --query 'Subnets[].SubnetId' --output text)
aws rds create-db-subnet-group --db-subnet-group-name coe-abc-db \
  --db-subnet-group-description "Private Subnetze von coe-abc-vpc" --subnet-ids $PRIVATE \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=3
```

## Die Datenbank anlegen

Die Konsole bietet unter «Create database» dieselben Einstellungen auf einer langen Seite an. Mit der CLI siehst du jede Wahl in einer Zeile. Der Befehl nutzt die Security Group `db` aus [Kapitel 2.2](../../network/security-groups/), die Port 5432 nur aus der Gruppe `web` zulässt.

```bash
DB_GROUP=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=db \
  --query 'SecurityGroups[0].GroupId' --output text)
aws rds create-db-instance --db-instance-identifier coe-abc-db \
  --engine postgres --db-instance-class db.t4g.micro --allocated-storage 20 --storage-type gp2 \
  --master-username postgres --manage-master-user-password \
  --db-subnet-group-name coe-abc-db --vpc-security-group-ids $DB_GROUP --no-publicly-accessible \
  --no-multi-az --backup-retention-period 7 --storage-encrypted \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=3
aws rds wait db-instance-available --db-instance-identifier coe-abc-db
```

| Einstellung | Bedeutung |
|---|---|
| `--engine postgres` | PostgreSQL in der Version, die RDS vorschlägt, am 9.12.2026 war das 18.3 |
| `--db-instance-class db.t4g.micro` | Die kleinste Klasse, die für das Portal reicht |
| `--allocated-storage 20 --storage-type gp2` | 20 GB auf dem einzigen Speichertyp, den das Lab erlaubt |
| `--manage-master-user-password` | RDS erzeugt das Passwort und legt es in Secrets Manager ab, mehr dazu in [Kapitel 3.3](../secrets/) |
| `--no-publicly-accessible` | Die Datenbank erhält keine öffentliche Adresse |
| `--no-multi-az` | Eine einzige Instanz ohne Ersatz in einer zweiten Zone |
| `--backup-retention-period 7` | Automatische Backups bleiben sieben Tage |
| `--storage-encrypted` | Der Speicher ist mit dem Schlüssel `aws/rds` verschlüsselt |

Den Stand liest du so. Der Endpunkt erscheint, sobald die Datenbank läuft.

```bash
aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].[DBInstanceStatus,Endpoint.Address,PubliclyAccessible,BackupRetentionPeriod]' --output text
```

![Die VPC coe-abc-vpc mit den Zonen us-east-1a links und us-east-1b rechts. Oben kommen Anfragen aus dem Internet über HTTP und vom Laptop über Session Manager zum Portal im öffentlichen Subnetz von us-east-1a, das in der Gruppe web liegt. Darunter liegt im privaten Subnetz derselben Zone die Datenbank coe-abc-db mit PostgreSQL in der Gruppe db, die Port 5432 nur aus der Gruppe web annimmt. Im privaten Subnetz von us-east-1b steht die Kopie, die RDS nur mit Multi-AZ betreibt. Ein Band unten zeigt die Subnetzgruppe coe-abc-db aus den beiden privaten Subnetzen. Achte darauf, dass kein Pfeil aus dem Internet direkt zur Datenbank führt.](../../../assets/figures/de/p3c2-database.svg)

## Backups und Snapshots

Mit eingeschalteten Backups sichert RDS die Datenbank einmal am Tag als Snapshot und hält die Änderungen dazwischen in Logs fest, die es alle fünf Minuten speichert. Innerhalb der Aufbewahrung von 1 bis 35 Tagen kannst du deshalb eine neue Datenbank mit dem Stand eines beliebigen Zeitpunkts anlegen, bis etwa fünf Minuten vor jetzt. Speicher für Backups kostet bis zur Grösse der Datenbank nichts, darüber hinaus pro GB und Monat.

Automatische Backups verschwinden mit der Datenbank. Einen Snapshot, den du selbst anlegst, behält RDS dagegen, bis du ihn löschst. Beim Löschen einer Datenbank legst du deshalb einen letzten Snapshot an. Aus dem Snapshot am Ende von Auftrag 3 stellst du die Datenbank in Teil 4 wieder her.

:::cc
In CC hast du mit RPO und RTO beschrieben, wie viele Daten ein Ausfall kosten darf und wie lange er dauern darf, siehe [RPO und RTO](https://cc.ndum.ch/operations/backup/#rpo-und-rto). Mit den automatischen Backups von RDS liegt das RPO bei wenigen Minuten. Das RTO hängt davon ab, wie schnell du aus einem Backup eine neue Datenbank startest und die Anwendung auf sie umstellst.
:::

## Multi-AZ

Mit Multi-AZ betreibt RDS neben der Datenbank eine Kopie in einer zweiten Zone und schreibt jede Änderung sofort auch dorthin. Fällt die erste Zone aus, übernimmt die Kopie. Der Endpunkt zeigt dann nach ein bis zwei Minuten auf sie. Bis dahin beantwortet die Kopie keine Abfragen. Multi-AZ kostet mehr, weil AWS auch die Kopie verrechnet. Vor einem falschen Befehl schützt es nicht, denn die Kopie führt ihn ebenfalls aus. Dagegen helfen nur Backups. Für das Portal genügt in Teil 3 eine Zone.

## Der Weg zur Datenbank

Die Datenbank hat nur eine private Adresse in einem privaten Subnetz. Ihr DNS-Name löst zwar auch im Internet auf, aber auf diese private Adresse, die nur innerhalb der VPC erreichbar ist. Von der Instanz des Portals aus kommst du an die Datenbank, weil die Instanz in der Gruppe `web` liegt. In einer Shell von Session Manager prüfst du den Port mit der Bash. Ein Client wie `psql` folgt in [Kapitel 3.3](../secrets/).

```bash
HOST=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].Endpoint.Address' --output text)
getent hosts $HOST
timeout 3 bash -c "</dev/tcp/$HOST/5432" && echo "Port 5432 erreichbar"
```

Vom Laptop aus führt eine Port-Weiterleitung von Session Manager über die Instanz zur Datenbank. Der Befehl hält sein Terminal besetzt, solange die Weiterleitung steht. In einem zweiten Terminal erreicht ein Programm auf deinem Laptop die Datenbank dann unter `localhost:5432`. Ist der Port bei dir schon belegt, etwa durch ein lokales PostgreSQL, wählst du bei `localPortNumber` einen anderen.

```bash
HOST=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].Endpoint.Address' --output text)
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters host=$HOST,portNumber=5432,localPortNumber=5432
```

Ohne Datenbank-Client prüfst du die Weiterleitung mit Python. Die acht Bytes fragen PostgreSQL, ob es TLS anbietet. PostgreSQL antwortet darauf mit dem Buchstaben `S`.

```bash
python3 -c "import socket; s = socket.create_connection(('localhost', 5432), timeout=5); s.sendall(bytes([0, 0, 0, 8, 4, 210, 22, 47])); print(s.recv(1))"
```

Ein Client auf dem Laptop prüft über die Weiterleitung nur, ob das Zertifikat der Datenbank von RDS stammt (`sslmode=verify-ca`). Den Namen kann er nicht prüfen, weil `localhost` nicht im Zertifikat steht.

::::exercise[Datenbank anlegen]
Lege die Subnetzgruppe und die Datenbank an. Wie lange braucht RDS, bis die Datenbank läuft? Lies danach Status, Endpunkt, öffentliche Erreichbarkeit und Aufbewahrung der Backups. Wofür zahlst du, wenn du die Datenbank am Ende einer Sitzung vergisst und sie eine Woche läuft?

:::solution
Im Test vom 9.12.2026 lief die Datenbank nach gut zehn Minuten. Die CLI meldet `available`, einen Endpunkt der Form `coe-abc-db.` mit einer Kennung und `.us-east-1.rds.amazonaws.com`, `False` für die öffentliche Erreichbarkeit und `7` für die Backups. Eine Woche hat 168 Stunden, du zahlst also 168 Stunden der Instanz. Den Speicher der Woche zahlst du auch, wenn die Datenbank gestoppt ist.

:::
::::

::::exercise[Weg zur Datenbank (Vertiefung)]
Prüfe Port 5432 der Datenbank in einer Shell auf der Instanz des Portals und danach in CloudShell. Was liefert `getent hosts` an beiden Orten? Öffne dann die Port-Weiterleitung von deinem Laptop aus und prüfe sie mit Python. Warum erreichst du die Datenbank von der Instanz und durch die Weiterleitung, aus CloudShell aber nicht?

:::solution
An beiden Orten löst der Name auf dieselbe private Adresse auf, die in 10.0.128.0/20 oder 10.0.144.0/20 liegt. Auf der Instanz meldet die Bash `Port 5432 erreichbar`, in CloudShell bleibt die Meldung aus, weil keine Verbindung zustande kommt. CloudShell läuft ausserhalb deiner VPC und hat keinen Weg zu ihren privaten Adressen. Die Instanz liegt in der VPC und in der Gruppe `web`, die die Gruppe `db` auf Port 5432 zulässt. Die Weiterleitung nutzt genau diesen Weg. Session Manager bringt die Verbindung zur Instanz, von dort geht sie wie aus dem Portal zur Datenbank. Python gibt deshalb `b'S'` aus.
:::
::::
