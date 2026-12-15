---
title: Serverless-Anmeldeportal (Idee C)
description: Die Gemeinde Hinterbüel öffnet die Anmeldung für ihren Ferienpass an einem Morgen. Funktionen in Lambda fangen den Ansturm auf, vergeben keinen Platz doppelt und kosten unter dem Jahr fast nichts.
sidebar:
  label: Idee C
  order: 5
---

:::message[Gemeinde Hinterbüel]
«Für den Ferienpass bieten Vereine und Betriebe im Juli rund 40 Kurse an. Die Anmeldung öffnen wir an einem festen Morgen. Dann wollen alle Eltern gleichzeitig die beliebten Kurse. Bisher ging das mit Papier und Telefon. Künftig sollen die Eltern ihre Kinder online anmelden und sofort sehen, ob sie einen Platz haben. Kein Kurs darf mehr Kinder haben, als er Plätze hat. Unser Ferienpass-Team will jeden Morgen eine Liste. Die Daten der Kinder gehören nur uns. Ausserhalb der Anmeldezeit soll das System fast nichts kosten.»
:::

Idee C baut die Anmeldung für den Ferienpass mit Funktionen in Lambda. Eine HTTP API nimmt die Anmeldungen entgegen und liefert auch die Seiten aus. Jede Anmeldung schreibt eine Transaktion in DynamoDB, die den Platz nur vergibt, solange der Kurs noch frei ist. Die Bestätigungen laufen über eine Queue von SQS, den Bericht für das Team startet jeden Morgen EventBridge Scheduler.

In Teil 6 hast du eine Funktion hinter einer HTTP API gebaut. Idee C geht weiter. Mehrere Funktionen teilen sich die zehn Umgebungen, die das Lab für das ganze Konto nennt. Die Stage der API bremst den Ansturm, bevor Lambda keine Umgebung mehr frei hat. Jede neue Version der Funktion `web` bekommt eine Nummer. Ein Alias zeigt auf die Version, die gerade läuft. Ein Rollback dauert deshalb nur Sekunden.

## Ziel

Am Ende zeigst du der Gemeinde vier Dinge. Eltern melden ihre Kinder über HTTPS an und erfahren sofort, ob ihr Kind einen Platz hat. Kein Kurs ist überbucht. Die Anmeldung hält die Öffnung im Zeitraffer aus und du kennst die Zeit einer Anmeldung mit ihren Wiederholungen. Jede Anmeldung bekommt ihre Bestätigung und das Team jeden Morgen seinen Bericht. Und ein fehlerhaftes Release nimmst du zurück, sobald der Alarm sich meldet.

## Anwendung

Der Kurs liefert die Anwendung im Ordner `apps/registration`. Sie besteht aus Funktionen in Python ohne Framework und braucht nur das boto3 der Laufzeit. Ein einziges Archiv enthält alle Funktionen, sie unterscheiden sich nur im Handler. `web.handler` liefert Seiten und API, `confirm.handler` schreibt die Bestätigungen und `report.handler` den Tagesbericht. `stats.handler` gehört zu einer Erweiterung. Das Frontend im Ordner `site/` und die Kurse in `offers.json` lädst du in den Bucket, `web` liest sie von dort.

Eine Familie meldet bis zu drei Kinder für je bis zu drei Kurse an, die zu ihrem Alter passen. Für jedes Kind und jeden Kurs schreibt `web` eine Transaktion. Sie erhöht den Zähler des Kurses nur unter seiner Kapazität und legt die Anmeldung für die Familie, für den Kurs und im Log des Tages an, alles oder nichts. Die Antwort heisst sofort «angemeldet» oder «ausgebucht». Danach legt `web` eine Nachricht in die Queue. `confirm` schreibt daraus die Bestätigung als Mail in den Bucket unter `outbox/`. Ausserhalb des Labs würde dieselbe Funktion sie über SES oder den Mailserver der Gemeinde verschicken.

