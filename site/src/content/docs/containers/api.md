---
title: API Gateway
description: Eine HTTP API mit Route, Integration und Stage, die Funktion stats hinter GET /stats, CORS für die Seiten des Portals, Drosselung mit Antwort 429 und die Kosten pro Anfrage.
sidebar:
  order: 4
---

:::message[Simone Wyss]
«Der Vorstand möchte auf einen Blick sehen, was im Portal läuft, wie viele Dateien diese Woche dazugekommen sind und wie gross sie sind. Am liebsten als Adresse, die man aus einer Seite des Portals abfragen kann. Fremde Seiten sollen das aber nicht können.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine HTTP API mit Route, Integration und Stage bauen
- Eine Funktion hinter einer Route betreiben
- CORS so einstellen, dass nur die Seiten des Portals die Antworten lesen
- Eine API mit Drosselung vor zu vielen Anfragen schützen
- Die Kosten einer Anfrage berechnen
:::

## HTTP API

Amazon API Gateway nimmt HTTP-Anfragen an und leitet sie an ein Ziel weiter, etwa an eine Funktion. Es kennt zwei Arten. Eine **REST API** bietet mehr, etwa Schlüssel für Kunden und Caching. Eine **HTTP API** ist einfacher und kostet pro Anfrage weniger. Für `/stats` reicht die HTTP API.

Eine HTTP API besteht aus vier Teilen:

| Teil | Aufgabe |
|---|---|
| API | Name, Protokoll und Einstellungen wie CORS, mit einer eigenen Adresse unter `execute-api.us-east-1.amazonaws.com` |
| Integration | das Ziel einer Anfrage, hier die Funktion `coe-abc-stats` |
| Route | Methode und Pfad wie `GET /stats`, die zu einer Integration führen |
| Stage | eine veröffentlichte Fassung der API mit Drosselung und Logs |

## Die Funktion stats

::code{file="examples/tofu/modules/functions/src/stats.py"}

Die Funktion zählt die Ereignisse der letzten sieben Tage nach Typ und summiert Zahl und Grösse der Dateien. Die Tabelle hat den Tag als Partitionsschlüssel, darum liest eine Abfrage pro Tag genau eine Partition. Ein `scan` läse stattdessen die ganze Tabelle und kostete mit jedem Tag mehr. `day`, `type` und `size` sind reservierte Wörter von DynamoDB, in Ausdrücken stehen dafür Platzhalter mit `#`. Der Paginator holt weitere Seiten, falls ein Tag mehr als 1 MB Einträge hat.

Die Antwort hat das Format, das API Gateway mit der Version 2.0 erwartet, mit `statusCode`, `headers` und `body`. `cold` zeigt, ob dieser Aufruf eine neue Ausführungsumgebung brauchte.

## Die API im Code

::code{file="examples/tofu/modules/functions/api.tf" lines="12-74"}

Die Integration vom Typ `AWS_PROXY` gibt die ganze Anfrage an die Funktion weiter und deren Antwort unverändert zurück. Die Stage `$default` mit `auto_deploy` veröffentlicht jede Änderung sofort. Ihre Adresse kommt ohne Namen der Stage aus. Wie bei S3 braucht API Gateway eine Erlaubnis an der Funktion. `source_arn` beschränkt sie auf die Route `GET /stats` dieser API.

Das Wurzelmodul ruft das Modul `functions` mit dem Bucket, der Tabelle und der Adresse des Portals auf:

```hcl
module "functions" {
  source       = "./modules/functions"
  code         = var.code
  bucket       = module.data.bucket
  events_table = module.data.events_table
  origin       = "http://${module.service.dns_name}"
}
```

Dazu kommt der Output `stats_url` mit dem Wert `module.functions.stats_url`. Nach `tofu init` und `tofu apply` fragst du die API ab:

```bash
curl -s $(tofu output -raw stats_url)
```

## CORS

Eine Seite im Browser darf mit `fetch` Adressen anderer Herkunft aufrufen, ihre Antworten aber nur lesen, wenn der Server es erlaubt. Die Herkunft besteht aus Schema, Hostname und Port, etwa `http://coe-abc-alb-123.us-east-1.elb.amazonaws.com`. Die API hat eine andere. Der Browser schickt die Herkunft der Seite im Header `Origin` mit. Die Antwort muss sie in `Access-Control-Allow-Origin` bestätigen. Diese Regeln heissen CORS (Cross-Origin Resource Sharing).

Mit `cors_configuration` übernimmt API Gateway die Arbeit. Es setzt die Header bei passender Herkunft selbst. Vor manchen Anfragen fragt der Browser mit `OPTIONS` nach, ob sie erlaubt sind. Auf diese Vorabanfragen antwortet API Gateway ebenfalls selbst, ohne die Funktion aufzurufen. Erlaubt ist nur die Adresse des Portals. Mit `"*"` dürfte jede Seite im Internet die Zahlen lesen.

