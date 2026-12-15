---
title: Load Balancer
description: Die Datenbank aus dem Snapshot von Teil 3, Application und Network Load Balancer, Listener, Zielgruppen und Health Checks, eine Startvorlage mit den Einstellungen des Portals und die Kosten eines Load Balancers.
sidebar:
  order: 1
---

:::message[Simone Wyss]
«Die Generalversammlung findet dieses Jahr online statt. An einem Abend stimmen alle Mitglieder gleichzeitig im Portal ab. Fällt dann unser einziger Server aus, ist die Versammlung vorbei. Ich möchte, dass das Portal so einen Abend übersteht.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine Datenbank aus einem Snapshot wiederherstellen und ihr Passwort wieder RDS übergeben
- Application und Network Load Balancer unterscheiden
- Listener, Zielgruppe und Health Check eines Application Load Balancers einrichten
- Gleiche Instanzen aus einer Startvorlage starten
- Die Kosten eines Load Balancers abschätzen
:::

## Die Datenbank zurückholen

Nach Auftrag 3 hast du die Datenbank gelöscht und einen letzten Snapshot `coe-abc-db-final` behalten. Aus ihm entsteht sie jetzt neu, mit den Mitgliedern und Mitteilungen aus Teil 3. Starte die Wiederherstellung als Erstes, denn sie dauert am längsten. In den Tests lief die Datenbank nach sieben bis gut acht Minuten.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
DB_GROUP=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=db \
  --query 'SecurityGroups[0].GroupId' --output text)
aws rds restore-db-instance-from-db-snapshot --db-instance-identifier coe-abc-db \
  --db-snapshot-identifier coe-abc-db-final --db-instance-class db.t4g.micro --storage-type gp2 \
  --no-multi-az --db-subnet-group-name coe-abc-db --vpc-security-group-ids $DB_GROUP --no-publicly-accessible \
  --backup-retention-period 7 --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query DBInstance.DBInstanceStatus --output text
```

Ohne `--storage-type` wählt RDS beim Wiederherstellen gp3, das Learner Lab erlaubt aber nur gp2. Ohne Subnetzgruppe und Security Group landete die Datenbank in der Standard-VPC und in deren Gruppe `default`. Die Tags gibst du neu an. Der letzte Snapshot trägt keine, ohne `--tags` bliebe die neue Datenbank also ohne Tags.

Der Snapshot enthält auch das Passwort des Benutzers `postgres`, so wie es beim Löschen war. Sein Geheimnis hat RDS aber mit der alten Datenbank gelöscht. Beim Wiederherstellen kann RDS ein neues Geheimnis nur für Oracle anlegen, für PostgreSQL holst du das mit einer Änderung nach, sobald die Datenbank läuft. RDS setzt dabei ein neues Passwort und legt es in einem neuen Geheimnis ab:

```bash
aws rds wait db-instance-available --db-instance-identifier coe-abc-db
aws rds modify-db-instance --db-instance-identifier coe-abc-db --manage-master-user-password --apply-immediately \
  --query DBInstance.DBInstanceStatus --output text
aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].[DBInstanceStatus, Endpoint.Address, MasterUserSecret.SecretStatus]' --output text
```

Im Test stand das neue Geheimnis nach gut einer Minute bereit. Sein Name beginnt wieder mit `rds!db-`, die Kennung danach ist neu. Das Portal braucht deshalb einen neuen Wert für `PORTAL_DB_SECRET`, `PORTAL_DB_HOST` bleibt gleich, weil der Endpunkt aus dem Namen der Datenbank entsteht.

## Lastverteilung bei AWS

Ein Load Balancer nimmt alle Anfragen unter einem Namen an und verteilt sie auf mehrere Ziele. Antwortet ein Ziel nicht mehr, schickt er ihm keine Anfragen mehr. Elastic Load Balancing bietet drei Typen an:

| Typ | Arbeitet mit | Passt für |
|---|---|---|
| Application Load Balancer (ALB) | HTTP und HTTPS | Webanwendungen, Regeln nach Pfad oder Hostname, Ziele sind Instanzen, IP-Adressen oder Lambda-Funktionen |
| Network Load Balancer (NLB) | TCP, UDP und TLS | andere Protokolle als HTTP, sehr viele Verbindungen, eine feste IP-Adresse pro Zone |
| Gateway Load Balancer | IP-Pakete | Firewalls und andere Geräte, durch die der ganze Verkehr fliessen soll |

Der Classic Load Balancer ist die ältere Generation, AWS empfiehlt für neue Anwendungen ALB oder NLB. Das Portal spricht HTTP, also nimmst du einen ALB. Er läuft in mindestens zwei Zonen, in jeder mit einem eigenen Knoten. Sein DNS-Name löst auf die Adressen dieser Knoten auf. Jeder Knoten verteilt auf die Ziele aller Zonen, beim ALB ist diese Verteilung über Zonen hinweg immer eingeschaltet.

## Listener, Zielgruppe und Health Check

Der Listener wartet auf einem Port und Protokoll, hier HTTP auf Port 80. Seine Regeln entscheiden, wohin eine Anfrage geht. Die Standardregel leitet alles an eine Zielgruppe weiter. Die Zielgruppe kennt die Ziele, also die Instanzen mit dem Portal. Sie prüft regelmässig, ob die Ziele antworten.

![Oben rufen die Mitglieder das Portal über HTTP auf Port 80 auf. In der VPC coe-abc-vpc nimmt der Application Load Balancer coe-abc-alb in der Gruppe alb die Anfragen an, sein Listener leitet sie an die Zielgruppe coe-abc-portal weiter. Darunter liegen die Zonen us-east-1a links und us-east-1b rechts. In jedem öffentlichen Subnetz läuft eine Instanz mit dem Portal in der Gruppe web, die Port 80 nur aus der Gruppe alb annimmt. Der Load Balancer fragt bei beiden /healthz ab. Beide Instanzen verbinden sich mit der Datenbank coe-abc-db im privaten Subnetz von us-east-1a, die aus dem Snapshot von Teil 3 entstand. Das private Subnetz von us-east-1b bleibt frei, eine Kopie gäbe es nur mit Multi-AZ. Ein Band unten nennt die Auto Scaling Group coe-abc-portal, die zwei bis vier Instanzen in beiden öffentlichen Subnetzen startet. Achte darauf, dass jede Instanz in beiden Zonen dieselbe Datenbank nutzt.](../../../assets/figures/de/p4c1-load-balancer.svg)

Die Prüfung heisst Health Check. Ohne Angaben fragt der ALB alle 30 Sekunden mit HTTP nach `/`, wartet fünf Sekunden auf eine Antwort, erklärt ein Ziel nach fünf guten Antworten für gesund und nach zwei schlechten für krank. Gut ist nur der Code 200. Für den Kurs fragst du alle zehn Sekunden nach `/healthz` und brauchst zwei gleiche Antworten in Folge. Eine neue Instanz bekommt so nach rund 20 Sekunden Anfragen, eine ausgefallene verliert sie ebenso schnell.

`/healthz` meldet nur, ob das Portal läuft. `/status` prüft dazu Datenbank, Bucket und Tabelle. Fragte der Health Check `/status`, wären bei einem Ausfall der Datenbank alle Instanzen auf einmal krank, obwohl jede von ihnen in Ordnung ist. Ein Health Check prüft deshalb nur, was ein Ersatz der Instanz beheben kann. Sind trotzdem alle Ziele krank, verteilt der ALB die Anfragen wieder auf alle, weil das besser ist als gar keine Antwort.

Ein Ziel durchläuft diese Zustände:

| Zustand | Bedeutung |
|---|---|
| `initial` | neu angemeldet, die ersten Health Checks laufen |
| `healthy` | bekommt Anfragen |
| `unhealthy` | hat die Health Checks nicht bestanden und bekommt keine Anfragen |
| `draining` | wird abgemeldet und beantwortet nur noch laufende Anfragen |
| `unused` | gehört zu keiner Zone des Load Balancers oder ist gestoppt |

Beim Abmelden wartet der ALB, bis laufende Anfragen fertig sind, ohne Angabe bis zu 300 Sekunden. Die Seiten des Portals antworten in Millisekunden, 30 Sekunden reichen.

:::cc
In CC hat Traefik die Anfragen an die Pods des Webshops verteilt. Kubernetes hat mit seinen Proben `/healthz` abgefragt, siehe [Der Webshop](https://cc.ndum.ch/platform/gitops/#der-webshop). Der Listener des ALB übernimmt die Rolle von Traefik, sein Health Check die der Readiness-Probe. Wer kranke Instanzen ersetzt, regelst du in [Kapitel 4.2](../auto-scaling/).
:::

## Die Gruppen für Load Balancer und Instanzen

Der Load Balancer bekommt eine eigene Security Group `alb`, die Port 80 aus dem Internet annimmt. Die Gruppe `web` der Instanzen lässt Port 80 danach nur noch aus der Gruppe `alb` zu. Das Portal ist dann nur noch über den Load Balancer erreichbar, wo seine Health Checks und Metriken entstehen.

```bash
ALB_GROUP=$(aws ec2 create-security-group --vpc-id $VPC --group-name alb --description "Load balancer over HTTP" \
  --tag-specifications 'ResourceType=security-group,Tags=[{Key=Name,Value=coe-abc-alb},{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=4}]' \
  --query GroupId --output text)