Jede Familie bekommt einen persönlichen Link mit einem zufälligen Token, von dem die Tabelle nur den Hashwert speichert. Mit dem Link sieht sie den Stand ihrer Anmeldungen und meldet Kinder ab. Die Übersicht des Teams unter `/team` verlangt den Benutzer `team` und das Passwort aus Secrets Manager. Sie zeigt die Belegung jedes Kurses mit seiner Liste und die Tagesberichte. Ohne Einstellungen läuft alles im Speicher, `local.py` startet die Anwendung so auf deinem Laptop. Die Einstellungen liest die Anwendung aus Umgebungsvariablen.

| Variable | Wirkung |
|---|---|
| `REGISTRATION_TABLE` | Tabelle für Familien, Anmeldungen, Zähler und das Log des Tages |
| `REGISTRATION_BUCKET` | Bucket mit Frontend, Kursen, Bestätigungen und Berichten |
| `REGISTRATION_QUEUE_URL` | Adresse der Queue für die Bestätigungen |
| `REGISTRATION_TOPIC_ARN` | Topic, über das der Tagesbericht seine Zahlen verschickt |
| `REGISTRATION_TEAM_SECRET` | ARN des Geheimnisses mit dem Passwort des Teams |
| `REGISTRATION_RELEASE` | Version `1.0` oder `1.1`, erst die zweite prüft das Alter auf dem Server und scheitert an Kursen ohne obere Altersgrenze |
| `REGISTRATION_LANG` | Sprache `de` oder `en` |
| `REGISTRATION_OWNER` | Dein Code am Fuss jeder Seite |
| `WORK_MS` | Rechenzeit pro Anmeldung in Millisekunden, damit `web` im Lasttest zu tun hat |
| `REGISTRATION_STATE_MACHINE` | Für die Erweiterung Warteliste, unten beschrieben |

Jede Antwort von `web` trägt die Header `X-Registration-Version` und `X-Registration-Function`. Der zweite nennt die Version der Funktion, die geantwortet hat. `/healthz` antwortet, solange die Funktion läuft. `/status` prüft dazu Tabelle, Bucket, Queue und Geheimnis.

## Zielarchitektur

![Oben stehen die Familien und das Ferienpass-Team mit ihren Browsern und der Lastgenerator load.py. Sie erreichen die HTTP API coe-abc-registration über HTTPS. Ihre Stage $default lässt 15 Anfragen pro Sekunde mit einem Burst von 6 durch und antwortet darüber mit 429. Darunter liegt Lambda ohne VPC. Die API ruft den Alias live auf, der auf eine Version der Funktion web zeigt. web liefert Seiten und API und reserviert sechs Umgebungen. Darunter stehen drei weitere Funktionen. confirm holt die Bestätigungen in höchstens zwei Umgebungen aus der Queue. report schreibt den Tagesbericht, wenn der Scheduler die Funktion jeden Morgen um 6.00 Uhr in Europe/Zurich aufruft. stats zählt als Erweiterung die neuen Einträge des Tageslogs aus dem Stream der Tabelle. Gestrichelt stehen die beiden anderen Erweiterungen, die State Machine der Warteliste in Step Functions und der Canary, für den der Alias einen Teil der Aufrufe an eine zweite Version gibt. Rechts liegt, was die Funktionen über die öffentlichen Endpunkte von AWS erreichen. Das sind der private Bucket coe-abc-registration-<Konto> mit Frontend, Kursen, Bestätigungen und Berichten, die Tabelle coe-abc-registration mit PITR und TTL, die Queue coe-abc-registration mit ihrer Dead-Letter-Queue nach drei Versuchen, Secrets Manager mit dem Passwort des Teams, EventBridge Scheduler, SNS für Alarme und Bericht, CloudWatch mit vier Alarmen, Dashboard und Logs und der State im Bucket coe-abc-tfstate-<Konto>. Achte darauf, dass kein Bucket öffentlich ist und die API nur den Alias aufruft.](../../../assets/figures/de/project-c-architecture.svg)

Das Bild zeigt vier Alarme, ein Dashboard und die Erweiterungen. Der Kern kommt mit den Alarmen auf die Fehler von `web` und auf die Dead-Letter-Queue aus.

Die Funktionen laufen ohne VPC. Sie erreichen DynamoDB, S3, SQS, SNS und Secrets Manager über deren öffentliche Endpunkte mit HTTPS und LabRole. In privaten Subnetzen bräuchten sie dafür fünf Interface-Endpunkte, die pro Stunde kosten. Das Budget der Gemeinde verlangt das Gegenteil, unter dem Jahr soll das Anmeldeportal fast nichts kosten.

