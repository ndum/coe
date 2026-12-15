---
title: Generalversammlung online (Auftrag 4)
description: Auftrag 4 schliesst Teil 4 ab. Das Portal läuft mit der wiederhergestellten Datenbank in einer Auto Scaling Group hinter einem Load Balancer, ein Alarm meldet kranke Ziele per Mail. Ein Last- und ein Ausfalltest zeigen, dass es einen Abend mit allen Mitgliedern übersteht.
sidebar:
  label: Auftrag 4
  order: 5
---

:::message[Simone Wyss]
«Bevor wir die Einladung zur Generalversammlung verschicken, will der Vorstand sehen, dass das Portal den Abend übersteht. Zeig ihm, was passiert, wenn alle gleichzeitig abstimmen und wenn dabei ein Server ausfällt.»
:::

Auftrag 4 schliesst Teil 4 ab. Du baust die Übungen der [Kapitel 4.1](../load-balancer/) bis 4.4 zu einem Ganzen zusammen. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus.

1. Lege zuerst das Topic an und abonniere es mit deiner Mail-Adresse, damit die Mail zur Bestätigung rechtzeitig ankommt. Bestätige ihren Link, sobald sie da ist ([4.3 Benachrichtigung mit SNS](../alarms/#benachrichtigung-mit-sns)).
2. Starte die Wiederherstellung der Datenbank aus dem Snapshot, sie dauert am längsten ([4.1 Die Datenbank zurückholen](../load-balancer/#die-datenbank-zurückholen)).
3. Während RDS wiederherstellt, liest du, welche Load Balancer es gibt und wie Listener, Zielgruppe und Health Check zusammenspielen ([4.1 Lastverteilung bei AWS](../load-balancer/#lastverteilung-bei-aws), [4.1 Listener, Zielgruppe und Health Check](../load-balancer/#listener-zielgruppe-und-health-check)).
4. Lege die Gruppe `alb` mit ihren Regeln an, danach Zielgruppe, Load Balancer und Listener ([4.1 Die Gruppen für Load Balancer und Instanzen](../load-balancer/#die-gruppen-für-load-balancer-und-instanzen), [4.1 Den Load Balancer anlegen](../load-balancer/#den-load-balancer-anlegen)).
5. Sobald die Datenbank läuft, übergibst du ihr Passwort wieder RDS und löst damit die Übung «Datenbank aus dem Snapshot» ([4.1 Die Datenbank zurückholen](../load-balancer/#die-datenbank-zurückholen)).
6. Erst wenn das neue Geheimnis bereitsteht, legst du die Startvorlage mit den Einstellungen des Portals an. Lies danach, was ein Load Balancer kostet ([4.1 Die Startvorlage](../load-balancer/#die-startvorlage), [4.1 Kosten](../load-balancer/#kosten)).
7. Lies, wie eine Auto Scaling Group Instanzen hält und wann sie dem Health Check des Load Balancers glaubt ([4.2 Die Auto Scaling Group](../auto-scaling/#die-auto-scaling-group), [4.2 Health Checks und Karenzzeit](../auto-scaling/#health-checks-und-karenzzeit)).
8. Lege die Gruppe mit ihrer Richtlinie an und löse die Übung «Gruppe mit dem Portal» ([4.2 Die Gruppe anlegen](../auto-scaling/#die-gruppe-anlegen), [4.2 Target Tracking](../auto-scaling/#target-tracking)).
9. Lies, was am Ende einer Sitzung mit Gruppe, Load Balancer und Datenbank geschieht ([4.2 Im Learner Lab](../auto-scaling/#im-learner-lab)).
10. Lies, wie CloudWatch Metriken und Alarme beschreibt ([4.3 Metriken in CloudWatch](../alarms/#metriken-in-cloudwatch), [4.3 Alarme](../alarms/#alarme)).
11. Lege den Alarm für kranke Ziele an und löse die Übung «Alarm per Mail» ([4.3 Der Alarm des Portals](../alarms/#der-alarm-des-portals)).
12. Lege die Tabelle für deine Tests in `tests.md` an. Starte den Lasttest und löse die Übung «Lasttest» ([4.4 Einen Test planen](../tests/#einen-test-planen), [4.4 Der Lasttest](../tests/#der-lasttest)).
13. Sobald der Lasttest so lange gelaufen ist, wie der Abschnitt zum Ausfalltest verlangt, hältst du das Portal auf einer Instanz an und löst die Übung «Ausfalltest». Während die Tests laufen, liest du, was sie nicht zeigen ([4.4 Der Ausfalltest](../tests/#der-ausfalltest), [4.4 Grenzen der Tests](../tests/#grenzen-der-tests)).
14. Starte den Check `part4` ([Check](#check)).
15. Beantworte die Fragen 1 und 2 und gib den Auftrag ab ([Fragen](#fragen), [Abgabe](#abgabe)).
16. Räume Teil 4 nach der Abgabe ab und lösche die Datenbank mit einem letzten Snapshot. VPC, Security Groups, Subnetzgruppe, Bucket und Tabelle bleiben für Teil 5 stehen ([Kosten und Aufräumen](#kosten-und-aufräumen)).

![Oben rufen die Mitglieder das Portal über HTTP auf Port 80 auf. In der VPC coe-abc-vpc nimmt der Application Load Balancer coe-abc-alb in der Gruppe alb die Anfragen an, sein Listener leitet sie an die Zielgruppe coe-abc-portal weiter. Darunter liegen die Zonen us-east-1a links und us-east-1b rechts. In jedem öffentlichen Subnetz läuft eine Instanz mit dem Portal in der Gruppe web, die Port 80 nur aus der Gruppe alb annimmt. Der Load Balancer fragt bei beiden /healthz ab. Beide Instanzen verbinden sich mit der Datenbank coe-abc-db im privaten Subnetz von us-east-1a, die aus dem Snapshot von Teil 3 entstand. Das private Subnetz von us-east-1b bleibt frei, eine Kopie gäbe es nur mit Multi-AZ. Ein Band unten nennt die Auto Scaling Group coe-abc-portal, die zwei bis vier Instanzen in beiden öffentlichen Subnetzen startet. Achte darauf, dass jede Instanz in beiden Zonen dieselbe Datenbank nutzt.](../../../assets/figures/de/p4c1-load-balancer.svg)

:::assignment
Das Portal läuft ausfallsicher und erfüllt diese Anforderungen:

1. Die Datenbank `coe-abc-db` entstand aus dem Snapshot von Teil 3 und läuft. Ihr Passwort verwaltet RDS wieder in Secrets Manager.
2. Der Application Load Balancer `coe-abc-alb` nimmt in zwei Zonen Anfragen auf Port 80 an und leitet sie an die Zielgruppe `coe-abc-portal` weiter, die `/healthz` prüft. Die Instanzen nehmen Port 80 nur vom Load Balancer an. Der Load Balancer trägt die Tags `course`, `owner` und `part`.
3. Die Auto Scaling Group `coe-abc-portal` startet das Portal aus einer Startvorlage, die die Einstellungen aus Teil 3 enthält. Sie hält mindestens zwei und höchstens vier Instanzen in zwei Zonen, ersetzt Instanzen nach dem Health Check des Load Balancers und wächst mit Target Tracking nach der CPU. Sie trägt die Tags.
4. Der Alarm `coe-abc-unhealthy` meldet kranke Ziele an das Topic `coe-abc-alerts`, das deine bestätigte Mail-Adresse abonniert hat.
5. Ein Lasttest hat die Gruppe wachsen lassen, ein Ausfalltest hat den Alarm ausgelöst und eine Instanz ersetzen lassen. Die Ergebnisse stehen in `tests.md`.
:::

## Check

Der Check `part4` prüft alle fünf Anforderungen. Er liest die Datenbank und ihre Ereignisse, Load Balancer, Listener und Zielgruppe, die Gruppe mit ihrer Richtlinie und ihrem Verlauf, die Security Groups der Instanzen, den Alarm mit seinem Verlauf und das Abonnement. Zum Schluss ruft er `/status` sechsmal über den Load Balancer auf.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part4
```

Jede Zeile mit `[x]` ist erfüllt, eine Zeile mit `[ ]` nennt darunter, was fehlt. Der Verlauf einer Gruppe reicht sechs Wochen zurück, die Ereignisse von RDS 14 Tage. Ist deine Datenbank älter, schreibt der Check ihre Wiederherstellung nur als Hinweis in den Bericht. Den Alarm zählt er nur, wenn ein echter Messwert ihn ausgelöst hat, ein Test mit `set-alarm-state` genügt nicht. Lege nach einer neuen Sitzung Load Balancer und Alarm neu an, bevor du den Check startest. Das Dashboard aus der Vertiefung prüft der Check nicht.

## Fragen

Beantworte diese Fragen in eigenen Worten, jede in wenigen Sätzen. Die Frage mit dem Zusatz «Vertiefung» ist freiwillig:

1. An den meisten Tagen würde eine Instanz die Last des Portals tragen. Warum verlangt der Auftrag trotzdem mindestens zwei Instanzen in zwei Zonen?
2. Was misst dein Alarm genau? Merken die Mitglieder etwas, wenn er auslöst? Welcher Alarm würde melden, was die Mitglieder tatsächlich spüren?
3. Was geschieht, wenn die Karenzzeit der Gruppe kürzer ist als die Zeit, die eine neue Instanz bis zur ersten Antwort des Portals braucht? Wie hast du deinen Wert gewählt? (Vertiefung)

## Abgabe

In deinem Abgabe-Repo liegt der Ordner `part4/` mit der User Data und der Startvorlage aus [Kapitel 4.1](../load-balancer/). Dazu kommen der Bericht des Checks, deine Antworten in `answers.md` und die Tabelle deiner Tests in `tests.md`. Den Bericht lädst du in CloudShell mit «Actions» › «Download file» herunter, sein Pfad steht am Ende der Ausgabe des Checks. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, wofür. Dann setzt du das Tag `part4` und lädst es hoch:

```bash
cd ~/coe-abc
git add part4
git commit -m "Auftrag 4"
git tag part4
git push origin main part4
```

Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part4-2`. Es zählt das neueste.

## Kosten und Aufräumen

Der Auftrag bleibt günstig, wenn du ihn in einem Termin erledigst und die Sitzung wie in [Kapitel 4.2](../auto-scaling/) beendest. Während du arbeitest, verrechnet AWS Load Balancer, zwei Instanzen, ihre öffentlichen Adressen und die laufende Datenbank pro Stunde. Dazu kosten der Speicher der Datenbank und ihr Geheimnis jeden Tag, auch wenn die Datenbank gestoppt ist. Vergisst du am Ende den Load Balancer, kostet er jede Stunde weiter, auch ohne eine einzige Anfrage.

Nach der Abgabe räumst du Teil 4 ab. Alarm, Dashboard, Gruppe, Startvorlage, Load Balancer, Zielgruppe und Topic löschst du. `--force-delete` beendet die Instanzen der Gruppe mit ihr. Die Datenbank löschst du wieder mit einem letzten Snapshot. Weil der Snapshot aus Teil 3 denselben Namen trägt, löschst du ihn vorher. Der neue Snapshot enthält die Daten von Teil 4.

```bash
aws cloudwatch delete-alarms --alarm-names coe-abc-unhealthy
aws cloudwatch delete-dashboards --dashboard-names coe-abc-portal
aws autoscaling delete-auto-scaling-group --auto-scaling-group-name coe-abc-portal --force-delete
aws ec2 delete-launch-template --launch-template-name coe-abc-portal
ALB=$(aws elbv2 describe-load-balancers --names coe-abc-alb --query 'LoadBalancers[0].LoadBalancerArn' --output text)
aws elbv2 delete-load-balancer --load-balancer-arn $ALB
aws elbv2 wait load-balancers-deleted --load-balancer-arns $ALB
TG=$(aws elbv2 describe-target-groups --names coe-abc-portal --query 'TargetGroups[0].TargetGroupArn' --output text)
until aws elbv2 delete-target-group --target-group-arn $TG; do sleep 10; done
aws sns delete-topic --topic-arn $(aws sns create-topic --name coe-abc-alerts --query TopicArn --output text)
aws rds delete-db-snapshot --db-snapshot-identifier coe-abc-db-final
aws rds wait db-snapshot-deleted --db-snapshot-identifier coe-abc-db-final
aws rds delete-db-instance --db-instance-identifier coe-abc-db --final-db-snapshot-identifier coe-abc-db-final
python3 ~/coe/tools/cleanup.py
```

Hast du kein Dashboard angelegt, meldet `delete-dashboards` je nach Version der CLI einen Fehler oder gar nichts. Die übrigen Befehle laufen in beiden Fällen. Direkt nach dem Load Balancer gilt die Zielgruppe noch einige Sekunden als belegt, im Test meldete `delete-target-group` den Fehler `ResourceInUse`. Die Schleife versucht es deshalb alle zehn Sekunden wieder, bis es klappt. Das Aufräumskript startest du ohne `--delete`, nur um nachzusehen, was noch pro Stunde kostet. VPC, Security Groups, Subnetzgruppe, Bucket und Tabelle bleiben für Teil 5 stehen.
