---
title: Bewertungsraster
description: Die sieben Pflichtblöcke als Grundlage der Note 4,0, sieben Qualitätskriterien mit 0 bis 3 Punkten, die Erweiterung, die Formel der Note und die Note unter 4,0.
sidebar:
  order: 8
---

Deine Lehrperson bewertet dein Projekt in drei Stufen. Die Pflichtblöcke entscheiden, ob du die Note 4,0 erreichst. Die Qualitätskriterien heben die Note bis 5,0, die Erweiterung bis 6,0. Die Kriterien hängen nicht von der Architektur ab, ein Projekt mit Funktionen kann so viele Punkte erreichen wie eines mit Servern.

## Pflichtblöcke

Ein Block ist erfüllt, wenn dein Projekt die Abnahmekriterien deiner Idee für diesen Block erfüllt, beim eigenen Projekt die Kriterien deines Antrags. Gezeigt ist er, wenn du ihn im Screencast, in der README oder mit den Berichten des Checks so belegst, wie die Tabelle es nennt.

| Block | Erfüllt, wenn | Gezeigt mit |
|---|---|---|
| 1 Alles in OpenTofu | `tofu apply` baut den ganzen Stack aus dem Code im Repo, `tofu destroy` entfernt ihn bis auf Buckets, Repositories und Zertifikate aus der CLI. | Berichte des Checks mit und ohne `--final` |
| 2 Zugriff | Kein Port für die Verwaltung ist aus dem Internet offen, Datenspeicher sind privat, Geheimnisse liegen in Secrets Manager oder SSM. | Sicherheitskonzept in der README, Bericht des Checks |
| 3 Datenspeicher mit Backup | Ein verwalteter Datenspeicher hat ein Backup oder eine Versionierung. | Bericht des Checks, README |
| 4 Alarm und Logs | Ein Alarm meldet sich bei einem Topic, die Logs liegen mit Aufbewahrung in CloudWatch. | Mail des ausgelösten Alarms im Screencast, Bericht des Checks |
| 5 Test | Der Test deiner Idee liefert in einem Lauf Messwerte zu seinen ein oder zwei Grenzen. | Ergebnis im Screencast, Tabelle der Tests in der README |
| 6 Kosten | Die Schätzung mit dem Pricing Calculator und die gemessenen Kosten im Lab stehen nebeneinander. | Tabelle der Kosten in der README |
| 7 Dokumentation und Screencast | README von ein bis zwei Seiten nach der Vorlage, Screencast von höchstens fünf Minuten mit seinen vier Teilen. | README und Link zum Screencast |

## Qualitätskriterien

Jedes Kriterium gibt 0 bis 3 Punkte. Ein höherer Wert setzt voraus, was die tieferen verlangen.

