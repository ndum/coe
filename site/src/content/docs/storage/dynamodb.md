---
title: DynamoDB
description: Tabellen, Elemente und Schlüssel von DynamoDB, Query und Scan, On-Demand und bereitgestellte Kapazität, die Tabelle für die Ereignisse des Portals und die Wahl zwischen RDS und DynamoDB.
sidebar:
  order: 4
---

:::message[Simone Wyss]
«Ich möchte sehen, was im Portal geschieht, wer eine Datei hochlädt und wer eine Mitteilung schreibt. Ein Protokoll, das mitwächst, ohne dass wir dafür noch einen Server pflegen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Tabellen, Elemente und Attribute von DynamoDB beschreiben
- Partitions- und Sortierschlüssel für eine Abfrage wählen
- Query und Scan unterscheiden
- On-Demand und bereitgestellte Kapazität vergleichen
- Begründen, wann RDS und wann DynamoDB passt
:::

## Tabellen und Elemente

DynamoDB ist eine Datenbank für Schlüssel und Werte, für die du weder Server noch Instanzklassen wählst. Sie speichert Elemente in Tabellen. Ein Element ist eine Sammlung von Attributen und höchstens 400 KB gross. Ausser dem Schlüssel schreibt die Tabelle keine Spalten vor, jedes Element darf andere Attribute haben. AWS legt die Daten in mehreren Availability Zones einer Region ab. Programme sprechen DynamoDB wie S3 über eine API an, etwa mit `PutItem`, `GetItem`, `Query` und `Scan`.

## Schlüssel

Jedes Element hat einen Partitionsschlüssel. DynamoDB verteilt die Elemente nach diesem Schlüssel auf Partitionen. Ein optionaler Sortierschlüssel ordnet die Elemente innerhalb einer Partition. Zusammen bestimmen die beiden ein Element eindeutig.

Eine `Query` liest die Elemente eines einzigen Partitionsschlüssels, auf Wunsch nur einen Bereich des Sortierschlüssels. Sie ist schnell und kostet nur, was sie liest. Ein `Scan` liest dagegen die ganze Tabelle und kostet bei grossen Tabellen entsprechend viel. Den Schlüssel wählst du deshalb nach den Abfragen, die eine Anwendung braucht, nicht nach den Daten.

Das Portal schreibt jede Änderung als Ereignis in die Tabelle. Der Partitionsschlüssel `day` ist das Datum in UTC wie `2027-03-02`, der Sortierschlüssel `at` der Zeitpunkt mit einer kurzen Zufallszahl, damit zwei Ereignisse derselben Sekunde sich nicht überschreiben. Die Startseite fragt die Ereignisse des Tages mit einer einzigen `Query` ab, die neusten zuerst. Weil alle Ereignisse eines Tages in derselben Partition landen, wäre dieser Schlüssel für eine Anwendung mit Tausenden Schreibvorgängen pro Sekunde zu eng. Eine Partition nimmt höchstens 1000 Schreibeinheiten pro Sekunde an, für das Portal reicht das bei Weitem.

## Kapazität und Kosten

Im Modus On-Demand zahlst du pro Anfrage. Eine Schreibeinheit deckt ein Element bis 1 KB, eine Leseeinheit ein Element bis 4 KB. Eine Schreibeinheit kostet mehr als eine Leseeinheit. Dazu kommt der Speicher. Im Modus mit bereitgestellter Kapazität legst du fest, wie viele Einheiten pro Sekunde die Tabelle bewältigt. Diese Einheiten zahlst du pro Stunde, auch wenn niemand sie nutzt. Das lohnt sich bei gleichmässiger, gut bekannter Last. Für das Portal mit wenigen Ereignissen am Tag passt On-Demand.

## Die Tabelle des Portals

Beim Anlegen nennst du nur die Attribute des Schlüssels mit ihrem Typ, `S` steht für eine Zeichenkette.

```bash
aws dynamodb create-table --table-name coe-abc-events \
  --attribute-definitions AttributeName=day,AttributeType=S AttributeName=at,AttributeType=S \
  --key-schema AttributeName=day,KeyType=HASH AttributeName=at,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=3
aws dynamodb wait table-exists --table-name coe-abc-events
```

Mit `PORTAL_EVENTS_TABLE` schreibt das Portal seine Ereignisse in die Tabelle. Du trägst den Namen in der Shell auf der Instanz ein.

```bash
echo "PORTAL_EVENTS_TABLE=coe-abc-events" | sudo tee -a /etc/portal.env
sudo systemctl restart portal
```

Die Ereignisse von heute liest diese `Query`. `day` ist ein reserviertes Wort von DynamoDB, deshalb steht im Ausdruck der Platzhalter `#d`.

```bash
DAY=$(date -u +%F)
aws dynamodb query --table-name coe-abc-events --key-condition-expression '#d = :d' \
  --expression-attribute-names '{"#d": "day"}' --expression-attribute-values "{\":d\": {\"S\": \"$DAY\"}}" \
  --query 'Items[].[at.S,type.S,detail.S]' --output table
```

## RDS oder DynamoDB

| Frage | RDS mit PostgreSQL | DynamoDB |
|---|---|---|
| Wie sehen die Daten aus? | Tabellen mit festen Spalten und Beziehungen zwischen ihnen | Elemente mit einem Schlüssel und freien Attributen |
| Wie fragst du ab? | Mit SQL, auch über mehrere Tabellen hinweg | Über den Schlüssel mit `Query`, alles andere ist ein `Scan` |
| Was läuft und kostet? | Eine Instanz, die pro Stunde kostet, auch ohne Last | Nur die Anfragen und der Speicher |
| Wie wächst die Datenbank? | Mit einer grösseren Klasse und Kopien zum Lesen | Von selbst, ohne dass du etwas einstellst |
| Was passt im Portal? | Mitglieder und Mitteilungen | Ereignisse |

::::exercise[Ereignisse des Portals]
Lege die Tabelle an, trage sie im Portal ein und starte es neu. Schreibe im Portal eine Mitteilung und lade eine Datei hoch. Was zeigt die Startseite? Lies die Ereignisse mit der `Query` von oben. Wie liest du alle Ereignisse der letzten Woche?

:::solution
Die Startseite zeigt unter «Ereignisse von heute» die Mitteilung und den Upload mit Zeitpunkt und Instanz. Die `Query` liefert dieselben Ereignisse mit `at`, `type` und `detail`. Für eine Woche brauchst du sieben Abfragen, eine pro Tag, denn eine `Query` liest immer nur einen Partitionsschlüssel. Ein `Scan` mit Filter ginge auch, läse aber die ganze Tabelle.
:::
::::

::::exercise[Schlüssel wählen (Vertiefung)]
Die Treuhand Aaregg will jede Buchung mit Kundennummer, Datum und Betrag festhalten und alle Buchungen eines Kunden für einen Monat abfragen. Wähle Partitions- und Sortierschlüssel. Welche Wahl wäre schlecht und warum?

:::solution
Als Partitionsschlüssel passt die Kundennummer, als Sortierschlüssel das Datum mit einer Nummer der Buchung, etwa `2027-03-15#0042`. Die Buchungen eines Monats liefert dann eine `Query` mit der Bedingung `begins_with` auf `2027-03`. Schlecht wäre das Datum als Partitionsschlüssel, denn für einen Kunden müsstest du jeden Tag einzeln abfragen oder die ganze Tabelle scannen. Auch eine Buchungsnummer als Partitionsschlüssel taugt nicht, weil jede Abfrage nach Kunde oder Monat zum `Scan` würde.
:::
::::