Das Frontend liegt in einem privaten Bucket mit Block Public Access, `web` liefert es über die HTTP API aus. So kommen Seiten und API von derselben Adresse und der Browser braucht kein CORS. Ein Website-Endpunkt von S3 spricht nur HTTP und verlangt einen öffentlichen Bucket. Ausserhalb des Labs liefert CloudFront mit einer Origin Access Control die Dateien aus einem privaten Bucket, das Lab hat aber kein CloudFront.

Das Readme des Learner Labs nennt höchstens zehn gleichzeitige Umgebungen von Lambda für das ganze Konto. Die Funktionen reservieren deshalb zusammen höchstens zehn, etwa `web` sechs, `confirm` zwei und `report` eine. Die Stage der API drosselt auf 15 Anfragen pro Sekunde mit einem Burst von 6 und antwortet darüber mit 429. Was die Stage durchlässt und keine freie Umgebung mehr findet, beantwortet Lambda mit 503. Seite und `load.py` wiederholen beide Antworten mit exponentiellem Backoff und Jitter. Eine Anmeldung darf zweimal ankommen, dieselbe Familie mit demselben Token ändert beim zweiten Mal nichts.

## Kern in zwei Terminen

Der Kern von Idee C beginnt mit dem Modul `functions` aus Teil 6, aus deinem Code mit dem Tag `part6` oder aus `examples/tofu/modules`. Es zeigt dir, wie OpenTofu ein Archiv packt, eine Funktion mit LabRole anlegt und eine HTTP API davor stellt. Daraus baust du die Funktionen `web`, `confirm` und `report` aus `apps/registration` mit dem Alias `live`. Dazu kommen die Queue der Bestätigungen, die Tabelle, das Geheimnis des Teams und der Zeitplan für den Bericht. Von den vier Alarmen im Bild brauchst du zwei, auf die Fehler von `web` und auf die Dead-Letter-Queue. Das Dashboard gehört nicht zum Kern.

Dein Projekt ist fertig, wenn es diese Abnahmekriterien erfüllt:

1. Die Funktionen laufen in Lambda ohne VPC. Alles entsteht aus deinem Code, jede Ressource trägt `part=project`.
2. Das Frontend liegt in einem privaten Bucket mit Block Public Access. Die HTTP API liefert Seiten und API über HTTPS aus, ruft `web` über den Alias `live` auf und ihre Stage drosselt die Anfragen.
3. Jede Funktion reserviert Umgebungen, zusammen höchstens zehn. `web` veröffentlicht jede Änderung als Version und ein Alarm mit Topic wacht über ihre Fehler.
4. Die Bestätigungen laufen durch eine Queue mit einer Dead-Letter-Queue nach höchstens drei Versuchen, die Nachrichten 14 Tage behält und von einem Alarm bewacht wird. `confirm` holt die Nachrichten in höchstens zwei Umgebungen gleichzeitig. EventBridge Scheduler ruft `report` jeden Morgen um 6.00 Uhr in Europe/Zurich auf.
5. In der Öffnung von `load.py` mit seinen Standardwerten scheitert keine Anmeldung endgültig und eine Anmeldung dauert mit ihren Wiederholungen im p95 höchstens 8 Sekunden.
6. Geht Version 1.1 live, meldet sich der Alarm auf die Fehler von `web`. Du nimmst das Release mit dem Alias zurück, danach scheitert keine Anmeldung mehr.

