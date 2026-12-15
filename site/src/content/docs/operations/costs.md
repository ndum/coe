---
title: Kosten analysieren
description: Die Kosten nach Dienst und Tag im Cost Explorer, Tags als Kostenzuordnung und ihre Grenzen im Lab, das Budget im Lab, Trusted Advisor, die Schätzung aus Teil 1 neben den echten Kosten und was nach dem Aufräumen bleibt.
sidebar:
  order: 4
---

Dieses Kapitel bearbeitest du zu Beginn des Projekts, in seiner ersten Sitzung. Für Auftrag 7 brauchst du es nicht.

:::message[Beat Kläy]
«In Teil 1 hast du dem Vorstand vorgerechnet, was ein Webshop bei AWS kosten würde. Jetzt läuft das Portal seit Wochen. Was hat es wirklich gekostet? Lag die Schätzung richtig? Und was kostet es uns, wenn du fertig bist und nur noch die Daten liegen?»
:::

:::goals
Nach diesem Kapitel kannst du:

- Die Kosten deines Kontos im Cost Explorer nach Dienst und Tag aufschlüsseln
- Erklären, wann Tags Kosten zuordnen und warum das im Lab nicht geht
- Budget und Trusted Advisor als weitere Quellen einordnen
- Eine Schätzung mit den echten Kosten vergleichen und Abweichungen begründen
- Ausrechnen, was nach dem Aufräumen noch kostet
:::

