---
title: Arbeitsplatz einrichten (Auftrag 0)
description: Auftrag 0 schliesst Teil 0 ab. Ein Bucket mit den Tags des Kurses, angelegt mit der AWS CLI auf deinem Laptop, ein erfüllter Check in CloudShell und die erste Abgabe in deinem Abgabe-Repo.
sidebar:
  label: Auftrag 0
  order: 5
---

:::message[Simone Wyss]
«Bevor du am Portal arbeitest, möchte ich sicher sein, dass dein Arbeitsplatz steht. Zeig mir, dass du von deinem Laptop aus in deinem Konto arbeitest und dass ich deine Arbeit in deinem Repo finde.»
:::

Auftrag 0 schliesst Teil 0 ab. Du richtest deinen Arbeitsplatz fertig ein und gibst zum ersten Mal ab. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus. Die erste Sitzung umfasst Teil 0 und danach Teil 1, dessen Schritte unter [Auftrag 1](../../basics/assignment/#weg-durch-den-kern) stehen.

1. Lies, wie das Praktikum aufgebaut ist, worum es im Fall geht und welche Regeln für KI-Werkzeuge gelten ([0.1 Kursüberblick](../overview/), [0.1 Der Fall](../overview/#der-fall), [0.1 KI-Werkzeuge](../overview/#ki-werkzeuge)).
2. Nimm die Einladung von AWS Academy an und starte dein Learner Lab zum ersten Mal ([0.2 Das Konto im Learner Lab](../lab/#das-konto-im-learner-lab)).
3. Lies die Abschnitte zu Sitzungen, Budget und Einschränkungen des Labs und löse die Übung «Lab starten» ([0.2 Sitzungen und Timer](../lab/#sitzungen-und-timer), [0.2 Das Budget](../lab/#das-budget), [0.2 Einschränkungen](../lab/#einschränkungen)).
4. Installiere die Werkzeuge auf deinem Laptop und richte unter Windows Git Bash ein ([0.3 Werkzeuge auf dem Laptop](../tools/#werkzeuge-auf-dem-laptop), [0.3 Git Bash unter Windows](../tools/#git-bash-unter-windows)).
5. Hole das Kursrepo auf den Laptop und schreibe die Schlüssel der Sitzung mit `coe-creds.py` in das Profil `coe` ([0.3 Das Profil coe](../tools/#das-profil-coe)).
6. Richte CloudShell mit dem Kursrepo und deinem Code ein und starte den Check `start` ([0.3 CloudShell](../tools/#cloudshell)).
7. Lege dein Abgabe-Repo an, gib deiner Lehrperson Zugriff, klone es auf deinen Laptop und löse die Übung «Arbeitsplatz» ([0.3 Das Abgabe-Repo](../tools/#das-abgabe-repo)).
8. Lege auf deinem Laptop den Bucket mit den drei Tags an und finde ihn über seine Tags ([0.4 Ein Bucket mit Tags](../tags/#ein-bucket-mit-tags), [0.4 Ressourcen mit einem Tag finden](../tags/#ressourcen-mit-einem-tag-finden)).
9. Lies, was im Leerlauf kostet, starte in CloudShell den Probelauf des Aufräumskripts und schliesse damit die Übung «Bucket mit Tags» ab. Den Bucket lässt du für den Auftrag stehen ([0.4 Kosten im Leerlauf](../tags/#kosten-im-leerlauf), [0.4 Aufräumen mit dem Skript](../tags/#aufräumen-mit-dem-skript)).
10. Starte den Check `part0` in CloudShell. Kennt CloudTrail den Bucket noch nicht, machst du mit Teil 1 weiter und startest den Check später noch einmal ([Check](#check)).
11. Beantworte die Frage und gib den Auftrag ab ([Frage](#frage), [Abgabe](#abgabe)).
12. Lösche den Bucket nach der Abgabe mit dem Aufräumskript ([Kosten und Aufräumen](#kosten-und-aufräumen)).
13. Was im Unterricht nicht fertig wird, machst du zu Hause fertig. Teil 2 baut auf deinem Arbeitsplatz auf.

:::assignment
Dein Arbeitsplatz erfüllt diese Anforderungen:

1. Auf deinem Laptop arbeitet die AWS CLI mit dem Profil `coe` in deinem Learner Lab.
2. In us-east-1 liegt ein Bucket, dessen Name mit `coe-` und deinem Code beginnt.
3. Der Bucket trägt die Tags `course=coe`, `owner` mit deinem Code und `part=0`.
4. Du hast den Bucket mit der AWS CLI auf deinem Laptop angelegt, nicht in der Konsole und nicht in CloudShell.
5. In CloudShell liegt das Kursrepo und `COE_CODE` enthält deinen Code.
6. Dein Abgabe-Repo `coe-` mit deinem Code ist privat und deine Lehrperson kann es lesen.
:::

## Check

Den Check startest du in CloudShell. Er prüft deine Rolle, die Region, den Bucket und seine Tags. Für die letzte Zeile fragt er CloudTrail, wer den Bucket angelegt hat. CloudTrail zeichnet jeden Aufruf an AWS auf, mit Zeit, Rolle und dem Werkzeug, das ihn geschickt hat. Die AWS CLI nennt sich dort selbst und verrät auch, ob sie in CloudShell lief.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part0
```

Jede Zeile mit `[x]` ist erfüllt, eine Zeile mit `[ ]` nennt darunter, was fehlt. Ein neues Ereignis zeigt CloudTrail erst nach einigen Minuten. Meldet die letzte Zeile, dass CloudTrail den Bucket noch nicht kennt, wartest du deshalb kurz und startest den Check noch einmal. Den Check darfst du beliebig oft wiederholen, abgegeben wird ein Bericht, in dem alle Zeilen erfüllt sind.

## Frage

Beantworte diese Frage in eigenen Worten und in wenigen Sätzen.

Deine Sitzung endet, während in deinem Konto eine Instanz, ein NAT-Gateway und eine Datenbank von RDS laufen. Was geschieht mit jeder der drei Ressourcen bis zur nächsten Sitzung? Was bedeutet das für dein Budget?

## Abgabe

In deinem Abgabe-Repo legst du den Ordner `part0/` an. Darin liegen der Bericht des Checks und deine Antwort in `answers.md`. Den Bericht lädst du in CloudShell mit «Actions» › «Download file» herunter, sein Pfad steht am Ende der Ausgabe des Checks. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, wofür. Dann setzt du das Tag `part0` und lädst es hoch:

```bash
cd ~/coe-abc
git add part0
git commit -m "Auftrag 0"
git tag part0
git push origin main part0
```

Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part0-2`. Es zählt das neueste.

## Kosten und Aufräumen

Der Auftrag kostet praktisch nichts. Ein leerer Bucket hat keine Speicherkosten, S3 verrechnet nur die wenigen Anfragen. Nach der Abgabe löschst du den Bucket mit dem Aufräumskript, zuerst mit dem Probelauf, dann mit `--delete`.

```bash
python3 ~/coe/tools/cleanup.py
python3 ~/coe/tools/cleanup.py --delete
```
