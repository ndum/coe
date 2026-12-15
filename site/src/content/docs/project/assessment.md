---
title: Bewertung
description: Wann du das Praktikum besucht hast, wie die acht Aufträge zählen und wie dein Projekt seine Note bekommt.
sidebar:
  order: 1
---

Das Praktikum endet mit dem Resultat «besucht» oder «nicht besucht». Besucht hast du es, wenn alle acht Aufträge bestanden sind und dein Projekt mindestens die Note 4,0 erreicht. Eine Note bekommt nur das Projekt, die Aufträge sind bestanden oder nicht bestanden.

| Teil | Was zählt | Ergebnis |
|---|---|---|
| Aufträge 0 bis 7 | Bericht des Checks und Antworten auf die Fragen | bestanden oder nicht bestanden |
| Projekt | Pflichtblöcke, Qualität und Erweiterung nach dem [Bewertungsraster](../rubric/) | Note von 1 bis 6 |
| Praktikum | alle Aufträge bestanden und Projektnote mindestens 4,0 | besucht oder nicht besucht |

Aufträge und Projekt löst du allein. Gemeinsam lernen und zusammen Fehler suchen ist erwünscht, deinen Code und deine Antworten schreibst du aber selbst.

## Aufträge

Jeder Auftrag nennt seine Anforderungen, einen Check und zwei bis drei Fragen. Bestanden ist er, wenn der Bericht des Checks alle Zeilen erfüllt und deine Antworten die Fragen in eigenen Worten richtig beantworten. Den Bericht und die Antworten legst du in deinem Abgabe-Repo in den Ordner des Teils, etwa `part3/`. Abgegeben ist der Auftrag mit einem Git-Tag wie `part3`.

Fehlt etwas, sagt dir deine Lehrperson, was. Du verbesserst den Auftrag und setzt ein weiteres Tag wie `part3-2`, es zählt das neueste. Die Fristen legt deine Lehrperson fest. Spätestens bei der Abgabe des Projekts müssen alle Aufträge bestanden sein. Mit dem Projekt darfst du aber schon vorher beginnen.

## Projekt

Das Projekt bewertet deine Lehrperson nach dem [Bewertungsraster](../rubric/) in drei Stufen:

1. Die sieben Pflichtblöcke aus [Das Projekt](../overview/#die-sieben-pflichtblöcke) sind die Grundlage. Sind alle erfüllt und gezeigt, hast du die Note 4,0.
2. Sieben Qualitätskriterien geben je 0 bis 3 Punkte, zusammen höchstens 21. Sie heben die Note bis 5,0.
3. Eine Erweiterung aus der Liste deiner Projektidee gibt 0 bis 3 Punkte. Erst sie hebt die Note über 5,0.

Die Note ist 4 + Qualitätspunkte / 21 + Punkte der Erweiterung / 3, gerundet auf eine Dezimale. Mit 14 Qualitätspunkten und 2 Punkten für die Erweiterung ergibt das 4 + 0,67 + 0,67 = 5,3.

Fehlt ein Pflichtblock, liegt die Note unter 4,0. Dann zählen nur die Blöcke, Qualität und Erweiterung zählen nicht. Die Note ist 1 + 3 × Blöcke / 7. Ein Block zählt 1, wenn er erfüllt und gezeigt ist. Ist er unvollständig oder nicht gezeigt, zählt er 0,5. Fehlt er ganz, zählt er 0. Ein fehlender Block ergibt so die Note 3,6. Was bei einer Projektnote unter 4,0 gilt, regelt deine Schule.

Der Check `project` prüft die lesbaren Abnahmekriterien deiner Projektidee und was dein Konto von den Pflichtblöcken zeigt. Sein Bericht hilft deiner Lehrperson bei der Bewertung. Die Note ergibt sich aber aus deiner Dokumentation, deinem Screencast und deinem Code.

## Abgabe

Alle Abgaben liegen in deinem privaten Abgabe-Repo `coe-abc`, das du in [Teil 0](../../start/tools/#das-abgabe-repo) angelegt hast. Deine Lehrperson kann es lesen.

| Abgabe | Ordner | Tag |
|---|---|---|
| Auftrag 0 bis 7 | `part0/` bis `part7/` | `part0` bis `part7` |
| Antrag für ein eigenes Projekt | `project/` | `proposal` |
| Projekt | `project/` | `project` |

Ein Tag hält fest, was zu diesem Zeitpunkt im Repo lag. Setzt du vor der Frist ein weiteres Tag wie `project-2`, zählt das neueste. Was du nach der Frist committest, zählt nicht mehr.

## KI-Werkzeuge

KI-Assistenten darfst du in den Aufträgen und im Projekt verwenden. Gib an, wofür du sie eingesetzt hast, bei einem Auftrag am Ende von `answers.md`, im Projekt in der README. Gib nur ab, was du selbst erklären kannst. Die Regeln stehen im [Kursüberblick](../../start/overview/#ki-werkzeuge).
