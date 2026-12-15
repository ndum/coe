---
title: Auto Scaling
description: Eine Auto Scaling Group über zwei Zonen mit Minimum, Wunsch und Maximum, Health Checks des Load Balancers mit Karenzzeit, Target Tracking auf die CPU, geplante Skalierung, der Ersatz von Instanzen und der Umgang mit Sitzungen im Learner Lab.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«Zwei Server sind schon besser als einer. Aber wer startet nachts einen neuen, wenn einer ausfällt? Und am Abend der Versammlung brauchen wir vielleicht vier, an den anderen Tagen reichen zwei.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine Auto Scaling Group mit einer Startvorlage über zwei Zonen anlegen
- Minimum, Wunsch und Maximum einer Gruppe festlegen
- Die Health Checks von EC2 und Load Balancer und die Karenzzeit erklären
- Eine Gruppe mit Target Tracking nach der CPU wachsen und schrumpfen lassen
- Eine Gruppe im Learner Lab am Ende einer Sitzung anhalten
:::

## Die Auto Scaling Group

Eine Auto Scaling Group hält eine Zahl gleicher Instanzen am Laufen. Drei Zahlen steuern sie. Das Minimum unterschreitet sie nie, das Maximum überschreitet sie nie. Dazwischen versucht sie, so viele Instanzen zu haben wie gewünscht (desired capacity). Fehlt eine Instanz, startet sie eine neue aus der Startvorlage. Ist eine zu viel da, beendet sie eine. Den Wunsch setzt du von Hand, ein Zeitplan oder eine Richtlinie, die Messwerte verfolgt.

Die Gruppe verteilt ihre Instanzen gleichmässig auf die Subnetze, die du ihr gibst. Mit `public1` und `public2` läuft je eine Instanz in us-east-1a und us-east-1b. Fällt eine Zone aus, startet die Gruppe den Ersatz in der anderen.

![Oben links liefern die Instanzen der Gruppe jede Minute ihre CPU an CloudWatch. Daraus entscheiden die beiden Alarme der Richtlinie, AlarmHigh und AlarmLow. Sie lösen die Richtlinie cpu-50 mit Target Tracking und dem Ziel von 50 Prozent aus, die den Wunsch der Auto Scaling Group setzt. Die Gruppe in der Mitte startet Instanzen aus der Startvorlage und ersetzt kranke, zwischen Minimum 2 und Maximum 4. Links in der Mitte fragt die Zielgruppe die Instanzen mit /healthz ab und meldet kranke Instanzen an die Gruppe. Unten zählt der Alarm coe-abc-unhealthy die kranken Ziele und benachrichtigt das Topic coe-abc-alerts von SNS, das eine Mail an dich schickt. Achte darauf, dass die Gruppe kranke Instanzen ohne den Alarm ersetzt, der Alarm meldet nur, dass es geschehen ist.](../../../assets/figures/de/p4c2-scaling.svg)

## Health Checks und Karenzzeit

Ohne weitere Angabe hält die Gruppe eine Instanz für gesund, solange EC2 sie als laufend meldet. Ein Portal, das abgestürzt ist, bemerkt sie so nicht. Mit dem Health-Check-Typ `ELB` zählt zusätzlich das Urteil der Zielgruppe. Meldet der Load Balancer eine Instanz als krank, beendet die Gruppe sie und startet eine neue.

Eine neue Instanz brauchte im Test rund anderthalb Minuten, bis das Skript Python installiert und das Portal gestartet hatte. In dieser Zeit fallen ihre Health Checks durch. Die Karenzzeit (health check grace period) gibt ihr diese Zeit, bevor die Gruppe dem Load Balancer glaubt. In der Konsole beträgt sie 300 Sekunden, mit der CLI 0 Sekunden, wenn du nichts angibst. Eine Instanz, die nicht mehr läuft, ersetzt die Gruppe auch während der Karenzzeit sofort.

Die Aufwärmzeit (default instance warmup) ist etwas anderes. Sie hält eine neue Instanz aus den Messwerten heraus, bis sie fertig gestartet ist, damit die CPU beim Installieren die Gruppe nicht weiter wachsen lässt. AWS schlägt 300 Sekunden als Anfang vor.

## Die Gruppe anlegen

Die Gruppe startet ihre eigenen Instanzen. Hast du in der Vertiefung von [Kapitel 4.1](../load-balancer/) zwei Instanzen von Hand gestartet, meldest du sie zuerst ab und beendest sie.

