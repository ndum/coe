---
title: Kosten
description: Die Preismodelle On-Demand, Savings Plans, Reserved Instances und Spot, die Kostentreiber, das Free Tier im Learner Lab, der Pricing Calculator, die eigene Cloud im Vergleich mit AWS, Support und Werkzeuge der Abrechnung.
sidebar:
  order: 3
---

:::message[Beat Kläy]
«Unsere Server haben wir einmal gekauft, seither zahlen wir Strom, Platz und deine Arbeitszeit. Bei AWS zahlt man offenbar für jede Stunde und jedes Gigabyte. Ich will verstehen, wovon die Rechnung abhängt, bevor wir einem Mitglied einen Preis nennen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Die Preismodelle von AWS unterscheiden und für eine Last das passende wählen
- Die Kostentreiber einer Anwendung benennen
- Eine Schätzung im Pricing Calculator erstellen, teilen und exportieren
- Die Kosten einer eigenen Cloud mit denen von AWS vergleichen
- Die Werkzeuge für Support und Abrechnung einordnen
:::

## Preismodelle

AWS verkauft dieselbe Rechenleistung zu verschiedenen Bedingungen. Je mehr du dich festlegst oder je mehr Unterbrechungen du hinnimmst, desto günstiger wird sie.

| Modell | So funktioniert es | Passt zu |
|---|---|---|
| On-Demand | Du zahlst die Laufzeit ohne Bindung, EC2 mit Linux pro Sekunde und mindestens eine Minute. | Wechselnder Last, Tests und allem im Learner Lab |
| Savings Plans | Du verpflichtest dich für ein oder drei Jahre zu einem festen Betrag pro Stunde und bekommst dafür einen Rabatt. | Stetiger Grundlast, auch wenn sich die Instanztypen ändern |
| Reserved Instances | Du reservierst einen Instanztyp für ein oder drei Jahre, ebenfalls mit Rabatt. | Stetiger Last mit festem Typ, auch für Datenbanken in RDS |
| Spot | Du nutzt freie Kapazität von AWS mit dem grössten Rabatt. AWS kann die Instanz mit zwei Minuten Vorwarnung zurückholen. | Arbeit, die eine Unterbrechung verträgt, etwa Auswertungen über Nacht |

Savings Plans und Reserved Instances bezahlst du ganz im Voraus, zum Teil im Voraus oder ohne Vorauszahlung. Im Learner Lab gibt es nur On-Demand. Für die Mitglieder von Wolkenwerk Bern lohnt sich ein Savings Plan erst, wenn eine Anwendung über ein Jahr stetig läuft.

## Kostentreiber

Fast jede Rechnung von AWS setzt sich aus vier Arten von Kosten zusammen.

| Kostentreiber | Einheit | Beispiele |
|---|---|---|
| Laufzeit | Stunden oder Sekunden | Instanz t3.small, Application Load Balancer |
| Speicher | GB pro Monat | Volume gp3, S3 Standard |
| Anfragen | Pro Anfrage oder pro Million | Anfragen an S3, Aufrufe von Lambda |
| Datenverkehr | Pro GB | Eingehend gratis, verrechnet zwischen Zonen in jede Richtung und ins Internet |

Für den Datenverkehr ins Internet gewährt AWS jeden Monat ein Freikontingent, zusammengezählt über alle Dienste und Regionen. Laufzeit und Speicher kannst du gut vorhersagen. Anfragen und Datenverkehr hängen von den Nutzerinnen und Nutzern ab und überraschen am ehesten.

## Free Tier und Learner Lab

Seit dem 15. Juli 2025 erhalten neue Konten bei AWS ein Guthaben und können mit ersten Schritten in einzelnen Diensten weiteres Guthaben verdienen. Wer den kostenlosen Plan wählt, kann damit sechs Monate lang arbeiten oder bis das Guthaben aufgebraucht ist. Danach schliesst AWS das Konto, wer innert 90 Tagen auf den bezahlten Plan wechselt, behält seine Daten. Ältere Konten behalten das frühere Free Tier mit Angeboten für zwölf Monate und dauerhaft kostenlosen Kontingenten. Ob das Free Tier für die Konten der AWS Academy gilt, sagen weder AWS noch das Readme des Learner Labs. Rechne im Kurs deshalb ohne es, jede Nutzung geht von deinem Budget ab.

## Der Pricing Calculator