| Kriterium | 0 Punkte | 1 Punkt | 2 Punkte | 3 Punkte |
|---|---|---|---|---|
| Begründung der Entscheide | Entscheide fehlen oder sind nur genannt. | Mindestens zwei Entscheide mit Gründen, aber ohne Alternativen. | Mindestens zwei Entscheide mit Alternativen und Gründen, die zum Fall passen. | Die Gründe sind mit Zahlen belegt, etwa mit Kosten, Messwerten oder Grenzen des Labs. |
| Sicherheit | Block 2 ist knapp erfüllt, die README begründet nichts. | Security Groups und Rechte sind eng gefasst und beschrieben. | Die Datenspeicher sind verschlüsselt und die README begründet, was aus dem Internet erreichbar ist und was nicht. | Das Sicherheitskonzept nennt die Risiken des Falls, wie die Lösung sie behandelt und welche offen bleiben. |
| OpenTofu-Code | Der Code läuft nur mit Handarbeit durch. | Der Code läuft mit `tofu apply` durch, ist aber schwer zu lesen. | Die Module aus den Teilen 5 bis 7 sind sauber erweitert, mit Variablen und Outputs und ohne fest eingetragene Werte wie Konto oder Code. | `tofu plan` zeigt nach dem Aufbau keine Änderungen, der Code ist formatiert, validiert und dort kommentiert, wo ein Entscheid nicht offensichtlich ist. |
| Test | Der Test fehlt oder hat kein Ergebnis. | Der Test lief, sein Ergebnis hat keine Zahlen. | Die Messwerte stehen in der Tabelle neben den Grenzen und sind mit ihnen verglichen. | Die Messmethode ist beschrieben und Abweichungen von der Erwartung oder von den Werten der Idee sind erklärt. |
| Betrieb | Der Alarm aus Block 4 ist nicht erklärt. | Die README erklärt, was der Alarm bewacht und warum seine Schwelle passt. Die Logs haben eine passende Aufbewahrung. | Dazu kommt ein kurzes Runbook für den Fehler, den der Alarm meldet. | Die gemessenen Kosten pro Stunde sind mit der Schätzung verglichen, die README nennt, was im Betrieb weiter zu überwachen ist. |
| Dokumentation | Teile der Vorlage fehlen. | Alle Teile sind da, aber knapp oder ungenau. | Vollständig auf ein bis zwei Seiten, das Bild der Architektur passt zum Code, die Lessons Learned sind konkret. | Die README nennt jeden Schritt ausserhalb von OpenTofu, sodass eine Fachperson die Lösung nachbauen kann. Die Quellen sind angegeben. |
| Screencast | Teile fehlen in den ersten fünf Minuten. | Alle vier Teile sind zu sehen, aber kaum erklärt. | Alle vier Teile sind gezeigt und in eigenen Worten erklärt. | Klar aufgebaut, mit Ergebnissen live und einem überzeugend begründeten Entscheid. |

## Erweiterung

Für eine Note über 5,0 baust du eine Erweiterung aus der Liste deiner Projektidee, beim eigenen Projekt die aus deinem Antrag. Jede Idee teilt ihre Erweiterungen in zwei Gruppen. Die Erweiterungen von etwa einer Stunde passen in den zweiten Termin, die längeren brauchen einen dritten. Die Erweiterung gibt 0 bis 3 Punkte.

| Punkte | Die Erweiterung |
|---|---|
| 0 | fehlt oder läuft nicht |
| 1 | ist gebaut, aber nicht gezeigt oder läuft nur teilweise |
| 2 | läuft und ist im Screencast gezeigt |
| 3 | ist dazu in der README begründet und mit einer Messung belegt |

Es zählt eine Erweiterung. Baust du zwei, zählt die bessere.

## Note

Sind alle sieben Pflichtblöcke erfüllt und gezeigt, ist die Note 4 + Qualitätspunkte / 21 + Punkte der Erweiterung / 3, gerundet auf eine Dezimale. Mit allen Punkten ergibt das genau 6,0.

| Qualitätspunkte | Erweiterung | Rechnung | Note |
|---|---|---|---|
| 14 | keine | 4 + 14/21 + 0/3 | 4,7 |
| 14 | 2 Punkte | 4 + 14/21 + 2/3 | 5,3 |
| 21 | 3 Punkte | 4 + 21/21 + 3/3 | 6,0 |

Fehlt ein Pflichtblock, zählen Qualität und Erweiterung nicht. Die Note ist dann 1 + 3 × Blöcke / 7, gerundet auf eine Dezimale. Ein Block zählt 1, wenn er erfüllt und gezeigt ist. Ist er unvollständig oder nicht gezeigt, zählt er 0,5. Fehlt er ganz, zählt er 0.

| Blöcke | Rechnung | Note |
|---|---|---|
| 6,5 | 1 + 3 × 6,5/7 | 3,8 |
| 6 | 1 + 3 × 6/7 | 3,6 |
| 5 | 1 + 3 × 5/7 | 3,1 |

Was bei einer Projektnote unter 4,0 gilt, regelt deine Schule.
