---
title: Belegverarbeitung mit Containern (Idee B)
description: Die Kundschaft der Treuhand Aaregg reicht Belege über eine API ein, Worker auf Fargate verarbeiten sie aus einer Queue, wachsen am Monatsende mit und verlieren keinen Beleg.
sidebar:
  label: Idee B
  order: 4
---

:::message[Treuhand Aaregg]
«Am Ende jedes Monats schicken uns fast alle Kundinnen und Kunden ihre Belege in denselben paar Tagen. Künftig sollen sie die Belege selbst hochladen und sehen, was daraus geworden ist. Auch wenn am letzten Tag alle gleichzeitig kommen, darf kein Beleg verloren gehen. Belege sind vertraulich. Ausser uns und der Kundschaft, der sie gehören, sieht sie niemand. Unter dem Monat ist es ruhig, dann soll das System auch wenig kosten.»
:::

Idee B baut die Belegverarbeitung der Treuhand auf ECS Fargate. Eine API nimmt die Belege entgegen, legt sie in S3 ab und hinterlässt für jeden eine Nachricht in einer Queue von SQS. Worker holen die Nachrichten ab, prüfen die Belege und halten das Ergebnis in DynamoDB fest. Am Monatsende wachsen die Worker mit der Queue, danach schrumpfen sie wieder.

In Teil 6 lief das Portal auf Fargate und seine Tasks hatten öffentliche Adressen. Der Kern von Idee B lässt die Tasks so laufen. Neu liegt zwischen API und Worker eine Queue, die das Monatsende auffängt. Sie verliert keinen Beleg, auch wenn ein Worker mitten in der Arbeit stoppt. Die Worker skalieren nach den wartenden Belegen und laufen ab dem zweiten auf Fargate Spot. Private Subnetze ohne Weg ins Internet, aus denen die Tasks die Dienste von AWS über VPC-Endpunkte erreichen, sind eine Erweiterung.

## Ziel

Am Ende zeigst du der Treuhand drei Dinge. Ihre Kundschaft lädt Belege über HTTPS hoch und jedes Mandat sieht nur seine eigenen. Die Verarbeitung hält ein Monatsende im Zeitraffer aus, auch wenn mitten in der Spitze ein Worker ausfällt. Dabei geht kein Beleg verloren und du kennst die Zeit vom Upload bis zum Ergebnis. Und scheitert ein Beleg immer wieder, landet er in der Dead-Letter-Queue und ein Alarm meldet es dir per Mail.

## Anwendung

Der Kurs liefert die Anwendung im Ordner `apps/receipts`. Wie Portal und Shop läuft sie mit Flask und gunicorn. Ein einziges Image enthält zwei Rollen. Die API nimmt Belege als PDF, PNG oder JPEG bis 5 MB entgegen. Sie legt die Datei in den Bucket, schreibt einen Eintrag in die Tabelle und eine Nachricht in die Queue. Der Worker holt die Nachrichten einzeln ab, prüft Typ und Grösse und erkennt doppelt eingereichte Belege an der Prüfsumme SHA-256 der Datei. Erst wenn das Ergebnis in der Tabelle steht, löscht er die Nachricht. Ohne Einstellungen läuft alles auf deinem Laptop, die Dateien in einem Ordner, Tabelle und Queue in SQLite. Die Einstellungen liest die Anwendung aus Umgebungsvariablen.

| Variable | Wirkung |
|---|---|
| `RECEIPTS_ROLE` | Rolle `api` oder `worker`, das Image setzt `api` |
| `RECEIPTS_BUCKET` | Bucket für die Belege |
| `RECEIPTS_TABLE` | Tabelle für Mandate und Belege |
| `RECEIPTS_QUEUE_URL` | Adresse der Queue |
| `RECEIPTS_ADMIN_SECRET` | ARN des Geheimnisses mit dem Passwort der Übersicht |
| `RECEIPTS_RELEASE` | Version `1.0` oder `1.1`, erst die zweite lehnt ein beschädigtes PDF sauber ab |
| `RECEIPTS_LANG` | Sprache `de` oder `en` |
| `RECEIPTS_OWNER` | Dein Code am Fuss jeder Seite |
| `WORK_MS` | Rechenzeit pro Beleg in Millisekunden, 0 bis 10’000, damit die Worker im Lasttest zu tun haben |
| `RECEIPTS_TEXTRACT`, `RECEIPTS_STATE_MACHINE`, `RECEIPTS_DIRECT_UPLOAD` | Für die Erweiterungen, unten beschrieben |

