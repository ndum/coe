---
title: Kompetenzraster für Teil 3
description: Was du nach Teil 3 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 6
---

Mit diesem Raster schätzt du ein, ob du Speicher und Datenbanken auf AWS sicher einsetzt. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 3 dient im Rahmenlehrplan vor allem den Kompetenzen B4.2 (aktuelle Technologien anwenden), B7.3 (technische Anforderungen) und B9.1 (Sicherheitskonzepte).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| Objekte in S3 ablegen und mit Präfixen ordnen | Lade eine Datei nach `uploads/` hoch und liste alles unter diesem Präfix auf. | [S3](../s3/#buckets-und-objekte) |
| eine Speicherklasse wählen | Begründe, welche Klasse für Protokolle passt, die zehn Jahre aufbewahrt und kaum gelesen werden. | [S3](../s3/#speicherklassen) |
| Versionierung und Lifecycle-Regeln einsetzen | Erkläre, was eine Löschmarkierung ist und wie du eine gelöschte Datei zurückholst. | [S3](../s3/#versionierung) |
| einen Bucket vor öffentlichem Zugriff schützen | Erkläre, was Block Public Access verhindert und was eine Bucket Policy zusätzlich regelt. | [S3](../s3/#öffentlicher-zugriff) |
| Dateien befristet freigeben (Vertiefung) | Erzeuge eine Presigned URL, die zehn Minuten gilt. | [S3](../s3/#presigned-url-mit-der-cli) |
| erklären, was RDS mir abnimmt | Nenne drei Aufgaben, die AWS bei RDS übernimmt. Welche drei bleiben bei dir? | [RDS](../rds/#eine-verwaltete-datenbank) |
| eine Datenbank privat anlegen | Erkläre, warum die Subnetzgruppe nur private Subnetze enthält und was die Gruppe `db` zulässt. | [RDS](../rds/#die-subnetzgruppe) |
| Backups und Multi-AZ unterscheiden | Erkläre, wovor Multi-AZ schützt und wovor nur ein Backup. | [RDS](../rds/#multi-az) |
| eine private Datenbank erreichen | Beschreibe den Weg von deinem Laptop zur Datenbank. | [RDS](../rds/#der-weg-zur-datenbank) |
| ein Geheimnis lesen und schützen | Nenne die Rechte, die das Portal für sein Passwort braucht. Erkläre, warum das Passwort nicht in User Data steht. | [Secrets Manager](../secrets/#rechte-zum-lesen) |
| die Folgen einer Rotation einschätzen | Erkläre, warum das Portal eine Rotation ohne Neustart übersteht. | [Secrets Manager](../secrets/#rotation) |
| Schlüssel für DynamoDB wählen (Vertiefung) | Wähle die Schlüssel für eine Tabelle, die alle Bestellungen eines Kunden nach Datum liefert. | [DynamoDB](../dynamodb/#schlüssel) |
| zwischen RDS und DynamoDB wählen | Begründe für zwei Fälle der Mitglieder, welche Datenbank passt. | [DynamoDB](../dynamodb/#rds-oder-dynamodb) |

In Teil 4 läuft das Portal auf mehreren Instanzen hinter einem Load Balancer und übersteht den Ausfall einer Zone.
