---
title: Kompetenzraster für Teil 1
description: Was du nach Teil 1 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 7
---

Mit diesem Raster schätzt du ein, ob du die Grundlagen von AWS für die nächsten Teile beherrschst. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 1 dient im Rahmenlehrplan vor allem den Kompetenzen B7.1 (ICT-Architektur beurteilen), B9.1 (Sicherheitskonzepte) und B15.5 (Nachhaltigkeit und Ethik).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| Regionen, Zonen und Edge-Standorte unterscheiden | Erkläre, warum das Portal ab Teil 4 in zwei Zonen läuft und nicht in zwei Regionen. | [Regionen und Zonen](../regions/#availability-zones) |
| eine Region begründet wählen | Nenne für den Webshop des Veloateliers je ein Argument für us-east-1 und für Zürich. | [Regionen und Zonen](../regions/#eine-region-wählen) |
| die geteilte Verantwortung für einen Dienst erklären | Sag für EC2 und RDS, wer das Betriebssystem aktualisiert und wer festlegt, wie lange Backups bleiben. | [Sicherheit und Rechte](../security/#geteilte-verantwortung) |
| Benutzer, Gruppen, Rollen und Richtlinien unterscheiden | Erkläre, warum die Schlüssel aus «AWS Details» nach der Sitzung nicht mehr gelten. | [Sicherheit und Rechte](../security/#iam) |
| eine Richtlinie mit minimalen Rechten schreiben und prüfen | Schreibe eine Richtlinie, die nur das Lesen eines Buckets erlaubt. Simuliere sie mit der CLI. | [Sicherheit und Rechte](../security/#minimale-rechte) |
| das passende Preismodell für eine Last wählen | Begründe, ob eine Auswertung über Nacht zu Spot passt. | [Kosten](../costs/#preismodelle) |
| die Kostentreiber einer Anwendung nennen | Nenne für das Portal die vier Arten von Kosten mit je einem Beispiel. | [Kosten](../costs/#kostentreiber) |
| eine Schätzung im Pricing Calculator erstellen und teilen | Erstelle eine Schätzung für eine Instanz t3.micro, teile sie und exportiere sie als JSON. | [Kosten](../costs/#der-pricing-calculator) |
| die Säulen des Well-Architected Framework nennen (Vertiefung) | Nenne die sechs Säulen mit je einem Designprinzip. | [Well-Architected](../well-architected/#das-framework) |
| Risiken im Well-Architected Tool lesen (Vertiefung) | Erkläre den Unterschied zwischen einem hohen Risiko und einem Entscheid, den ein Team bewusst trifft. | [Well-Architected](../well-architected/#das-well-architected-tool) |
| die Bekanntgabe von Personendaten ins Ausland beurteilen | Erkläre, unter welcher Bedingung Personendaten zu AWS in die USA gehen dürfen. | [Datenschutz und Datenhoheit](../data-protection/#daten-im-ausland) |
| die Wirkung des CLOUD Act einschätzen | Begründe, warum die Region Zürich allein nicht vor einer Herausgabe schützt. | [Datenschutz und Datenhoheit](../data-protection/#der-cloud-act) |
| Verschlüsselung nach dem Ort des Schlüssels einordnen | Sag für SSE-S3, einen eigenen Schlüssel in KMS und die Verschlüsselung vor dem Hochladen, wer die Daten lesen kann. | [Datenschutz und Datenhoheit](../data-protection/#verschlüsselung-und-eigene-schlüssel) |

In Teil 2 baust du das Mitgliederportal in einem eigenen Netz auf AWS.
