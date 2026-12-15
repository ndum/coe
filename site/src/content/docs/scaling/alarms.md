---
title: Alarme
description: Metriken in CloudWatch mit Namespace, Dimensionen, Statistik und Periode, Alarme mit ihren Zuständen, Benachrichtigungen über ein Topic von SNS per Mail, ein Alarm für kranke Ziele und ein Dashboard für die Tests.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Wenn am Abend der Versammlung etwas klemmt, will ich es von dir hören und nicht von den Mitgliedern. Und ich möchte sehen können, wie es dem Portal geht, ohne jemanden anrufen zu müssen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine Metrik in CloudWatch mit Namespace, Dimensionen, Statistik und Periode beschreiben
- Einen Alarm mit Schwelle, Perioden und dem Umgang mit fehlenden Daten anlegen
- Eine Benachrichtigung per Mail über ein Topic von SNS einrichten
- Ein Dashboard mit den wichtigsten Metriken des Portals anlegen
- Ursachen und Symptome bei Alarmen unterscheiden
:::

## Metriken in CloudWatch

Die Dienste von AWS liefern ihre Messwerte als Metriken an CloudWatch. Eine Metrik hat einen Namespace wie `AWS/EC2` oder `AWS/ApplicationELB`, einen Namen wie `CPUUtilization` und Dimensionen, die sagen, wovon der Wert stammt. Dieselbe Metrik `CPUUtilization` gibt es pro Instanz mit der Dimension `InstanceId` und für eine ganze Gruppe mit `AutoScalingGroupName`. Beim Lesen wählst du eine Periode wie 60 Sekunden und eine Statistik wie Durchschnitt, Minimum, Maximum, Summe oder ein Perzentil wie p95.

Für das Portal zählen vor allem diese Metriken:

| Namespace | Metrik | Dimensionen | Sagt |
|---|---|---|---|
| `AWS/EC2` | `CPUUtilization` | `AutoScalingGroupName` | wie stark die Instanzen rechnen |
| `AWS/ApplicationELB` | `RequestCount` | `LoadBalancer` | wie viele Anfragen ankommen |
| `AWS/ApplicationELB` | `TargetResponseTime` | `LoadBalancer` | wie lange die Instanzen für eine Antwort brauchen |
| `AWS/ApplicationELB` | `HTTPCode_ELB_5XX_Count` | `LoadBalancer` | wie oft der Load Balancer selbst einen Fehler meldet |
| `AWS/ApplicationELB` | `HealthyHostCount`, `UnHealthyHostCount` | `LoadBalancer`, `TargetGroup` | wie viele Ziele gesund oder krank sind |
| `AWS/AutoScaling` | `GroupInServiceInstances` | `AutoScalingGroupName` | wie viele Instanzen die Gruppe in Betrieb hat |

EC2 liefert ohne Aufpreis alle fünf Minuten einen Wert, mit detaillierter Überwachung jede Minute. Der Load Balancer liefert jede Minute. Die Werte einer Metrik liest du mit der CLI so:

```bash
aws cloudwatch get-metric-statistics --namespace AWS/EC2 --metric-name CPUUtilization \
  --dimensions Name=AutoScalingGroupName,Value=coe-abc-portal --statistics Average --period 60 \
  --start-time $(date -u -d '-15 minutes' +%Y-%m-%dT%H:%M:%SZ) --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
  --query 'sort_by(Datapoints, &Timestamp)[].[Timestamp, Average]' --output text
```

Auf macOS kennt `date` die Option `-d` nicht, dort schreibst du `-v-15M` für die Zeit vor 15 Minuten.

## Alarme

Ein Alarm beobachtet eine Metrik und vergleicht sie mit einer Schwelle. Er kennt drei Zustände, `OK`, `ALARM` und `INSUFFICIENT_DATA` für fehlende Werte. Wie schnell er umschaltet, bestimmen Periode und Zahl der Perioden. Ein Alarm mit einer Periode von 60 Sekunden, der drei von drei Perioden über der Schwelle verlangt, meldet sich nach drei Minuten und übersieht eine kurze Spitze. Fehlen Werte, etwa weil der Load Balancer gerade nicht existiert, entscheidet `--treat-missing-data`, ob das als gut, schlecht oder unbekannt gilt.

Ändert ein Alarm seinen Zustand, löst er Aktionen aus. Das kann eine Richtlinie einer Auto Scaling Group sein, wie bei den Alarmen des Target Tracking, eine Aktion für eine Instanz oder eine Nachricht an ein Topic von Simple Notification Service (SNS).

## Benachrichtigung mit SNS

