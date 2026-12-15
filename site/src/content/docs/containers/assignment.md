---
title: Portal in Containern und Funktionen (Auftrag 6)
description: Auftrag 6 schliesst Teil 6 ab. Das Portal läuft als Image aus ECR in einem Service auf Fargate hinter dem Load Balancer, zwei Funktionen verarbeiten Uploads und beantworten eine HTTP API, alles als Erweiterung des Codes aus Teil 5.
sidebar:
  label: Auftrag 6
  order: 5
---

:::message[Simone Wyss]
«Wenn der Umzug neue Versionen ohne Unterbruch bringt und im Betrieb nicht mehr kostet, ziehen wir um. Zeig mir, dass das Portal weiterläuft, auch wenn eine Version schiefgeht. Und der Vorstand will seine Zahlen.»
:::

Auftrag 6 schliesst Teil 6 ab. Du baust die Übungen der [Kapitel 6.1](../ecr/) bis 6.4 zu einem Ganzen zusammen und ergänzt, was die Kapitel offen lassen. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus.

1. Baue das Image des Portals in CloudShell ([6.1 Bauen in CloudShell](../ecr/#bauen-in-cloudshell)).
2. Lege das Repository an und setze seine Lifecycle Policy ([6.1 Das Repository in ECR](../ecr/#das-repository-in-ecr)).
3. Melde Docker bei ECR an, pushe das Image und lies die Befunde des Scans ([6.1 Anmelden und pushen](../ecr/#anmelden-und-pushen), [6.1 Der Scan](../ecr/#der-scan)).
4. Kopiere die Module `service` und `functions`, verschiebe zuerst den Alarm in das Modul `service` und lösche erst dann das Modul `app`. Ergänze `propagate_tags` und die Variable `email`, wie es die Anforderungen unten verlangen ([6.2 Das Modul service](../fargate/#das-modul-service)).
5. Setze im Wurzelmodul `part = "6"`, ergänze die Variable `image_tag` und rufe die Module `service` und `functions` mit den Outputs `url` und `stats_url` auf ([6.2 Das Modul service](../fargate/#das-modul-service), [6.4 Die API im Code](../api/#die-api-im-code)).
6. Baue den Stack mit `tofu init` und `tofu apply` auf und bestätige danach die Mail von AWS. Während der Aufbau läuft, liest du die [Kapitel 6.2](../fargate/) bis 6.4 ([6.2 Aufbauen und beobachten](../fargate/#aufbauen-und-beobachten)).
7. Löse die Übung «Tasks und Ziele» ([6.2 Aufbauen und beobachten](../fargate/#aufbauen-und-beobachten)).
8. Löse die Übung «Version ohne Image» und kehre nach drei Minuten zu `1.0.0` zurück ([6.2 Der Circuit Breaker](../fargate/#der-circuit-breaker)).
9. Lade eine Datei über das Portal hoch und lies das Log der Funktion `files` ([6.3 Der Auslöser von S3](../lambda/#der-auslöser-von-s3)).
10. Lies den Abschnitt zu den anderen Auslösern und löse die Übung «Aufruf mit der CLI» ([6.3 Andere Auslöser](../lambda/#andere-auslöser)).
11. Frage `/stats` mit `curl` ab, löse die Übung «CORS im Browser» und lies den Abschnitt zur Drosselung ([6.4 Die API im Code](../api/#die-api-im-code), [6.4 CORS](../api/#cors), [6.4 Drosselung](../api/#drosselung)).
12. Rufe den Check auf, sobald ECS die Version mit `1.0.0` als `COMPLETED` meldet ([Check](#check)).
13. Schreibe `plan.txt` und baue den Stack mit `tofu destroy` ab. Während der Abbau läuft, schreibst du deine Antworten und gibst ab ([Abgabe](#abgabe), [Kosten und Aufräumen](#kosten-und-aufräumen)).

:::assignment
Das Portal läuft in Containern und Funktionen und erfüllt diese Anforderungen:

1. Das Image des Portals liegt im Repository `coe-abc-portal` in ECR, mit unveränderlichen Tags, Scan beim Push und einer Lifecycle Policy. Das Repository trägt die Tags `course=coe`, `owner` und `part=6`.
2. Das Portal läuft als Service `coe-abc-portal` im Cluster `coe-abc` auf Fargate, mit zwei Tasks in zwei Zonen hinter dem Load Balancer. Die Tasks nutzen `LabRole` und schreiben ihre Logs nach CloudWatch. Der Circuit Breaker ist mit Rollback eingeschaltet. Die Auto Scaling Group aus Teil 5 gibt es nicht mehr.
3. Die Funktion `coe-abc-files` trägt jede neue Datei unter `uploads/` mit ihrer Prüfsumme in die Tabelle `coe-abc-events` ein. Die Funktion `coe-abc-stats` beantwortet `GET /stats` der HTTP API `coe-abc-api`, mit CORS nur für die Adresse des Portals und mit Drosselung. Beide Funktionen reservieren zusammen höchstens zehn Umgebungen.
4. Alles ausser dem Repository entsteht aus deinem Code in `tofu/`. Jede Ressource trägt die Tags `course=coe`, `owner` und `part=6`, auch die Tasks. Der Alarm `coe-abc-unhealthy` aus Auftrag 5 überwacht die neue Zielgruppe und meldet sich an deine bestätigte Mail-Adresse.
5. Application Auto Scaling steuert die Zahl der Tasks mit Target Tracking auf die durchschnittliche CPU, mit mindestens zwei und höchstens vier Tasks. (Vertiefung)
:::

An zwei Stellen findest du keinen fertigen Code in den Kapiteln. `default_tags` erreicht den Service, nicht aber die Tasks, die er startet. Das Argument `propagate_tags` des Services kopiert seine Tags auf jeden neuen Task. Den Alarm verschiebst du aus dem alten Modul `app` in das Modul `service`, bevor du das alte Modul löschst. Dort braucht er die Variable `email`, die du im Wurzelmodul weitergibst. Machst du die Vertiefung mit Anforderung 5, beschreibt [Kapitel 6.2](../fargate/) Ziel und Richtlinie in Worten, den Code schreibst du selbst. Vergiss dann `ignore_changes` für `desired_count` nicht.

## Check

Der Check `part6` prüft die Anforderungen 1 bis 4. Er liest den State im Bucket und prüft die Tags jeder Ressource darin. Dazu prüft er Repository, Lifecycle Policy, Service, Aufgabendefinition, Tasks, Ziele und Alarm, die beiden Funktionen mit ihren Auslösern und die API mit CORS und Drosselung. Er sucht in der Tabelle einen Eintrag der Funktion `files` aus den letzten sieben Tagen und ruft `/stats` mit der Herkunft des Portals auf. CloudTrail muss zeigen, dass Service, Funktionen und API aus OpenTofu stammen. Zum Schluss ruft der Check `/status` sechsmal über den Load Balancer auf und erwartet Antworten von mindestens zwei Tasks.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part6
```

Lade vor dem Check eine Datei über das Portal hoch, damit die Tabelle einen Eintrag der Funktion enthält. CloudTrail zeigt ein Ereignis erst bis zu 15 Minuten nach dem Aufruf. Rufe den Check nach einem Neuaufbau darum erst auf, wenn das Portal eine Weile läuft. Rollt ECS gerade eine neue Version aus, laufen mehr Tasks als gewünscht. Warte dann, bis ECS die Version als `COMPLETED` meldet. Der Scan des Images und das Autoscaling aus Anforderung 5 erscheinen als Hinweise ohne Bewertung.

## Fragen

Beantworte diese Fragen in eigenen Worten, jede in wenigen Sätzen. Die Frage mit dem Zusatz «Vertiefung» ist freiwillig:

1. Der Verein will an jedem Monatsersten aus den Ereignissen einen Bericht erstellen, was rund zwei Minuten dauert. Würdest du dafür EC2, Fargate oder Lambda wählen? Begründe mit Laufzeit, Kosten und Aufwand im Betrieb.
2. Was ist ein Kaltstart? Wie lange dauerte er bei deinen Funktionen? Warum stört er bei `/stats` kaum?
3. Beide Rollen deiner Tasks sind `LabRole`. Was dürfte das Portal damit, was es nicht braucht? Welche Rechte bekäme seine Task-Rolle in einem eigenen Konto? (Vertiefung)

## Abgabe

In deinem Abgabe-Repo liegt der Ordner `tofu/` mit deinem Code und der Datei `.terraform.lock.hcl`, ohne `.terraform/`, ohne State und ohne die Archive in `build/`. Im Ordner `part6/` liegen der Bericht des Checks, deine Antworten in `answers.md` und die Ausgabe von `tofu plan` in `plan.txt`, die keine Änderungen zeigt. Den Bericht lädst du in CloudShell mit «Actions» › «Download file» herunter, sein Pfad steht am Ende der Ausgabe des Checks. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, welche und wofür.

```bash
cd ~/coe-abc/tofu
mkdir -p ../part6
tofu plan -no-color > ../part6/plan.txt
cd ~/coe-abc
echo "tofu/modules/functions/build/" >> .gitignore
git add .gitignore tofu part6
git status
git commit -m "Auftrag 6"
git tag part6
git push origin main part6
```

Prüfe vor dem Commit mit `git status`, dass weder `terraform.tfstate` noch die Ordner `.terraform/` und `build/` dabei sind. Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part6-2`. Es zählt das neueste.

## Kosten und Aufräumen

Eine Stunde mit dem ganzen Stack kostet so viel wie in Teil 5. Die beiden Tasks mit ihren öffentlichen Adressen, der Load Balancer und die Datenbank kosten für jede Stunde, die sie laufen. Funktionen und API kosten nur pro Aufruf und fallen bei den wenigen Aufrufen des Auftrags kaum ins Gewicht. Der Auftrag bleibt günstig, wenn du ihn in einem Termin erledigst und mit `tofu destroy` beendest. Das Repository in ECR kostet für den Speicher seiner Images pro Gigabyte und Monat, auch nach dem Abbau.

Nach der Abgabe baust du den Stack mit `tofu destroy` ab. Code, Repository, der Bucket mit dem State, der Bucket mit den Dateien und die zwei neusten Snapshots bleiben für Teil 7. Lösche ältere Snapshots wie in [Kapitel 5.4](../../iac/rebuild/) und starte das Aufräumskript ohne `--delete`, um nachzusehen, was noch pro Stunde kostet.

```bash
cd ~/coe-abc/tofu
tofu destroy
python3 ~/coe/tools/cleanup.py
```