```bash
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
IDS=$(aws elbv2 describe-target-health --target-group-arn $TG --query 'TargetHealthDescriptions[].Target.Id' --output text)
aws elbv2 deregister-targets --target-group-arn $TG --targets $(for ID in $IDS; do echo Id=$ID; done)
aws ec2 terminate-instances --instance-ids $IDS --query 'TerminatingInstances[].CurrentState.Name' --output text
```

Die Gruppe selbst entsteht mit diesen Befehlen.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
PUBLIC=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*public*" \
  --query 'Subnets[].SubnetId' --output text)
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws autoscaling create-auto-scaling-group --auto-scaling-group-name coe-abc-portal \
  --launch-template 'LaunchTemplateName=coe-abc-portal,Version=$Default' \
  --min-size 2 --max-size 4 --desired-capacity 2 --vpc-zone-identifier "$(echo $PUBLIC | tr ' ' ',')" \
  --target-group-arns $TG --health-check-type ELB --health-check-grace-period 300 --default-instance-warmup 300 \
  --tags Key=course,Value=coe,PropagateAtLaunch=false Key=owner,Value=abc,PropagateAtLaunch=false \
  Key=part,Value=4,PropagateAtLaunch=false
aws autoscaling enable-metrics-collection --auto-scaling-group-name coe-abc-portal --granularity 1Minute
```

`$Default` steht in einfachen Anführungszeichen, weil es keine Variable der Shell ist, sondern die Standardversion der Vorlage meint. Die Tags der Gruppe gelten nur für sie selbst, ihre Instanzen bekommen ihre Tags aus der Vorlage. `enable-metrics-collection` lässt die Gruppe jede Minute melden, wie viele Instanzen sie hat und wünscht. Diese Metriken sind kostenlos. Den Zustand der Gruppe liest du so:

```bash
aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names coe-abc-portal \
  --query 'AutoScalingGroups[0].Instances[].[InstanceId, AvailabilityZone, LifecycleState, HealthStatus]' --output table
```

Im Test liefen die beiden Instanzen nach rund anderthalb Minuten als gesunde Ziele. Was die Gruppe tut und warum, steht in ihrem Verlauf:

```bash
aws autoscaling describe-scaling-activities --auto-scaling-group-name coe-abc-portal --max-items 5 \
  --query 'Activities[].[StartTime, StatusCode, Description]' --output table
```

## Target Tracking

Eine Richtlinie mit Target Tracking hält einen Messwert nahe an einem Ziel. Für das Portal ist das die mittlere CPU aller Instanzen der Gruppe, das Ziel 50 %. Liegt die CPU darüber, vergrössert die Richtlinie die Gruppe im Verhältnis, liegt sie lange darunter, verkleinert sie sie.

```text
gewünschte Instanzen = aufrunden(aktuelle Instanzen × aktuelle CPU / Ziel)
```

Zwei Instanzen mit 100 % CPU ergeben bei einem Ziel von 50 % vier Instanzen. Mehr als das Maximum werden es nie.

```bash
aws autoscaling put-scaling-policy --auto-scaling-group-name coe-abc-portal --policy-name cpu-50 \
  --policy-type TargetTrackingScaling \
  --target-tracking-configuration 'PredefinedMetricSpecification={PredefinedMetricType=ASGAverageCPUUtilization},TargetValue=50'
```

Für die Richtlinie legt AWS zwei Alarme in CloudWatch an. `AlarmHigh` schlägt an, wenn die mittlere CPU drei Minuten lang über 50 % liegt, `AlarmLow`, wenn sie 15 Minuten lang unter 45 % bleibt. Diese Alarme verwaltet die Richtlinie selbst, du änderst und löschst sie nicht. Die Gruppe wächst schnell und schrumpft vorsichtig, damit sie bei schwankender Last nicht ständig Instanzen startet und beendet. Mit Messwerten im Abstand von fünf Minuten reagierte sie viel langsamer. Darum schaltet die Startvorlage die detaillierte Überwachung ein, wie AWS es für Target Tracking mit der CPU empfiehlt.

Andere Richtlinien zählen etwa die Anfragen pro Ziel am Load Balancer (`ALBRequestCountPerTarget`) oder skalieren in Stufen nach einem eigenen Alarm. Für das Portal passt die CPU, weil jede Seite rechnet und der Lasttest in [Kapitel 4.4](../tests/) genau das tut.

:::cc
In CC hat der HorizontalPodAutoscaler die Zahl der Pods nach derselben Rechnung gesteuert, siehe [Autoscaling](https://cc.ndum.ch/observability/autoscaling/). Auch hier gilt, dass nur eine Stelle die Zahl bestimmen darf. Setzt du den Wunsch von Hand, überschreibt ihn die Richtlinie bei der nächsten Messung. In Teil 5 lässt du deshalb OpenTofu die Zahl der Instanzen nicht verwalten.
:::

## Geplante Skalierung

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Die Generalversammlung ist ein Termin. Statt auf die Last zu warten, kann die Gruppe vorher wachsen. Eine geplante Aktion setzt Minimum, Wunsch oder Maximum zu einer Zeit. Angenommen, die Versammlung beginnt am 21. Mai 2027 um 19 Uhr. Die Zeiten der CLI gelten in UTC, in der Schweiz ist es im Mai zwei Stunden später:

```bash
aws autoscaling put-scheduled-update-group-action --auto-scaling-group-name coe-abc-portal \
  --scheduled-action-name gv-start --start-time 2027-05-21T16:30:00Z --min-size 4 --desired-capacity 4