Die Kriterien 1 bis 4 prüft der Check mit `--idea c`. Kriterium 5 ist dein Test, ein Lauf von `load.py` mit zwei Grenzen, wie ihn [Die Öffnung im Zeitraffer](#die-öffnung-im-zeitraffer) beschreibt. Seine Zusammenfassung zeigt auch, dass kein Kurs überbucht ist und wann die Bestätigungen in der Outbox lagen. Kriterium 6 löst den Alarm aus, wie es [Ein fehlerhaftes Release](#ein-fehlerhaftes-release) beschreibt. Die Zeiten von Release, Alarm und Rollback gehören in deine README.

Am Ende des ersten Termins antwortet `/status` über die HTTP API mit `ok` und der Check mit `--idea c` erfüllt seine Zeilen. Im zweiten Termin folgen die Öffnung, das fehlerhafte Release mit dem Alarm und der Screencast.

## Pflichtblöcke

| Block | Bei Idee C |
|---|---|
| 1 Alles in OpenTofu | Funktionen mit Archiv, Versionen und Alias, HTTP API, Queues, Tabelle, Geheimnis, Zeitplan, Topics, Alarme und Log-Gruppen entstehen aus deinem Code, auch die Dateien des Frontends im Bucket. Den Bucket selbst legst du mit der CLI an. |
| 2 Zugriff | Der Bucket ist privat, öffentlich ist nur die HTTP API mit HTTPS. Jede Familie sieht nur ihre Anmeldungen, die Übersicht des Teams liegt hinter einem Passwort aus Secrets Manager, das nie im State landet. |
| 3 Datenspeicher mit Backup | Die Tabelle mit Point-in-Time Recovery. Eine Time to Live löscht jede Anmeldung 30 Tage nach dem Ende des Ferienpasses, eine Lifecycle-Regel die Bestätigungen und Berichte im Bucket nach 30 Tagen. |
| 4 Alarm und Logs | Alarme auf die Fehler von `web` und auf die Dead-Letter-Queue melden sich bei einem Topic. Jede Funktion schreibt in eine Log-Gruppe mit Aufbewahrung. |
| 5 Test | Die Öffnung im Zeitraffer, mit `load.py` gemessen. |
| 6 Kosten | Die Schätzung nennt einen Monat mit der Öffnung und den Kursen im Juli. Daneben stehen die gemessenen Kosten im Lab. |
| 7 Dokumentation und Screencast | Die README enthält die Messwerte der Öffnung und die Zeiten des Rollbacks. Der Screencast zeigt die Öffnung, das Release mit seinem Rollback und die Mail des Alarms. |

Die Gemeinde untersteht dem Datenschutzgesetz des Kantons Bern (KDSG). Echte Anmeldungen gehören deshalb in eine Region in der Schweiz und die Tabelle speichert nur, was die Kurse brauchen. Im Lab trägst du nur erfundene Familien ein, `load.py` verwendet erfundene Namen.

## Die Öffnung im Zeitraffer

`load.py` im Ordner `apps/registration` spielt den Morgen der Öffnung in 15 Minuten durch. In den ersten zwei Minuten schauen einige Eltern die Kurse an. Dann melden sich 200 Familien innert fünf Minuten an, die Hälfte davon im ersten Viertel. Jede Familie meldet ein bis drei Kinder für je ein bis drei Kurse an, die zum Alter passen und noch Plätze haben. Danach melden einige Familien einen Kurs ab. Das Skript braucht nur die Standardbibliothek von Python und läuft deshalb auch in CloudShell:

```bash
export REGISTRATION_PASSWORD=$(aws secretsmanager get-secret-value --secret-id <Name des Geheimnisses> --query SecretString --output text)
python3 load.py https://<ID der API>.execute-api.us-east-1.amazonaws.com
```

Alle zehn Sekunden zeigt das Skript die Familien, die Anfragen, die Antworten 429 und 503, die endgültig gescheiterten Anmeldungen, die vergebenen Plätze und p50 und p95 einer Anmeldung mit ihren Wiederholungen. Am Ende wartet es, bis jede Bestätigung in der Outbox liegt. Mit dem Passwort des Teams vergleicht es dann in jedem Kurs den Zähler mit der Liste. Diese Zusammenfassung belegt in deiner README das Abnahmekriterium 5.

Im Test vom 13. Dezember 2026 waren alle 537 Plätze drei Minuten nach der Öffnung vergeben, 48 Familien fanden danach keinen freien Kurs mehr. Von 878 Anfragen beantwortete die Stage 59 mit 429 und Lambda 54 mit 503. Fast alle fielen in die ersten zehn Sekunden, als 38 Familien gleichzeitig kamen. Nach 45 Wiederholungen scheiterte keine Anmeldung. Eine Anmeldung dauerte mit ihren Wiederholungen p50 0,63 Sekunden und p95 4,2 Sekunden, in den ersten zehn Sekunden 7,2 Sekunden. `web` lief in allen sechs Umgebungen und machte keinen Fehler. Kein Kurs war überbucht. Die 560 Bestätigungen lagen p95 15,3 Sekunden nach ihrer Anmeldung in der Outbox, die letzte nach 20,5 Sekunden.

## Ein fehlerhaftes Release

Mit diesem Release löst du den Alarm des Kerns aus. Eine Anwendung ohne Server hat keinen Server und keine Zone, die ausfallen kann. Ihr häufigster Ausfall ist ein fehlerhaftes Release. Version 1.1 prüft das Alter der Kinder auch auf dem Server. Bei den Kursen ohne obere Altersgrenze scheitert sie mit einem `TypeError` und die API antwortet mit 500. Weil `web` jede Version behält, zeigst du mit dem Alias einfach wieder auf die Version davor.

1. Setze `REGISTRATION_RELEASE` auf `1.1` und wende den Code an. Die neue Version steht danach hinter dem Alias `live`. Notiere die Zeit.
2. Starte `load.py` kürzer, etwa mit `--minutes 6 --before 0.5 --peak 3 --families 80 --cancel 0`.
3. Warte, bis der Alarm auf die Fehler von `web` sich meldet. Notiere die Zeit.
4. Zeig mit `aws lambda update-alias --function-name <Funktion web> --name live --function-version <Version davor>` wieder auf die Version davor. Setze danach dieselbe Version im Code, damit der nächste Plan den Alias nicht wieder umstellt.
5. Lies in der Zusammenfassung von `load.py` ab, wie viele Familien scheiterten und welche Versionen geantwortet haben.

Im Test vom 13. Dezember 2026 kamen die ersten Fehler mit der Öffnung. Der Alarm meldete sich rund 63 Sekunden später und eine Sekunde danach zeigte der Alias wieder auf Version 1. Die Fehler dauerten damit rund 70 Sekunden. 29 von 80 Familien scheiterten endgültig, jede hatte einen Kurs ohne obere Altersgrenze gewählt. Keine bekam eine halbe Anmeldung, weil Version 1.1 alle Kinder prüft, bevor sie schreibt. Wer erst das Mail des Alarms lesen muss, braucht einige Minuten länger.

## Erweiterungen

Für eine Note über 5,0 baust du eine dieser Erweiterungen. Etwa eine Stunde brauchen diese zwei, sie passen in den zweiten Termin, wenn dein Kern früh steht:

- Statistik mit DynamoDB Streams. Eine vierte Funktion `stats` liest den Stream der Tabelle. Ein Filter lässt nur neue Einträge des Tageslogs durch. Die Funktion zählt sie pro Stunde, pro Kurs und pro Jahrgang in die Tabelle, die Übersicht des Teams zeigt die Zahlen. `stats` reserviert eine Umgebung, zusammen sind es dann zehn. Lambda gibt jeden Datensatz des Streams mindestens einmal weiter, nach einem Fehler auch ein zweites Mal. Du zeigst, dass jeder Eintrag trotzdem genau einmal zählt.
- Canary-Release mit dem Alias. Der Alias `live` gibt einen Teil der Aufrufe, etwa 10 %, an eine neue Version. Ein Alarm wacht über die Fehler dieser Version, Lambda nennt sie in der Dimension `ExecutedVersion`. Mit `tofu apply` stellst du ganz um oder zurück. Du vergleichst die gescheiterten Familien mit dem vollen Rollout aus dem Test des Releases.

Einen dritten Termin brauchen diese zwei:

- Export und Athena. DynamoDB exportiert die Tabelle zu einem Zeitpunkt nach `exports/` im Bucket. Der Export liest aus der Point-in-Time Recovery und nimmt der Tabelle keine Kapazität. Eine Tabelle im Glue-Katalog liegt über dem Export. Drei gespeicherte Abfragen in einer Arbeitsgruppe von Athena zählen die Anmeldungen pro Kurs, pro Jahrgang und pro Stunde der Öffnung.
- Warteliste mit Step Functions. Mit `REGISTRATION_STATE_MACHINE` und der ARN einer State Machine kommt ein Kind in einem ausgebuchten Kurs auf die Warteliste. Meldet eine Familie ein Kind ab, hält `web` den Platz für die Warteliste fest und startet eine Ausführung. Die State Machine bietet den Platz dem ersten Kind an und schickt das Angebot mit einem Task-Token in die Queue. Dann wartet sie ohne Kosten auf die Antwort der Familie, die über ihren Link annimmt oder ablehnt. Nach einer Absage oder nach der Frist geht der Platz an das nächste Kind. Du zeigst in der Konsole eine Ausführung mit Annahme und eine mit abgelaufener Frist.

Im Test vom 13. Dezember 2026 liefen alle vier Erweiterungen. In der Öffnung mit Warteliste kamen 226 Kinder auf eine Warteliste. Nach 23 Abmeldungen nahmen die Familien 11 Plätze an und lehnten 4 ab, kein freier Platz lief an einem wartenden Kind vorbei. Eine abgelaufene Frist von drei Minuten führte in derselben Sekunde zum nächsten Angebot. `stats` zählte genau so viele Einträge wie das Tageslog. Mit 10 % für Version 1.1 gingen rund 6 % der Aufrufe an die neue Version. 7 von 80 Familien scheiterten statt 29 beim vollen Rollout. Der Alarm des Canary meldete sich nach 38 Sekunden, während der Alarm auf alle Fehler von `web` ruhig blieb. Der Export dauerte 2 Minuten 36 Sekunden und jede der drei Abfragen 1,4 Sekunden.

## Hinweise zum Learner Lab

- Funktionen, Scheduler und State Machine verwenden LabRole, eigene Rollen kannst du im Lab nicht anlegen. LabRole darf auch den Stream lesen und Step Functions starten. Export, Glue und Athena funktionieren im Lab ebenfalls.
- `aws lambda get-account-settings` meldete im Test 400 gleichzeitige Umgebungen. Plane trotzdem mit den zehn aus dem Readme.
- `aws_s3_bucket` scheitert im Lab, weil OpenTofu die Konfiguration von Object Lock nicht lesen darf. Den Bucket legst du deshalb mit der CLI an und liest ihn mit `data "aws_s3_bucket"`. Block Public Access, Lifecycle-Regel und Dateien verwaltet OpenTofu.
- Das Passwort des Teams erzeugt OpenTofu mit einer ephemeren Ressource und schreibt es mit `secret_string_wo` in Secrets Manager. So landet es nie im State.
- Ein einmaliger Zeitplan mit `at(...)` einige Minuten nach `tofu apply` zeigt den Tagesbericht schon im Test. Im Test lief er 43 Sekunden nach seiner Zeit.
- Löschst du die Tabelle mit eingeschaltetem Point-in-Time Recovery, legt DynamoDB ein Systembackup an. Es bleibt 35 Tage und kostet nichts.
- Der erste Aufbau mit den Buckets und `tofu apply` dauerte im Test unter zwei Minuten für 36 Ressourcen. Ein Release von `web` dauerte rund 20 Sekunden.

## Kosten pro Sitzung

Ohne Last kostet das Anmeldeportal fast nichts. Lambda, die HTTP API, DynamoDB, SQS und S3 kosten nur, wenn jemand sie aufruft. Geheimnis, Alarme, Dashboard und Logs kosten zusammen kaum etwas. Die HTTP API kostet pro Million Anfragen, Lambda pro Million Aufrufe und pro GB-Sekunde. DynamoDB kostet im Modus On-Demand pro Million Schreibeinheiten. Eine Transaktion braucht pro Element bis 1 KB zwei Schreibeinheiten, eine Anmeldung mit ihren vier Elementen also acht. Die rund 900 Anfragen der Öffnung mit `WORK_MS` 200 und den 537 Anmeldungen bleiben damit günstig.

Die Erweiterungen ändern daran wenig. Step Functions kostet pro Zustandswechsel, ein Angebot braucht rund zehn davon. Athena kostet pro TB und rechnet mindestens 10 MB pro Abfrage, eine Abfrage über den Export kostet also fast nichts. Beende trotzdem jede Sitzung mit `tofu destroy`, damit keine Daten von Testfamilien liegen bleiben.
