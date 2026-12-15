---
title: Portal als Code (Auftrag 5)
description: Auftrag 5 schliesst Teil 5 ab. Das ganze Portal aus den Teilen 2 bis 4 entsteht aus OpenTofu-Code mit Modulen, State im Bucket und Tags auf jeder Ressource. Ein Abbau und ein Neuaufbau zeigen, dass die Daten der Mitglieder den Abend überstehen.
sidebar:
  label: Auftrag 5
  order: 5
---

:::message[Simone Wyss]
«Wenn das Portal am Abend verschwinden darf, will ich am Morgen nicht raten müssen, ob es wieder so aussieht wie gestern. Zeig mir, dass ein Befehl es baut und dass danach nichts von Hand nachzubessern ist.»
:::

Auftrag 5 schliesst Teil 5 ab. Du baust die Übungen der [Kapitel 5.1](../opentofu/) bis 5.4 zu einem Ganzen zusammen und ergänzt, was die Kapitel offen lassen. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus.

1. Lies, was Infrastruktur als Code ausmacht, wie der Provider zu Schlüsseln und Tags kommt, was Data Sources lesen und welche Grenzen das Learner Lab setzt ([5.1 Code statt Befehle](../opentofu/#code-statt-befehle), [5.1 Der Provider](../opentofu/#der-provider), [5.1 Tags für alles](../opentofu/#tags-für-alles), [5.1 Data Sources](../opentofu/#data-sources), [5.1 Grenzen des Learner Labs](../opentofu/#grenzen-des-learner-labs)).
2. Lege den Ordner `tofu/` an und darin `terraform.tfvars` mit deinem Code ([5.1 Der Ordner für den Code](../opentofu/#der-ordner-für-den-code), [5.1 Tags für alles](../opentofu/#tags-für-alles)).
3. Lösche die Subnetzgruppe und das alte Netz aus Teil 2 ([5.1 Das alte Netz abbauen](../opentofu/#das-alte-netz-abbauen)).
4. Lies, was der State festhält. Ergänze dann `.gitignore` in deinem Abgabe-Repo ([5.2 Der Inhalt des States](../state/#der-inhalt-des-states)).
5. Lege den Bucket für den State an und schreib `versions.tf` mit dem Block `backend` ([5.2 Der State gehört in einen Bucket](../state/#der-state-gehört-in-einen-bucket), [5.2 Das Backend](../state/#das-backend)).
6. Kopiere die Module und die Dateien des Wurzelmoduls aus dem Kursrepo und lies, wie die Module zusammenarbeiten ([5.3 Module](../modules/#module), [5.3 Variablen, Outputs und Locals](../modules/#variablen-outputs-und-locals), [5.3 Das Wurzelmodul](../modules/#das-wurzelmodul), [5.3 Das Modul data](../modules/#das-modul-data), [5.3 Das Modul app](../modules/#das-modul-app)).
7. Rufe `tofu init`, `tofu fmt` und `tofu validate` auf ([5.3 Formatieren und prüfen](../modules/#formatieren-und-prüfen)).
8. Übernimm die Tabelle mit `tofu import` in das Modul `data` und löse die Übung «Import» ([5.2 Bestehende Ressourcen übernehmen](../state/#bestehende-ressourcen-übernehmen)).
9. Lies den Plan und starte `tofu apply` für den ganzen Stack ([5.3 Der ganze Stack](../modules/#der-ganze-stack)).
10. Während AWS baut, schreibst du den Alarm mit Topic, Abonnement und der Variable `email`, wie es die Hinweise unter den Anforderungen beschreiben. Lies ausserdem, wie eine Sitzung mit zwei Befehlen abläuft und was der Abbau löscht ([5.4 Eine Sitzung mit zwei Befehlen](../rebuild/#eine-sitzung-mit-zwei-befehlen), [5.4 Abgebaut und geblieben](../rebuild/#abgebaut-und-geblieben)).
11. Sobald der Aufbau fertig ist, löst du die Übung «Der ganze Stack». Ein zweites `tofu apply` legt den Alarm an. Bestätige danach den Link in der Mail von AWS ([5.3 Der ganze Stack](../modules/#der-ganze-stack)).
12. Lege im Portal ein eigenes Mitglied an. Baue den Stack dann mit `tofu destroy` ab, mit `tofu apply` wieder auf und löse die Übung «Abbau und Neuaufbau». Während AWS arbeitet, liest du den Rest von [Kapitel 5.4](../rebuild/). Bestätige danach das neue Abonnement ([5.4 Abbauen](../rebuild/#abbauen), [5.4 Neu aufbauen](../rebuild/#neu-aufbauen), [5.4 Datenbank aus dem Snapshot oder neu](../rebuild/#datenbank-aus-dem-snapshot-oder-neu), [5.4 Ressourcen mit Wartezeit](../rebuild/#ressourcen-mit-wartezeit), [5.4 Kosten einer Sitzung](../rebuild/#kosten-einer-sitzung)).
13. Beantworte die Fragen 1 und 2, während CloudTrail die Aufrufe von OpenTofu nachträgt ([Fragen](#fragen)).
14. Starte den Check `part5` und gib den Auftrag mit `plan.txt` ab ([Check](#check), [Abgabe](#abgabe)).
15. Baue den Stack nach der Abgabe mit `tofu destroy` ab. Code, beide Buckets und die zwei neusten Snapshots bleiben für Teil 6 ([Kosten und Aufräumen](#kosten-und-aufräumen)).

:::assignment
Das Portal entsteht ganz aus Code und erfüllt diese Anforderungen:

1. Der Ordner `tofu/` deines Abgabe-Repos beschreibt das Portal aus den Teilen 2 bis 4 mit den Modulen `network`, `data` und `app` aus `examples/tofu` im Kursrepo. Der State liegt im Bucket `coe-abc-tfstate-` mit deiner Konto-ID, mit Versionierung und Sperre.
2. Jede Ressource trägt die Tags `course=coe`, `owner` und `part=5`, auch die Auto Scaling Group, ihre Instanzen und deren Volumes.
3. Die Datenbank `coe-abc-db` startet aus dem neusten Snapshot, ihr Passwort verwaltet RDS. Beim Abbau sichert sie ein letzter Snapshot. Die Tabelle `coe-abc-events` hast du mit `tofu import` in das Modul `data` übernommen.
4. Der Alarm `coe-abc-unhealthy` aus Teil 4 ist ebenfalls Code, mit dem Topic `coe-abc-alerts` und deiner bestätigten Mail-Adresse.
5. Du hast den Stack einmal mit `tofu destroy` abgebaut und mit `tofu apply` wieder aufgebaut. Danach zeigt `tofu plan` keine Änderungen.
:::

Für Anforderung 4 findest du keinen fertigen Code in den Kapiteln. Die Tags für Anforderung 2 bringt das Modul `app` schon mit, [Kapitel 5.3](../modules/) erklärt seine Blöcke. Den Alarm schreibst du in eine eigene Datei `alarm.tf` im Modul `app`, denn dort entstehen Load Balancer und Zielgruppe. Du übersetzt dafür die Befehle aus [Kapitel 4.3](../../scaling/alarms/) in die Ressourcen `aws_sns_topic`, `aws_sns_topic_subscription` und `aws_cloudwatch_metric_alarm`. Die Dimensionen des Alarms liefern die Attribute `arn_suffix` von Load Balancer und Zielgruppe. Die Mail-Adresse schreibst du in kein Modul. Sie kommt als Variable `email` aus `terraform.tfvars` und gelangt über das Wurzelmodul in das Modul `app`.

## Check

Der Check `part5` prüft alle fünf Anforderungen. Er liest den Bucket und den neusten State darin, auch seine früheren Versionen. Daraus erkennt er Abbau und Neuaufbau und prüft die Tags jeder Ressource im State. Dazu prüft er Netz, Tabelle, Datenbank, Load Balancer, Gruppe mit Instanzen und Volumes, Alarm und Abonnement und fragt CloudTrail, ob VPC, Load Balancer und Datenbank aus OpenTofu stammen. Zum Schluss ruft er `/status` sechsmal über den Load Balancer auf.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part5
```

Jede Zeile mit `[x]` ist erfüllt, eine Zeile mit `[ ]` nennt darunter, was fehlt. CloudTrail zeigt ein Ereignis erst bis zu 15 Minuten nach dem Aufruf. Rufe den Check nach einem Neuaufbau darum erst auf, wenn das Portal eine Weile läuft. Den State liest der Check als JSON, verschlüssle ihn deshalb nicht zusätzlich mit OpenTofu.

## Fragen

Beantworte diese Fragen in eigenen Worten, jede in wenigen Sätzen. Die Frage mit dem Zusatz «Vertiefung» ist freiwillig:

1. Was steht im State? Warum liegt er in einem Bucket statt in deinem Git-Repo?
2. Was geschieht bei `tofu destroy` mit den Mitgliedern in der Datenbank, mit den Dateien im Bucket und mit den Ereignissen in der Tabelle? Wie würdest du die Ereignisse behalten?
3. Welche Ressourcen erreicht `default_tags` nicht? Wie markiert das Modul `app` sie trotzdem? (Vertiefung)

## Abgabe

In deinem Abgabe-Repo liegt der Ordner `tofu/` mit deinem Code und der Datei `.terraform.lock.hcl`, ohne `.terraform/` und ohne State. Im Ordner `part5/` liegen der Bericht des Checks, deine Antworten in `answers.md` und die Ausgabe von `tofu plan` nach dem Neuaufbau in `plan.txt`. Den Bericht lädst du in CloudShell mit «Actions» › «Download file» herunter, sein Pfad steht am Ende der Ausgabe des Checks. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, welche und wofür.

```bash
cd ~/coe-abc/tofu
mkdir -p ../part5
tofu plan -no-color > ../part5/plan.txt
cd ~/coe-abc
git add .gitignore tofu part5
git status
git commit -m "Auftrag 5"
git tag part5
git push origin main part5
```

Prüfe vor dem Commit mit `git status`, dass weder `terraform.tfstate` noch der Ordner `.terraform/` dabei sind. Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part5-2`. Es zählt das neueste.

## Kosten und Aufräumen

Der Auftrag bleibt günstig, wenn du ihn in einem Termin erledigst und mit `tofu destroy` beendest. Eine Stunde mit dem ganzen Stack kostet so viel wie in Teil 4. Abbau und Wiederaufbau dauern zusammen 15 bis 25 Minuten. Über Nacht kosten nur Snapshots und Buckets, solange du ältere Snapshots löschst.

Nach der Abgabe baust du den Stack mit `tofu destroy` ab. Der Code, der Bucket mit dem State, der Bucket mit den Dateien und die zwei neusten Snapshots bleiben für Teil 6, der auf diesem Code aufbaut. Lösche ältere Snapshots wie in [Kapitel 5.4](../rebuild/) und starte das Aufräumskript ohne `--delete`, um nachzusehen, was noch pro Stunde kostet.

```bash
cd ~/coe-abc/tofu
tofu destroy
python3 ~/coe/tools/cleanup.py
```