Ein Topic von SNS verteilt jede Nachricht an alle, die es abonniert haben, etwa an Adressen per Mail, an Queues von SQS oder an Lambda-Funktionen. Ein Abonnement per Mail gilt erst, wenn die Empfängerin den Link in der Mail von AWS bestätigt hat. Bis dahin steht es auf `PendingConfirmation`.

```bash
TOPIC=$(aws sns create-topic --name coe-abc-alerts \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 --query TopicArn --output text)
aws sns subscribe --topic-arn $TOPIC --protocol email --notification-endpoint vorname.name@example.org
```

Setze deine eigene Adresse ein und bestätige den Link in der Mail. Jede Mail von SNS enthält zudem einen Link zum Abmelden. Klickst du ihn, endet das Abonnement. Du müsstest es dann neu anlegen. Ob die Bestätigung angekommen ist, zeigt diese Liste:

```bash
aws sns list-subscriptions-by-topic --topic-arn $TOPIC --query 'Subscriptions[].[Protocol, Endpoint, SubscriptionArn]' --output text
```

## Der Alarm des Portals

Der Alarm meldet, wenn ein Ziel des Load Balancers krank ist. Er nennt Load Balancer und Zielgruppe mit dem hinteren Teil ihrer ARN. AWS empfiehlt für diese Metrik die Statistik Minimum, weil jeder Knoten des Load Balancers seine Ziele selbst prüft. Das Minimum ist nur dann 1, wenn alle Knoten das Ziel für krank halten.

```bash
ALB=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
TOPIC=$(aws sns create-topic --name coe-abc-alerts --query TopicArn --output text)
aws cloudwatch put-metric-alarm --alarm-name coe-abc-unhealthy \
  --alarm-description "Ein Ziel von coe-abc-alb besteht den Health Check nicht" \
  --namespace AWS/ApplicationELB --metric-name UnHealthyHostCount \
  --dimensions Name=TargetGroup,Value=${TG##*:} Name=LoadBalancer,Value=${ALB#*:loadbalancer/} \
  --statistic Minimum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching \
  --alarm-actions $TOPIC --ok-actions $TOPIC --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4
```

`create-topic` gibt für ein bestehendes Topic dessen ARN zurück, deshalb funktioniert der Block auch in einer neuen Sitzung. `${TG##*:}` schneidet von der ARN der Zielgruppe alles bis zum letzten Doppelpunkt ab, `${ALB#*:loadbalancer/}` alles bis `loadbalancer/`. Fehlende Werte gelten als gut, damit der Alarm nach dem Ende einer Sitzung ohne Load Balancer still bleibt. Weil er auch bei `OK` eine Mail schickt, erfährst du, wann der Ausfall vorbei ist.

Im Test wertete CloudWatch die Werte einer Minute zwei bis drei Minuten nach deren Ende aus. Ein krankes Ziel meldete der Alarm deshalb erst nach dreieinhalb Minuten. Er schlug zudem jedes Mal an, wenn die Gruppe hinter dem laufenden Load Balancer neue Instanzen startete, etwa beim Wachsen, denn ein neues Ziel gilt als krank, bis sein Portal läuft. Zu Beginn einer Sitzung blieb er still, weil der neue Load Balancer erst aktiv wurde, als das Portal schon lief. Bei neuen Instanzen lag der Wert eine Minute lang bei 1 oder 2, beim Ausfall in [Kapitel 4.4](../tests/) zwei Minuten lang bei 1. Mit `--evaluation-periods 2` hätte der Alarm im Test nur den Ausfall gemeldet, eine Minute später. Ob ein Ausfall eine oder zwei Minuten trifft, hängt aber davon ab, wann er beginnt. Ein Alarm über zwei Perioden kann ihn deshalb übersehen. Dieses Kapitel bleibt bei einer Periode und nimmt die zusätzlichen Mails in Kauf.

Ob die Mail ankommt, prüfst du, ohne etwas kaputt zu machen. `set-alarm-state` setzt den Zustand bis zur nächsten Auswertung von Hand:

```bash
aws cloudwatch set-alarm-state --alarm-name coe-abc-unhealthy --state-value ALARM --state-reason "Test der Benachrichtigung"
```

Im Test schaltete der Alarm wenige Sekunden nach dem Befehl um, SNS gab die Nachricht in derselben Sekunde weiter. Mit der nächsten Auswertung kehrte der Alarm zu `OK` zurück und schickte eine zweite Mail. In den Tests dauerte das zwischen zwölf Sekunden und zweieinhalb Minuten. Steht er schon auf `ALARM`, etwa kurz nach dem Start neuer Instanzen, ändert der Befehl nichts und es geht keine Mail hinaus. Warte dann, bis er wieder `OK` zeigt. Für jeden Alarm verlangt AWS eine Gebühr pro Monat.