aws autoscaling put-scheduled-update-group-action --auto-scaling-group-name coe-abc-portal \
  --scheduled-action-name gv-end --start-time 2027-05-21T21:00:00Z --min-size 2 --desired-capacity 2
aws autoscaling describe-scheduled-actions --auto-scaling-group-name coe-abc-portal \
  --query 'ScheduledUpdateGroupActions[].[ScheduledActionName, StartTime, MinSize, DesiredCapacity]' --output table
```

Wiederholt sich ein Termin, nimmt die Aktion einen Ausdruck von cron mit fünf Feldern, etwa `--recurrence "0 7 * * 1-5" --time-zone Europe/Zurich` für jeden Werktag um 7 Uhr Schweizer Zeit. Für dieses Kapitel löschst du die beiden Aktionen wieder mit `aws autoscaling delete-scheduled-action --auto-scaling-group-name coe-abc-portal --scheduled-action-name gv-start` und demselben Befehl für `gv-end`.

## Instanzen ersetzen

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Die Gruppe startet neue Instanzen immer aus der Version der Vorlage, die beim Start gilt. Laufende Instanzen ändert sie nicht. Eine neue Version der Vorlage, ein neues Image von Amazon Linux oder ein neuer Stand des Portals, den das Skript beim Start herunterlädt, braucht deshalb neue Instanzen. AWS ersetzt sie mit einem Instance Refresh, den das Learner Lab aber nicht erlaubt. Du erreichst dasselbe von Hand. Die Richtlinie `OldestInstance` lässt die Gruppe beim Schrumpfen ihre ältesten Instanzen beenden. Dann hebst du Minimum und Wunsch auf 4. Sobald vier Ziele gesund sind, senkst du beide wieder auf 2:

```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --termination-policies OldestInstance
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 4 --desired-capacity 4
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 describe-target-health --target-group-arn $TG   --query 'TargetHealthDescriptions[].[Target.Id, TargetHealth.State]' --output text
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 2 --desired-capacity 2
```

Das Minimum von 4 hält die Richtlinie davon ab, die Gruppe bei niedriger CPU gleich wieder zu verkleinern. Bevor die Gruppe die alten Instanzen beendet, meldet sie sie beim Load Balancer ab, offene Anfragen haben dann noch 30 Sekunden Zeit. Im Test waren vier Ziele nach knapp zwei Minuten gesund, nach weiteren knapp zwei Minuten liefen nur noch die beiden neuen Instanzen. Zwei Benutzer auf der Startseite sahen dabei keinen einzigen Fehler.

## Im Learner Lab

Das Learner Lab erlaubt in einer Region höchstens neun gleichzeitig laufende Instanzen, weitere beendet es sofort. Ab 20 laufenden Instanzen sperrt AWS Academy das Konto und löscht alle Ressourcen darin. Eine Gruppe, die bei einem Fehler endlos neue Instanzen startet, darf diese Grenze nie erreichen. Das Maximum der Gruppe bleibt deshalb bei 4.

Am Ende einer Sitzung stoppt das Lab die laufenden Instanzen. Eine gestoppte Instanz hält die Gruppe für krank und ersetzt sie durch eine neue, die dann bis zum Ende der nächsten Sitzung läuft. Im Test nahm die Gruppe eine gestoppte Instanz nach gut 20 Sekunden ausser Betrieb, ihr Ersatz war nach knapp zwei Minuten gesund. Load Balancer und Datenbank laufen ohnehin weiter, die Datenbank lief im Test nach dem Ende der Sitzung die ganze Nacht. Schliesst du den Auftrag in einer Sitzung ab, räumst du danach wie in Auftrag 4 ab. Bleibt er offen, beendest du jede Sitzung so:

```bash
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 0 --desired-capacity 0
ALB=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 delete-load-balancer --load-balancer-arn $ALB
aws rds stop-db-instance --db-instance-identifier coe-abc-db --query DBInstance.DBInstanceStatus --output text
```

Startvorlage, Zielgruppe und Gruppe kosten nichts und bleiben stehen. Zu Beginn der nächsten Sitzung startest du die Datenbank, legst Load Balancer und Listener neu an und gibst der Gruppe wieder zwei Instanzen:

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
PUBLIC=$(aws ec2 describe-subnets --filters Name=vpc-id,Values=$VPC "Name=tag:Name,Values=*public*" \
  --query 'Subnets[].SubnetId' --output text)
ALB_GROUP=$(aws ec2 describe-security-groups --filters Name=vpc-id,Values=$VPC Name=group-name,Values=alb \
  --query 'SecurityGroups[0].GroupId' --output text)
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws rds start-db-instance --db-instance-identifier coe-abc-db --query DBInstance.DBInstanceStatus --output text
ALB=$(aws elbv2 create-load-balancer --name coe-abc-alb --subnets $PUBLIC --security-groups $ALB_GROUP \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=4 \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 create-listener --load-balancer-arn $ALB --protocol HTTP --port 80 \
  --default-actions Type=forward,TargetGroupArn=$TG
aws autoscaling update-auto-scaling-group --auto-scaling-group-name coe-abc-portal --min-size 2 --desired-capacity 2
```

