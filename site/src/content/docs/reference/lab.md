---
title: Learner Lab im Überblick
description: Die Regeln des Learner Labs in Tabellen, was nach dem Ende einer Sitzung weiterläuft, die Grenzen der Dienste und was die Tests des Kurses im Lab gezeigt haben.
sidebar:
  order: 1
---

Diese Seite fasst die Regeln deines Learner Labs zusammen. Sie stammen aus dem Readme des Labs mit dem Stand vom 24. Juni 2025, das du im Lab über «Readme» öffnest. Dazu kommt, was der Kurs bei seinen Tests im Lab im Dezember 2026 herausgefunden hat. Die Grundlagen zu Sitzungen, Budget und Konsole erklärt [Kapitel 0.2](../../start/lab/). AWS Academy kann die Regeln jederzeit ändern. Steht im Readme deines Labs etwas anderes, gilt das Readme.

## Konto und Sitzungen

| Thema | Im Learner Lab |
|---|---|
| Konto | Ein eigenes AWS-Konto für die Dauer deiner Klasse. Was du anlegst, bleibt zwischen den Sitzungen erhalten. |
| Sitzung | «Start Lab» beginnt eine Sitzung von vier Stunden. Ein weiterer Klick setzt den Timer wieder auf vier Stunden, «End Lab» beendet die Sitzung sofort. |
| Zugangsdaten | Die Schlüssel unter «AWS Details» gelten bis zum Ende der Sitzung. In jeder neuen Sitzung schreibst du sie mit `coe-creds.py` neu ins Profil `coe`. |
| Budget | Ein Budget für die ganze Klasse. Die Anzeige im Lab wird meist nur alle acht bis zwölf Stunden nachgeführt. |
| Budget überschritten | AWS Academy deaktiviert das Konto, alles darin geht verloren. Deine Lehrperson kann dich einmal in eine zweite Klasse einschreiben, einen Anspruch darauf hast du nicht. |
| Reset | Löscht alles im Konto. Das verbrauchte Budget bleibt verbraucht. |
| Regionen | Nur us-east-1 und us-west-2. Der Kurs arbeitet in us-east-1, Idee D zusätzlich in us-west-2. |
| Rechte | Du arbeitest mit der Rolle `voclabs`. Eigene Benutzer, Gruppen und Rollen darfst du nicht anlegen, nur Service-linked Roles, die ein Dienst für sich selbst braucht. |
| Rolle für Dienste | Die Rolle `LabRole` und das Instanzprofil `LabInstanceProfile` sind schon angelegt. Instanzen, Funktionen, Tasks und andere Dienste arbeiten mit ihnen. |

## Nach dem Ende einer Sitzung

Am Ende einer Sitzung stoppt das Lab nur deine EC2-Instanzen. Im Test des Kurses vom 13. Dezember 2026 fragte es dabei nur nach Instanzen von EC2 und SageMaker. Alles andere läuft weiter und kostet weiter.

