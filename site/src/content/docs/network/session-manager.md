---
title: Session Manager
description: Zugang zu Instanzen ohne SSH und ohne offenen Port mit Session Manager, der Agent und sein Weg zu AWS über eine öffentliche Adresse, ein NAT-Gateway oder Endpunkte, Shell und Port-Weiterleitung vom Laptop.
sidebar:
  order: 4
---

:::message[Simone Wyss]
«Wenn am Portal etwas klemmt, muss jemand vom Plattform-Team auf den Server können. Einen offenen SSH-Port will ich trotzdem nicht. Gibt es einen Weg, der ohne auskommt, auch für Server, die gar nicht im Internet hängen?»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, wie Session Manager ohne offenen Port auf eine Instanz kommt
- Die drei Wege des Agenten zu AWS nennen und ihre Kosten vergleichen
- Eine Shell auf einer Instanz in der Konsole und vom Laptop aus öffnen
- Einen Port der Instanz mit einer Port-Weiterleitung auf deinen Laptop holen
:::

## Zugang ohne offenen Port

Session Manager gehört zu AWS Systems Manager. Auf der Instanz läuft der SSM Agent, bei Amazon Linux 2023 ist er vorinstalliert. Der Agent baut selbst eine ausgehende Verbindung über HTTPS zu den Endpunkten von Systems Manager in der Region auf und hält sie offen. Öffnest du eine Sitzung, reicht AWS sie über diese Verbindung an den Agenten weiter. Die Instanz braucht deshalb keine eingehende Regel, keinen SSH-Schlüssel und keinen Sprungserver.

Wer eine Sitzung öffnen darf, regelt IAM. In deinem Learner Lab darf das deine Rolle `voclabs`. Der Agent selbst meldet sich mit der Rolle des Instanzprofils an, `LabRole` enthält dafür die Richtlinie `AmazonSSMManagedInstanceCore`. Ohne Instanzprofil erscheint die Instanz nicht in Session Manager. Jede Sitzung ist in AWS sichtbar und lässt sich auf Wunsch in S3 oder CloudWatch Logs aufzeichnen.

![Der Weg einer Sitzung von Session Manager. Links öffnest du eine Sitzung auf dem Laptop mit der AWS CLI und dem Plugin von Session Manager oder im Browser in der Konsole. Beide erreichen die Endpunkte von Systems Manager in der Region. Rechts in der VPC baut der SSM Agent auf der Instanz eine ausgehende Verbindung über HTTPS zu denselben Endpunkten auf. Er hat drei mögliche Wege dorthin, über seine öffentliche Adresse und das Internet Gateway, aus einem privaten Subnetz über ein NAT-Gateway oder über Interface-Endpunkte in der VPC. Achte darauf, dass jeder Pfeil eines Agenten aus der VPC hinaus zeigt und die Instanz keinen eingehenden Port braucht.](../../../assets/figures/de/p2c4-session-manager.svg)

## Der Weg zu AWS

Damit der Agent die Endpunkte erreicht, braucht die Instanz einen Weg aus der VPC. Es gibt drei:

| Weg | Wann | Kosten |
|---|---|---|
| öffentliche Adresse und Internet Gateway | Instanz in einem öffentlichen Subnetz | pro Stunde für die Adresse |
| NAT-Gateway | Instanz in einem privaten Subnetz | pro Stunde und pro GB, dazu die Elastic IP |
| Interface-Endpunkte für ssm, ssmmessages und ec2messages | private Subnetze ohne jeden Weg ins Internet | pro Stunde, Endpunkt und Zone |

Das Portal steht in einem öffentlichen Subnetz und nutzt den ersten Weg. Eine Datenbank oder ein interner Dienst in einem privaten Subnetz braucht den zweiten oder dritten. Interface-Endpunkte lohnen sich, wenn ein Netz aus Sicherheitsgründen keinen Weg ins Internet haben darf. Der Agent meldet sich wenige Minuten nach dem Start an. Fehlt ihm der Weg beim Start, versucht er es später erneut. Das kann eine Weile dauern. Ein Neustart der Instanz beschleunigt die Anmeldung.

## Shell in der Konsole

