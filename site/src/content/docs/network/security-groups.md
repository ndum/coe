---
title: Security Groups
description: Security Groups als zustandsbehaftete Firewall der Instanzen, die Gruppen web und db mit einer Regel, die auf eine Gruppe verweist, keine Admin-Ports aus dem Internet und Network ACLs im Vergleich.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«Unsere Mitglieder fragen als Erstes, wer an ihre Daten kommt. Ins Portal sollen alle, an die Datenbank nur das Portal. Und ich möchte keinen Server, an dem jemand aus dem Internet ein Passwort durchprobieren kann.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, wie eine Security Group Verkehr zulässt und warum sie zustandsbehaftet ist
- Die Gruppen `web` und `db` anlegen und eine Regel auf eine andere Gruppe verweisen lassen
- Begründen, weshalb kein Admin-Port aus dem Internet erreichbar sein soll
- Security Groups und Network ACLs unterscheiden
:::

## Security Groups

Eine Security Group ist eine Firewall, die AWS vor jede Netzwerkschnittstelle einer Instanz setzt. Sie kennt nur Regeln, die Verkehr erlauben. Was keine Regel erlaubt, kommt nicht durch. Eine Regel nennt Protokoll, Port und Quelle. Die Quelle ist ein Adressbereich wie 0.0.0.0/0 oder eine andere Security Group. Eine neue Gruppe lässt keinen eingehenden Verkehr zu und allen ausgehenden. Änderungen gelten sofort, auch für laufende Instanzen.

Security Groups sind zustandsbehaftet. Lässt eine Regel eine Anfrage an Port 80 herein, darf die Antwort ohne eigene Regel wieder hinaus. Umgekehrt kommt die Antwort auf eine Anfrage herein, die die Instanz selbst gestellt hat. Du denkst deshalb nur in Verbindungen und beschreibst, wer eine Verbindung beginnen darf.

Eine Instanz kann mehrere Security Groups haben, die Regeln aller Gruppen gelten zusammen. Ohne Angabe bekommt eine Instanz die Default-Gruppe ihrer VPC. Diese lässt Verkehr von allen Mitgliedern derselben Gruppe herein, für das Portal ist sie also nicht gemacht.

![Zwei Security Groups in der VPC. Links steht das Internet, aus dem Anfragen an Port 80 durch die Gruppe web zur Instanz mit dem Portal gehen. Rechts steht die Gruppe db, die Verbindungen an Port 5432 nur von Mitgliedern der Gruppe web annimmt. Eine Anfrage aus dem Internet an Port 5432 und eine Anfrage an Port 22 enden an den Gruppen. Achte darauf, dass die Regel von db keine Adresse nennt, sondern die Gruppe web.](../../../assets/figures/de/p2c2-groups.svg)

## Die Gruppen web und db

Das Portal braucht zwei Gruppen. Die Gruppe `web` lässt HTTP auf Port 80 aus dem ganzen Internet zu, denn die Mitglieder sollen das Portal von überall erreichen. Die Gruppe `db` ist für die Datenbank ab Teil 3. Sie lässt PostgreSQL auf Port 5432 nur von Instanzen zu, die zur Gruppe `web` gehören.

Diese Regel verweist auf eine Gruppe statt auf Adressen. Startest du in Teil 4 weitere Instanzen mit dem Portal, dürfen sie sofort auf die Datenbank, weil sie zur Gruppe `web` gehören. Ihre Adressen musst du dafür weder kennen noch in einer Liste pflegen. Eine Instanz, die nicht zur Gruppe gehört, kommt nicht an die Datenbank, auch wenn sie im selben Subnetz läuft.

In der Konsole legst du die Gruppen im Dienst EC2 unter «Security Groups» mit «Create security group» an:

1. `web` in der VPC `coe-abc-vpc` mit der eingehenden Regel «HTTP», Port 80, Quelle «Anywhere-IPv4»
2. `db` in derselben VPC mit der eingehenden Regel «PostgreSQL», Port 5432, Quelle «Custom» mit der Gruppe `web`

Die ausgehenden Regeln lässt du bei beiden, wie sie sind. Als Tags setzt du wieder `course`, `owner` und `part`. Die Konsole zeigt die Regeln einer Gruppe danach im Reiter «Inbound rules».

Mit der CLI prüfst du die Regeln beider Gruppen. `IsEgress` ist `True` für ausgehende Regeln, die letzte Spalte nennt die Quelle oder das Ziel:

```bash
WEB=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values="$VPC" Name=group-name,Values=web --query 'SecurityGroups[0].GroupId' --output text)
DB=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values="$VPC" Name=group-name,Values=db --query 'SecurityGroups[0].GroupId' --output text)
aws ec2 describe-security-group-rules --filters Name=group-id,Values="$WEB","$DB" \
  --query 'SecurityGroupRules[].[GroupId, IsEgress, IpProtocol, FromPort, ToPort, CidrIpv4 || ReferencedGroupInfo.GroupId]' --output table
```

## Keine Admin-Ports aus dem Internet

SSH auf Port 22 und RDP auf Port 3389 öffnen einen Server für die Verwaltung. Eine öffentliche Adresse wird wenige Minuten nach ihrer Vergabe von Scannern gefunden, die Passwörter und bekannte Schwachstellen durchprobieren. Eine Regel 0.0.0.0/0 auf Port 22 macht den Server zum Ziel, auch mit einem Schlüssel statt eines Passworts. Im Kurs bleibt jeder Admin-Port geschlossen. Auf die Instanz kommst du mit Session Manager aus [Kapitel 2.4](../session-manager/), der keinen offenen Port braucht. Der Check prüft deshalb jede Gruppe deiner VPC auf offene Admin-Ports.

Braucht ein Mitglied trotzdem SSH, beschränkt die Regel die Quelle auf die eine Adresse seines Büros, etwa 198.51.100.17/32. Nach der Arbeit wird sie wieder entfernt.

## Network ACLs

Zusätzlich zu den Security Groups kann jedes Subnetz eine Network ACL haben. Sie prüft die Pakete an der Grenze des Subnetzes und arbeitet anders als eine Security Group:

| | Security Group | Network ACL |
|---|---|---|
| Wirkt auf | die Netzwerkschnittstelle einer Instanz | alle Pakete eines Subnetzes |
| Regeln | nur Erlauben | Erlauben und Verbieten, nach Nummer geprüft |
| Antworten | sind automatisch erlaubt | brauchen eigene Regeln |
| Vorgabe | eine neue Gruppe lässt nichts herein | die Default-ACL lässt alles durch |

Weil eine Network ACL keinen Zustand kennt, braucht sie für die Antworten eine Regel für die kurzlebigen Ports der Clients, die Ephemeral Ports von 1024 bis 65535. Network ACLs eignen sich, um ganze Adressbereiche für ein Subnetz zu sperren. Im Kurs bleiben die Default-ACLs unverändert, die Feinarbeit leisten die Security Groups.

::::exercise[Konsole]
Lege die Gruppen `web` und `db` an und lies ihre Regeln mit der CLI aus. Wie viele ausgehende Regeln haben die beiden Gruppen und was erlauben sie?

:::solution
Jede Gruppe hat eine ausgehende Regel mit dem Protokoll `-1` und dem Ziel 0.0.0.0/0. Sie erlaubt jeden ausgehenden Verkehr. Die Instanz mit dem Portal braucht das, um Pakete und das Portal selbst aus dem Internet zu laden und um Session Manager zu erreichen.
:::
::::

::::exercise[Zustand (Vertiefung)]
Die Gruppe `web` hat keine ausgehende Regel für Port 80. Warum kommt die Seite des Portals trotzdem beim Browser an? Was müsstest du einrichten, wenn das öffentliche Subnetz eine eigene Network ACL hätte, die nur Port 80 hereinlässt?

:::solution
Die Gruppe ist zustandsbehaftet. Sie merkt sich die Verbindung, die über Port 80 hereinkam. Die Antwort auf diese Verbindung lässt sie hinaus. Die Network ACL kennt keine Verbindungen. Sie bräuchte eine ausgehende Regel, die Pakete an die Ephemeral Ports 1024 bis 65535 der Clients erlaubt, sonst gingen die Antworten verloren.
:::
::::

::::exercise[Zugang für die Gemeinde (Vertiefung)]
Der Informatikdienstleister der Gemeinde Hinterbüel möchte sich per SSH auf einen Server der Gemeinde einloggen und schlägt eine Regel für Port 22 aus dem ganzen Internet vor. Was antwortest du?

:::solution
Port 22 bleibt für das Internet geschlossen. Der Dienstleister bekommt Zugang über Session Manager mit einer eigenen Berechtigung in AWS. So braucht der Server keinen offenen Port und jede Sitzung lässt sich protokollieren. Ist SSH unumgänglich, erlaubt die Regel nur die feste Adresse des Dienstleisters, etwa 198.51.100.17/32. Der Dienstleister meldet sich mit einem Schlüssel statt eines Passworts an. Nach dem Einsatz wird die Regel wieder gelöscht.
:::
::::
