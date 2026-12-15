---
title: Last- und Ausfalltest
description: Einen Test mit Erwartung und Messwerten planen, mit dem Lastgenerator des Kurses die Gruppe wachsen lassen, den Ausfall einer Instanz nachstellen, Alarm und Ersatz beobachten und festhalten, was die Tests nicht zeigen.
sidebar:
  order: 4
---

:::message[Simone Wyss]
«Der Vorstand glaubt erst, dass das Portal den Abend übersteht, wenn wir es ausprobiert haben. Spiel die Versammlung durch, bevor sie stattfindet. Und schaltet dabei ruhig einmal einen Server ab.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Einen Test mit Erwartung, Messung und Abbruchgrenze planen
- Mit einem Lastgenerator eine Gruppe wachsen lassen und die Zeiten messen
- Den Ausfall einer Instanz nachstellen und Alarm und Ersatz beobachten
- Die Ergebnisse eines Tests festhalten
- Benennen, welche Ausfälle die Tests nicht abdecken
:::

## Einen Test planen

Ein Test beantwortet eine Frage. Vor dem Start schreibst du auf, was du erwartest, woran du es misst und wann du abbrichst. Für den Lasttest lautet die Frage etwa, ob die Gruppe wächst, bevor die Antworten zu langsam werden. Du erwartest, dass sie nach einigen Minuten von zwei auf vier Instanzen wächst und die Antwortzeit danach sinkt. Du misst die Zeiten mit der Uhr und liest Instanzen und Antwortzeit ab. Abbrechen würdest du, wenn sich die Fehler häufen und die Gruppe nicht wächst.

Halte jedes Ergebnis mit Uhrzeit fest. Für den Auftrag reicht eine Tabelle in `tests.md` in deinem Ordner `part4`:

| Test | Erwartung | Gemessen |
|---|---|---|
| Lasttest, Zeit bis zur ersten neuen Instanz | einige Minuten | |
| Lasttest, Instanzen am Ende | 4 | |
| Lasttest, Antwortzeit p95 vor und nach dem Wachsen | sinkt | |
| Ausfall, Zeit bis das Ziel krank ist | rund 20 Sekunden | |
| Ausfall, Zeit bis zur Mail | wenige Minuten | |
| Ausfall, Zeit bis zum gesunden Ersatz | einige Minuten | |
| Ausfall, fehlgeschlagene Anfragen | wenige | |

## Der Lasttest

Der Lastgenerator `load.py` aus dem Kursrepo braucht nur Python. Er schickt mit mehreren Benutzern Anfragen, so schnell das Portal antwortet. Alle zehn Sekunden gibt er aus, wie viele Anfragen gelangen, wie lange sie dauerten und welche Instanzen antworteten. Er läuft am besten in CloudShell, das in derselben Region liegt wie das Portal. Die Seite `/work?ms=100` lässt eine CPU pro Anfrage 100 Millisekunden rechnen, damit die Last in der CPU sichtbar wird.

```bash
cd ~/coe && git pull
DNS=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].DNSName' --output text)
python3 ~/coe/apps/portal/load.py "http://$DNS/work?ms=100" --users 20 --minutes 12
```

Während der Test läuft, beobachtest du die Gruppe in einem zweiten Tab von CloudShell:

```bash
while true; do
  aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names coe-abc-portal \
    --query 'AutoScalingGroups[0].[DesiredCapacity, length(Instances[?LifecycleState==`InService`])]' --output text
  sleep 15
done
```

Die Schleife gibt alle 15 Sekunden den Wunsch der Gruppe und die Zahl der Instanzen in Betrieb aus, `Ctrl+C` beendet sie. Hast du in der Vertiefung von [Kapitel 4.3](../alarms/) das Dashboard angelegt, zeigt es dir in der Konsole zusätzlich Anfragen und Antwortzeit.

Im Test vom 9.12.2026 lief der Lastgenerator in us-east-1. Zwei Instanzen beantworteten rund 110 Anfragen pro Sekunde mit einem Median (p50) von gut 170 Millisekunden und einem p95 zwischen 250 und 290 Millisekunden, ihre CPU lag bei fast 100 %. Nach gut viereinhalb Minuten schlug `AlarmHigh` an und die Gruppe setzte ihren Wunsch von 2 auf 4. Nach sechs Minuten antworteten vier Instanzen. Nun kamen rund 146 Anfragen pro Sekunde durch, der Median sank auf 128 und p95 auf rund 195 Millisekunden. Fehler gab es keine. Die CPU blieb trotzdem über 90 %, weil jeder Benutzer seine nächste Anfrage schickt, sobald die letzte zurück ist. Die Richtlinie hätte weitere Instanzen verlangt, doch das Maximum der Gruppe liegt bei 4.

