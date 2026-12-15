---
title: Logs und Audit
description: Log-Gruppen mit Aufbewahrung, Abfragen mit Logs Insights, ein Metrikfilter mit Alarm für Serverfehler, die Ereignisse von CloudTrail, ein Trail in einen eigenen Bucket und GuardDuty und Security Hub im Überblick.
sidebar:
  order: 1
---

In der Sitzung legst du den Bucket des Trails, den Schlüssel und den Tresor zuerst mit der CLI an. Danach baust du das ganze Modul `operations` mit einem einzigen `tofu apply`, wie der [Weg durch den Kern](../assignment/#weg-durch-den-kern) von Auftrag 7 zeigt. Die Kapitel 7.1 bis 7.3 erklären das Modul Stück für Stück.

:::message[Simone Wyss]
«Der Vorstand hat getagt. Bevor sich die Mitglieder auf das Portal verlassen, will er Logs sehen, mit denen du Fehler findest. Er will auch nachlesen können, wer im Konto etwas ändert. Dazu kommen verschlüsselte Dateien, eine Aufstellung der bisherigen Kosten und eine Sicherung, die nachweislich funktioniert. Fang mit den Logs an.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Die Logs des Portals in CloudWatch finden und ihre Aufbewahrung festlegen
- Logs mit Logs Insights abfragen
- Aus Logzeilen mit einem Metrikfilter eine Metrik mit Alarm machen
- Mit CloudTrail herausfinden, wer im Konto etwas geändert hat
- Einen Trail anlegen, der die Ereignisse in einen eigenen Bucket schreibt
- GuardDuty und Security Hub einordnen
:::

:::cc
In CC hast du die Logs des Clusters mit Loki gesammelt und in Grafana mit LogQL durchsucht, siehe [LogQL](https://cc.ndum.ch/observability/logs/#logql). Alarme hat Alertmanager gebündelt und weitergeleitet, siehe [Alertmanager](https://cc.ndum.ch/observability/slo/#alertmanager). In AWS sammelt CloudWatch Logs die Zeilen und Logs Insights fragt sie ab. Ein Alarm von CloudWatch meldet sich über ein Topic von SNS.
:::

## Logs in CloudWatch

Seit Teil 6 schreiben die Tasks des Portals alles, was gunicorn und das Portal ausgeben, in die Log-Gruppe `/ecs/coe-abc-portal` von CloudWatch Logs. Die beiden Funktionen schreiben in `/aws/lambda/coe-abc-files` und `/aws/lambda/coe-abc-stats`. Eine Log-Gruppe enthält Log-Streams, einen pro Task oder pro Ausführungsumgebung einer Funktion. Jede Zeile darin ist ein Ereignis mit einem Zeitstempel.

Das Portal schreibt zwei Arten von Zeilen. Für jede Anfrage schreibt gunicorn eine Zeile ins Zugriffslog. Sie nennt die Adresse des Mitglieds aus dem Header `X-Forwarded-For`, die Adresse des Load Balancers, die Anfrage, den Status, die Grösse der Antwort in Bytes und die Dauer in Millisekunden.

```text
198.51.100.7 10.0.1.12 "POST /files HTTP/1.1" 500 265 31ms
```

Die eigenen Zeilen des Portals beginnen mit Datum, Uhrzeit und Stufe. Scheitert eine Anfrage an einem Fehler im Code, schreibt Flask die Stufe `ERROR` und darunter den Traceback, jede Zeile davon als eigenes Ereignis.

```text
2026-12-11 17:15:40,431 INFO portal event upload vertrag-7-2.txt
2026-12-11 17:15:55,984 ERROR portal Exception on /files [POST]
Traceback (most recent call last):
  File "/usr/local/lib/python3.14/site-packages/flask/app.py", line 1511, in wsgi_app
    response = self.full_dispatch_request()
```

Die meisten Zeilen stammen vom Load Balancer. Er fragt `/healthz` bei jedem Task alle zehn Sekunden ab, das sind pro Task 8640 Zeilen am Tag.

## Aufbewahrung

Eine neue Log-Gruppe behält ihre Ereignisse ohne Ende. Das Aufnehmen kostet pro GB, das Speichern pro GB und Monat. Den grössten Posten macht aus, was ein Programm schreibt. Was niemand löscht, kostet aber Monat für Monat weiter. Dein Code setzt deshalb seit Teil 5 für jede Log-Gruppe eine Aufbewahrung von sieben Tagen, beim Portal so:

::code{file="examples/tofu/modules/service/main.tf" lines="58-61"}

Für die Gruppen der Funktionen ist das besonders wichtig. Findet Lambda beim ersten Aufruf keine Log-Gruppe vor, legt es selbst eine an. Diese Gruppe hat keine Aufbewahrung. Darum legt dein Code die beiden Gruppen an, bevor es die Funktionen gibt. Mit der CLI siehst du die Aufbewahrung und die Grösse aller Gruppen:

```bash
aws logs describe-log-groups --log-group-name-prefix /ecs/coe-abc \
  --query 'logGroups[].[logGroupName,retentionInDays,storedBytes]' --output table
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/coe-abc \
  --query 'logGroups[].[logGroupName,retentionInDays,storedBytes]' --output table
```

Wie lange du Logs aufbewahrst, entscheidet ihr Zweck. Zur Fehlersuche genügen wenige Tage. Wer nachweisen muss, wer wann was getan hat, braucht Monate oder Jahre. Dafür gibt es CloudTrail, das weiter unten folgt.

## Abfragen mit Logs Insights

Mit Logs Insights durchsuchst du eine oder mehrere Log-Gruppen mit einer eigenen Abfragesprache. In der Konsole öffnest du CloudWatch, wählst «Logs Insights», die Gruppe `/ecs/coe-abc-portal` und einen Zeitraum. Im Test vom 13. Dezember 2026 leitete die Konsole dabei auf «Log Analytics» weiter, das Logs Insights, Live Tail und Contributor Insights zusammenfasst. Die Abfragen bleiben dieselben, der Editor setzt nur eine Zeile mit `SOURCE` für Gruppe und Zeitraum davor. Eine Abfrage reiht Befehle mit `|` aneinander. `fields` wählt Felder aus, `filter` lässt nur passende Zeilen durch, `sort` und `limit` ordnen und kürzen das Ergebnis. Diese Abfrage zeigt die letzten 20 Zeilen mit `ERROR`:

```text
fields @timestamp, @message
| filter @message like /ERROR/
| sort @timestamp desc
| limit 20
```

Felder wie `@timestamp` und `@message` liefert CloudWatch für jede Zeile. Die Felder des Zugriffslogs zerlegst du mit `parse` selbst. Jeder `*` im Muster wird zu einem Feld, der Rest des Musters muss genau passen. Diese Abfrage zählt die Anfragen pro Status und berechnet ihre mittlere Dauer, ohne die Abfragen des Load Balancers:

```text
parse @message '* * "* * *" * * *ms' as client, proxy, method, path, protocol, status, bytes, ms
| filter ispresent(status) and path != "/healthz"
| stats count(*) as requests, avg(ms) as average by status
| sort status
```

Im Test ergab die Abfrage nach ein paar Seiten und einem Upload diese Zeilen, die Dauer in Millisekunden:

| status | requests | average |
|---|---|---|
| 200 | 7 | 131 |
| 302 | 1 | 47 |
| 404 | 2 | 1 |

Der Status 302 stammt vom Upload, nach dem das Portal auf die Liste der Dateien weiterleitet. Eine der beiden Anfragen mit 404 kam nicht aus dem Test. Wenige Minuten nach dem Aufbau fragte ein Scanner aus dem Internet über den Load Balancer einen Pfad unter `/boaform/` ab, den es im Portal nicht gibt. Solche Anfragen findest du im Log jedes öffentlichen Dienstes.

In der Konsole sieht die Abfrage so aus. Das Bild stammt aus einem zweiten Test. Vier Anfragen endeten mit 200, der Upload und der Download der Datei mit 302 und eine Anfrage nach `/favicon.ico` mit 404. Der Download leitet mit 302 weiter, weil das Portal die Datei über eine Presigned URL direkt aus S3 liefert.

Logs Insights kostet pro GB, das eine Abfrage durchsucht. Die Logs einer Sitzung des Portals umfassen wenige MB, eine Abfrage darüber kostet also fast nichts. Ein enger Zeitraum hält die Kosten auch bei grossen Gruppen klein.

::::exercise[Die langsamsten Seiten (Vertiefung)]
Rufe im Portal einige Seiten auf und lade eine Datei hoch. Finde dann mit Logs Insights die fünf Pfade mit der grössten mittleren Dauer in der letzten Stunde. Wie viele Anfragen hat jeder Pfad?

:::solution
Diese Abfrage gruppiert nach Pfad und sortiert nach der mittleren Dauer:

```text
parse @message '* * "* * *" * * *ms' as client, proxy, method, path, protocol, status, bytes, ms
| filter ispresent(status) and path != "/healthz"
| stats avg(ms) as average, count(*) as requests by path
| sort average desc
| limit 5
```

Im Test war `/status` mit rund 240 ms am langsamsten, denn es fragt Datenbank, Bucket und Tabelle ab. Die Startseite brauchte rund 150 ms, `/members` rund 70 ms und `/files` mit drei Anfragen rund 35 ms. Deine Zahlen hängen davon ab, welche Seiten du aufgerufen hast.
:::
::::

## Metrikfilter und Alarm

Logs Insights findet Fehler, wenn du nach ihnen suchst. Damit du von einem Fehler erfährst, ohne zu suchen, zählt ein **Metrikfilter** passende Zeilen in eine Metrik von CloudWatch. Ein Alarm auf dieser Metrik meldet sich dann wie in Teil 4 über das Topic mit deiner Mail-Adresse.

Ein Muster in eckigen Klammern zerlegt eine Zeile an den Leerzeichen in Felder. Text in Anführungszeichen zählt dabei als ein Feld. `[client, proxy, request, status=5*, size, duration]` benennt die sechs Felder des Zugriffslogs und lässt nur Zeilen durch, deren viertes Feld mit 5 beginnt. Auch eine Zeile mit mehr Feldern als das Muster kann passen. Die eigenen Zeilen des Portals haben aber an vierter Stelle den Namen `portal`, sie zählen also nicht mit. Bevor du ein Muster einsetzt, testest du es mit Beispielzeilen:

```bash
aws logs test-metric-filter --filter-pattern '[client, proxy, request, status=5*, size, duration]' \
  --log-event-messages '198.51.100.7 10.0.1.12 "POST /files HTTP/1.1" 500 265 31ms' \
  '198.51.100.7 10.0.1.12 "GET /status HTTP/1.1" 200 412 12ms' \
  --query 'matches[].eventMessage'
```

Nur die erste Zeile passt. Filter, Alarm und alles Weitere aus Teil 7 legst du in einem neuen Modul `operations` an. Seine Datei `main.tf` liest Konto und Region und setzt die Adresse des Trails zusammen, den du weiter unten anlegst.

::code{file="examples/tofu/modules/operations/main.tf"}

::code{file="examples/tofu/modules/operations/variables.tf"}

Die Datei `logs.tf` enthält den Filter und den Alarm:

::code{file="examples/tofu/modules/operations/logs.tf"}

Der Filter schreibt für jede passende Zeile den Wert 1 in die Metrik `ServerErrors` im Namensraum `CoE/Portal`. Mit `default_value = 0` schreibt er für Zeilen ohne Treffer eine 0, so zeigt die Metrik auch ruhige Minuten. Der Alarm summiert die Fehler pro Minute und geht ab einem Fehler los. Fehlen Werte, gilt das als gut. Ein Filter zählt nur Zeilen, die nach seinem Anlegen ankommen. Ältere Fehler siehst du mit Logs Insights.

Im Wurzelmodul bindest du das neue Modul ein und setzt in den `default_tags` das Tag `part = "7"`:

```hcl
module "operations" {
  source       = "./modules/operations"
  code         = var.code
  bucket       = module.data.bucket
  events_table = module.data.events_table
  log_group    = module.service.log_group
  topic_arn    = module.service.topic_arn
}
```

Das Modul `service` braucht dafür zwei Outputs. `log_group` gibt den Namen von `aws_cloudwatch_log_group.portal` weiter, `topic_arn` die Adresse deines Topics aus Auftrag 6. Den Filter wirst du in [Kapitel 7.2](../kms/) auslösen.

Eine eigene Metrik und ein Alarm kosten je eine Gebühr pro Monat, anteilig pro Stunde.

## CloudTrail

Logs zeigen, was eine Anwendung tut. Wer am Konto etwas ändert, zeigt CloudTrail. Es hält jeden Aufruf der API von AWS als Ereignis fest, ob er aus der Konsole, der CLI, OpenTofu oder einem Dienst von AWS kommt. Ein Ereignis nennt, wer aufgerufen hat (`userIdentity`), wann (`eventTime`), von wo (`sourceIPAddress`), mit welchem Programm (`userAgent`), was (`eventName` mit den Parametern) und ob es gelang (`errorCode`). Die Checks des Kurses lesen seit Teil 0 im Feld `userAgent`, ob eine Ressource aus OpenTofu stammt.

![Oben liegt CloudWatch Logs. Die Tasks des Portals auf Fargate schreiben jede Anfrage als Zeile in die Log-Gruppe /ecs/coe-abc-portal, die ihre Ereignisse sieben Tage behält. Logs Insights fragt die Gruppe bei Bedarf ab. Ein Metrikfilter zählt jede Zeile mit einem Status 5xx in die Metrik ServerErrors. Sobald in einer Minute ein Fehler auftritt, geht der Alarm coe-abc-errors los und schickt eine Nachricht an das Topic coe-abc-alerts, das sie per Mail weitergibt. Unten liegt CloudTrail. Konsole, CLI und OpenTofu rufen die API von AWS auf. CloudTrail hält jeden Aufruf als Ereignis fest. Der Ereignisverlauf zeigt die Ereignisse der Verwaltung 90 Tage lang ohne Kosten. Der Trail coe-abc-trail gilt für beide Regionen und schreibt die Ereignisse alle paar Minuten als Dateien in den Bucket coe-abc-trail-<Konto>, verschlüsselt mit dem eigenen Schlüssel alias/coe-abc und mit Prüfsummen. Achte darauf, dass Logs zeigen, was eine Anwendung tut. Wer etwas am Konto ändert, zeigt CloudTrail.](../../../assets/figures/de/p7c1-audit.svg)

CloudTrail unterscheidet zwei Arten von Ereignissen. **Verwaltungsereignisse** betreffen Ressourcen, etwa `CreateBucket`, `PutMetricFilter` oder `DeleteTable`. **Datenereignisse** betreffen die Daten in einer Ressource, etwa das Lesen einer Datei mit `GetObject`, ein `PutItem` in DynamoDB oder den Aufruf einer Funktion. Datenereignisse fallen viel häufiger an, CloudTrail zeichnet sie deshalb nur auf, wenn du es verlangst.

Die Verwaltungsereignisse der letzten 90 Tage zeigt der **Ereignisverlauf** ohne Kosten, pro Region. In der Konsole findest du ihn unter CloudTrail › «Event history». Mit der CLI fragst du ihn nach einem Merkmal ab, etwa nach dem Dienst:

```bash
aws cloudtrail lookup-events --max-results 10 \
  --lookup-attributes AttributeKey=EventSource,AttributeValue=logs.amazonaws.com \
  --query 'Events[].[EventTime,EventName,Username]' --output table
```

Die Spalte `Username` nennt den Namen deiner Sitzung im Lab. Das ganze Ereignis als JSON steht im Feld `CloudTrailEvent`.

::::exercise[Spurensuche im Ereignisverlauf]
Finde im Ereignisverlauf heraus, wann und mit welchem Programm die Aufbewahrung deiner Log-Gruppe `/ecs/coe-abc-portal` zuletzt gesetzt wurde. Das Ereignis heisst `PutRetentionPolicy`.

:::solution
Diese Abfrage zeigt Zeit, Gruppe und Programm der letzten drei Ereignisse:

```bash
aws cloudtrail lookup-events --max-results 3 \
  --lookup-attributes AttributeKey=EventName,AttributeValue=PutRetentionPolicy \
  --query 'Events[].CloudTrailEvent' --output json \
  | python3 -c 'import json,sys; [print(e["eventTime"], e["requestParameters"]["logGroupName"], e["userAgent"][:110]) for e in map(json.loads, json.load(sys.stdin))]'
```

Das neuste Ereignis stammt von deinem letzten `tofu apply`. Das Feld `userAgent` beginnt mit `APN/1.0 HashiCorp` und enthält `terraform-provider-aws`, das ist der Provider, den OpenTofu verwendet. Hättest du die Aufbewahrung in der Konsole gesetzt, stünde dort die Kennung der Konsole.
:::
::::

## Ein Trail

Der Ereignisverlauf hat zwei Grenzen. Nach 90 Tagen ist ein Ereignis weg. Ausserdem kann niemand belegen, dass ein Ereignis unverändert ist. Ein **Trail** schreibt die Ereignisse als Dateien in einen Bucket, wo sie bleiben, solange du willst. Mit eingeschalteter Prüfung schreibt CloudTrail zudem jede Stunde eine signierte Datei mit den Prüfsummen aller Logdateien dieser Stunde. Damit lässt sich später zeigen, ob jemand eine Datei geändert oder gelöscht hat.

Den Bucket legst du wie die anderen Buckets des Kurses mit der CLI an, denn das Lab erlaubt OpenTofu nicht, Buckets zu erstellen:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api create-bucket --bucket coe-abc-trail-$ACCOUNT
aws s3api put-bucket-tagging --bucket coe-abc-trail-$ACCOUNT \
  --tagging 'TagSet=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=7}]'
```

Die Datei `audit.tf` liest den Bucket und legt den Trail an. Mit einer Bucket Policy gibt sie CloudTrail das Recht, in den Bucket zu schreiben:

::code{file="examples/tofu/modules/operations/audit.tf"}

CloudTrail prüft zuerst mit `GetBucketAcl`, wem der Bucket gehört. Dann schreibt es mit `PutObject` unter `AWSLogs/<Konto>/`. Beide Rechte gelten nur für deinen Trail, dafür sorgt die Bedingung auf `aws:SourceArn`. Die zweite Bedingung verlangt, dass jede Datei dir als Besitzerin oder Besitzer des Buckets gehört. `is_multi_region_trail` zeichnet die Ereignisse beider Regionen des Labs in einem Trail auf, `enable_log_file_validation` schaltet die Prüfung ein. Baust du das Modul Kapitel für Kapitel auf, lässt du die Zeile `kms_key_id` und den Eintrag `aws_kms_key_policy.main` in `depends_on` vorerst weg. Sie kommen in [Kapitel 7.2](../kms/) dazu, sobald es deinen Schlüssel gibt. In der Sitzung legst du den Schlüssel vor dem Aufbau an und übernimmst die Datei, wie sie ist.

Im Test lag die erste Datei vier Minuten nach dem Anlegen des Trails im Bucket, danach kamen alle paar Minuten neue dazu. Die Dateien liegen gepackt unter `AWSLogs/<Konto>/CloudTrail/<Region>/<Jahr>/<Monat>/<Tag>/`, die Prüfdateien unter `CloudTrail-Digest/`. In die Logs von CloudWatch schreiben kann ein Trail im Lab nicht.

Die erste Kopie der Verwaltungsereignisse kostet nichts. Jede weitere Kopie, etwa ein zweiter Trail mit denselben Ereignissen, kostet pro 100’000 Ereignisse. Auch Datenereignisse kosten pro 100’000. Dazu kommt der Speicher im Bucket. Ein zweiter Trail ist darum teurer als einer für beide Regionen.

::::exercise[Spur im Bucket (Vertiefung)]
Warte nach `tofu apply` zehn Minuten. Suche dann im Bucket des Trails die neuste Datei aus us-east-1 und zeige die ersten Ereignisse darin an. Welche Ereignisse findest du?

:::solution
Mit diesen Befehlen findest du die neuste Datei und packst sie aus:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
KEY=$(aws s3api list-objects-v2 --bucket coe-abc-trail-$ACCOUNT \
  --prefix AWSLogs/$ACCOUNT/CloudTrail/us-east-1/ \
  --query 'sort_by(Contents, &LastModified)[-1].Key' --output text)
aws s3 cp s3://coe-abc-trail-$ACCOUNT/$KEY - | gunzip \
  | python3 -c 'import json,sys; [print(r["eventTime"], r["eventSource"], r["eventName"]) for r in json.load(sys.stdin)["Records"][:15]]'
```

Die neuste Datei enthält oft nur wenige Ereignisse, im Test ein einziges. CloudTrail schreibt alle paar Minuten mehrere kleine Dateien. Nach 13 Minuten lagen 15 Dateien mit 165 Ereignissen im Bucket. Die meisten stammten vom Provider während `tofu apply`. Darunter waren Schreibaufrufe wie `CreateService` oder `PutMetricAlarm` und 52-mal `DescribeDBInstances`, mit dem der Provider wartet, bis die Datenbank bereit ist. Andere Ereignisse lösen Dienste von AWS für dich aus, etwa RDS oder ECS. Sie nennen den Dienst im Feld `invokedBy` der `userIdentity`. Einige stammen vom Lab selbst. Seine Rolle `vocareum` fragt mit `aws-sdk-php` immer wieder Dienste wie SageMaker, Glue und Redshift ab.
:::
::::

## GuardDuty und Security Hub

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Zwei weitere Dienste werten aus, was CloudTrail und das Netz aufzeichnen. **Amazon GuardDuty** sucht in den Ereignissen von CloudTrail, in den Flow Logs der VPC und in den Anfragen an DNS nach verdächtigem Verhalten. Es meldet etwa eine Instanz, die mit einer bekannten Adresse für Krypto-Mining spricht, oder Zugangsdaten, die plötzlich aus einem anderen Land benutzt werden. GuardDuty kostet pro Region je nach Menge der ausgewerteten Daten.

**AWS Security Hub** sammelt die Befunde von GuardDuty und anderen Diensten an einer Stelle und bewertet sie nach Schwere. Wer Security Hub einschaltet, schaltet auch **Security Hub CSPM** ein (Cloud Security Posture Management). Dieser Dienst prüft das Konto laufend gegen Empfehlungen wie die AWS Foundational Security Best Practices, etwa ob ein Bucket öffentlichen Zugriff sperrt. Früher hiess er selbst Security Hub, ältere Anleitungen nennen ihn noch so. In einem Konto mit Kundendaten gehören diese Dienste dazu.

Im Lab ist keiner davon eingeschaltet. `aws guardduty list-detectors` liefert eine leere Liste. `aws securityhub describe-hub` meldet, dass das Konto Security Hub CSPM nicht abonniert hat. Im Kurs schaltest du sie nicht ein. GuardDuty etwa kostet in jeder Region, in der es läuft.
