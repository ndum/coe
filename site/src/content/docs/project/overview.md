---
title: Das Projekt
description: Wie du dein Projekt wählst und in zwei Terminen baust, testest, dokumentierst und abgibst, die sieben Pflichtblöcke, Code und Tags, der Check, die Kosten und das Aufräumen.
sidebar:
  label: Projekt
  order: 2
---

:::message[Simone Wyss]
«Drei Mitglieder und die Genossenschaft selbst haben je eine Aufgabe, die über das Portal hinausgeht. Such dir eine davon aus oder bring eine eigene Idee mit, die der Genossenschaft hilft. Was du baust, muss der Vorstand abnehmen können. Es muss laufen und sicher sein. Und du zeigst, wie du es getestet hast und was es kostet.»
:::

Nach den Aufträgen setzt du ein Projekt um. Du wählst eine der vier Projektideen oder schlägst ein eigenes Projekt vor. Das Projekt füllt zwei Termine. Gibt es einen dritten Termin, reicht er für eine Erweiterung. Du beginnst nicht leer, denn jedes Projekt baut auf deinem Stack aus den Teilen 5 bis 7 auf. Das Projekt löst du allein. Beginnen darfst du, bevor alle Aufträge bestanden sind.

## Projektideen

| Idee | Für | Worum es geht |
|---|---|---|
| [A Webshop für Lastspitzen](../idea-a/) | Veloatelier Matte | Der Webshop läuft in zwei Zonen und wächst an einem Frühlingssamstag mit. |
| [B Belegverarbeitung mit Containern](../idea-b/) | Treuhand Aaregg | Belege kommen über eine API nach S3, ein Worker in Containern verarbeitet sie aus einer Queue. |
| [C Serverless-Anmeldeportal](../idea-c/) | Gemeinde Hinterbüel | Anmeldungen laufen über Funktionen und DynamoDB, jeden Morgen kommt ein Bericht. |
| [D Notfallwiederherstellung über zwei Regionen](../idea-d/) | Wolkenwerk Bern | Das Portal läuft nach dem Ausfall von us-east-1 in us-west-2 weiter. |

Die vier Ideen sind etwa gleich umfangreich. Für A bis C liefert der Kurs eine getestete Anwendung, D verwendet das Portal. Jede Idee beschreibt einen Kern, der in zwei Termine passt. Er beginnt mit Modulen aus den Teilen 5 bis 7. Die Infrastruktur schreibst du ganz in OpenTofu, die Anwendung darfst du erweitern. Statt einer Idee kannst du ein [eigenes Projekt](../own-project/) vorschlagen. Es braucht vor dem Start die Bewilligung deiner Lehrperson.

## Ablauf

Wähle deine Idee vor dem ersten Termin. Für A bis D brauchst du keine Bewilligung. Ein eigenes Projekt beantragst du vor dem letzten Termin der Teile und wartest, bis deine Lehrperson den Antrag bewilligt.

Der erste Termin beginnt mit [Kapitel 7.4](../../operations/costs/) [Kosten analysieren](../../operations/costs/). Dort liest du im Cost Explorer ab, was deine Aufträge gekostet haben. Dieselben Zahlen brauchst du im Projekt für den Block Kosten. Danach kopierst du die Module, mit denen deine Idee beginnt, schreibst deine Ergänzungen und baust den Kern in kleinen Schritten auf. Am Ende des ersten Termins ist das erreicht:

- Dein Code baut den Kern mit `tofu apply` auf und entfernt ihn mit `tofu destroy` wieder.
- Du hast die Mail mit dem Link für das Topic bestätigt.
- Der Check `project` mit dem Buchstaben deiner Idee erfüllt seine Zeilen.
- Die README enthält Architektur, Entscheide und Sicherheitskonzept. Diese Teile schreibst du, während `tofu apply` läuft.
- Der Stack ist abgebaut.

Im zweiten Termin baust du den Stack wieder auf, testest und gibst ab. Am Ende des zweiten Termins ist das erreicht:

- Der Test deiner Idee ist mit einem Lauf gemessen.
- Der Alarm hat sich gemeldet und seine Mail ist bei dir angekommen.
- Der [Screencast](../documentation/#der-screencast) ist aufgenommen, solange dein Stack lief.
- Die Berichte des Checks mit und ohne `--final` liegen in `project/`.
- Die [README](../documentation/#die-readme) ist fertig und das Tag `project` gesetzt.
- Der Stack ist abgebaut.

Was im Termin nicht fertig wird, schliesst du bis zum nächsten Termin ab. Gibt es einen dritten Termin, baust du darin eine Erweiterung. Jede Idee nennt auch Erweiterungen von etwa einer Stunde. Sie passen in den zweiten Termin, wenn dein Kern früh steht.

## Die sieben Pflichtblöcke

Jedes Projekt erfüllt diese sieben Blöcke. Jede Projektidee schreibt sie mit Abnahmekriterien aus, beim eigenen Projekt tust du das im Antrag.

1. Die ganze Infrastruktur entsteht mit `tofu apply` aus deinem Code und verschwindet mit `tofu destroy` vollständig. Die Konsole brauchst du nur zum Anschauen. Buckets legst du wie seit Teil 3 mit der AWS CLI an. OpenTofu liest sie mit `data "aws_s3_bucket"` und verwaltet ihre Einstellungen.
2. Jeder Zugriff ist auf das Nötige beschränkt. Kein Port für die Verwaltung ist aus dem Internet erreichbar, auf Server kommst du über Session Manager. Datenspeicher sind nicht öffentlich. In Code und Repo stehen keine Geheimnisse.
3. Mindestens ein verwalteter Datenspeicher wie RDS, DynamoDB oder S3 hat ein Backup oder eine Versionierung.
4. Mindestens ein Alarm meldet sich bei einem Topic mit deiner Mail-Adresse. Im zweiten Termin löst du ihn aus. Die Logs der Anwendung liegen mit einer Aufbewahrung in CloudWatch.
5. Ein Test mit einem Lauf misst die ein oder zwei Grenzen, die deine Idee nennt. Die README vergleicht die Messwerte in einer Tabelle mit den Grenzen.
6. Eine Schätzung mit dem Pricing Calculator nennt die Kosten des Betriebs pro Monat. Daneben stehen die Kosten, die dein Projekt im Lab wirklich verursacht hat.
7. Die README dokumentiert das Projekt auf ein bis zwei Seiten, ein Screencast von höchstens fünf Minuten zeigt es. Beides beschreibt die Seite [Screencast und Dokumentation](../documentation/).

Was ein erfüllter und gezeigter Block heisst und wie die Blöcke die Note bestimmen, steht im [Bewertungsraster](../rubric/).

## Code und Tags

Dein Code liegt im Abgabe-Repo unter `project/`, etwa in `project/tofu/`. Du beginnst mit den Modulen, die deine Idee nennt. Deinen eigenen Code findest du im Repo so, wie du ihn mit dem Tag eines Auftrags abgegeben hast. So holst du zum Beispiel den Stand von Teil 6 in den Ordner `project/tofu/`:

```bash
cd ~/coe-abc
mkdir -p project
git archive part6 tofu | tar -xf - -C project
```

Hast du einen Auftrag verbessert, nimmst du sein neustes Tag wie `part6-2`. Die Module des Kursrepos kopierst du wie in Teil 5 aus `~/coe/examples/tofu/modules`. Den State legst du in deinen Bucket aus Teil 5, unter einem Schlüssel, der mit `project/` beginnt. Brauchst du mehr als ein Wurzelmodul, bekommt jedes seinen eigenen Schlüssel.

```hcl
terraform {
  backend "s3" {
    bucket       = "coe-abc-tfstate-123456789012"
    key          = "project/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
```

Jede Ressource trägt die Tags `course=coe`, `owner` mit deinem Code und `part=project`. Am einfachsten setzt du sie wie in den Teilen 5 bis 7 über die `default_tags` des Providers:

```hcl
provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "project"
    }
  }
}
```

## Check

Der Check `project` liest dein Konto. Er findet dein Projekt über die Tags und die States unter `project/`. Er prüft, was das Konto von den Pflichtblöcken 1 bis 4 zeigt. Mit `--idea` und dem Buchstaben deiner Idee prüft er zusätzlich ihre lesbaren Abnahmekriterien. Für ein eigenes Projekt lässt du `--idea` weg.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py project --idea d
```

Nach dem Abbau prüft der Check mit `--final`, dass deine States keine Ressourcen mehr enthalten und in keiner Region mehr etwas läuft, das pro Stunde kostet. Er fragt einmal den Cost Explorer ab, dessen API jede Anfrage verrechnet. Beide Berichte legst du in `project/`. Sie helfen deiner Lehrperson bei der Bewertung, ersetzen aber weder README noch Screencast.

## Kosten und Aufräumen

Dein Budget ist für alle Aufträge und das Projekt vorgesehen, ein Teil davon als Reserve. Jede Projektidee nennt, was in einer Sitzung mit dem ganzen Stack kostet. Beende jede Sitzung mit `tofu destroy`. Load Balancer, Datenbanken und NAT-Gateways laufen sonst weiter, auch wenn das Lab deine Sitzung beendet.

Ist dein Budget aufgebraucht, deaktiviert AWS Academy dein Konto. Alles darin geht verloren, dein Code im Abgabe-Repo bleibt aber. Deine Lehrperson kann dich einmal in eine zweite Klasse mit neuem Budget aufnehmen, einen Anspruch darauf hast du nicht.

## Abgabe

Am Ende liegt in deinem Abgabe-Repo der Ordner `project/` mit diesen Dateien:

| Datei | Inhalt |
|---|---|
| `README.md` | die Dokumentation mit dem Link zum Screencast |
| `proposal.md` | nur beim eigenen Projekt, der bewilligte Antrag |
| `tofu/` und weitere Ordner | dein Code mit `.terraform.lock.hcl`, ohne `.terraform/` und ohne State |
| `project-….md` | der Bericht des Checks, solange der Stack läuft |
| `project-final-….md` | der Bericht des Checks nach dem Abbau |

Abgegeben ist das Projekt mit dem Tag `project`:

```bash
cd ~/coe-abc
git add project
git status
git commit -m "Projekt"
git tag project
git push origin main project
```

Prüfe vor dem Commit mit `git status`, dass weder ein State noch ein Ordner `.terraform/` dabei ist. Bis zur Frist deiner Lehrperson darfst du weitere Tags wie `project-2` setzen, es zählt das neueste. Baust du im dritten Termin eine Erweiterung, gibst du sie so ab.

## KI-Werkzeuge

KI-Assistenten darfst du auch im Projekt verwenden. In der README gibst du an, wofür du sie eingesetzt hast. Im Screencast erklärst du deine Lösung in eigenen Worten.