Vom Laptop aus gelingt der Test ebenfalls, er misst dann aber vor allem den Weg über den Atlantik. Aus der Schweiz schickten die 20 Benutzer im Test nur rund 64 Anfragen pro Sekunde. Die Gruppe wuchs auch dann, der Median sank aber nur von 305 auf 290 Millisekunden.

## Die Gruppe schrumpft

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Nach dem Test schrumpft die Gruppe zurück auf zwei Instanzen, sobald die CPU lange genug unter dem Ziel liegt. Im Test dauerte das gut 18 Minuten. Die Gruppe gab die Instanzen dabei einzeln ab. Die Schleife aus dem Lasttest zeigt dir, wann ihr Wunsch sinkt.

## Der Ausfalltest

Den Ausfalltest startest du frühestens etwa zehn Minuten nach dem Beginn des Lasttests. Bis dahin ist die Gruppe gewachsen und ihre neuen Instanzen sind gesund, in den Tests nach fünf bis sechs Minuten. Mitten im Wachsen liesse sich ein Ausfall kaum vom Start der neuen Instanzen unterscheiden, denn auch neue Instanzen zählen als krank, bis ihr Portal läuft. Läuft der Lasttest noch, startest du den Ausfalltest in einem weiteren Tab.

Für den Ausfall hältst du das Portal auf einer Instanz an. Die Instanz läuft weiter, beantwortet aber keine Anfragen mehr, wie nach einem Absturz des Portals. Damit du siehst, ob Mitglieder etwas merken, laufen währenddessen zwei Benutzer auf der Startseite:

```bash
DNS=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].DNSName' --output text)
python3 ~/coe/apps/portal/load.py "http://$DNS/" --users 2 --minutes 10 &
ID=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names coe-abc-portal \
  --query 'AutoScalingGroups[0].Instances[0].InstanceId' --output text)
aws ssm send-command --instance-ids $ID --document-name AWS-RunShellScript \
  --parameters 'commands=["systemctl stop portal"]' --query Command.Status --output text
date +%H:%M:%S
```

`send-command` führt den Befehl über den Agenten von Session Manager als root auf der Instanz aus, so wie du es in einer Shell mit `sudo` tätest. Das `&` lässt den Lastgenerator im Hintergrund laufen, seine Zeilen erscheinen zwischen deinen Befehlen. Den Weg der Instanz verfolgst du mit dem Zustand des Ziels, dem Alarm und dem Verlauf der Gruppe:

```bash
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
aws elbv2 describe-target-health --target-group-arn $TG \
  --query 'TargetHealthDescriptions[].[Target.Id, TargetHealth.State]' --output text
aws cloudwatch describe-alarms --alarm-names coe-abc-unhealthy --query 'MetricAlarms[0].StateValue' --output text
aws autoscaling describe-scaling-activities --auto-scaling-group-name coe-abc-portal \
  --query 'Activities[:2].[StartTime, Description, Cause]' --output text
```

Im Test vom 9.12.2026 sank die Zahl der gesunden Ziele nach gut 20 Sekunden, nach 37 Sekunden galt das Ziel als krank. Bis dahin gingen Anfragen an die Instanz ohne Portal und scheiterten, in der ersten Minute 6,8 Prozent aller Anfragen, danach keine mehr. Nach 72 Sekunden nahm die Gruppe die Instanz mit dem Grund «ELB system health check failure» ausser Betrieb und startete einen Ersatz, der nach 2,6 Minuten gesund war. Der Alarm schlug erst nach 3,5 Minuten an, weil CloudWatch die Werte einer Minute erst zwei bis drei Minuten nach deren Ende auswertete. Da lief der Ersatz schon. Nach 5,5 Minuten kehrte der Alarm zu `OK` zurück. Im Test vom 14.12.2026 galt das Ziel schon nach 17 Sekunden als krank. Der Alarm schlug nach 2,6 Minuten an, elf Sekunden bevor der Ersatz gesund war. Von 4373 Anfragen scheiterten 16, alle in den ersten 25 Sekunden. Die Benachrichtigung geht also ungefähr dann hinaus, wenn die Gruppe den Schaden behebt. Beim Lasttest hatte der Alarm bereits einmal angeschlagen, weil auch neue Instanzen als krank zählen, bis ihr Portal läuft.

