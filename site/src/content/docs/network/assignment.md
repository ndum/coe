---
title: Portal im eigenen Netz (Auftrag 2)
description: Auftrag 2 schliesst Teil 2 ab. Das Mitgliederportal läuft in der eigenen VPC über zwei Zonen auf EC2, erreichbar über HTTP und Session Manager, ohne offenen Admin-Port und ohne NAT-Gateway.
sidebar:
  label: Auftrag 2
  order: 5
---

:::message[Simone Wyss]
«Nächste Woche trifft sich der Vorstand. Zeig ihm das Portal in unserem eigenen Netz auf AWS. Die Mitglieder sollen es von überall erreichen, an die Server soll aber niemand kommen, der dort nichts verloren hat. Über Nacht soll nichts unnötig Geld kosten.»
:::

Auftrag 2 schliesst Teil 2 ab. Du baust die Übungen der [Kapitel 2.1](../vpc/) bis 2.4 zu einem Ganzen zusammen und entscheidest dabei selbst, wo die Kapitel dir die Wahl lassen. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus.

1. Lies, wie die VPC mit ihrem Adressplan und ihren öffentlichen und privaten Subnetzen aufgebaut ist und was ein NAT-Gateway kostet ([2.1 Die VPC](../vpc/#die-vpc), [2.1 Adressplan](../vpc/#adressplan), [2.1 Öffentliche und private Subnetze](../vpc/#öffentliche-und-private-subnetze), [2.1 NAT-Gateway](../vpc/#nat-gateway)).
2. Lege die VPC mit dem Assistenten an, setze ihre Tags mit der CLI und löse die Übung «Konsole und CLI» ([2.1 Die VPC in der Konsole](../vpc/#die-vpc-in-der-konsole), [2.1 Die VPC mit der CLI lesen](../vpc/#die-vpc-mit-der-cli-lesen)).
3. Lege die Gruppen `web` und `db` an, lies ihre Regeln mit der CLI und löse die Übung «Konsole» ([2.2 Security Groups](../security-groups/#security-groups), [2.2 Die Gruppen web und db](../security-groups/#die-gruppen-web-und-db)).
4. Lies, warum kein Admin-Port aus dem Internet offen sein soll und was eine Network ACL anders macht ([2.2 Keine Admin-Ports aus dem Internet](../security-groups/#keine-admin-ports-aus-dem-internet), [2.2 Network ACLs](../security-groups/#network-acls)).
5. Starte das Portal mit User Data und `LabInstanceProfile` und löse die Übung «Portal» ([2.3 User Data](../ec2/#user-data), [2.3 Instanzprofil und IMDSv2](../ec2/#instanzprofil-und-imdsv2), [2.3 Das Portal starten](../ec2/#das-portal-starten)).
6. Lies, was Volumes kosten und wie sich Stoppen und Beenden unterscheiden ([2.3 EBS-Volumes und Snapshots](../ec2/#ebs-volumes-und-snapshots), [2.3 Stoppen und Beenden](../ec2/#stoppen-und-beenden)).
7. Lies, wie Session Manager ohne offenen Port auf die Instanz kommt ([2.4 Zugang ohne offenen Port](../session-manager/#zugang-ohne-offenen-port), [2.4 Der Weg zu AWS](../session-manager/#der-weg-zu-aws)).
8. Öffne eine Shell in der Konsole und vom Laptop aus. Löse dazu die Übungen «Shell» und «Port-Weiterleitung» ([2.4 Shell in der Konsole](../session-manager/#shell-in-der-konsole), [2.4 Vom Laptop](../session-manager/#vom-laptop)).
9. Schau zu, wie deine Lehrperson die Übung «Private Instanz» mit einem NAT-Gateway vorführt. Für den Auftrag legst du selbst kein NAT-Gateway an.
10. Starte den Check `part2` ([Check](#check)).
11. Beantworte die Fragen 1 und 2 und gib den Auftrag ab ([Fragen](#fragen), [Abgabe](#abgabe)).
12. Beende nach der Abgabe die Instanz. VPC, Subnetze und Gruppen bleiben für Teil 3 stehen ([Kosten und Aufräumen](#kosten-und-aufräumen)).

:::assignment
Das Mitgliederportal läuft in deiner VPC auf AWS und erfüllt diese Anforderungen:

1. Die VPC `coe-abc-vpc` mit deinem Code hat je ein öffentliches und ein privates Subnetz in us-east-1a und us-east-1b. Nur die öffentlichen Subnetze haben eine Route zum Internet Gateway. Die VPC trägt die Tags `course` und `owner`.
2. Die Security Group `web` lässt HTTP auf Port 80 aus dem Internet zu, die Gruppe `db` PostgreSQL auf Port 5432 nur aus der Gruppe `web`. Keine Gruppe der VPC öffnet einen Admin-Port für das Internet.
3. Das Portal läuft auf einer Instanz im öffentlichen Subnetz mit `LabInstanceProfile`, IMDSv2 und den Tags `course` und `owner`. Es antwortet über HTTP und zeigt deinen Code.
4. Session Manager erreicht die Instanz.
5. Es läuft kein NAT-Gateway mehr.
:::

## Check

Der Check `part2` prüft alle fünf Anforderungen. Er läuft in CloudShell und liest nur:

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part2
```

Jede Zeile mit `[x]` ist erfüllt, eine Zeile mit `[ ]` nennt darunter, was fehlt. Unter «Kosten» listet der Bericht alles, was in deinem Konto nach Stunden kostet. Das zählt nicht für den Auftrag, erinnert dich aber ans Aufräumen. Den Check darfst du beliebig oft wiederholen, abgegeben wird ein Bericht, in dem alle Zeilen erfüllt sind.

## Fragen

Beantworte diese Fragen in eigenen Worten, jede in wenigen Sätzen. Die Frage mit dem Zusatz «Vertiefung» ist freiwillig:

1. Die Gruppe `db` lässt nur Verbindungen aus der Gruppe `web` zu. Warum gehört die Datenbank trotzdem in ein privates Subnetz?
2. Eine Instanz der Treuhand Aaregg steht in einem privaten Subnetz und braucht einmal pro Nacht während einer halben Stunde Updates aus dem Internet. Vergleiche die Kosten eines NAT-Gateways, das den ganzen Monat läuft, mit einem, das du nur für die Updates anlegst. Welche Lösung empfiehlst du? Was spricht gegen sie?
3. Was prüft eine Security Group, was eine Network ACL? Nenne einen Fall, in dem du zusätzlich eine Network ACL einsetzen würdest. (Vertiefung)

## Abgabe

In deinem Abgabe-Repo legst du den Ordner `part2/` an. Darin liegen der Bericht des Checks und deine Antworten in `answers.md`. Den Bericht lädst du in CloudShell mit «Actions» › «Download file» herunter, sein Pfad steht am Ende der Ausgabe des Checks. Dann setzt du das Tag `part2` und lädst es hoch:

```bash
git add part2
git commit -m "Auftrag 2"
git tag part2
git push origin main part2
```

Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part2-2`. Es zählt das neueste.

## Kosten und Aufräumen

Im Auftrag kostet vor allem die Instanz mit ihrer öffentlichen Adresse. Machst du die Übung «Private Instanz» der Vertiefung, kommt ihr NAT-Gateway für die wenigen Minuten dazu, in denen es läuft. Nach der Abgabe beendest du die Instanz mit dem Portal, sonst startet das Learner Lab sie in jeder neuen Sitzung wieder. VPC, Subnetze und Security Groups kosten nichts und bleiben für Teil 3 stehen. Das Aufräumskript zeigt dir, was noch kostet. Nach deiner Bestätigung löscht es diese Ressourcen:

```bash
python3 ~/coe/tools/cleanup.py
python3 ~/coe/tools/cleanup.py --delete
```