Im Test antwortete das Portal gut zweieinhalb Minuten nach diesen Befehlen über den neuen Load Balancer. Eine gestoppte Datenbank brauchte in Teil 3 rund dreieinhalb Minuten für den Start, so lange meldet das Portal `degraded`. Läuft die Datenbank noch, meldet `start-db-instance` den Fehler `InvalidDBInstanceState`, die übrigen Befehle laufen trotzdem.

Der neue Load Balancer hat einen neuen DNS-Namen. Sobald du in [Kapitel 4.3](../alarms/) den Alarm angelegt hast, setzt du ihn danach mit demselben Befehl neu, denn er erkennt den Load Balancer an seiner Kennung. Dasselbe gilt für das Dashboard, falls du es in der Vertiefung angelegt hast. Teil 5 erledigt diese Schritte mit einem einzigen Befehl.

::::exercise[Gruppe mit dem Portal]
Lege die Gruppe mit der Richtlinie an. In welchen Zonen laufen ihre Instanzen? Rufe das Portal über den Load Balancer auf, bis du beide Instanzen gesehen hast. Was steht im Verlauf der Gruppe? Welche Alarme hat AWS für die Richtlinie angelegt?

:::solution
Die Gruppe startet je eine Instanz in us-east-1a und us-east-1b, nach rund anderthalb Minuten sind beide gesunde Ziele. Die Fusszeile des Portals nennt mal die eine, mal die andere Instanz mit ihrer Zone. Der Verlauf zeigt zwei Einträge `Launching a new EC2 instance` mit dem Grund, dass der Wunsch von 0 auf 2 stieg. `aws cloudwatch describe-alarms --alarm-name-prefix TargetTracking-coe-abc-portal --query 'MetricAlarms[].AlarmName'` zeigt einen Alarm mit `AlarmHigh` und einen mit `AlarmLow` im Namen.
:::
::::

::::exercise[Ende der Sitzung (Vertiefung)]
Beende die Sitzung wie oben beschrieben und beginne sie wieder. Warum genügt es nicht, die Instanzen der Gruppe vom Lab stoppen zu lassen? Was kostet ein vergessener Load Balancer in einer Woche?

:::solution
Die Gruppe hält gestoppte Instanzen für krank und startet neue, die nach dem Ende der Sitzung weiterlaufen, bis das Lab sie am Ende der nächsten Sitzung wieder stoppt. Mit dem Minimum und dem Wunsch auf 0 startet sie keine. Ein vergessener Load Balancer kostet mit seinen beiden öffentlichen Adressen in jeder der 168 Stunden einer Woche, auch ohne eine einzige Anfrage. Den Betrag rechnest du mit den aktuellen Preisen pro Stunde aus, etwa im Pricing Calculator. Zwei vergessene Instanzen samt Adressen kämen für dieselben Stunden dazu.
:::
::::