Mit dem [AWS Pricing Calculator](https://calculator.aws/) schätzt du die Kosten einer Anwendung, bevor du sie baust. Er läuft im Browser und braucht keine Anmeldung. Für jeden Dienst wählst du die Region und die Werte deiner Last, etwa Anzahl und Typ der Instanzen, Gigabytes und Datenverkehr. Dienste fasst du in Gruppen zusammen, zum Beispiel eine Gruppe pro Region. Der Calculator rechnet die Kosten pro Monat und für zwölf Monate aus.

Mit «Share» bekommst du einen öffentlichen Link, der ein Jahr gültig bleibt. AWS speichert die Schätzung dafür auf seinen öffentlichen Servern, wer den Link kennt, kann sie lesen. Änderst du die Schätzung danach, erzeugst du beim Speichern einen neuen Link. Exportieren kannst du die Schätzung als CSV, PDF oder JSON. Der Export als JSON nennt die Regionen wie der Bildschirm, etwa «Europe (Zurich)».

Eine Schätzung ist so gut wie ihre Annahmen. Halte deshalb fest, woher deine Werte stammen, etwa aus Messungen oder aus der Erfahrung des Mitglieds.

## Eigene Cloud oder AWS

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Eine eigene Cloud verlangt zuerst Investitionen in Server, Netz und Einrichtung, danach laufen Betriebskosten für Strom, Platz, Wartung und Arbeitszeit. Bei AWS fallen fast nur Betriebskosten an, abgerechnet nach Verbrauch. Vergleichen lassen sich beide über die Gesamtkosten über mehrere Jahre, die Total Cost of Ownership. Dazu gehört auf beiden Seiten die Arbeitszeit des Plattform-Teams.

AWS lohnt sich, wo die Last stark schwankt oder nur kurz gebraucht wird, etwa für die Frühlingssamstage des Veloateliers. Eine stetige, gut ausgelastete Grundlast ist in der eigenen Cloud oft günstiger, besonders wenn die Server schon gekauft sind. Viele Organisationen kombinieren deshalb beides. Bei AWS kommen zudem Posten dazu, die in der eigenen Cloud anders anfallen. Dazu gehören der Support und der Datenverkehr ins Internet, den AWS pro GB verrechnet.

:::cc
In CC hast du die Kosten der eigenen Cloud in Investitionen und Betriebskosten gegliedert und Showback kennengelernt, siehe [Souveränität, Recht und Kosten](https://cc.ndum.ch/basics/sovereignty/#kosten). Für den Vergleich mit AWS brauchst du genau diese Gliederung.
:::

## Support und Abrechnung

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. AWS bietet Support in Stufen an, deren Preis vom Verbrauch abhängt. Seit Dezember 2025 heissen sie Basic, Business Support+, Enterprise Support und Unified Operations. Die früheren Pläne Developer, Business und Enterprise On-Ramp laufen am 1. Januar 2027 aus. Basic ist in jedem Konto enthalten. Für die anderen Stufen zahlt man den höheren von zwei Beträgen, einen Mindestbetrag pro Monat oder einen Anteil der monatlichen Kosten bei AWS. AWS verrechnet Business Support+ pro Konto. Hat ein Mitglied nur kleine Kosten bei AWS, ist der Anteil kleiner als der Mindestbetrag. Es zahlt dann den Mindestbetrag.

Für die Abrechnung bietet AWS mehrere Werkzeuge. Der Cost Explorer zeigt die Kosten der vergangenen Monate nach Dienst, Region oder Tag und schätzt die kommenden. AWS Budgets warnt per E-Mail, wenn Kosten eine Schwelle erreichen oder zu erreichen drohen. Cost Anomaly Detection meldet ungewöhnliche Ausschläge. Damit Kosten nach Mitglied aufgeteilt werden, aktiviert man Tags wie `owner` als Cost Allocation Tags. Im Learner Lab siehst du dein Budget oben im Lab, mit der Verzögerung aus [Kapitel 0.2](../../start/lab/).

::::exercise[Schätzung für eine kleine Webanwendung (Vertiefung)]
Erstelle im Pricing Calculator eine Schätzung für das Mitgliederportal, wie es in Teil 2 läuft. Es braucht in us-east-1 eine Instanz t3.micro mit Linux, die den ganzen Monat läuft, ein Volume gp3 mit 8 GB und eine öffentliche IPv4-Adresse. Was kostet das Portal pro Monat? Welcher Posten überrascht dich?

:::solution
Die Instanz kostet 730 Stunden mal ihren Preis pro Stunde, die öffentliche IPv4-Adresse ebenso. Das Volume kostet 8 GB mal den Preis pro GB und Monat. Der Calculator zählt die drei Posten zusammen. Überraschend ist meist die Adresse, die AWS getrennt von der Instanz pro Stunde verrechnet. Im Calculator findest du sie unter Amazon VPC, nicht unter EC2.
:::
::::

::::exercise[Preismodell wählen (Vertiefung)]
Welches Preismodell passt zu diesen Lasten? Das Mitgliederportal läuft seit einem Jahr Tag und Nacht. Die Treuhand Aaregg rechnet am Monatsende während einiger Stunden Auswertungen, die man neu starten kann. Der Webshop des Veloateliers braucht an Frühlingssamstagen dreimal so viele Server wie sonst.

:::solution
Für das Portal passt ein Savings Plan oder eine Reserved Instance über ein Jahr, weil die Last stetig und bekannt ist. Die Auswertungen der Treuhand vertragen Unterbrechungen und eignen sich für Spot. Die Spitzen des Veloateliers deckst du mit On-Demand und Auto Scaling ab, die Grundlast des Shops könnte ein Savings Plan tragen.
:::
::::
