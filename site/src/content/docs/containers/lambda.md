---
title: Lambda und Ereignisse
description: Funktionen in Python mit Handler und Ausführungsumgebung, Kaltstarts, LabRole, Verpacken mit OpenTofu, Logs, die Grenze von zehn gleichzeitigen Umgebungen im Lab und Auslöser aus S3, SQS und EventBridge Scheduler.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Der Vorstand will bei jeder hochgeladenen Datei später nachweisen können, dass sie seither nicht verändert wurde. Dafür einen Server laufen zu lassen, der den ganzen Tag wartet, kommt mir übertrieben vor. Es kommen ja nur ein paar Dateien pro Woche.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, wie Lambda eine Funktion ausführt und was ein Kaltstart ist
- Eine Funktion in Python mit OpenTofu verpacken und bereitstellen
- Eine Funktion an Ereignisse von S3 binden
- Die Grenze des Labs für gleichzeitige Ausführungen einhalten
- Synchrone, asynchrone und abfragende Auslöser unterscheiden
:::

## Funktionen statt Servern

AWS Lambda führt Code aus, wenn ein Ereignis eintrifft. Du lädst nur den Code hoch und nennst die Funktion, die Lambda aufrufen soll. Server, Betriebssystem und Python stellt Lambda. Bezahlt wird pro Aufruf und pro Gigabyte-Sekunde, also Speicher mal Laufzeit, auf die Millisekunde genau. Eine Funktion mit 128 MB, die 200 Millisekunden läuft, verbraucht damit pro Aufruf 0,025 Gigabyte-Sekunden. Wartet niemand, kostet sie nichts.

Ein Aufruf darf höchstens 15 Minuten dauern. Lambda passt darum zu kurzen Arbeiten, die ein Ereignis auslöst, etwa eine neue Datei, eine Nachricht oder eine Uhrzeit. Ein Webserver wie das Portal, der ständig Anfragen beantwortet, bleibt auf Fargate.

## Handler und Ausführungsumgebung

Für jeden Aufruf braucht Lambda eine **Ausführungsumgebung**, eine kleine, abgeschottete Umgebung mit Python und deinem Code. Gibt es keine freie, legt Lambda eine neue an. Es lädt den Code, führt alles ausserhalb des Handlers aus und ruft dann den Handler auf. Das ist ein **Kaltstart**. Danach bleibt die Umgebung eine Weile bestehen. Der nächste Aufruf verwendet sie wieder und ruft nur noch den Handler auf.

Der Handler ist eine Funktion mit zwei Argumenten. `event` enthält das Ereignis als Dictionary, sein Aufbau hängt vom Auslöser ab. `context` liefert Angaben zum Aufruf, etwa den Namen der Funktion und die verbleibende Zeit. Was die Funktion mit `print` ausgibt, landet in CloudWatch Logs in der Gruppe `/aws/lambda/<Name>`. Am Ende jedes Aufrufs schreibt Lambda eine Zeile `REPORT` mit Dauer, abgerechneter Dauer und Speicher. Bei einem Kaltstart enthält sie zusätzlich `Init Duration`.

## Die Funktion files

Die Funktion `coe-abc-files` erfüllt den Wunsch des Vorstands. S3 ruft sie für jede neue Datei des Portals auf. Sie liest die Datei, berechnet ihre Prüfsumme SHA-256 und schreibt einen Eintrag vom Typ `file` in die Tabelle `coe-abc-events`. Die Startseite des Portals zeigt ihn bei den Ereignissen des Tages an.

::code{file="examples/tofu/modules/functions/src/files.py"}

Die Clients für S3 und DynamoDB entstehen ausserhalb des Handlers, also einmal pro Umgebung. Ein Ereignis von S3 kann mehrere Einträge in `Records` enthalten. Den Schlüssel der Datei schreibt S3 URL-codiert ins Ereignis. Aus `Bericht 2026.txt` wird `Bericht+2026.txt`, darum decodiert `unquote_plus` ihn zuerst. Die Funktion liest die Datei in Stücken von 1 MB, damit auch grosse Dateien in 128 MB Speicher passen.

## Verpacken mit OpenTofu

Lambda erwartet den Code als ZIP-Archiv. Die Data Source `archive_file` packt die Python-Datei bei jedem Plan neu. Ihr Hash `output_base64sha256` ändert sich nur, wenn sich der Code ändert. OpenTofu lädt dann eine neue Version hoch.

::code{file="examples/tofu/modules/functions/files.tf" lines="1-39"}

`archive_file` stammt aus dem Provider `hashicorp/archive`. Das Modul nennt ihn deshalb in `versions.tf`. `tofu init` lädt ihn mit den anderen Providern. Die Archive entstehen im Ordner `build/` des Moduls. Sie gehören nicht ins Repo, darum nimmst du den Ordner in `.gitignore` auf.

