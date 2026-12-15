---
title: Screencast und Dokumentation
description: Was dein Screencast in höchstens fünf Minuten zeigt, wie du ihn aufnimmst und ablegst und wie du die README von ein bis zwei Seiten nach der Vorlage schreibst.
sidebar:
  order: 9
---

Ein Gespräch über dein Projekt gibt es nicht. Deine Lehrperson sieht dein Projekt im Screencast und liest die README. Zusammen mit den Berichten des Checks belegen sie die Pflichtblöcke und die Qualität.

## Der Screencast

Der Screencast dauert höchstens fünf Minuten. Du sprichst dazu, die Kamera ist freiwillig. Was nach fünf Minuten kommt, zählt nicht. Diese vier Teile gehören hinein:

1. Die Architektur anhand des Bildes aus deiner README.
2. Die Abnahmekriterien deiner Idee, live im Browser, in der CLI oder in der Konsole.
3. Das Ergebnis des Tests und die Mail des Alarms, den du ausgelöst hast.
4. Ein Entscheid, den du begründest.

Nimm den Screencast im zweiten Termin in Abschnitten auf, solange dein Stack läuft. Wartezeiten schneidest du heraus. `tofu apply` und `tofu destroy` musst du nicht zeigen, sie belegen die Berichte des Checks. Achte darauf, dass im Bild keine Zugangsdaten zu sehen sind, weder die Schlüssel aus «AWS Details» noch ein Passwort aus Secrets Manager.

Lege das Video auf dem Speicher ab, den deine Schule dafür vorsieht. Gib deiner Lehrperson Zugriff darauf und setze den Link in die README. Ins Abgabe-Repo gehört nur der Link, nicht das Video.

## Die README

Die README dokumentiert dein Projekt auf ein bis zwei Seiten. Sie liegt als `project/README.md` in deinem Abgabe-Repo und folgt der Vorlage aus dem Kursrepo unter `templates/project/de/README.md`. Schreib knapp, aber so, dass eine Fachperson deine Lösung versteht und jeden Schritt ausserhalb von OpenTofu findet.

::code{file="templates/project/de/README.md"}

Das Bild der Architektur zeichnest du mit einem Werkzeug deiner Wahl und legst es als PNG oder SVG neben die README. Es zeigt die Dienste, die Netze und den Weg der Daten so, wie dein Code sie anlegt.

Die Tabelle des Tests stellt jede Grenze deiner Idee neben deinen Messwert. Die Tabelle der Kosten stellt die Schätzung pro Monat neben die Kosten im Lab. Diese liest du wie in [Kapitel 7.4](../../operations/costs/) im Cost Explorer ab. Den zweiten Termin zeigt Cost Explorer erst am nächsten Tag. Fehlt er dir bei der Abgabe, rechnest du ihn mit den Kosten pro Stunde, die du im ersten Termin gemessen hast.

Mindestens zwei Entscheide und zwei Lessons Learned gehören in die README. Sie machen den Unterschied zwischen einer knappen und einer guten README. Ein Entscheid nennt, was du hättest anders machen können und warum du es so gemacht hast. Bei den Lessons Learned beschreibst du konkrete Fälle statt allgemeiner Einsichten. «OpenTofu ist mächtig» sagt wenig. Mehr sagt ein Fall wie «S3 lehnte die Regel für die Replikation ab, solange der Bucket im Ziel keine Versionierung hatte. Den Grund fand ich erst im Fehlertext von `tofu apply`.»

Die KI-Deklaration gehört auch dann in die README, wenn du keine KI-Werkzeuge verwendet hast. Dann schreibst du «keine».