Das Image baut das Skript aus [Zertifikat und Image](#zertifikat-und-image) wie in Teil 6 aus `apps/receipts` und pusht es in dein Repository. API und Worker laufen als zwei Services aus demselben Image. Mit `RECEIPTS_ROLE=worker` öffnet ein Task keinen Port und holt nur Nachrichten ab, er braucht deshalb keinen Load Balancer.

Die Treuhand legt für jede Kundin und jeden Kunden ein Mandat an. Ihre Übersicht unter `/office` verlangt den Benutzer `treuhand` und das Passwort aus Secrets Manager. Sie zeigt alle Mandate mit ihren Belegen und erzeugt für jedes Mandat einen persönlichen Link mit einem zufälligen Token, von dem die Tabelle nur den Hashwert speichert. Wer den Link öffnet, bekommt das Token als Cookie und sieht nur die Belege dieses Mandats. Ein Beleg geht von «eingegangen» über «in Arbeit» zu «erfasst», «Duplikat» oder «abgelehnt».

Jede Antwort der API trägt die Header `X-Receipts-Instance`, `X-Receipts-Zone` und `X-Receipts-Version`. `/healthz` antwortet, solange der Prozess läuft. `/status` prüft dazu Bucket, Tabelle, Queue und Geheimnis und meldet die wartenden Belege, die Belege in Arbeit und die Nachrichten in der Dead-Letter-Queue.

## Zielarchitektur

![Oben stehen die Kundschaft und die Treuhand mit ihren Browsern und der Lastgenerator load.py. Sie erreichen den Load Balancer coe-abc-alb über HTTPS mit einem importierten Zertifikat, Anfragen über HTTP leitet er mit 301 auf HTTPS um. Darunter liegen die Zonen us-east-1a und us-east-1b. Im öffentlichen Subnetz jeder Zone steht nur der Load Balancer. Im privaten Subnetz läuft je ein Task der API auf Fargate, der Load Balancer verteilt die Anfragen auf beide. Neben der API läuft in us-east-1a der erste Worker auf Fargate. Am Monatsende kommen bis zu sieben Worker auf Fargate Spot dazu, die ECS auf beide Zonen verteilt. Das Bild zeigt sie gestrichelt in us-east-1b. Die Tasks erreichen die Dienste von AWS über VPC-Endpunkte. In jeder Zone liegen Interface-Endpunkte für ecr.api, ecr.dkr, logs, sqs und secretsmanager, in der Routentabelle stehen Gateway-Endpunkte für S3 und DynamoDB und keine Route ins Internet. Rechts liegt, was für die ganze Region gilt. Das sind der Bucket coe-abc-receipts-<Konto> mit Versionierung, der Belege nach elf Jahren löscht, die Tabelle coe-abc-receipts mit PITR, die Queue coe-abc-receipts mit ihrer Dead-Letter-Queue nach drei Versuchen, das Repository coe-abc-receipts mit dem Image für API und Worker, Secrets Manager mit dem Passwort der Übersicht, Auto Scaling mit dem Ziel von 20 wartenden Belegen pro Worker, CloudWatch mit drei Alarmen, Dashboard und Logs und der State im Bucket coe-abc-tfstate-<Konto>. Achte darauf, dass kein Task eine öffentliche Adresse hat und jeder Weg zu einem Dienst über einen Endpunkt führt.](../../../assets/figures/de/project-b-architecture.svg)

Das Bild zeigt die Idee mit der Erweiterung «Privates Netz mit Endpunkten». Der Kern lässt die Tasks wie in Teil 6 mit einer öffentlichen Adresse in den öffentlichen Subnetzen laufen. Die Security Group der API lässt nur Anfragen des Load Balancers zu, die der Worker gar keine.

In der Erweiterung kennt die Routentabelle der privaten Subnetze keine Route ins Internet. Zu den Diensten von AWS führen VPC-Endpunkte. Für S3 und DynamoDB sind das Gateway-Endpunkte, Einträge in der Routentabelle, die nichts kosten. Für ECR, CloudWatch Logs, SQS und Secrets Manager legt AWS als Interface-Endpunkte in jedem Subnetz eine Netzwerkschnittstelle mit einer privaten Adresse an. Mit privatem DNS zeigen die üblichen Namen der Dienste auf diese Adressen, die Anwendung merkt davon nichts. ECR braucht zwei Endpunkte, `ecr.api` für die Anmeldung und `ecr.dkr` für das Image. Die Schichten des Images liefert S3 über den Gateway-Endpunkt.

Ein Interface-Endpunkt kostet pro Zone und Stunde. Fünf Endpunkte in zwei Zonen sind damit wie NAT-Gateways ein fester Posten. Dafür laufen die Belege nie über öffentliche Adressen und kein Task erreicht das Internet. Endpunkte in nur einer Zone kosten weniger. Fällt diese Zone aus, erreichen aber auch die Tasks der anderen Zone ihre Dienste nicht mehr. Diese Variante ist deshalb nur mit einer Begründung in der README erlaubt.

Der Load Balancer spricht HTTPS und leitet Anfragen über HTTP mit dem Status 301 dorthin um. Ein Zertifikat, dem jeder Browser vertraut, stellt ACM nur für eine eigene Domain aus. Eine solche hat das Lab nicht. Das Skript aus [Zertifikat und Image](#zertifikat-und-image) erzeugt deshalb ein selbst signiertes Zertifikat und importiert es in ACM. Der Browser warnt beim ersten Besuch, verschlüsselt ist die Verbindung trotzdem.

## Kern in zwei Terminen

Der Kern von Idee B beginnt mit den Modulen `network` und `service` aus Teil 6, aus deinem Code mit dem Tag `part6` oder aus `examples/tofu/modules`. Aus `service` werden zwei Services aus demselben Image, die API hinter dem Load Balancer und die Worker ohne ihn. Die Tasks laufen wie in Teil 6 mit einer öffentlichen Adresse in den öffentlichen Subnetzen. Private Subnetze hinter einem NAT-Gateway sind ebenfalls erlaubt, das NAT-Gateway kostet aber auch ohne einen einzigen Beleg. Dazu schreibst du die Queue mit ihrer Dead-Letter-Queue und dem Alarm, die Tabelle, das Geheimnis der Übersicht, den Listener mit HTTPS, die Strategie mit Fargate Spot und die Skalierung der Worker. Die Richtlinie für die Skalierung steht unter [Das Monatsende im Zeitraffer](#das-monatsende-im-zeitraffer). Zertifikat und Image legt ein Skript des Kurses an. Den Bucket der Belege mit Versionierung und Lifecycle-Regel legst du mit der CLI an, damit er jeden Abbau übersteht. Das private Netz mit Endpunkten ist eine Erweiterung.

Dein Projekt ist fertig, wenn es diese Abnahmekriterien erfüllt:

1. API und Worker laufen als zwei Services aus einem Image auf Fargate in zwei Zonen. Die API nimmt nur Anfragen des Load Balancers an, die Worker nehmen gar keine an. Alles entsteht aus deinem Code, jede Ressource trägt `part=project`.
2. Der Load Balancer spricht HTTPS mit dem importierten Zertifikat und leitet HTTP darauf um.
3. Die Queue gibt einen Beleg nach höchstens drei Versuchen an eine Dead-Letter-Queue weiter, die ihn 14 Tage behält. Ein Alarm meldet jede Nachricht darin.
4. Target Tracking skaliert die Worker nach den wartenden Belegen pro Worker zwischen einem und höchstens acht Workern. Der erste Worker läuft auf Fargate, jeder weitere auf Fargate Spot, die API nur auf Fargate.
5. Im Monatsende von `load.py` mit seinen Standardwerten, `--damaged 3` und `WORK_MS=2000` stoppst du einen Worker, sobald in der Spitze mehrere Worker laufen. Trotzdem scheitert keine Anfrage und kein Beleg fehlt. In der Spitze bleibt das p95 vom Upload bis zum Ergebnis bei höchstens sechs Minuten.

Die Kriterien 1 bis 4 prüft der Check mit `--idea b`. Kriterium 5 ist dein Test, ein Lauf von `load.py` mit zwei Grenzen. Wie das Monatsende abläuft, steht unter [Das Monatsende im Zeitraffer](#das-monatsende-im-zeitraffer). Wie du einen Worker stoppst, steht unter [Ausfall eines Workers](#ausfall-eines-workers). Die Zusammenfassung von `load.py` und die Skalierungsaktivitäten der Worker belegen das Ergebnis in deiner README.

Den Alarm lösen die drei beschädigten Belege im selben Lauf aus. Version 1.0 des Workers scheitert an ihnen. Nach drei Versuchen gibt die Queue sie an die Dead-Letter-Queue weiter und der Alarm meldet sich. Was danach mit ihnen geschieht, zeigt [Beschädigte Belege](#beschädigte-belege).

Willst du die Worker unter dem Monat auf null schrumpfen lassen, brauchst du für den ersten Worker eine zusätzliche Richtlinie mit Step Scaling. Ohne laufenden Worker kann Target Tracking keine wartenden Belege pro Worker berechnen. Begründe diese Variante in der README.

Am Ende des ersten Termins laufen beide Services, `/status` meldet über HTTPS `ok` und der Check mit `--idea b` erfüllt seine Zeilen. Im zweiten Termin folgen das Monatsende, der Alarm und der Screencast.

## Zertifikat und Image

Zertifikat und Image gehören nicht zum Lernziel des Projekts und überstehen jeden `tofu destroy`. Das Skript `apps/receipts/deploy/prepare.sh` im Kursrepo legt sie deshalb mit der CLI an. Es erstellt das Repository `coe-abc-receipts` in ECR mit unveränderlichen Tags und der Lifecycle Policy aus Teil 6, baut das Image und pusht es. Dann erzeugt es mit `openssl` ein selbst signiertes Zertifikat und importiert es in ACM. Starte es in CloudShell, dort ist Docker installiert:

```bash
cd ~/coe && git pull
bash ~/coe/apps/receipts/deploy/prepare.sh
```

Deinen Code liest das Skript wie die Checks aus `COE_CODE`. Am Ende nennt es die ARN des Zertifikats für den Listener und die Adresse des Images für die Task-Definitionen. Das Zertifikat legt es in `~/receipts.pem` ab. Ein zweiter Lauf findet Repository, Image und Zertifikat wieder und legt nichts doppelt an. Ein neues Image baust du mit einem neuen Tag, etwa mit `TAG=1.0.1` vor dem Aufruf. Dein Code liest das Repository wie in Teil 6 mit einer Data Source.

::code{file="apps/receipts/deploy/prepare.sh"}

## Pflichtblöcke

| Block | Bei Idee B |
|---|---|
| 1 Alles in OpenTofu | Netz, Load Balancer, Cluster, Services, Queues, Tabelle, Geheimnis, Skalierung, Alarm und Log-Gruppen entstehen aus deinem Code. Den Bucket der Belege legst du mit der CLI an, Repository, Image und Zertifikat das Skript `prepare.sh`. |
| 2 Zugriff | Die API nimmt nur Anfragen des Load Balancers an, die Worker nehmen gar keine an. Der Load Balancer spricht HTTPS. Jedes Mandat sieht nur seine Belege, die Übersicht der Treuhand liegt hinter einem Passwort aus Secrets Manager, das nie im State landet. |
| 3 Datenspeicher mit Backup | Die Tabelle mit Point-in-Time Recovery, der Bucket mit Versionierung und einer Lifecycle-Regel, die Belege nach elf Jahren löscht. |
| 4 Alarm und Logs | Ein Alarm auf die Dead-Letter-Queue meldet sich bei einem Topic. API und Worker schreiben in Log-Gruppen mit Aufbewahrung. |
| 5 Test | Das Monatsende im Zeitraffer mit einem gestoppten Worker, mit `load.py` gemessen. |
| 6 Kosten | Die Schätzung nennt einen Monat im Betrieb rund um die Uhr mit einem Monatsende. Daneben stehen die gemessenen Kosten im Lab. |
| 7 Dokumentation und Screencast | Die README enthält die Messwerte des Monatsendes. Der Screencast zeigt das Wachsen der Worker, das Ergebnis des Monatsendes und die Mail des Alarms. |

Nach Art. 958f OR bewahrt ein Unternehmen seine Belege zehn Jahre auf, gezählt ab dem Ende des Geschäftsjahres. S3 zählt ab dem Upload. Eine Regel mit zehn Jahren würde einen Beleg vom Januar also bis zu einem Jahr zu früh löschen. Die Lifecycle-Regel für `receipts/` wartet deshalb 4018 Tage, elf Jahre, für aktuelle und ältere Versionen.

## Das Monatsende im Zeitraffer

`load.py` im Ordner `apps/receipts` spielt das Ende eines Monats in 15 Minuten durch. In den ersten fünf Minuten reicht ab und zu jemand einen Beleg ein. Danach laden 30 Mandate fünf Minuten lang je 20 Belege hoch, jeweils einen bis vier auf einmal. Die letzten fünf Minuten sind wieder ruhig. Das Skript legt die Mandate des Tests mit dem Passwort der Übersicht an und baut erfundene Belege als PDF und PNG. Einige schickt es doppelt, damit der Worker Duplikate findet. Es braucht nur die Standardbibliothek von Python und läuft deshalb auch in CloudShell:

```bash
export RECEIPTS_PASSWORD=$(aws secretsmanager get-secret-value --secret-id <Name des Geheimnisses> --query SecretString --output text)
python3 load.py https://<Adresse des Load Balancers> --insecure
```

`--insecure` lässt das selbst signierte Zertifikat zu. Für den Test des Kerns gibst du `--damaged 3` mit, dann schickt das Skript in der Spitze drei beschädigte PDFs. Alle zehn Sekunden zeigt das Skript die eingereichten Belege, die Fehler, die Länge der Queue, die Belege in Arbeit, die Nachrichten in der Dead-Letter-Queue, die erledigten Belege, die Worker und p50 und p95 der Zeit vom Upload bis zum Ergebnis. Nach dem Monatsende wartet es, bis jeder Beleg erledigt ist. Dann fasst es zusammen, was es gemessen hat. Diese Zusammenfassung belegt in deiner README das Abnahmekriterium 5.

Die Worker skalierst du mit Target Tracking nach den wartenden Belegen pro Worker. CloudWatch rechnet diese Zahl mit Metric Math aus zwei Metriken aus, den sichtbaren Nachrichten der Queue (`ApproximateNumberOfMessagesVisible`) geteilt durch die laufenden Tasks der Worker (`RunningTaskCount` aus Container Insights). Container Insights schaltest du am Cluster ein. Die CPU sagt wenig über den Rückstand. Ein Worker arbeitet einen Beleg nach dem anderen ab und liegt bei voller CPU, ob zehn oder tausend Belege warten. Im Test schaffte ein Worker mit `WORK_MS=2000` rund 26 Belege pro Minute. Mit dem Ziel von 20 wartenden Belegen pro Worker wartet ein Beleg deshalb weniger als eine Minute, sobald genug Worker laufen.

So sieht die Richtlinie in OpenTofu aus. Die Namen der Ressourcen passt du an deinen Code an. Liegt die Queue in einem anderen Modul, gibst du ihren Namen als Variable weiter. Am Service der Worker sorgt `ignore_changes = [desired_count]` dafür, dass der nächste Plan die Zahl der Worker nicht zurücksetzt.

```hcl
resource "aws_appautoscaling_target" "worker" {
  service_namespace  = "ecs"
  resource_id        = "service/${aws_ecs_cluster.main.name}/${aws_ecs_service.worker.name}"
  scalable_dimension = "ecs:service:DesiredCount"
  min_capacity       = 1
  max_capacity       = 8
}

resource "aws_appautoscaling_policy" "backlog" {
  name               = "coe-${var.code}-receipts-backlog"
  policy_type        = "TargetTrackingScaling"
  service_namespace  = aws_appautoscaling_target.worker.service_namespace
  resource_id        = aws_appautoscaling_target.worker.resource_id
  scalable_dimension = aws_appautoscaling_target.worker.scalable_dimension

  target_tracking_scaling_policy_configuration {
    target_value       = 20
    scale_out_cooldown = 60
    scale_in_cooldown  = 120

    customized_metric_specification {
      metrics {
        id          = "waiting"
        label       = "Receipts waiting in the queue"
        return_data = false

        metric_stat {
          stat = "Sum"

          metric {
            namespace   = "AWS/SQS"
            metric_name = "ApproximateNumberOfMessagesVisible"

            dimensions {
              name  = "QueueName"
              value = aws_sqs_queue.receipts.name
            }
          }
        }
      }

      metrics {
        id          = "workers"
        label       = "Running workers"
        return_data = false

        metric_stat {
          stat = "Average"

          metric {
            namespace   = "ECS/ContainerInsights"
            metric_name = "RunningTaskCount"

            dimensions {
              name  = "ClusterName"
              value = aws_ecs_cluster.main.name
            }

            dimensions {
              name  = "ServiceName"
              value = aws_ecs_service.worker.name
            }
          }
        }
      }

      metrics {
        id          = "backlog"
        label       = "Receipts waiting per worker"
        expression  = "waiting / workers"
        return_data = true
      }
    }
  }
}
```

Im Test vom 12. Dezember 2026 reichten die 30 Mandate 667 Belege in 320 Anfragen ein. Keine Anfrage scheiterte und kein Beleg ging verloren, 24 erkannte der Worker als Duplikat. In der Spitze wuchs die Queue auf rund 440 Belege. Target Tracking hob die Worker von einem auf acht, allerdings erst rund vier Minuten, nachdem die wartenden Belege pro Worker das Ziel überschritten hatten. Sein Alarm für das Wachsen wartet drei Perioden von einer Minute, dazu kommen die Verzögerung der Metriken und der Start der Tasks. Sieben der acht Worker liefen auf Fargate Spot, verteilt auf beide Zonen. Zusammen schafften sie 210 bis 245 Belege pro Minute und drei Minuten nach dem Ende der Spitze war die Queue leer. Vom Upload bis zum Ergebnis vergingen p50 165 Sekunden und p95 250 Sekunden, der älteste Beleg wartete 266 Sekunden. Die beiden Tasks der API lagen nie über 13 % CPU. Im Test vom 14. Dezember 2026 kamen 656 Belege in 294 Anfragen. Die Queue wuchs auf 462 Belege, die Worker stiegen in einem Schritt von einem auf acht. 4,5 Minuten nach der Spitze war die Queue leer. Das p95 vom Upload bis zum Ergebnis lag bei 330 Sekunden, knapp unter der Grenze von sechs Minuten.

Das Schrumpfen dauerte länger. Der Alarm für das Schrumpfen wartet 15 Perioden unter 90 % des Ziels. Danach nahm Target Tracking alle drei Minuten einen Worker weg. 40 Minuten nach dem Ende der Spitze lief wieder ein einziger Worker. AWS legt Target Tracking so aus, dass die Verfügbarkeit vorgeht. Es wächst so schnell, wie die Metrik es verlangt, schrumpfen lässt es die Worker nur schrittweise. Die Skalierungsaktivitäten der Worker zeigen jeden Schritt mit seiner Zeit:

```bash
aws application-autoscaling describe-scaling-activities --service-namespace ecs --resource-id service/<Cluster>/<Service der Worker> --query 'ScalingActivities[].[StartTime,Description]' --output text
```

## Ausfall eines Workers

Ein Worker kann jederzeit verschwinden. Auf Fargate Spot holt AWS die Kapazität mit zwei Minuten Vorwarnung zurück und ein Release ersetzt alle Worker nach und nach. ECS schickt dem Container dann SIGTERM und wartet die Zeit aus `stopTimeout` ab, ohne Angabe 30 Sekunden. Erst dann beendet es ihn mit SIGKILL. Der Worker nimmt nach SIGTERM keinen neuen Beleg mehr an und schliesst den laufenden ab. Eine Nachricht, die er schon geholt, aber noch nicht begonnen hat, gibt er sofort an die Queue zurück. Stirbt ein Worker mitten in der Arbeit, wird seine Nachricht nach dem Visibility Timeout der Queue wieder sichtbar und ein anderer Worker übernimmt sie. Jeder Schreibvorgang in die Tabelle trägt eine Bedingung, deshalb schadet es nicht, wenn ein Beleg zweimal in Arbeit kommt.

1. Starte `load.py` und warte, bis in der Spitze mehrere Worker laufen.
2. Stoppe einen Worker mit `aws ecs stop-task --cluster <Cluster> --task <ID des Tasks>` und notiere die Zeit.
3. Lies im Log des Workers nach, wann SIGTERM ankam und wann er sich beendete. ECS startet sofort einen neuen Worker.
4. Prüfe in der Zusammenfassung von `load.py`, dass kein Beleg fehlt.

Im Test vom 12. Dezember 2026 kam SIGTERM drei Sekunden nach dem Befehl beim Worker an. Er nahm keinen neuen Beleg mehr an und beendete sich drei Sekunden später. Von 43 Belegen fehlte keiner. Im Test vom 14. Dezember 2026 traf der Stopp einen Worker auf Fargate Spot, während 380 Belege warteten. SIGTERM kam innert zwei Sekunden an, der Worker beendete sich 1,9 Sekunden später und sein Ersatz lief nach 24 Sekunden.

## Beschädigte Belege

Version 1.0 des Workers scheitert an einem beschädigten PDF. Er löscht die Nachricht nicht und nach dem Visibility Timeout holt der nächste Worker sie wieder. Nach drei Versuchen gibt die Queue sie an die Dead-Letter-Queue weiter. Ein Alarm auf ihre Nachrichten meldet sich. Dort bleibt der Beleg 14 Tage, bis du den Fehler behoben hast. Version 1.1 lehnt ein beschädigtes PDF sauber ab.

Für den Kern genügt es, dem Monatsende `--damaged 3` mitzugeben, wie es Kriterium 5 verlangt. Dann lösen die beschädigten Belege im selben Lauf den Alarm aus. Die Schritte 1 und 2 zeigen dasselbe in einem kurzen Lauf, die Schritte 3 bis 5 gehören zur Erweiterung «Release mit Redrive».

1. Starte `load.py` mit beschädigten Belegen, etwa mit `--minutes 3 --clients 6 --receipts 5 --damaged 3`.
2. Warte, bis die drei Nachrichten in der Dead-Letter-Queue liegen und der Alarm sich meldet. `load.py` zeigt sie in der Spalte `dead`.
3. Setze `RECEIPTS_RELEASE` auf `1.1` und warte, bis ECS alle Worker ersetzt hat.
4. Hol die Nachrichten mit `aws sqs start-message-move-task --source-arn <ARN der Dead-Letter-Queue>` zurück. Ohne Ziel schickt SQS sie in die Queue, aus der sie kamen.
5. Prüfe, dass Version 1.1 die drei Belege als beschädigt ablehnt und die Dead-Letter-Queue leer ist.

Im Test vom 12. Dezember 2026 scheiterten die drei PDFs je dreimal und lagen fünf Minuten nach dem Start von `load.py` in der Dead-Letter-Queue. Der Alarm meldete sich zwei Minuten danach. Version 1.1 lief nach viereinhalb Minuten auf allen Tasks. Der Redrive brachte die drei Nachrichten in rund 20 Sekunden zurück und Version 1.1 lehnte die Belege beim vierten Versuch ab.

## Erweiterungen

Für eine Note über 5,0 baust du eine dieser Erweiterungen. Etwa eine Stunde brauchen diese zwei, sie passen in den zweiten Termin, wenn dein Kern früh steht:

- Texterkennung mit Textract. Mit `RECEIPTS_TEXTRACT=1` liest der Worker jeden Beleg, den er erfasst, mit AnalyzeExpense und hält Lieferant, Datum, Total und MWST fest, die Seiten zeigen sie unter dem Ergebnis. Im privaten Netz brauchen die Tasks dafür den Interface-Endpunkt `textract`. Du zeigst im Screencast einige Belege und rechnest aus, was Textract für ein Monatsende kosten würde.
- Release mit Redrive. Nach dem Monatsende liegen die beschädigten Belege in der Dead-Letter-Queue. Du spielst Version 1.1 ein und holst sie mit einem Redrive zurück, wie es [Beschädigte Belege](#beschädigte-belege) beschreibt. Version 1.1 lehnt sie ab und die Dead-Letter-Queue ist danach leer. Du misst die Dauer von Release und Redrive und schreibst ein Runbook für Belege in der Dead-Letter-Queue in deine README.

Einen dritten Termin brauchen diese drei:

- Privates Netz mit Endpunkten. Die Tasks laufen ohne öffentliche Adresse in privaten Subnetzen ohne Route ins Internet. Sie erreichen S3 und DynamoDB über Gateway-Endpunkte und ECR, CloudWatch Logs, SQS und Secrets Manager über Interface-Endpunkte, wie es die [Zielarchitektur](#zielarchitektur) beschreibt. Du begründest in der README, was die Endpunkte kosten und was sie schützen. Der Check nennt die Endpunkte in seinen Hinweisen.
- Verarbeitung mit Step Functions. Mit `RECEIPTS_STATE_MACHINE` und der ARN einer State Machine prüft der Worker Typ und Grösse, rechnet die Prüfsumme und übergibt den Beleg einer Ausführung, die den Namen des Belegs trägt. Die State Machine sichert die Prüfsumme mit einem bedingten PutItem und erkennt so Duplikate. Ist Textract eingeschaltet, liest sie den Beleg. Das Ergebnis hält sie mit UpdateItem fest, bei Drosselung mit Wiederholungen. Im privaten Netz brauchen die Tasks dafür den Endpunkt `states`. Du zeigst in der Konsole eine erfolgreiche Ausführung, ein Duplikat und einen Fehler.
- Direkter Upload nach S3. Mit `RECEIPTS_DIRECT_UPLOAD=1` gibt die API dem Browser für jede Datei ein Presigned POST, fünf Minuten gültig und für höchstens 5 MB. Der Browser schickt die Datei direkt an S3 und S3 meldet jede neue Datei unter `receipts/` an die Queue. Der Bucket braucht dafür CORS für die Adresse des Load Balancers und die Queue eine Policy, die S3 das Senden erlaubt. Du zeigst, dass die Dateien die Tasks nicht mehr passieren. Dazu misst du die Zeit vom Upload bis zum Ergebnis.

Im Test vom 12. Dezember 2026 liefen Textract, Step Functions und der direkte Upload zusammen. S3 nahm ein Presigned POST in rund 0,33 Sekunden an und lehnte eine Datei über 5 MB mit `EntityTooLarge` ab. Mit State Machine und Textract waren die Belege 5,7 bis 5,9 Sekunden nach der Meldung von S3 mit Lieferant, Datum, Total und MWST erfasst. Ein PNG ohne Text dauerte 10,3 Sekunden, ein Duplikat 4,1 Sekunden. Liest der Worker die Belege selbst mit Textract, waren es 3,2 bis 5,8 Sekunden. Eine Datei, die nach dem Signieren nie bei S3 ankommt, zeigt die Seite nach zehn Minuten als «nicht angekommen».

## Hinweise zum Learner Lab

- Die Tasks verwenden LabRole als Task-Rolle und als Ausführungsrolle, eigene Rollen kannst du im Lab nicht anlegen. LabRole darf auch Textract und Step Functions aufrufen.
- Für das private Netz braucht privates DNS der Interface-Endpunkte in der VPC `enable_dns_support` und `enable_dns_hostnames`. Lass die Services erst entstehen, wenn die Endpunkte bereit sind, etwa mit `depends_on`. Sonst finden die ersten Tasks den Weg zu ECR nicht und ECS startet sie immer wieder neu.
- Das Skript `prepare.sh` erzeugt das Zertifikat mit `openssl` und importiert es mit `aws acm import-certificate`. So landet sein privater Schlüssel nicht im State. Es trägt neben dem eigenen Namen den Namen `*.us-east-1.elb.amazonaws.com`, deshalb prüft `curl --cacert ~/receipts.pem` die Verbindung zum Load Balancer ohne `--insecure`.
- Den Bucket der Belege legst du mit der CLI an, Repository und Zertifikat das Skript. Alle drei bleiben nach `tofu destroy` stehen.
- Im Test liefen zwei Tasks der API und acht Worker gleichzeitig, sieben davon auf Fargate Spot. Textract und Step Functions funktionieren im Lab ebenfalls.
- Load Balancer und Tasks kosten auch ohne einen einzigen Beleg, im privaten Netz auch die Endpunkte. Beende deshalb jede Sitzung mit `tofu destroy`.
- Löschst du die Tabelle mit eingeschaltetem Point-in-Time Recovery, legt DynamoDB ein Systembackup an. Es bleibt 35 Tage und kostet nichts.
- Der erste Aufbau mit dem Image, den Buckets und `tofu apply` dauerte im Test mit dem privaten Netz rund fünf Minuten für 55 Ressourcen. Ein Release beider Services dauerte vier bis viereinhalb Minuten.

## Kosten pro Sitzung

Auch ohne Last kosten der Load Balancer des Kerns mit seinen beiden Adressen und die drei Tasks mit je 0,25 vCPU, 0,5 GB und einer öffentlichen Adresse pro Stunde. Container Insights kostet nach der Zahl seiner rund 60 Metriken. Queues, Tabelle, Bucket, Geheimnis, Alarm und Logs kosten zusammen fast nichts. Die zusätzlichen Worker des Monatsendes liefen im Test zusammen gut drei Task-Stunden. Das fällt selbst zum normalen Preis von Fargate kaum ins Gewicht, auf Spot zahlst du laut AWS noch weniger.

Im privaten Netz fallen die öffentlichen Adressen der Tasks weg, dafür kommen fünf Interface-Endpunkte in zwei Zonen dazu, die pro Zone und Stunde kosten.

Textract kostet pro Seite, das Monatsende mit 667 Belegen wird damit teuer. Lass es deshalb ohne Textract laufen und zeig die Erweiterung mit einigen Belegen. Im privaten Netz kommen die Endpunkte `textract` und `states` dazu, die ebenfalls pro Zone und Stunde kosten. Beende jede Sitzung mit `tofu destroy`, denn Load Balancer und Tasks kosten auch ohne einen einzigen Beleg.