WEB=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=web \
  --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 authorize-security-group-ingress --group-id $ALB_GROUP --protocol tcp --port 80 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $WEB --protocol tcp --port 80 --source-group $ALB_GROUP
aws ec2 revoke-security-group-ingress --group-id $WEB --protocol tcp --port 80 --cidr 0.0.0.0/0
```

## Den Load Balancer anlegen

Zielgruppe, Load Balancer und Listener entstehen mit drei Befehlen. Der Load Balancer liegt in den beiden öffentlichen Subnetzen.

```bash
PUBLIC=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*public*" \
  --query 'Subnets[].SubnetId' --output text)
TG=$(aws elbv2 create-target-group --name coe-abc-portal --protocol HTTP --port 80 --vpc-id $VPC \
  --health-check-path /healthz --health-check-interval-seconds 10 --healthy-threshold-count 2 \
  --unhealthy-threshold-count 2 --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 modify-target-group-attributes --target-group-arn $TG \
  --attributes Key=deregistration_delay.timeout_seconds,Value=30
ALB=$(aws elbv2 create-load-balancer --name coe-abc-alb --subnets $PUBLIC --security-groups $ALB_GROUP \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 create-listener --load-balancer-arn $ALB --protocol HTTP --port 80 \
  --default-actions Type=forward,TargetGroupArn=$TG
aws elbv2 wait load-balancer-available --load-balancer-arns $ALB
DNS=$(aws elbv2 describe-load-balancers --load-balancer-arns $ALB --query 'LoadBalancers[0].DNSName' --output text)
echo $DNS
```

Im Test war der Load Balancer nach rund zwei Minuten bereit. Noch hat die Zielgruppe keine Ziele, `curl http://$DNS/` bekommt deshalb den Code 503.

## Die Startvorlage

Eine Startvorlage (launch template) hält fest, wie eine Instanz startet, also Image, Typ, Instanzprofil, Netzwerk, Tags und User Data. Jede Instanz aus der Vorlage startet gleich. Ändert sich etwas, legst du eine neue Version an, die alten bleiben erhalten. Die Gruppe in [Kapitel 4.2](../auto-scaling/) startet ihre Instanzen aus dieser Vorlage.

Das Skript des Portals hat oben einen Block mit Einstellungen, die in Teil 2 leer blieben. Für die Vorlage füllst du sie mit den Werten aus Teil 3. Lege dafür in deinem Abgabe-Repo den Ordner `part4` an, die Befehle von Teil 4 laufen darin:

```bash
mkdir -p ~/coe-abc/part4 && cd ~/coe-abc/part4
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
DB_HOST=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].Endpoint.Address' --output text)
SECRET=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
sed -e "s|^PORTAL_DB_HOST=.*|PORTAL_DB_HOST=\"$DB_HOST\"|" \
    -e "s|^PORTAL_DB_SECRET=.*|PORTAL_DB_SECRET=\"$SECRET\"|" \
    -e "s|^PORTAL_BUCKET=.*|PORTAL_BUCKET=\"coe-abc-files-$ACCOUNT\"|" \
    -e "s|^PORTAL_EVENTS_TABLE=.*|PORTAL_EVENTS_TABLE=\"coe-abc-events\"|" \
    ~/coe/apps/portal/deploy/user-data.sh > user-data.sh
grep '^PORTAL_' user-data.sh
```

`grep` zeigt die gefüllten Zeilen. Steht irgendwo `None`, lief ein Befehl davor zu früh, etwa bevor das neue Geheimnis bereitstand. Die Vorlage selbst beschreibt eine Datei im JSON-Format. Die Shell setzt beim Schreiben die Kennung der Gruppe `web` ein und die User Data in Base64, wie EC2 sie verlangt:

```bash
cat > template.json <<EOF
{
  "ImageId": "resolve:ssm:/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64",
  "InstanceType": "t3.micro",
  "IamInstanceProfile": {"Name": "LabInstanceProfile"},
  "NetworkInterfaces": [{"DeviceIndex": 0, "AssociatePublicIpAddress": true, "Groups": ["$WEB"]}],
  "MetadataOptions": {"HttpTokens": "required"},
  "Monitoring": {"Enabled": true},
  "TagSpecifications": [
    {"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": "coe-abc-portal"},
      {"Key": "course", "Value": "coe"}, {"Key": "owner", "Value": "abc"}, {"Key": "part", "Value": "4"}]},
    {"ResourceType": "volume", "Tags": [{"Key": "course", "Value": "coe"}, {"Key": "owner", "Value": "abc"},
      {"Key": "part", "Value": "4"}]}
  ],
  "UserData": "$(base64 < user-data.sh | tr -d '\n')"
}
EOF
aws ec2 create-launch-template --launch-template-name coe-abc-portal --launch-template-data file://template.json \
  --tag-specifications 'ResourceType=launch-template,Tags=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=4}]'
```

Statt einer festen Kennung des Images nennt die Vorlage einen Parameter von Systems Manager, den AWS mit jedem neuen Image von Amazon Linux 2023 nachführt. Jede neue Instanz startet so mit dem aktuellen Image. Die Instanzen brauchen eine öffentliche Adresse, damit sie ohne NAT-Gateway Python und das Portal herunterladen können. `Monitoring` schaltet die detaillierte Überwachung ein, mit der EC2 jede Minute Messwerte liefert statt alle fünf Minuten. Die Gruppe in [Kapitel 4.2](../auto-scaling/) reagiert dadurch schneller auf Last.

## Zwei Instanzen hinter dem Load Balancer

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Zum Ausprobieren startest du je eine Instanz aus der Vorlage in den beiden öffentlichen Subnetzen und meldest sie bei der Zielgruppe an. In [Kapitel 4.2](../auto-scaling/) übernimmt das die Gruppe.

```bash
IDS=""
for SUBNET in $PUBLIC; do
  IDS="$IDS $(aws ec2 run-instances --launch-template LaunchTemplateName=coe-abc-portal \
    --network-interfaces "DeviceIndex=0,SubnetId=$SUBNET,AssociatePublicIpAddress=true,Groups=$WEB" \
    --query 'Instances[0].InstanceId' --output text)"
done
aws ec2 wait instance-running --instance-ids $IDS
aws elbv2 register-targets --target-group-arn $TG --targets $(for ID in $IDS; do echo Id=$ID; done)
aws elbv2 describe-target-health --target-group-arn $TG \
  --query 'TargetHealthDescriptions[].[Target.Id, TargetHealth.State, TargetHealth.Reason]' --output table
```

`run-instances` nimmt die Netzwerkschnittstelle mit Subnetz neu an, weil die Vorlage kein Subnetz festlegt. Die Ziele stehen zuerst auf `initial` und werden gesund, sobald das Skript das Portal gestartet hat. Welche Instanz eine Anfrage beantwortet, zeigt der Header `X-Portal-Instance`:

```bash
for i in 1 2 3 4 5 6; do curl -sI http://$DNS/healthz | grep -i x-portal-instance; done
```

## Kosten

Ein ALB kostet für jede Stunde, die er läuft. Zusätzlich verrechnet AWS pro Stunde jede genutzte Load Balancer Capacity Unit (LCU), in der neue Verbindungen, aktive Verbindungen, Datenmenge und Regeln zusammenfliessen. Für die Lasttests des Kurses reicht weniger als eine LCU. Dazu kommen die öffentlichen IPv4-Adressen seiner beiden Knoten, die ebenfalls pro Stunde kosten. Ein ALB kostet so auch ohne eine einzige Anfrage. Das Learner Lab stoppt ihn am Ende einer Sitzung nicht. [Kapitel 4.2](../auto-scaling/) zeigt, wie du ihn am Ende jeder Sitzung löschst und zu Beginn der nächsten neu anlegst.

::::exercise[Datenbank aus dem Snapshot]
Stelle die Datenbank aus dem Snapshot wieder her und übergib ihr Passwort wieder RDS. Vergleiche den Namen des neuen Geheimnisses mit dem aus Teil 3 in deinen Notizen oder deinem Bericht. Warum muss die Startvorlage den neuen Namen kennen, den alten Endpunkt aber nicht neu lernen?

:::solution
Die Datenbank läuft nach sieben bis gut acht Minuten, das Geheimnis steht gut eine Minute später bereit. Sein Name beginnt mit `rds!db-`, die Kennung danach unterscheidet sich von der aus Teil 3, weil RDS das Geheimnis neu angelegt hat. Das alte Geheimnis hat RDS mit der alten Datenbank gelöscht, ein Portal mit dem alten Namen fände kein Passwort. Der Endpunkt bleibt gleich, weil er aus dem Namen `coe-abc-db`, einer festen Kennung deines Kontos in der Region und `.us-east-1.rds.amazonaws.com` entsteht.
:::
::::

::::exercise[Zwei Instanzen (Vertiefung)]
Starte die beiden Instanzen aus der Startvorlage und melde sie bei der Zielgruppe an. Wie lange dauert es, bis beide Ziele gesund sind? Rufe das Portal sechsmal über den Load Balancer auf. Was zeigt der Header `X-Portal-Instance`? Versuche danach, eine der Instanzen direkt über ihre öffentliche Adresse zu erreichen.

:::solution
Im Test waren beide Ziele rund 80 Sekunden nach `run-instances` gesund. Der Header nennt beide Instanzen, aber nicht streng abwechselnd, weil jeder der beiden Knoten des Load Balancers die Anfragen für sich reihum verteilt. Über die öffentliche Adresse antwortet keine Instanz mehr, `curl` wartet, bis die Zeit abläuft. Die Gruppe `web` lässt Port 80 nur noch aus der Gruppe `alb` zu. Die öffentliche Adresse brauchen die Instanzen nur noch für den Weg ins Internet, etwa für Updates.
:::
::::
