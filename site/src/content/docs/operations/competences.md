---
title: Kompetenzraster für Teil 7
description: Was du nach Teil 7 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 6
---

Mit diesem Raster schätzt du ein, ob du eine Anwendung auf AWS so betreibst, dass du Fehler bemerkst, Daten schützt, sie wiederherstellst und die Kosten kennst. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 7 dient im Rahmenlehrplan vor allem den Kompetenzen B9.1 (Sicherheitskonzepte), B14.4 (Betriebsrisiken) und B13.4 (Anforderungen aus dem Service-Management).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| die Logs einer Anwendung finden | Nenne, wo die Logs des Portals und seiner Funktionen liegen und warum dein Code ihre Log-Gruppen selbst anlegt. | [Logs und Audit](../logs/#aufbewahrung) |
| Logs abfragen | Schreibe eine Abfrage für Logs Insights, die die Anfragen pro Status zählt. | [Logs und Audit](../logs/#abfragen-mit-logs-insights) |
| aus Logs einen Alarm machen | Erkläre, warum der Metrikfilter die eigenen Zeilen des Portals nicht mitzählt. | [Logs und Audit](../logs/#metrikfilter-und-alarm) |
| Änderungen am Konto nachvollziehen | Nenne die Felder eines Ereignisses von CloudTrail, die zeigen, wer was mit welchem Programm geändert hat. | [Logs und Audit](../logs/#cloudtrail) |
| einen Trail einrichten | Begründe, wofür ein Trail neben dem Ereignisverlauf nötig ist. | [Logs und Audit](../logs/#ein-trail) |
| Schlüssel einordnen | Erkläre, was ein eigener Schlüssel gegenüber SSE-S3 bringt und was er kostet. | [Verschlüsselung mit KMS](../kms/#schlüssel-in-aws) |
| Envelope Encryption erklären | Beschreibe, was S3 beim Hochladen einer Datei mit SSE-KMS von KMS holt und was es speichert. | [Verschlüsselung mit KMS](../kms/#datenschlüssel) |
| eine Key Policy schreiben | Erkläre, warum die Key Policy eine Aussage für das Konto braucht. | [Verschlüsselung mit KMS](../kms/#der-eigene-schlüssel) |
| Daten mit einem eigenen Schlüssel schützen | Nenne, was mit den bestehenden Dateien geschieht, wenn du die Verschlüsselung des Buckets umstellst. | [Verschlüsselung mit KMS](../kms/#die-dateien-verschlüsseln) |
| einen Schlüssel sicher löschen | Beschreibe, was während der Wartezeit geschieht und was danach mit den Daten. | [Verschlüsselung mit KMS](../kms/#abschalten-und-löschen) |
| RPO und RTO bestimmen | Bestimme das RPO der Ereignisse mit der täglichen Sicherung und mit PITR. | [Backup und Wiederherstellung](../backup/#rpo-und-rto) |
| eine Tabelle wiederherstellen | Nenne, was eine wiederhergestellte Tabelle von der alten nicht übernimmt. | [Backup und Wiederherstellung](../backup/#pitr-für-die-tabelle) |
| Sicherungen planen | Begründe, warum der Tresor nicht im Stack liegt. | [Backup und Wiederherstellung](../backup/#aws-backup) |
| Kosten aufschlüsseln | Erkläre, warum du im Lab die Kosten über die Tage und nicht über die Tags den Teilen zuordnest. | [Kosten analysieren](../costs/#tags-als-kostenzuordnung) |
| eine Schätzung prüfen | Nenne zwei Gründe, warum die echten Kosten von einer Schätzung abweichen. | [Kosten analysieren](../costs/#schätzung-und-wirklichkeit) |

Nach Teil 7 folgt das Projekt. Du wählst eine der vier Ideen oder ein eigenes Projekt und baust es mit allem, was du in den Teilen 2 bis 7 gelernt hast.