:::cc
In CC hast du Alerts nach Symptomen und Ursachen unterschieden, siehe [Symptome und Ursachen](https://cc.ndum.ch/observability/slo/#symptome-und-ursachen). Ein krankes Ziel ist eine Ursache. Solange ein anderes Ziel gesund ist, merken die Mitglieder davon nichts. Ein Symptom wären Fehler, die der Load Balancer selbst ausliefert, oder Antwortzeiten, die steigen.
:::

## Ein Dashboard

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Ein Dashboard zeigt mehrere Metriken auf einer Seite der Konsole von CloudWatch. Für die Tests in [Kapitel 4.4](../tests/) legst du eines mit vier Feldern an, für Anfragen, Antwortzeit, CPU und die Zahl der Instanzen und Ziele:

```bash
LB=${ALB#*:loadbalancer/}
cat > dashboard.json <<EOF
{"widgets": [
  {"type": "metric", "x": 0, "y": 0, "width": 12, "height": 6, "properties": {"title": "Anfragen pro Minute",
    "region": "us-east-1", "stat": "Sum", "period": 60,
    "metrics": [["AWS/ApplicationELB", "RequestCount", "LoadBalancer", "$LB"]]}},
  {"type": "metric", "x": 12, "y": 0, "width": 12, "height": 6, "properties": {"title": "Antwortzeit p95 in Sekunden",
    "region": "us-east-1", "stat": "p95", "period": 60,
    "metrics": [["AWS/ApplicationELB", "TargetResponseTime", "LoadBalancer", "$LB"]]}},
  {"type": "metric", "x": 0, "y": 6, "width": 12, "height": 6, "properties": {"title": "CPU der Gruppe in Prozent",
    "region": "us-east-1", "stat": "Average", "period": 60,
    "metrics": [["AWS/EC2", "CPUUtilization", "AutoScalingGroupName", "coe-abc-portal"]]}},
  {"type": "metric", "x": 12, "y": 6, "width": 12, "height": 6, "properties": {"title": "Instanzen und Ziele",
    "region": "us-east-1", "stat": "Minimum", "period": 60,
    "metrics": [["AWS/AutoScaling", "GroupInServiceInstances", "AutoScalingGroupName", "coe-abc-portal"],
                ["AWS/ApplicationELB", "HealthyHostCount", "TargetGroup", "${TG##*:}", "LoadBalancer", "$LB"],
                [".", "UnHealthyHostCount", ".", ".", ".", "."]]}}
]}
EOF
aws cloudwatch put-dashboard --dashboard-name coe-abc-portal --dashboard-body file://dashboard.json
```

Ein Punkt in einer Zeile der Metriken übernimmt den Wert darüber. In der Konsole findest du das Dashboard unter CloudWatch › «Dashboards». Das kostenlose Angebot von CloudWatch umfasst nur wenige Dashboards, für jedes weitere verlangt AWS eine Gebühr pro Monat.

::::exercise[Alarm per Mail]
Lege das Topic an, abonniere es mit deiner Adresse und bestätige den Link. Lege den Alarm an und prüfe die Benachrichtigung mit `set-alarm-state`. Wie viele Mails bekommst du und warum? Was zeigt `aws cloudwatch describe-alarm-history --alarm-name coe-abc-unhealthy --history-item-type StateUpdate --query 'AlarmHistoryItems[].HistorySummary'`?

:::solution
Du bekommst zwei Mails, eine für den Wechsel zu `ALARM` und eine für die Rückkehr zu `OK`, weil der Alarm bei beiden Zuständen das Topic benachrichtigt. Die Rückkehr kommt mit der nächsten Auswertung, weil kein Ziel krank ist. Der Verlauf zeigt `Alarm updated from OK to ALARM` und `Alarm updated from ALARM to OK`, davor den Wechsel von `INSUFFICIENT_DATA` zu `OK` nach dem Anlegen. Den Grund «Test der Benachrichtigung» findest du in den Details des Eintrags. Für den Auftrag zählt dieser Test nicht, dort muss der Alarm durch einen echten Messwert auslösen.
:::
::::

::::exercise[Dashboard (Vertiefung)]
Lege das Dashboard an und öffne es in der Konsole. Welche Felder zeigen schon Werte, welche noch nicht? Rufe das Portal ein paar Mal über den Load Balancer auf und lade das Dashboard nach einer Minute neu.

:::solution
CPU und Instanzen zeigen schon Werte, weil die Instanzen laufen und die Gruppe ihre Metriken meldet. Anfragen und Antwortzeit bleiben leer, bis Anfragen über den Load Balancer laufen, denn der Load Balancer meldet diese Metriken nur, wenn es etwas zu zählen gibt. Die Health Checks zählen nicht als Anfragen. Nach einigen Aufrufen erscheinen beide Felder mit der nächsten Minute.
:::
::::