Im Dienst EC2 wählst du die Instanz, dann «Connect» und den Reiter «Session Manager». Im Browser öffnet sich eine Shell als Benutzer `ssm-user`, der Befehle mit `sudo` als root ausführen darf. Damit siehst du dir das Portal an:

```bash
systemctl status portal
sudo journalctl -u portal -n 20
cat /etc/portal.env
curl -s localhost/status
```

`systemctl status portal` meldet den Dienst als `active (running)`. Im Log siehst du, wie gunicorn auf Port 80 startet.

## Vom Laptop

Mit der AWS CLI und dem Plugin von Session Manager aus [Kapitel 0.3](../../start/tools/) öffnest du dieselbe Shell im Terminal auf deinem Laptop. `exit` beendet sie.

```bash
aws ssm start-session --target i-0123456789abcdef0
```

Eine Port-Weiterleitung holt einen Port der Instanz auf deinen Laptop. Danach erreichst du das Portal unter `http://localhost:8080`, ohne dass der Verkehr über seine öffentliche Adresse geht. So erreichst du in Teil 3 auch die Datenbank im privaten Subnetz. `Ctrl+C` beendet die Weiterleitung.

```bash
aws ssm start-session --target i-0123456789abcdef0 \
  --document-name AWS-StartPortForwardingSession --parameters portNumber=80,localPortNumber=8080
```

::::exercise[Shell]
Öffne eine Shell auf der Instanz mit dem Portal, in der Konsole und vom Laptop aus. Wo steht dein Code, den das Portal anzeigt? Was liefert `curl -s localhost/status` für die Datenbank?

:::solution
Der Code steht in `/etc/portal.env` als `PORTAL_OWNER`. Das Skript der User Data hat ihn beim ersten Start aus dem Tag `owner` gelesen. `/status` meldet bei `database` die Art `sqlite`, weil das Portal noch keine Datenbank kennt und seine Daten in einer Datei auf dem Volume ablegt.
:::
::::

::::exercise[Port-Weiterleitung]
Leite Port 80 der Instanz auf Port 8080 deines Laptops weiter und öffne das Portal unter `http://localhost:8080`. Lass die Weiterleitung laufen und entferne in der Gruppe `web` kurz die Regel für Port 80. Was geht noch, was nicht mehr? Stelle die Regel danach wieder her.

:::solution
Über `localhost:8080` ist das Portal weiter erreichbar, über seine öffentliche Adresse nicht mehr. Die Weiterleitung läuft über die ausgehende Verbindung des Agenten und kommt auf der Instanz von innen an Port 80. Die Security Group prüft nur, was von aussen hereinkommt.
:::
::::

::::exercise[Private Instanz (Vertiefung)]
Starte eine Instanz `coe-abc-private` im privaten Subnetz `private1` ohne öffentliche Adresse, mit `LabInstanceProfile` und der Default-Gruppe der VPC. Erscheint sie nach fünf Minuten in Session Manager?

Gib der Instanz danach für kurze Zeit einen Weg ins Internet. Lege ein NAT-Gateway im Modus «Zonal» im Subnetz `public1` mit einer neuen Elastic IP an. Trage dann in der Routentabelle von `private1` die Route 0.0.0.0/0 zum NAT-Gateway ein. Starte die Instanz neu und öffne eine Shell. Welche Adresse meldet `curl -s https://checkip.amazonaws.com`?

Räume gleich danach auf. Beende die Instanz, lösche die Route und das NAT-Gateway und gib die Elastic IP frei, sobald das NAT-Gateway gelöscht ist. So bleibt die Übung günstig.

:::solution
Ohne NAT-Gateway erscheint die Instanz nicht, der Agent erreicht die Endpunkte nicht. Mit dem NAT-Gateway meldet er sich nach dem Neustart innert weniger Minuten. `checkip` zeigt die Elastic IP des NAT-Gateways, denn mit dieser Adresse gehen alle Pakete der privaten Subnetze ins Internet. Die Elastic IP lässt sich erst freigeben, wenn das NAT-Gateway ganz gelöscht ist. Bis dahin gehört sie ihm.
:::
::::
