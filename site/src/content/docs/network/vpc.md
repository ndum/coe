---
title: VPC und Subnetze
description: Die eigene VPC für das Mitgliederportal mit öffentlichen und privaten Subnetzen in zwei Availability Zones, Routentabellen, Internet Gateway, NAT-Gateway und Gateway-Endpunkten.
sidebar:
  order: 1
---

:::message[Simone Wyss]
«Bevor der Vorstand über die ersten Mitglieder entscheidet, möchte er unser Mitgliederportal auf AWS laufen sehen. Fang klein an, mit einem Server in einem eigenen Netz. Plane das Netz aber so, dass später eine Datenbank und eine zweite Zone darin Platz haben, ohne dass wir es neu bauen müssen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine VPC mit einem Adressplan über zwei Availability Zones entwerfen
- Öffentliche und private Subnetze an ihren Routen unterscheiden
- Erklären, wofür Internet Gateway, NAT-Gateway und Gateway-Endpunkte da sind und was sie kosten
- Eine VPC in der Konsole anlegen und mit der AWS CLI lesen
:::

## Die VPC

Eine Virtual Private Cloud (VPC) ist ein logisch abgetrenntes Netz in einer Region. Sie gehört zu deinem AWS-Konto, andere Konten sehen ihren Verkehr nicht. Eine VPC reicht über alle Availability Zones der Region, ihre Subnetze liegen dagegen in genau einer Zone. Wer eine Anwendung über zwei Zonen verteilt, braucht deshalb mindestens zwei Subnetze.

Jede Region hat bereits eine Default-VPC mit dem Bereich 172.31.0.0/16 und einem öffentlichen Subnetz pro Zone. Zum Ausprobieren ist sie praktisch, weil jede neue Instanz darin sofort eine öffentliche Adresse bekommt. Für das Portal baust du eine eigene VPC. Darin bestimmst du selbst, welche Subnetze das Internet erreichen. Ausserdem bleibt das Netz getrennt von allem, was du sonst ausprobierst.

![Die VPC coe-abc-vpc mit dem Bereich 10.0.0.0/16 in der Region us-east-1. Links liegt die Zone us-east-1a, rechts us-east-1b, in jeder Zone oben ein öffentliches und unten ein privates Subnetz. Oben verbindet das Internet Gateway die öffentlichen Subnetze mit dem Internet, ihre Routentabelle schickt dafür 0.0.0.0/0 zum Gateway. Die privaten Subnetze haben nur die Route local. Im öffentlichen Subnetz von us-east-1a läuft das Portal, in den privaten Subnetzen ist Platz für die Datenbank ab Teil 3. Gestrichelt ist der Weg vom privaten Subnetz zum NAT-Gateway, das es nur während der Übung in Kapitel 2.4 gibt. Achte darauf, dass allein die Routen ein Subnetz öffentlich oder privat machen.](../../../assets/figures/de/p2c1-vpc.svg)

## Adressplan

Eine VPC bekommt einen IPv4-Bereich in CIDR-Schreibweise, mindestens /28 mit 16 Adressen und höchstens /16 mit 65’536 Adressen. Vergrössern lässt sich dieser Bereich später nicht, du kannst der VPC nur weitere Bereiche hinzufügen. Plane deshalb grosszügig. Üblich sind private Bereiche nach [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918), etwa 10.0.0.0/16. Wird die VPC später über ein VPN mit dem Netz der Genossenschaft verbunden, dürfen sich die Bereiche der beiden Netze nicht überschneiden.

Die Subnetze teilen den Bereich der VPC auf. In jedem Subnetz hält AWS fünf Adressen zurück. Das sind die Netzadresse, die drei folgenden Adressen für den Router der VPC, den DNS-Server und spätere Zwecke sowie die letzte Adresse des Bereichs. Ein Subnetz /20 hat damit 4091 nutzbare Adressen, ein Subnetz /24 noch 251. Für das Portal schlägt der Assistent der Konsole diesen Plan vor:

| Subnetz | Zone | Bereich | Zweck |
|---|---|---|---|
| public1 | us-east-1a | 10.0.0.0/20 | das Portal, später Load Balancer und NAT-Gateway |
| public2 | us-east-1b | 10.0.16.0/20 | die zweite Zone für Load Balancer und Auto Scaling ab Teil 4 |
| private1 | us-east-1a | 10.0.128.0/20 | die Datenbank ab Teil 3 |
| private2 | us-east-1b | 10.0.144.0/20 | die zweite Zone der Datenbank |