Im Test bestätigte die API die Herkunft des Portals im Header `access-control-allow-origin`. Eine Vorabanfrage beantwortete sie mit `204 No Content`, mit `access-control-allow-methods: GET` und `access-control-max-age: 300`. Für `https://example.org` fehlte der Header, die Funktion lieferte die Antwort trotzdem. CORS schützt also nicht die API. Es verhindert, dass eine fremde Seite im Browser ihrer Besucher Antworten liest, die nicht für sie bestimmt sind. Wer `curl` benutzt, bekommt die Antwort immer.

::::exercise[CORS im Browser]
Öffne das Portal im Browser und dann die Konsole der Entwicklerwerkzeuge. Rufe die API mit `fetch("<stats_url>").then(r => r.json()).then(console.log)` auf. Wiederhole den Aufruf auf einer anderen Seite, etwa `https://example.org`.

:::solution
Auf der Seite des Portals gibt die Konsole die Antwort der Funktion aus, etwa mit `events`, `files` und `cold`. Auf `https://example.org` meldet die Konsole, dass die Richtlinie CORS den Zugriff blockiert, weil der Header `Access-Control-Allow-Origin` fehlt. `fetch` scheitert mit `TypeError: Failed to fetch`. Die Anfrage hat die Funktion trotzdem erreicht, nur gibt der Browser die Antwort nicht an die Seite weiter. Eine Vorabanfrage schickt der Browser hier nicht, ein einfaches `GET` ohne eigene Header braucht keine.
:::
::::

## Drosselung

Ohne Grenze darf eine HTTP API in einem Konto bis zu 10’000 Anfragen pro Sekunde annehmen. Jede ruft die Funktion auf und kostet. Die Stage begrenzt deshalb die Route mit `throttling_rate_limit = 5` und `throttling_burst_limit = 10`. API Gateway füllt dafür einen Eimer mit zehn Marken jede Sekunde um fünf nach. Jede Anfrage nimmt eine Marke. Ist der Eimer leer, bekommt die Anfrage die Antwort `429 Too Many Requests`, ohne dass die Funktion läuft.

Im Test mit 40 Anfragen auf einmal kamen nur drei mit `200` durch. 23 bekamen von API Gateway `429` mit `{"message":"Too Many Requests"}`, die übrigen 14 aber `503` mit `{"message":"Service Unavailable"}`. Die Stage hatte also mehr als zehn Anfragen durchgelassen, ihre Grenzen gelten nur ungefähr. Für diese Anfragen fand Lambda keine der drei Umgebungen der Funktion frei und drosselte sie. API Gateway meldete das mit 503. Eine Spitze von drei statt zehn verschob im Test nur einige 503 zu 429. Über längere Zeit hält die Stage die Rate gut ein. Fünf Anfragen pro Sekunde mit je rund 0,24 Sekunden Laufzeit belegen im Mittel kaum mehr als eine Umgebung.

## Kosten pro Anfrage

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Eine Anfrage an `/stats` kostet bei zwei Diensten. API Gateway verrechnet die Anfrage, Lambda den Aufruf der Funktion und ihre Laufzeit in Gigabyte-Sekunden. Im Test lief die warme Funktion im Median 234 Millisekunden mit 128 MB. Mit den aktuellen Preisen von API Gateway und Lambda rechnest du daraus aus, was eine Million Anfragen kosten. Am meisten kosten dabei die Anfragen selbst. Die Drosselung begrenzt die Kosten auf höchstens fünf Anfragen pro Sekunde.

::::exercise[Drosselung (Vertiefung)]
Schicke mit dem Lastgenerator 30 Sekunden lang Anfragen an die API:

```bash
python3 ~/coe/apps/portal/load.py $(tofu output -raw stats_url) --users 20 --minutes 0.5 --interval 10
```

Wie viele Anfragen pro Sekunde kommen durch? Wie viele Aufrufe der Funktion zählt CloudWatch in dieser Zeit?

:::solution
Im Test schickte der Lastgenerator rund 27 Anfragen pro Sekunde und zählte 82 Prozent davon als Fehler, also die Antworten 429 und 503. Durch kamen knapp fünf pro Sekunde, die Rate der Stage. Im Log der Funktion standen für diese 30 Sekunden rund 150 Zeilen `REPORT`, ebenfalls knapp fünf pro Sekunde. Die abgewiesenen Anfragen haben die Funktion nie erreicht. Unter `copies` zeigt der Lastgenerator `?`, weil die Antworten der API keinen Header `X-Portal-Instance` tragen.
:::
::::