`runtime = "python3.14"` wählt Python 3.14 auf Amazon Linux 2023, AWS unterstützt diese Version bis Mitte 2029. `boto3` gehört zur Laufzeit und muss nicht ins Archiv. Andere Pakete müsstest du mitpacken. Die Funktion läuft mit `LabRole`, die S3 lesen und in DynamoDB schreiben darf. Die Log-Gruppe legt der Code selbst an, damit sie eine Aufbewahrung von sieben Tagen hat und `tofu destroy` sie mitlöscht. Sonst legte Lambda sie beim ersten Aufruf ohne Ablaufdatum an.

## Gleichzeitige Ausführungen im Lab

Jeder Aufruf, der läuft, belegt eine eigene Umgebung. Treffen zehn Dateien gleichzeitig ein, braucht Lambda zehn Umgebungen. Das Lab erlaubt höchstens zehn gleichzeitig, für alle Funktionen deines Kontos zusammen. `aws lambda get-account-settings` zeigt eine höhere Zahl, sie gilt im Lab aber nicht.

Mit `reserved_concurrent_executions = 3` reservierst du für jede Funktion drei Umgebungen und begrenzt sie zugleich darauf. Beide Funktionen dieses Teils belegen so höchstens sechs. Kommen mehr Aufrufe, als die Funktion Umgebungen hat, drosselt Lambda sie. Einen Aufruf von S3 wiederholt Lambda später, bis zu sechs Stunden lang. Ein Aufruf über die API bekommt sofort einen Fehler.

## Der Auslöser von S3

::code{file="examples/tofu/modules/functions/files.tf" lines="41-62"}

Damit S3 die Funktion aufrufen darf, braucht die Funktion eine Erlaubnis, eine Richtlinie an der Funktion selbst. `source_arn` und `source_account` beschränken sie auf deinen Bucket in deinem Konto. Die Benachrichtigung des Buckets meldet jedes neue Objekt unter `uploads/` an die Funktion. Ein Bucket hat nur eine einzige Konfiguration der Benachrichtigungen. `aws_s3_bucket_notification` ersetzt sie ganz, darum beschreibst du alle Benachrichtigungen eines Buckets in einer Ressource.

S3 ruft die Funktion **asynchron** auf. S3 wartet nicht auf das Ergebnis, Lambda stellt das Ereignis in eine eigene Queue. Scheitert die Funktion, versucht Lambda es noch zweimal. Selten liefert S3 ein Ereignis doppelt. Eine Funktion, die ein Ereignis zweimal verarbeitet, sollte deshalb kein falsches Ergebnis liefern. Die Funktion `files` legte dann einen zweiten Eintrag an. `/stats` zählte die Datei doppelt.

Schriebe die Funktion selbst eine Datei unter `uploads/`, riefe sie sich immer wieder auf. Lambda erkennt solche Schleifen über S3 und stoppt sie nach rund 16 Aufrufen. Die Funktion `files` schreibt nur in die Tabelle, der Präfix hält auch andere Dateien des Buckets fern.

Im Test stand der Eintrag fünf Sekunden nach dem Upload über das Portal in der Tabelle. Der erste Aufruf war ein Kaltstart. Die Zeile `REPORT` nannte `Init Duration: 564.43 ms` und für den Handler 536 Millisekunden. Abgerechnet wurden 1101 Millisekunden, Lambda verrechnet also auch die Init-Phase. Der nächste Aufruf brauchte 77 Millisekunden. Beide Male nutzte die Funktion 98 der 128 MB.

```bash
aws logs tail /aws/lambda/coe-abc-files --since 10m
```

::::exercise[Datei mit Leerzeichen (Vertiefung)]
Lade eine Datei mit Leerzeichen im Namen direkt in den Bucket, etwa mit `aws s3 cp bericht.txt "s3://coe-abc-files-<ID>/uploads/Bericht 2026.txt"`. Suche den Eintrag auf der Startseite des Portals und die Zeilen der Funktion im Log. Was wäre ohne `unquote_plus` geschehen?

:::solution
Die Startseite zeigt ein Ereignis `file` mit `Bericht 2026.txt sha256` und den ersten 16 Zeichen der Prüfsumme. Im Log stehen `recorded uploads/Bericht 2026.txt` und die Zeile `REPORT`. Ohne `unquote_plus` hätte die Funktion `uploads/Bericht+2026.txt` gelesen. Diesen Schlüssel gibt es nicht, `GetObject` wäre mit `NoSuchKey` gescheitert. Lambda hätte es noch zweimal versucht und das Ereignis dann verworfen.
:::
::::

## Andere Auslöser

Wie ein Auslöser die Funktion aufruft, bestimmt, wer auf das Ergebnis wartet und wer Fehler sieht:

| Art | Beispiele | Verhalten |
|---|---|---|
| synchron | API Gateway, `aws lambda invoke` | der Aufrufer wartet auf die Antwort und sieht Fehler selbst |
| asynchron | S3, EventBridge Scheduler, SNS | Lambda nimmt das Ereignis an, ruft die Funktion später auf und wiederholt sie bei Fehlern |
| Abfrage | SQS, DynamoDB Streams | Lambda holt Ereignisse in Stapeln ab und ruft die Funktion damit auf |