Zwischen 10.0.32.0 und 10.0.127.255 bleibt Platz für weitere Subnetze.

## Öffentliche und private Subnetze

Ob ein Subnetz öffentlich ist, entscheidet seine Routentabelle. Jede Routentabelle enthält die Route `local` für den Bereich der VPC, damit sich alle Subnetze untereinander erreichen. Hat sie zusätzlich eine Route 0.0.0.0/0 zu einem Internet Gateway, ist das Subnetz öffentlich. Fehlt diese Route, ist es privat. Jedes Subnetz hängt an genau einer Routentabelle. Ohne eigene Zuordnung gilt die Haupt-Routentabelle der VPC.

Das Internet Gateway verbindet die VPC mit dem Internet. AWS betreibt es redundant und ohne Grenze für die Bandbreite, es selbst kostet nichts. Es übersetzt die private Adresse einer Instanz in ihre öffentliche IPv4-Adresse und zurück. Eine Instanz in einem öffentlichen Subnetz erreicht das Internet deshalb nur, wenn sie eine öffentliche Adresse hat. Seit Februar 2024 verrechnet AWS jede öffentliche IPv4-Adresse pro Stunde, auch wenn sie gerade niemand nutzt.

Eine Instanz in einem privaten Subnetz ist aus dem Internet nicht erreichbar. Dorthin gehört ab Teil 3 die Datenbank. Manchmal muss aber auch eine private Instanz selbst ins Internet, etwa für Updates oder um mit einem Dienst von AWS zu sprechen.

## NAT-Gateway

Ein NAT-Gateway steht in einem öffentlichen Subnetz und hat eine feste öffentliche Adresse, eine Elastic IP. Die Routentabelle der privaten Subnetze schickt 0.0.0.0/0 an das NAT-Gateway. Es ersetzt die Absenderadresse der ausgehenden Pakete durch seine eigene, die Antworten kommen über dieselbe Verbindung zurück. Eine Verbindung, die im Internet beginnt, erreicht die privaten Instanzen weiterhin nicht. Ein solches NAT-Gateway im Modus «Zonal» steht in einer einzigen Zone. Fällt die Zone aus, verlieren auch die privaten Subnetze der anderen Zone den Weg ins Internet, deshalb bauen produktive Netze eines pro Zone. Im Modus «Regional» verteilt AWS ein NAT-Gateway selbst auf alle Zonen mit Instanzen und verrechnet es pro Zone.

Ein NAT-Gateway kostet pro Stunde und zusätzlich pro GB, das es verarbeitet. Ein vergessenes NAT-Gateway kostet also auch ohne Daten jede Stunde, dazu kommt seine Elastic IP. Anders als eine EC2-Instanz läuft es nach dem Ende deiner Sitzung im Learner Lab weiter und verbraucht dein Budget. Deshalb bekommt deine VPC kein NAT-Gateway. Nur die Übung «Private Instanz» der Vertiefung in [Kapitel 2.4](../session-manager/) legt für wenige Minuten eines an und löscht es gleich wieder.