Beendest du eine Instanz mit `aws ec2 terminate-instances`, statt ihr Portal anzuhalten, ersetzt die Gruppe sie ebenso. Im Test bemerkte sie das nach knapp zwei Minuten und startete sofort einen Ersatz, der nach dreieinhalb Minuten gesund war. Ein beendetes Ziel zählt der Load Balancer nicht als krank. Der Alarm schlug trotzdem an, weil der Ersatz als krank zählte, bis sein Portal lief.

## Grenzen der Tests

Die Tests zeigen, dass das Portal mehr Last mit mehr Instanzen trägt und den Ausfall einer Instanz übersteht. Andere Ausfälle decken sie nicht ab. Die Datenbank läuft in einer einzigen Zone. Fällt sie aus, hilft keine Zahl von Instanzen, das Portal meldet dann `degraded`. Erst Multi-AZ aus [Kapitel 3.2](../../storage/rds/) entfernt diesen Single Point of Failure. Dafür betreibt RDS eine Kopie in einer zweiten Zone, die du ebenfalls bezahlst. Den Ausfall einer ganzen Zone kannst du im Learner Lab nicht auslösen. Die Gruppe würde dann alle Instanzen in der verbleibenden Zone starten, solange diese genug Platz hat. Gegen den Ausfall der Region schützt erst eine zweite Region, wie sie Projektidee D aufbaut.

Auch die Last ist eine Annahme. 20 Benutzer, die ohne Pause Seiten anfordern, die 100 Millisekunden rechnen, entsprechen nicht 300 Mitgliedern, die abstimmen. Ein Test sagt nur etwas über die Last, die er erzeugt.

:::cc
In CC hast du mit `load.py` den Webshop belastet und den HorizontalPodAutoscaler beobachtet, siehe [Der Lasttest](https://cc.ndum.ch/observability/autoscaling/#der-lasttest). Pods starteten in Sekunden, Instanzen brauchen Minuten. Darum hilft bei EC2 eine geplante Skalierung vor einem bekannten Termin mehr als in Kubernetes.
:::

::::exercise[Lasttest]
Führe den Lasttest durch und halte die Zeiten in deiner Tabelle fest. Wann startet die Gruppe die erste neue Instanz? Ab wann antworten mehr als zwei Instanzen? Was geschieht mit der Antwortzeit?

:::solution
In den Tests setzte die Gruppe ihren Wunsch nach knapp vier bis gut viereinhalb Minuten von 2 auf 4 und startete beide Instanzen zugleich. `AlarmHigh` verlangt drei Minuten mit mehr als 50 % CPU. Den Wert einer Minute kennt CloudWatch erst nach deren Ende. Nach gut fünf bis sechs Minuten antworteten vier Instanzen, weil eine neue Instanz rund anderthalb Minuten zum Starten braucht. Mit dem Lastgenerator in us-east-1 sank der Median von gut 170 auf 128 Millisekunden, p95 von 250 bis 290 auf rund 195 Millisekunden. Zugleich stieg die Zahl der Anfragen von 110 auf 146 pro Sekunde, weil die Benutzer ihre nächste Anfrage früher schicken.
:::
::::

::::exercise[Ausfalltest]
Halte das Portal auf einer Instanz an und miss, wann das Ziel krank ist, wann die Mail ankommt und wann der Ersatz gesund ist. Wie viele Anfragen schlugen fehl? Warum ersetzt die Gruppe die Instanz, obwohl sie noch läuft?

:::solution
In den Tests galt das Ziel nach 17 bis 37 Sekunden als krank. Der Ersatz war nach 2,6 bis 2,8 Minuten gesund, der Alarm schlug nach 2,6 bis 3,5 Minuten an. SNS gab die Benachrichtigung in derselben Sekunde weiter. Gescheitert sind nur Anfragen der ersten halben Minute, weil der Load Balancer bis zum zweiten gescheiterten Health Check noch Anfragen an die Instanz schickte. Im ersten Test waren das 6,8 Prozent der ersten Minute, im zweiten 16 von 4373 Anfragen. Die Gruppe ersetzt die laufende Instanz, weil sie mit dem Health-Check-Typ `ELB` auch dem Urteil der Zielgruppe folgt. EC2 meldet die Instanz als laufend, die Zielgruppe meldet sie als krank. Nach der Karenzzeit zählt das Urteil der Zielgruppe. Deine Zeiten weichen etwas ab, je nachdem, wann die Health Checks und die Auswertung des Alarms fallen.
:::
::::
