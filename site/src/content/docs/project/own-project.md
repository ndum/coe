---
title: Eigenes Projekt
description: Was ein eigenes Projekt erfüllen muss, damit es in zwei Termine passt, wie du den Antrag schreibst und abgibst und wie deine Lehrperson ihn bewilligt.
sidebar:
  order: 7
---

Statt einer der vier Projektideen kannst du ein eigenes Projekt umsetzen. Es muss gleich viel verlangen wie die Ideen, dieselben sieben Pflichtblöcke erfüllen und wie sie in zwei Termine passen. Darum braucht es eine Bewilligung, bevor du mit dem Bauen beginnst.

## Kriterien

Ein eigenes Projekt erfüllt diese Kriterien:

1. Es löst ein Problem eines Mitglieds von Wolkenwerk Bern oder einer anderen Organisation, die du beschreiben kannst. Personendaten aus der Wirklichkeit verwendest du nicht.
2. Es baut auf deinem Stack aus den Teilen 5 bis 7 oder auf den Modulen in `examples/tofu/modules` auf. Die Anwendung läuft schon vor dem ersten Termin des Projekts, etwa eine Anwendung des Kurses, das Portal oder eine kleine eigene.
3. Es verwendet mindestens fünf Dienste von AWS aus mindestens drei Bereichen. Die Bereiche sind Compute, Daten, Netzwerk und Integration sowie Betrieb. Einer der Dienste ist ein verwalteter Datenspeicher wie RDS, DynamoDB oder S3. Höchstens ein Dienst ist neu, die Teile 2 bis 7 haben ihn nicht gebaut.
4. Es erfüllt die [sieben Pflichtblöcke](../overview/#die-sieben-pflichtblöcke). Der Antrag sagt für jeden Block, wie du ihn lösen willst. Dazu nennt er drei bis fünf Abnahmekriterien.
5. Es läuft im Learner Lab. Alle Dienste stehen auf der Liste des Labs und alles liegt in us-east-1 oder us-west-2. Wo ein Dienst eine Rolle braucht, nimmt er `LabRole`, eigene Rollen kannst du im Lab nicht anlegen.
6. Es passt in zwei Termine. `tofu apply` braucht vom leeren Konto aus höchstens 15 Minuten und keine Wartezeit auf AWS dauert länger als 15 Minuten. Der Test dauert höchstens 30 Minuten und löst einen Alarm aus. Eine Sitzung von drei Stunden bleibt günstig.
7. Es nennt eine Erweiterung von etwa einer Stunde. Sie hebt die Note über 5,0.

Deine Lehrperson achtet darauf, dass dein Projekt etwa gleich viel verlangt wie die vier Ideen. Eine statische Website in S3 erfüllt schon das dritte Kriterium nicht. Eine einzelne Instanz mit einer Anwendung zeigt zu wenig von dem, was du in den Teilen 2 bis 7 gelernt hast. Zu gross ist ein Stack wie der von Idee D, dessen Aufbau in us-east-1 im Test gut 17 Minuten dauerte.

## Antrag

Der Antrag hat höchstens eine Seite. Die Vorlage liegt im Kursrepo unter `templates/project/de/proposal.md`:

::code{file="templates/project/de/proposal.md"}

Lege den Antrag als `project/proposal.md` in dein Abgabe-Repo, die Skizze der Architektur als Bild daneben. Abgegeben ist er mit dem Tag `proposal`:

```bash
cd ~/coe-abc
git add project
git commit -m "Antrag für das Projekt"
git tag proposal
git push origin main proposal
```

Gib den Antrag vor dem letzten Termin der Teile ab, dem Termin von Teil 7. Die genaue Frist legt deine Lehrperson fest. Sie bewilligt den Antrag oder verlangt Änderungen. Änderst du ihn, setzt du ein weiteres Tag wie `proposal-2`. Erst mit der Bewilligung beginnst du zu bauen.

## Bewertung

Ein eigenes Projekt bewertet deine Lehrperson nach demselben [Bewertungsraster](../rubric/) wie die Projektideen. An die Stelle der Abnahmekriterien einer Idee treten die Kriterien aus deinem bewilligten Antrag. Für eine Note über 5,0 baust du die Erweiterung aus deinem Antrag.

Den Check `project` rufst du ohne `--idea` auf. Er prüft nur den allgemeinen Teil der Pflichtblöcke. Wie du deine Abnahmekriterien erfüllst, zeigst du in der README und im Screencast.