:::cc
In CC hast du das interne Netz deiner Cloud mit einem Gateway und Source NAT auf dem Front-end selbst gebaut, siehe [Virtuelle Netze](https://cc.ndum.ch/iaas/networks/). In der VPC übernimmt AWS diese Teile. Die Route `local` verbindet die Subnetze wie die Bridge der VMs, das NAT-Gateway tut, was in CC die Regel `masquerade` getan hat. Ein Overlay mit VXLAN siehst du in der VPC nicht, AWS trennt die Netze der Konten in seiner eigenen Infrastruktur.
:::

## Gateway-Endpunkte

Für S3 und DynamoDB gibt es Gateway-Endpunkte. Ein solcher Endpunkt ist ein Eintrag in der Routentabelle, über den Instanzen diese beiden Dienste ohne Internet und ohne NAT-Gateway erreichen. Gateway-Endpunkte kosten nichts. Für die übrigen Dienste gibt es Interface-Endpunkte. Ein Interface-Endpunkt legt in jeder Zone eine Netzwerkschnittstelle mit einer privaten Adresse an und kostet pro Stunde und Zone. [Kapitel 2.4](../session-manager/) zeigt, wann sie sich trotzdem lohnen.

## Die VPC in der Konsole

Der Assistent «VPC and more» legt VPC, Subnetze, Routentabellen und Internet Gateway in einem Durchgang an. Seine Vorschau zeigt schon vor dem Anlegen, wie die Teile zusammenhängen. Öffne in der Konsole den Dienst VPC, wähle «Create VPC» und dann «VPC and more».

1. Unter «Name tag auto-generation» trägst du `coe-` und deinen Code ein, etwa `coe-abc`. Daraus bildet der Assistent die Namen aller Teile.
2. Der IPv4-Bereich ist `10.0.0.0/16`, ohne IPv6.
3. Wähle zwei Availability Zones, zwei öffentliche und zwei private Subnetze.
4. Bei «NAT gateways» wählst du «None», bei «VPC endpoints» ebenfalls «None».
5. Die beiden DNS-Optionen lässt du eingeschaltet.

Mit diesen Einstellungen zeigt die Vorschau vier Subnetze in zwei Zonen, drei Routentabellen und das Internet Gateway.

Mit «Create VPC» entsteht das Netz. Die VPC, ihre Subnetze und Routentabellen kosten nichts, sie dürfen bis zum Ende des Kurses stehen bleiben.

## Die VPC mit der CLI lesen

Die Konsole zeigt jedes Teil für sich. Mit der AWS CLI siehst du die Zusammenhänge in wenigen Zeilen. Zuerst suchst du die VPC über ihren Namen und merkst dir ihre ID in einer Variablen. Dann gibst du ihr die Tags aus [Kapitel 0.4](../../start/tags/), an denen der Check sie erkennt. Steht in den Befehlen noch «abc», ersetzt du es durch deinen Code.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
aws ec2 create-tags --resources "$VPC" --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=2
```

Die Subnetze listest du mit Zone und Bereich auf:

```bash
aws ec2 describe-subnets --filters Name=vpc-id,Values="$VPC" \
  --query 'Subnets[].[Tags[?Key==`Name`]|[0].Value, AvailabilityZone, CidrBlock]' --output table
```

Die Routentabellen zeigen, welche Subnetze öffentlich sind. Jede Zeile nennt eine Tabelle mit ihren Routen als Ziel und Weg:

```bash
aws ec2 describe-route-tables --filters Name=vpc-id,Values="$VPC" \
  --query 'RouteTables[].[Tags[?Key==`Name`]|[0].Value, join(`", "`, Routes[].join(`" -> "`, [DestinationCidrBlock, GatewayId || NatGatewayId]))]' \
  --output table
```

::::exercise[Konsole und CLI]
Lege die VPC mit dem Assistenten an, setze die Tags mit der CLI und lies Subnetze und Routentabellen aus. Woran erkennst du in der Ausgabe die öffentlichen Subnetze? Welche Routentabelle gilt für ein Subnetz, das du später ohne Zuordnung anlegst?

:::solution
Die Tabelle `coe-abc-rtb-public` hat neben `10.0.0.0/16 -> local` die Route `0.0.0.0/0 -> igw-…`, die beiden privaten Tabellen haben nur `local`. Welche Subnetze an welcher Tabelle hängen, zeigt die Konsole unter «Subnet associations». Die Zeile ohne Namen ist die Haupt-Routentabelle. Ein neues Subnetz ohne Zuordnung hängt an ihr. Der Assistent lässt sie ohne Route ins Internet, ein neues Subnetz ist damit zuerst privat und wird nicht aus Versehen öffentlich.
:::
::::

::::exercise[Adressplan (Vertiefung)]
Die Genossenschaft möchte später Anwendungen mehrerer Mitglieder mit zusammen bis zu 300 Servern in dieselbe VPC stellen, verteilt auf zwei Zonen. Reicht der Plan dieses Kapitels? Welche Subnetze würdest du ergänzen?

:::solution
Der Plan reicht. Die vier Subnetze /20 belegen 16’384 der 65’536 Adressen der VPC. Pro Zone braucht die Genossenschaft bis zu 150 Adressen, ein Subnetz /24 mit 251 nutzbaren Adressen würde knapp reichen. Mit Reserve passen zwei private Subnetze /23 mit je 507 nutzbaren Adressen, etwa 10.0.32.0/23 in us-east-1a und 10.0.34.0/23 in us-east-1b. Die neuen Bereiche dürfen sich mit keinem bestehenden Subnetz überschneiden.
:::
::::
