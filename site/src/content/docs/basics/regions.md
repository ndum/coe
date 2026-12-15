---
title: Regionen und Zonen
description: Regionen, Availability Zones und Edge-Standorte von AWS, die Wahl einer Region nach Latenz, Preis, Recht und Diensten, die Region Zürich und die zwei Regionen des Learner Labs.
sidebar:
  order: 1
---

:::message[Beat Kläy]
«Bevor ein Mitglied umzieht, will der Vorstand eine Entscheidungsgrundlage. Wo lägen unsere Daten, wer wäre wofür verantwortlich, was kostet es und was erlaubt das Gesetz? Fang mit der ersten Frage an. Wo stehen die Rechenzentren von AWS überhaupt?»
:::

:::goals
Nach diesem Kapitel kannst du:

- Regionen, Availability Zones und Edge-Standorte unterscheiden
- Erklären, warum eine Anwendung über mindestens zwei Zonen verteilt wird
- Eine Region nach Latenz, Preis, Recht und Diensten wählen
- Regionen und Zonen mit der CLI auflisten
:::

## Regionen

Eine Region ist ein geografisches Gebiet, in dem AWS mehrere Rechenzentren betreibt. Jede Region ist von den anderen getrennt. Was du in einer Region anlegst, bleibt dort, bis du es selbst in eine andere Region kopierst. Die meisten Dienste wie EC2 oder RDS arbeiten pro Region, einige wie IAM gelten für das ganze Konto. Jede Region hat einen Code wie `us-east-1` und einen Namen wie «US East (N. Virginia)». Im Dezember 2026 nennt AWS 39 Regionen mit 124 Availability Zones. Dazu gehören zwei Regionen für Behörden der USA, zwei in China und die AWS European Sovereign Cloud in Deutschland. Einem gewöhnlichen Konto stehen 34 Regionen offen.

Einige Regionen sind in einem Konto erst nutzbar, wenn jemand sie ausdrücklich freischaltet. Dazu gehört die Region Zürich mit dem Code `eu-central-2`. AWS hat sie am 8. November 2022 eröffnet, ihre drei Availability Zones liegen in der Umgebung von Zürich.

## Availability Zones

Eine Availability Zone besteht aus einem oder mehreren Rechenzentren mit eigener Stromversorgung, Kühlung und Netzanbindung. Jede Region hat mindestens drei Zonen, us-east-1 hat sechs, us-west-2 vier. Ein Brand oder ein Stromausfall trifft deshalb nur eine Zone. Eine Anwendung, die in zwei Zonen läuft, übersteht den Ausfall einer Zone. Das Portal baust du in Teil 4 so auf.

![Die Region us-east-1 in Nord-Virginia mit drei ihrer sechs Availability Zones us-east-1a, us-east-1b und us-east-1c. Jede Zone besteht aus einem oder mehreren Rechenzentren mit eigener Stromversorgung und Kühlung. Ein Netz mit geringer Latenz verbindet die Zonen, die Daten bleiben in der Region. Ab Teil 4 läuft das Portal in zwei Zonen, damit es den Ausfall einer Zone übersteht. Achte darauf, dass eine Zone mehr als ein Rechenzentrum sein kann.](../../../assets/figures/de/p1c1-regions.svg)

In älteren Konten ordnet AWS die Namen der Zonen wie `us-east-1a` jedem Konto einzeln zu, damit sich die Last auf die Zonen verteilt. Für Konten, die seit November 2025 eröffnet werden, ist die Zuordnung überall gleich. Sicher erkennst du eine Zone über alle Konten hinweg an ihrer ID wie `use1-az1`. Im Testkonto des Kurses gehörte zum Beispiel `us-east-1c` zur ID `use1-az4`.

## Edge-Standorte und Local Zones

Edge-Standorte sind Rechenzentren ausserhalb der Regionen. Über sie liefert der Dienst CloudFront Inhalte wie Bilder und Videos nahe bei den Nutzerinnen und Nutzern aus. Im Dezember 2026 nennt AWS über 750 solche Standorte, die auch Points of Presence heissen. Local Zones bringen ausgewählte Dienste wie EC2 näher an grosse Städte, jede gehört zu einer Region. Für die Mitglieder von Wolkenwerk Bern spielen beide im Kurs keine Rolle, du solltest sie aber kennen.

## Eine Region wählen

Für eine Anwendung wählst du die Region nach vier Fragen. Die Antworten widersprechen sich oft, dann wägst du ab.

| Kriterium | Frage | Beispiel bei Wolkenwerk Bern |
|---|---|---|
| Latenz | Wie nahe sind die Nutzerinnen und Nutzer? | Die Kundschaft des Veloateliers sitzt in der Schweiz. Zürich antwortet ihr schneller als Virginia. |
| Preis | Was kostet derselbe Dienst in dieser Region? | Eine Instanz t3.micro kostet in Zürich pro Stunde mehr als in us-east-1. |
| Recht | Wo dürfen die Daten liegen? | Die Daten der Praxis Rosenweg sollen die Schweiz nicht verlassen, mehr dazu in [Kapitel 1.5](../data-protection/). |
| Dienste | Gibt es alle nötigen Dienste und Instanztypen? | Nicht jede Region bietet jeden Dienst und jeden Instanztyp an. Das prüfst du, bevor du entscheidest. |

Im Learner Lab stehen nur us-east-1 und us-west-2 zur Verfügung. Der Kurs arbeitet deshalb in Virginia, auch wenn Wolkenwerk Bern im Betrieb eher Zürich wählen würde. Preise für Zürich vergleichst du ohne Konto mit dem Pricing Calculator aus [Kapitel 1.3](../costs/).

## Regionen und Zonen mit der CLI

Die CLI zeigt dir, welche Regionen es gibt und ob sie in deinem Konto offen sind. Mit `--all-regions` erscheinen auch die Regionen, die noch freigeschaltet werden müssen.

```bash
aws ec2 describe-regions --all-regions --query 'Regions[].[RegionName,OptInStatus]' --output table
aws ec2 describe-availability-zones --query 'AvailabilityZones[].[ZoneName,ZoneId,State]' --output table
```

`opt-in-not-required` heisst, dass die Region in jedem Konto offen ist, `not-opted-in`, dass sie erst freigeschaltet werden muss. Im Learner Lab kannst du keine Region freischalten. Fragst du dort die Zonen von Zürich ab, meldet AWS deshalb einen Fehler. Am 9. Dezember 2026 listete der erste Befehl im Testkonto 34 Regionen.

::::exercise[Regionen und Zonen (Vertiefung)]
Liste die Regionen und ihren Status auf. Zeige dann die Zonen von us-east-1 und mit `--region us-west-2` die Zonen von us-west-2. Vergleiche die IDs deiner Zonen mit jemandem aus der Klasse. Suche zum Schluss im Pricing Calculator oder auf der Preisseite von EC2 den Preis einer Instanz t3.micro in us-east-1 und in Zürich.

:::solution
Zürich `eu-central-2` hat den Status `not-opted-in`, us-east-1 und us-west-2 sind offen. us-east-1 hat sechs Zonen von `us-east-1a` bis `us-east-1f`, us-west-2 hat vier. Dieselbe ID gehört in jedem Konto zur selben Zone. In Konten, die vor November 2025 eröffnet wurden, kann derselbe Name dagegen eine andere Zone bezeichnen. Eine Instanz t3.micro mit Linux kostet in Zürich pro Stunde mehr als in us-east-1. Für einen Monat rechnest du den Preis pro Stunde mal 730 Stunden.
:::
::::