:::cc
In CC hast du mit einer Vollkostenrechnung bestimmt, was der eigene Cluster im Jahr kostet, mit Hardware, Strom und Arbeit, siehe [Vollkostenrechnung](https://cc.ndum.ch/operations/cost/#vollkostenrechnung). Dazu kam die Suche nach Ressourcen, die nichts tun und trotzdem kosten, siehe [Ungenutzte Ressourcen](https://cc.ndum.ch/operations/cost/#ungenutzte-ressourcen). Bei AWS liefert die Rechnung die Kosten pro Dienst fertig, die Arbeit bleibt aber in keiner Abrechnung von AWS sichtbar.
:::

## Cost Explorer

Der Cost Explorer zeigt die Kosten deines Kontos nach Dienst, Region, Verwendungsart oder Tag. In der Konsole öffnest du «Billing and Cost Management» und darin den Cost Explorer. Wähle als Zeitraum die Wochen des Kurses, als Granularität «Daily» und gruppiere nach «Service». Die Daten hinken bis zu einem Tag hinterher, was du heute gebaut hast, erscheint erst morgen.

Im Lab bezahlt das Guthaben deines Kurses jede Nutzung. AWS bucht deshalb zu jedem Betrag eine Gutschrift in gleicher Höhe. Ohne Filter zeigt der Cost Explorer nur Nullen. Wähle in der Konsole unter «Charge type» nur «Usage». Diesen Filter siehst du erst, wenn du die weiteren Filter aufklappst. Die Anfragen der CLI filtern dafür auf `RECORD_TYPE`.

Die Konsole kostet nichts. Die API des Cost Explorers verrechnet dagegen jede Anfrage. Ein Bericht mit der CLI ist trotzdem bequem, wenn du die Zahlen weiterverarbeiten willst. Diese Anfrage summiert die Kosten nach Dienst über den ganzen Zeitraum, das Ende zählt nicht mehr dazu:

```bash
aws ce get-cost-and-usage --time-period Start=2026-10-01,End=2026-12-11 \
  --granularity MONTHLY --metrics UnblendedCost \
  --filter '{"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Usage"]}}' \
  --group-by Type=DIMENSION,Key=SERVICE \
  --query 'ResultsByTime[].Groups[].[Keys[0],Metrics.UnblendedCost.Amount]' --output text \
  | awk -F'\t' '{sum[$1] += $2} END {for (s in sum) if (sum[s] >= 0.01) printf "%8.2f  %s\n", sum[s], s}' | sort -rn
```

Diese Anfrage zeigt die Summe pro Tag:

```bash
aws ce get-cost-and-usage --time-period Start=2026-12-01,End=2026-12-11 \
  --granularity DAILY --metrics UnblendedCost \
  --filter '{"Dimensions": {"Key": "RECORD_TYPE", "Values": ["Usage"]}}' \
  --query 'ResultsByTime[].[TimePeriod.Start,Total.UnblendedCost.Amount]' --output text
```

Im Testkonto des Kurses zeigten die beiden Anfragen am 11.12.2026 die Kosten des 9. und des 10. Dezembers. Am meisten kostete RDS, danach folgten «EC2 - Other», der Load Balancer und CloudWatch. Hinter «EC2 - Other» standen vor allem die Stunden eines NAT-Gateways und die CPU-Guthaben der Instanzen t3 im Lasttest, hinter CloudWatch das Dashboard und die Metriken. Für den 11. Dezember stand noch nichts da.

## Tags als Kostenzuordnung

Seit Teil 0 trägt jede Ressource die Tags `course`, `owner` und `part`. In einem eigenen Konto würdest du `part` in der Abrechnung als **Cost Allocation Tag** aktivieren. Danach kann der Cost Explorer die Kosten nach Teil gruppieren. Aktivieren kann so ein Tag nur das Verwaltungskonto einer Organisation oder ein Konto ohne Organisation. Es wirkt erst nach bis zu 24 Stunden und nur auf Kosten, die danach entstehen.

Dein Konto im Lab gehört als verknüpftes Konto zu einer Organisation. Schon `aws ce list-cost-allocation-tags` meldet deshalb «Linked account doesn't have access to cost allocation tags». Deine Kosten ordnest du nach Tagen den Teilen zu. Wann du welchen Auftrag abgegeben hast, zeigen die Tags in deinem Abgabe-Repo:

```bash
cd ~/coe-abc
git log --tags --simplify-by-decoration --format='%ad %D' --date=short
```

## Budget und Trusted Advisor

Das Budget oben im Lab kennst du aus [Kapitel 0.2](../../start/lab/). Es zeigt, was vom ganzen Betrag noch übrig ist. Dabei hinkt es acht bis zwölf Stunden hinterher. Es eignet sich, um das Ganze im Auge zu behalten. Woher die Kosten kommen, zeigt es nicht.

AWS Trusted Advisor prüft ein Konto gegen Empfehlungen von AWS, etwa ob Instanzen kaum ausgelastet sind, ob Volumes ohne Instanz herumliegen oder ob ein Kontingent bald erreicht ist. Welche Prüfungen er zeigt, hängt von der Supportstufe des Kontos ab. Mit Basic Support sind es die Kontingente und einige Prüfungen zur Sicherheit, die Prüfungen zur Kostenoptimierung gehören zu den höheren Stufen. Das Readme des Labs empfiehlt trotzdem, dort nach Einsparungen zu suchen. Im Test vom 13. Dezember 2026 zeigte die Konsole unter «Trusted Advisor» aber keine einzige Prüfung, sie meldete `AccessDeniedException` für `support:DescribeTrustedAdvisorChecks`. Auch die API lehnt das Lab ab. `aws trustedadvisor list-checks` meldet, die Supportstufe genüge nicht. `aws support describe-trusted-advisor-checks` erlaubt deine Rolle nicht.

## Schätzung und Wirklichkeit

In Auftrag 1 hast du einen Webshop mit zwei Instanzen t3.small, einem Load Balancer und einer Datenbank db.t4g.micro für einen ganzen Monat geschätzt. Das Portal in den Teilen 4 bis 6 hatte fast dieselben Bausteine, lief aber nur während deiner Sitzungen. Um Schätzung und Wirklichkeit zu vergleichen, rechnest du die gemessenen Kosten einer Stunde auf einen Monat mit 730 Stunden hoch und vergleichst sie Posten für Posten.

| Posten | Schätzung aus Teil 1 | Portal in Teil 6 |
|---|---|---|
| Rechenleistung | zwei Instanzen t3.small | zwei Tasks mit 0,25 vCPU und ihren öffentlichen Adressen |
| Load Balancer | ein Load Balancer mit 50 GB | ein Load Balancer |
| Datenbank | db.t4g.micro mit 20 GB gp3 | db.t4g.micro |

Die Beträge der Schätzung nimmst du aus deinem Export in `~/coe-part1/`, die gemessenen Kosten des Portals aus dem Cost Explorer. Abweichungen haben meist einfache Gründe. Eine Schätzung vergisst gern Posten wie die öffentlichen IPv4-Adressen, Snapshots, Logs oder den Schlüssel aus KMS. Die Last ist eine Annahme. Im Lab läuft der Stack zudem nur einige Stunden pro Woche statt 730 Stunden im Monat.

::::exercise[Kosten pro Teil]
Gruppiere im Cost Explorer die Kosten deines Kontos nach Dienst und Tag, vom Beginn des Kurses bis gestern. Ordne die Tage mit Hilfe der Tags in deinem Abgabe-Repo den Teilen 2 bis 7 zu. Welcher Teil hat am meisten gekostet? Welcher Dienst trägt am meisten dazu bei?

:::solution
Filtere wie oben auf «Usage» und gruppiere nach Dienst und Tag. An den Tagen von Teil 0 und Teil 1 kostet fast nichts. Ab Teil 3 kommt die Datenbank dazu, die auch gestoppt ihren Speicher kostet. Darum liegen die Teile 3 und 4 meist vorne, gefolgt von den Teilen 5 bis 7, in denen jede Sitzung mit `tofu destroy` endet. Der grösste Dienst ist meist RDS, danach folgen der Load Balancer, die öffentlichen IPv4-Adressen und CloudWatch. Im Testkonto des Kurses war RDS der grösste Posten. Ein vergessenes NAT-Gateway oder ein Load Balancer über Nacht fällt als einzelner teurer Tag auf.
:::
::::

## Nach dem Aufräumen

Am Ende von Auftrag 7 hast du alles abgebaut, was pro Stunde kostet. Einiges bleibt aber liegen, weil du es für das Projekt brauchst oder weil es auf das Löschen wartet. Es kostet nach seiner Grösse:

| Was bleibt | Kosten |
|---|---|
| Buckets für den State und die Dateien, S3 Standard | pro GB und Monat |
| Images im Repository von ECR | pro GB und Monat |
| Snapshots der Datenbank | pro GB und Monat |
| Schlüssel in KMS, solange er auf das Löschen wartet | nichts |

Wie gross jedes Stück ist, zeigte der Check `part7` mit `--final`. Den Bucket des Trails hast du gelöscht, denn seine Logs kann nach dem Löschen des Schlüssels niemand mehr lesen.
