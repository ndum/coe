---
title: Kompetenzraster für Teil 5
description: Was du nach Teil 5 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 6
---

Mit diesem Raster schätzt du ein, ob du Infrastruktur auf AWS als Code beschreibst, baust und wieder abbaust. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 5 dient im Rahmenlehrplan vor allem den Kompetenzen B4.6 (Entwicklungswerkzeuge), B4.2 (aktuelle Technologien anwenden) und B14.4 (Betriebsrisiken).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| Infrastruktur als Code von einer Folge von Befehlen unterscheiden | Erkläre, warum ein zweites `tofu apply` nichts ändert, ein zweiter Durchlauf deiner Befehle aus Teil 4 aber scheitert. | [OpenTofu mit AWS](../opentofu/#code-statt-befehle) |
| den Provider für AWS einrichten | Nenne, woher OpenTofu Schlüssel und Region nimmt und was nach dem Ende einer Sitzung geschieht. | [OpenTofu mit AWS](../opentofu/#der-provider) |
| alle Ressourcen markieren | Nenne zwei Ressourcen, die `default_tags` nicht erreicht. | [OpenTofu mit AWS](../opentofu/#tags-für-alles) |
| mit Data Sources lesen | Erkläre, was OpenTofu mit `LabRole` tut und was nie. | [OpenTofu mit AWS](../opentofu/#data-sources) |
| die Grenzen des Learner Labs umgehen | Beschreibe, wie ein Bucket in den Code kommt, obwohl `aws_s3_bucket` scheitert. | [OpenTofu mit AWS](../opentofu/#grenzen-des-learner-labs) |
| den State schützen | Begründe, warum der State nicht ins Git-Repo gehört und was die Versionierung des Buckets bringt. | [State](../state/#der-inhalt-des-states) |
| den State in einen Bucket verlegen | Nenne die Angaben im Block `backend` und was `use_lockfile` verhindert. | [State](../state/#das-backend) |
| eine bestehende Ressource übernehmen | Beschreibe, was ein Plan mit `-/+` bei einem Import bedeutet. | [State](../state/#bestehende-ressourcen-übernehmen) |
| Drift erkennen (Vertiefung) | Erkläre den Unterschied zwischen `tofu apply` und `tofu apply -refresh-only` nach einer Änderung in der Konsole. | [State](../state/#drift) |
| Code in Module aufteilen | Zeichne, welche Werte vom Modul `network` zu den Modulen `data` und `app` fliessen. | [Module und Variablen](../modules/#das-wurzelmodul) |
| Ressourcen ohne Neubau verschieben (Vertiefung) | Erkläre, was ohne `moved` mit der Tabelle geschehen wäre. | [Module und Variablen](../modules/#umzug-mit-moved) |
| eine Datenbank über den Abbau retten | Nenne die Angaben im Code, mit denen die Datenbank aus dem neusten Snapshot startet und beim Abbau einen neuen anlegt. | [Module und Variablen](../modules/#das-modul-data) |
| eine Sitzung mit zwei Befehlen führen | Zähle auf, was `tofu destroy` löscht und was bleibt. | [Abbauen und neu aufbauen](../rebuild/#abgebaut-und-geblieben) |
| Ressourcen mit Wartezeit erkennen | Nenne eine Ressource, deren Name nach dem Löschen belegt bleibt. Wie umgehst du das im Code? | [Abbauen und neu aufbauen](../rebuild/#ressourcen-mit-wartezeit) |

In Teil 6 läuft das Portal in Containern und Funktionen. Du baust dafür den Code dieses Teils weiter aus.