![Oben lädt ein Mitglied über einen Task des Portals eine Datei hoch. Der Task legt sie im Bucket coe-abc-files unter uploads/ ab. S3 meldet das neue Objekt und ruft die Funktion coe-abc-files asynchron auf. Sie liest die Datei, berechnet ihre Prüfsumme SHA-256 und schreibt einen Eintrag vom Typ file in die Tabelle coe-abc-events rechts. Unten ruft eine Seite des Portals im Browser GET /stats bei der HTTP API coe-abc-api auf, mit der Adresse des Portals als Origin. Die API prüft CORS und lässt höchstens 5 Anfragen pro Sekunde mit Spitzen bis 10 durch, weitere erhalten die Antwort 429. Sie ruft die Funktion coe-abc-stats synchron auf und wartet auf deren Antwort. Die Funktion fragt für jeden der letzten sieben Tage eine Partition der Tabelle ab und zählt die Ereignisse. Beide Funktionen laufen mit LabRole und reservieren je 3 der 10 gleichzeitigen Umgebungen, die das Lab erlaubt. Achte darauf, dass S3 nicht auf die Funktion wartet, die API aber schon.](../../../assets/figures/de/p6c3-functions.svg)

Eine Queue von **SQS** zwischen Quelle und Funktion fängt Spitzen ab. Lambda holt die Nachrichten so schnell, wie die reservierten Umgebungen es erlauben. Nachrichten, die immer wieder scheitern, landen in einer zweiten Queue für Fehler, der Dead-Letter-Queue. So gehen sie nicht verloren. **EventBridge Scheduler** ruft eine Funktion zu festen Zeiten auf, auch mit Zeitzone, etwa jeden Werktag um 7 Uhr mit `cron(0 7 ? * MON-FRI *)` und `Europe/Zurich`. Der Zeitplan braucht eine Rolle, mit der er die Funktion aufruft. Im Lab ist das wieder `LabRole`.

::::exercise[Aufruf mit der CLI]
Rufe die Funktion `coe-abc-stats` aus [Kapitel 6.4](../api/) direkt auf und lies die Antwort:

```bash
aws lambda invoke --function-name coe-abc-stats \
  --cli-binary-format raw-in-base64-out --payload '{}' answer.json
cat answer.json
```

Rufe sie gleich noch einmal auf. Was ändert sich an `cold` und `calls`?

:::solution
Die CLI meldet `"StatusCode": 200`, `answer.json` enthält die Antwort im Format für API Gateway mit `statusCode`, `headers` und `body`. Im Body zählt die Funktion die Ereignisse der letzten sieben Tage. Beim ersten Aufruf nach einer Pause steht `"cold": true` und `"calls": 1`, Lambda hat eine neue Umgebung angelegt. Beim zweiten Aufruf ist `cold` falsch und `calls` 2, denn dieselbe Umgebung hat geantwortet. Der Zähler liegt ausserhalb des Handlers und überlebt deshalb zwischen den Aufrufen.
:::
::::

::::exercise[Zeitplan (Vertiefung)]
Lass EventBridge Scheduler die Funktion `coe-abc-stats` jede Minute aufrufen:

```bash
ARN=$(aws lambda get-function --function-name coe-abc-stats --query Configuration.FunctionArn --output text)
ROLE=$(aws iam get-role --role-name LabRole --query Role.Arn --output text)
aws scheduler create-schedule --name coe-abc-stats-minute \
  --schedule-expression "rate(1 minute)" --flexible-time-window Mode=OFF \
  --target "{\"Arn\":\"$ARN\",\"RoleArn\":\"$ROLE\"}"
```

Lies nach drei Minuten die Zeilen `REPORT` im Log der Funktion. Wie viele Kaltstarts siehst du? Lösche den Zeitplan danach mit `aws scheduler delete-schedule --name coe-abc-stats-minute`.

Die Übung hilft dir, wenn du im Projekt [Idee C](../../project/idea-c/) wählst. Dort ruft EventBridge Scheduler jeden Morgen die Funktion für den Tagesbericht auf.

:::solution
Im Test rief der Zeitplan die Funktion zum ersten Mal 43 Sekunden nach dem Anlegen auf, danach etwa jede Minute. Keine der Zeilen `REPORT` enthielt `Init Duration`, denn die Umgebung war von früheren Aufrufen noch warm. Nach einer Pause zeigt nur der erste Aufruf einen Kaltstart, danach hält der Zeitplan die Umgebung warm. Gegen Kaltstarts bei mehreren gleichzeitigen Aufrufen hilft das nicht. Ein letzter Aufruf kam noch acht Sekunden nach dem Löschen. Ein Zeitplan trägt keine Tags. Lösche ihn darum gleich nach der Übung, damit er nicht vergessen weiterläuft.
:::
::::