| Ressource | Nach dem Ende einer Sitzung |
|---|---|
| EC2-Instanz | Das Lab stoppt sie und entfernt einen Stoppschutz. Zu Beginn der nächsten Sitzung startet es sie wieder, auch eine Instanz, die du selbst gestoppt hast. Ohne Elastic IP bekommt sie dann eine neue öffentliche Adresse. |
| Instanz in einer Auto Scaling Group | Die Gruppe hält die gestoppte Instanz für krank und startet sofort eine neue, die bis zum Ende der nächsten Sitzung läuft. [Kapitel 4.2](../../scaling/auto-scaling/#im-learner-lab) zeigt, wie du eine Gruppe anhältst. |
| Datenbank in RDS | Läuft weiter. Eine gestoppte Datenbank startet AWS nach sieben Tagen von selbst wieder. |
| Task in Fargate | Läuft weiter, bis du ihn stoppst oder den Service löschst. |
| NAT-Gateway, Load Balancer, Interface-Endpunkt, Elastic IP | Laufen weiter und kosten pro Stunde. |
| Verbindung von Site-to-Site VPN | Läuft weiter und kostet pro Stunde. |
| Daten in S3, DynamoDB, ECR und Secrets Manager | Bleiben erhalten und kosten nach Menge. |

Wie du vergessene Ressourcen findest, zeigt [Kapitel 0.4](../../start/tags/).

## Grenzen der Dienste

Das Lab erlaubt nur die Dienste, die im Readme stehen, mit ihren eigenen Grenzen. Wer eine Grenze überschreitet, riskiert, dass AWS das Konto sofort deaktiviert und alles darin löscht. Für die Dienste des Kurses gelten diese Regeln.

| Dienst | Regel im Learner Lab | Kapitel |
|---|---|---|
| EC2 | Grössen nano bis large, nur On-Demand. Pro Region laufen höchstens neun Instanzen mit zusammen 32 vCPUs, weitere beendet das Lab sofort. Ab 20 gleichzeitig laufenden Instanzen deaktiviert es das Konto und löscht alles darin. Keine Images aus dem AWS Marketplace und kein EC2 Fleet. Das Schlüsselpaar `vockey` gibt es nur in us-east-1. | [2.3](../../network/ec2/) |
| EBS | Volumes bis 100 GB vom Typ gp2, gp3, sc1 oder standard, ohne Provisioned IOPS. | [2.3](../../network/ec2/) |
| RDS | Klassen nano bis medium, nur On-Demand. Speicher gp2 bis 100 GB, ohne Provisioned IOPS und ohne Enhanced Monitoring. | [3.2](../../storage/rds/#im-learner-lab) |
| Auto Scaling | Grössen nano bis large. Die Grenzen von EC2 zählen auch für die Instanzen der Gruppe. | [4.2](../../scaling/auto-scaling/) |
| ECR | `LabRole` darf Images nur lesen. Hochladen darfst du selbst. | [6.1](../../containers/ecr/) |
| ECS und Fargate | Eine Aufgabendefinition braucht `LabRole` als Task Role und als Task Execution Role. | [6.2](../../containers/fargate/#labrole-als-rolle-der-tasks) |
| Lambda | Höchstens zehn Ausführungsumgebungen laufen gleichzeitig. | [6.3](../../containers/lambda/) |
| CloudTrail | Ein Trail ist erlaubt, seine Weiterleitung an CloudWatch Logs nicht. | [7.1](../../operations/logs/) |
| Route 53 | Domains registrieren ist nicht möglich. | |
| S3 Glacier | Ein Vault Lock ist nicht möglich. | |

## Befunde aus den Tests des Kurses

Bei seinen Tests im Dezember 2026 stiess der Kurs auf weitere Grenzen, die das Readme nicht nennt. Die Kapitel zeigen jeweils einen Weg, der im Lab funktioniert.

| Vorhaben | Im Learner Lab | Kapitel |
|---|---|---|
| Bucket mit der Ressource `aws_s3_bucket` von OpenTofu | Scheitert, weil das Lab das Lesen der Einstellung für Object Lock verbietet. Buckets legst du mit der CLI an und liest sie mit einer Data Source. | [5.1](../../iac/opentofu/#grenzen-des-learner-labs) |
| Instance Refresh einer Auto Scaling Group | Verboten. Du ersetzt die Instanzen von Hand. | [4.2](../../scaling/auto-scaling/) |
| Ressourcen im Tag Editor oder in Resource Explorer suchen | Verboten. Die Resource Groups Tagging API funktioniert. | [0.4](../../start/tags/#ressourcen-mit-einem-tag-finden) |
| Kosten nach Tags aufteilen | Cost Allocation Tags brauchen das Management-Konto der Organisation, das ein Konto im Lab nicht erreicht. | [7.4](../../operations/costs/#tags-als-kostenzuordnung) |
| Prüfungen von Trusted Advisor | Die Konsole zeigt keine Prüfung, auch die API lehnt das Lab ab. | [7.4](../../operations/costs/#budget-und-trusted-advisor) |
| Lesereplik einer Datenbank | In us-west-2 verboten. In us-east-1 legt RDS keine Lesereplik an, solange RDS das Passwort selbst in Secrets Manager verwaltet. | [Idee A](../../project/idea-a/#hinweise-zum-learner-lab) |
| Ausfall einer Zone mit Zonal Shift oder dem Fault Injection Service nachstellen | Beides verboten. Eine Network ACL ohne Regeln stellt den Ausfall nach. | [Idee A](../../project/idea-a/#ausfall-einer-zone) |
| Web ACL von AWS WAF an einem Load Balancer | Lässt sich nicht verbinden. | |
| AWS Backup mit Kopien in die zweite Region | Funktioniert mit `LabRole`, auch die Wiederherstellung. | [Idee D](../../project/idea-d/#hinweise-zum-learner-lab) |
| Tasks in Fargate am Ende einer Sitzung | Laufen weiter. Beende jede Sitzung mit `tofu destroy`. | [6.2](../../containers/fargate/) |
