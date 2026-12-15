---
title: ECS mit Fargate
description: Cluster, Aufgabendefinition und Service von ECS, LabRole als Rolle der Tasks, das Netz awsvpc mit der Zielgruppe vom Typ ip, Logs in CloudWatch, neue Versionen mit dem Circuit Breaker und das Autoscaling des Services.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«Das Image liegt bei AWS. Und jetzt? Ich will nicht wieder Server pflegen, nur weil das Portal irgendwo laufen muss. Und wenn eine neue Version nicht funktioniert, soll die alte weiterlaufen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Cluster, Aufgabendefinition, Task und Service unterscheiden
- Die beiden Rollen eines Tasks erklären und LabRole dafür einsetzen
- Das Portal als Service auf Fargate hinter dem Load Balancer betreiben
- Eine neue Version ausrollen und eine fehlerhafte ersetzen
- Die Zahl der Tasks mit der CPU-Last steuern
:::

:::cc
In CC hat ein Deployment die Pods des Webshops am Laufen gehalten, siehe [Soll-Zustand und Controller](https://cc.ndum.ch/platform/kubernetes/#soll-zustand-und-controller). Der Service von ECS übernimmt diese Rolle, ein Task entspricht einem Pod. Requests und Limits heissen hier `cpu` und `memory` der Aufgabendefinition. Fargate reserviert sie fest für jeden Task.
:::

## ECS und Fargate

Amazon ECS (Elastic Container Service) startet Container und hält sie am Laufen. Es kennt vier Begriffe:

| Begriff | Bedeutung |
|---|---|
| Cluster | Gruppe von Services und Tasks, hier `coe-abc` |
| Aufgabendefinition | Vorlage eines Tasks mit Image, CPU, Speicher, Rollen, Umgebungsvariablen und Logs, jede Änderung ergibt eine neue Revision |
| Task | ein laufendes Exemplar einer Aufgabendefinition mit einem oder mehreren Containern |
| Service | hält eine gewünschte Zahl von Tasks am Laufen und meldet sie beim Load Balancer an |

Wo die Tasks laufen, bestimmt der Starttyp. Mit EC2 laufen sie auf Instanzen in deinem Konto, die du selbst startest, aktualisierst und bezahlst. Mit **Fargate** stellt AWS für jeden Task eine eigene, abgeschottete Umgebung bereit. Du gibst nur CPU und Speicher an und bezahlst sie pro Sekunde, mindestens eine Minute pro Task. Eine öffentliche IPv4-Adresse des Tasks kostet zusätzlich pro Stunde.

## LabRole als Rolle der Tasks

Ein Task braucht zwei Rollen. Mit der **Ausführungsrolle** holt ECS das Image aus ECR, bevor dein Container startet. Mit derselben Rolle schickt ECS die Logs des Containers nach CloudWatch. Mit der **Task-Rolle** ruft das Portal im Container AWS auf, also S3, DynamoDB und Secrets Manager. Die Schlüssel dafür holt das SDK über einen Endpunkt, den ECS im Task bereitstellt, wie auf einer Instanz über das Instanzprofil.

Im Lab darfst du keine eigenen Rollen anlegen. Beide Rollen sind deshalb `LabRole`. In einem eigenen Konto gäbest du dem Portal eine Task-Rolle, die nur seinen Bucket, seine Tabelle und sein Geheimnis erreicht.

## Das Modul service

Der Code dieses Teils baut auf dem Code von Teil 5 auf. Das Modul `app` mit Startvorlage und Auto Scaling Group fällt weg, an seine Stelle tritt das Modul `service`. Die Beispiele liegen im Kursrepo. Den Alarm aus Auftrag 5 verschiebst du zuerst nach `modules/service`, denn dort entstehen jetzt Load Balancer und Zielgruppe. Erst danach löschst du das alte Modul:

```bash
cd ~/coe && git pull
cd ~/coe-abc/tofu
cp -r ~/coe/examples/tofu/modules/service ~/coe/examples/tofu/modules/functions modules/
mv modules/app/alarm.tf modules/service/
rm -r modules/app
```

Liegt dein Alarm in einer anderen Datei, verschiebst du diese. Die Variable `email` braucht der Alarm jetzt im Modul `service`, Auftrag 6 beschreibt das. Das Modul `functions` folgt in [Kapitel 6.3](../lambda/). Weil du den Stack am Ende von Teil 5 abgebaut hast, existiert keine dieser Ressourcen. Du brauchst darum keine Blöcke `moved`.

Im Wurzelmodul setzt du das Tag `part` auf `"6"`, ergänzt die Variable `image_tag` mit dem Standardwert `"1.0.0"` und ersetzt den Aufruf des Moduls `app`:

```hcl
module "service" {
  source            = "./modules/service"
  code              = var.code
  vpc_id            = module.network.vpc_id
  public_subnet_ids = module.network.public_subnet_ids
  alb_group_id      = module.network.alb_group_id
  web_group_id      = module.network.web_group_id
  image_tag         = var.image_tag
  db_host           = module.data.db_host
  db_secret_arn     = module.data.db_secret_arn
  bucket            = module.data.bucket
  events_table      = module.data.events_table
  lang              = var.lang
}
```

Den Output `url` nimmst du von `module.service.dns_name`. Der Block `moved` für die Tabelle aus Teil 5 darf bleiben oder weg, die Tabelle liegt längst im Modul `data`.

### Load Balancer und Zielgruppe

::code{file="examples/tofu/modules/service/main.tf" lines="1-56"}

Das Modul liest die Region, `LabRole` und dein Repository. Load Balancer und Listener sind dieselben wie in Teil 5. Die Zielgruppe hat aber den Typ `ip`. Ein Task auf Fargate ist keine Instanz, sein Container bekommt eine eigene Netzwerkschnittstelle mit eigener privater Adresse im Subnetz. Diese Art Netz heisst `awsvpc`. Der Load Balancer schickt die Anfragen direkt an diese Adresse auf Port 8080, denn das Portal läuft ohne root und darf Port 80 nicht öffnen. Die Gruppe `web` braucht dafür eine Regel für Port 8080 aus der Gruppe `alb`. Mit `deregistration_delay = 30` wartet der Load Balancer bei einem Task, der geht, 30 statt 300 Sekunden auf laufende Anfragen. Neue Versionen laufen so schneller durch.

### Die Aufgabendefinition

::code{file="examples/tofu/modules/service/main.tf" lines="58-106"}

`cpu = 256` steht für 0,25 vCPU, `memory = 512` für 512 MB. Fargate erlaubt nur bestimmte Paare, zu 0,25 vCPU passen 0,5, 1 oder 2 GB. Die Architektur `X86_64` passt zum Image aus CloudShell. ARM wäre günstiger, bräuchte aber ein Image für ARM.

Die Umgebungsvariablen sind die Einstellungen aus Teil 3. Statt der User Data setzt jetzt ECS sie beim Start des Containers. Sie stehen nach Namen sortiert, denn so gibt ECS sie zurück. OpenTofu vergleicht sie in dieser Reihenfolge. Der Treiber `awslogs` schickt alles, was das Portal ausgibt, in die Log-Gruppe `/ecs/coe-abc-portal`. Sie behält die Einträge sieben Tage lang.

### Der Service

::code{file="examples/tofu/modules/service/main.tf" lines="108-139"}

Der Service hält zwei Tasks am Laufen und meldet jeden in der Zielgruppe an. `health_check_grace_period_seconds` gibt einem neuen Task 60 Sekunden, bis die Health Checks des Load Balancers zählen. Die Tasks starten in den öffentlichen Subnetzen und bekommen eine öffentliche Adresse. Über sie holen sie das Image aus ECR und erreichen S3, DynamoDB und Secrets Manager. In privaten Subnetzen bräuchten sie dafür ein NAT-Gateway oder Endpunkte der VPC, beides kostet pro Stunde. Von aussen erreicht trotzdem niemand den Container, denn die Gruppe `web` lässt Port 8080 nur aus der Gruppe `alb` zu.

![Oben rufen die Mitglieder das Portal über HTTP auf Port 80 auf. In der VPC coe-abc-vpc nimmt der Load Balancer coe-abc-alb die Anfragen an. Sein Listener leitet sie an die Zielgruppe coe-abc-portal vom Typ ip weiter, die Port 8080 der Tasks anspricht. Darunter liegen die Zonen us-east-1a links und us-east-1b rechts. In jedem öffentlichen Subnetz läuft ein Task des Portals mit 0,25 vCPU und 0,5 GB. Er hat eine eigene Netzwerkschnittstelle in der Gruppe web mit einer privaten und einer öffentlichen Adresse. Der Load Balancer fragt bei beiden /healthz auf Port 8080 ab. Beide Tasks verbinden sich mit der Datenbank coe-abc-db im privaten Subnetz von us-east-1a. Rechts ausserhalb der VPC liegen die Dienste, welche die Tasks mit LabRole nutzen, nämlich ECR für das Image, CloudWatch Logs für die Ausgabe des Portals und S3, DynamoDB und Secrets Manager für Dateien, Ereignisse und Passwort. Ein Band unten nennt den Service coe-abc-portal im Cluster coe-abc, der zwei Tasks am Laufen hält und neue Versionen nacheinander startet. Achte darauf, dass an der Stelle der Instanzen aus Teil 5 jetzt Tasks stehen.](../../../assets/figures/de/p6c2-service.svg)

## Aufbauen und beobachten

```bash
cd ~/coe-abc/tofu
tofu init
tofu apply
```

`tofu init` lädt die Module neu, `tofu apply` baut den Stack. In den Tests dauerte der ganze Aufbau zehn bis gut zwölf Minuten. Die meiste Zeit braucht wie in Teil 5 die Datenbank aus dem Snapshot. Der Service entstand in einer Sekunde, denn OpenTofu wartet nicht auf seine Tasks. ECS startete sie nacheinander. 42 bis 48 Sekunden nach dem Ende von `tofu apply` antwortete das Portal, nach 80 Sekunden meldete ECS den stabilen Zustand. Das Portal meldet in der Fusszeile und in `/status` jetzt `task` mit dem Anfang der ID des Tasks statt einer Instanz.

```bash
aws ecs list-tasks --cluster coe-abc --service-name coe-abc-portal
aws ecs describe-services --cluster coe-abc --services coe-abc-portal \
  --query 'services[0].events[0:5].[createdAt,message]' --output text
aws logs tail /ecs/coe-abc-portal --since 10m
```

Die Ereignisse des Services erzählen, was ECS tut, etwa `has started 2 tasks` und `has reached a steady state`. Startet ein Task nicht, steht der Grund in `stoppedReason` des Tasks:

```bash
aws ecs list-tasks --cluster coe-abc --desired-status STOPPED
aws ecs describe-tasks --cluster coe-abc --tasks <ARN> \
  --query 'tasks[0].[stoppedReason,containers[0].reason]'
```

::::exercise[Tasks und Ziele]
Lass dir die privaten Adressen und Zonen deiner Tasks mit `aws ecs describe-tasks` anzeigen und vergleiche sie mit den Zielen der Zielgruppe aus `aws elbv2 describe-target-health`. Stoppe danach einen Task mit `aws ecs stop-task --cluster coe-abc --task <ARN>` und beobachte, was der Service tut.

:::solution
Jedes Ziel der Zielgruppe ist die private Adresse eines Tasks mit Port 8080, je eine in us-east-1a und us-east-1b. In den Tests beantwortete der gestoppte Task noch 21 bis 42 Sekunden lang Anfragen. Dann meldete ECS ihn beim Load Balancer ab. Das Ziel wechselte auf `draining`, gleich danach startete der Ersatz. Nach gut einer bis gut zwei Minuten waren wieder zwei Tasks gesund. Das Portal beantwortete in dieser Zeit alle Anfragen ohne Fehler.
:::
::::

## Neue Versionen

Änderst du die Aufgabendefinition, etwa eine Umgebungsvariable oder das Tag des Images, legt OpenTofu eine neue Revision an und gibt sie dem Service. ECS rollt sie aus, ohne dass das Portal ausfällt. Mit `deployment_minimum_healthy_percent = 100` bleiben die beiden alten Tasks, bis neue gesund sind. `deployment_maximum_percent = 200` erlaubt dafür bis zu vier Tasks gleichzeitig. Sind die neuen Tasks gesund, meldet ECS die alten beim Load Balancer ab und stoppt sie.

Im Test wechselte das Portal mit `lang = "en"` die Sprache. `tofu apply` war nach zwölf Sekunden fertig. Die erste Antwort auf Englisch kam 55 Sekunden nach dem Start, die letzte deutsche nach 2 Minuten 23 Sekunden. Dazwischen antwortete das Portal abwechselnd deutsch und englisch, aber in 334 Anfragen nie mit einem Fehler. Nach dreieinhalb Minuten meldete ECS die neue Version als `COMPLETED`.

### Der Circuit Breaker

Startet die neue Version nicht, etwa weil ihr Image fehlt, würde ECS es ohne Ende weiter versuchen. Der **Circuit Breaker** zählt die Tasks, die scheitern. Ab einer Schwelle bricht er ab und rollt zur letzten Version zurück, die vollständig lief. Die Schwelle ist die Hälfte der gewünschten Tasks, mindestens 3 und höchstens 200. Bei zwei Tasks sind es drei Fehlschläge.

Im Test zeigte `image_tag = "9.9.9"` auf ein Image, das es nicht gibt. ECS startete einen Task der neuen Version nach dem anderen. Jeder scheiterte nach eineinhalb bis zwei Minuten mit `CannotPullContainerError`. Nach dem dritten Fehlschlag startete ECS minutenlang keinen weiteren Task. So lange blieb `failedTasks` bei 2. Laut der [Dokumentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-throttle-logic.html) verlängert ECS die Pausen zwischen den Versuchen, wenn Tasks immer wieder scheitern. Im ersten Durchlauf stand die Version nach 9 Minuten noch auf `IN_PROGRESS`. Im zweiten startete ECS nach viereinhalb Minuten Pause einen vierten Task, erst da stieg `failedTasks` auf 3. Ausgelöst hatte der Circuit Breaker auch nach 14 Minuten nicht. Die alten Tasks liefen die ganze Zeit weiter, das Portal blieb erreichbar.

Warte deshalb nicht auf den Circuit Breaker. Setze das Tag in `terraform.tfvars` zurück und rufe `tofu apply` noch einmal auf. OpenTofu legt eine neue Revision an, die ECS wie jede andere Version ausrollt. Löst der Circuit Breaker doch aus, erfährt OpenTofu nichts davon. Im State steht weiter die neue Revision, `tofu plan` will den Service darum wieder darauf setzen. Auch dann korrigierst du das Tag und rufst `tofu apply` auf.

::::exercise[Version ohne Image]
Setze `image_tag = "9.9.9"` in `terraform.tfvars` und rufe `tofu apply` auf. Beobachte drei Minuten lang mit `aws ecs describe-services --cluster coe-abc --services coe-abc-portal --query 'services[0].deployments'`, wie ECS die Version ausrollt. Lies auch die Ereignisse des Services mit `--query 'services[0].events[0:4]'`. Kehre danach zu `1.0.0` zurück.

:::solution
`tofu apply` endet nach wenigen Sekunden erfolgreich, denn es wartet nicht auf die Tasks. In `deployments` steht die neue Revision als `PRIMARY` mit `IN_PROGRESS`, `runningCount` 0 und einem langsam steigenden `failedTasks`. Die alte steht als `ACTIVE` daneben, ihre Tasks laufen weiter. Den Grund nennen die Ereignisse, nämlich `CannotPullContainerError` für das Tag `9.9.9`. Im Test hatte der Circuit Breaker auch nach 14 Minuten nicht ausgelöst. Nach dem Wechsel zurück auf `1.0.0` meldete ECS die neue Revision nach knapp vier Minuten als `COMPLETED`. `tofu plan` zeigte danach keine Änderungen mehr.
:::
::::

## Autoscaling des Services

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Die Zahl der Tasks steuert wie in [Kapitel 4.2](../../scaling/auto-scaling/) eine Richtlinie mit Target Tracking, hier aber über Application Auto Scaling. Zwei Ressourcen sind nötig. `aws_appautoscaling_target` meldet die Zahl der Tasks als steuerbare Grösse an, mit `service_namespace = "ecs"`, der `resource_id` in der Form `service/coe-abc/coe-abc-portal` und `scalable_dimension = "ecs:service:DesiredCount"`. Dazu kommen Minimum und Maximum. `aws_appautoscaling_policy` mit `policy_type = "TargetTrackingScaling"` hält dann einen Zielwert der Metrik `ECSServiceAverageCPUUtilization`.

Jetzt bestimmen zwei Stellen die Zahl der Tasks, die Richtlinie und `desired_count` im Code. Ohne weitere Angabe setzt jedes `tofu apply` die Zahl auf zwei zurück, auch mitten in einer Last. Mit `lifecycle { ignore_changes = [desired_count] }` im Service nimmt OpenTofu den Wert nur beim ersten Aufbau.

Im Test mit 20 Benutzern auf `/work?ms=100` und dem Zielwert 50 Prozent beantworteten zwei Tasks rund 42 Anfragen pro Sekunde, im Median in 460 Millisekunden. Nach 5 Minuten 11 Sekunden setzte die Richtlinie den Wunsch von 2 auf 4. Gut eine Minute später liefen vier Tasks, der dritte beantwortete da schon Anfragen. In Teil 4 antworteten vier Instanzen erst eineinhalb Minuten nach dem Alarm.

::::exercise[Lasttest auf Fargate (Vertiefung)]
Ergänze das Modul `service` um Ziel und Richtlinie mit zwei bis vier Tasks und dem Zielwert 50 Prozent. Starte danach den Lastgenerator aus [Kapitel 4.4](../../scaling/tests/) mit `python3 ~/coe/apps/portal/load.py http://<DNS>/work?ms=100 --users 20 --minutes 9` und beobachte die Zahl der Tasks.

:::solution
Die Richtlinie legt in CloudWatch zwei Alarme an, `TargetTracking-service/coe-abc/coe-abc-portal-AlarmHigh-…` und `…-AlarmLow-…`. Im Test schlug `AlarmHigh` gut fünf Minuten nach dem Start der Last an. Application Auto Scaling meldete `Setting desired count to 4`, das zeigt `aws application-autoscaling describe-scaling-activities --service-namespace ecs`. Kurz darauf zählte der Lastgenerator unter `copies` drei Tasks statt zwei, gut eine Minute nach dem Alarm liefen vier. `AlarmHigh` verlangt drei Minuten über 50 Prozent CPU, `AlarmLow` 15 Minuten unter 45 Prozent. Nach dem Ende der Last baut die Richtlinie die zusätzlichen Tasks deshalb frühestens nach einer Viertelstunde ab.
:::
::::
