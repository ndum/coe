---
title: Cloud Practitioner
description: Das freiwillige Angebot mit AWS Academy Cloud Foundations und der Zertifizierung AWS Certified Cloud Practitioner, die Bereiche der Prüfung mit den passenden Kapiteln und die übrigen Begriffe der Prüfung in Kürze.
sidebar:
  order: 4
---

CoE bereitet dich nicht gezielt auf eine Prüfung vor. Viele Begriffe der Zertifizierung AWS Certified Cloud Practitioner kennst du nach dem Kurs trotzdem, weil die Kapitel sie am Fall von Wolkenwerk Bern einführen. Möchtest du die Zertifizierung freiwillig ablegen, zeigt dir diese Seite, welches Kapitel welchen Teil der Prüfung abdeckt und welche Begriffe der Kurs nicht behandelt. Die Angaben zur Prüfung stammen von den Seiten von AWS, Stand 14. Dezember 2026.

## AWS Academy Cloud Foundations

Cloud Foundations ist ein Einführungskurs von AWS Academy. Er behandelt die Konzepte der Cloud, die wichtigsten Dienste von AWS, Sicherheit, Architektur, Preise und Support. Du bearbeitest ihn in einer eigenen Klasse von AWS Academy, in die dich deine Lehrperson einschreiben kann. Wer ihn abschliesst, erhält das digitale Abzeichen «AWS Academy Graduate - Cloud Foundations - Training Badge». Für CoE ist der Kurs freiwillig. Grundlage für die Aufträge und das Projekt sind die Seiten dieses Kurses.

## Die Prüfung

| Merkmal | Stand 14.12.2026 |
|---|---|
| Prüfung | AWS Certified Cloud Practitioner mit dem Code CLF-C02, seit September 2023 |
| Fragen | 65 Fragen, davon zählen 50. Die übrigen 15 erprobt AWS für spätere Prüfungen, sie sind nicht gekennzeichnet. |
| Fragetypen | Multiple Choice mit einer richtigen Antwort aus vier, Multiple Response mit zwei oder mehr richtigen Antworten aus mindestens fünf. Eine leere Antwort zählt als falsch, für eine falsche gibt es keinen Abzug. |
| Dauer | 90 Minuten |
| Bestehen | Punkte von 100 bis 1000, bestanden ab 700. Es zählt nur das Gesamtergebnis. |
| Ort | In einem Testcenter von Pearson VUE oder online unter Aufsicht |
| Sprache | Auf Deutsch nur bis zum 31. Dezember 2026. Danach legst du sie zum Beispiel auf Englisch oder Französisch ab. Ist Englisch nicht deine Muttersprache, kannst du vor der Anmeldung 30 Minuten mehr Zeit beantragen. |
| Gültigkeit | Drei Jahre |

Die Prüfung richtet sich an Personen mit bis zu sechs Monaten Erfahrung mit AWS, auch aus Rollen ohne Technik. Programmieren, Architekturen entwerfen, Fehler suchen und Lasttests gehören laut AWS nicht dazu. Die Prüfungsanleitung und die Anmeldung findest du auf der [Seite der Zertifizierung](https://aws.amazon.com/certification/certified-cloud-practitioner/).

## Die Bereiche der Prüfung

Die Prüfung gliedert sich in vier Bereiche mit unterschiedlichem Gewicht.

| Bereich | Anteil |
|---|---|
| 1 Cloud Concepts | 24 % |
| 2 Security and Compliance | 30 % |
| 3 Cloud Technology and Services | 34 % |
| 4 Billing, Pricing, and Support | 12 % |

Jeder Bereich besteht aus Aufgaben. Die Tabelle nennt zu jeder Aufgabe die Kapitel, in denen du ihre Inhalte findest.

| Aufgabe | Inhalte | Kapitel |
|---|---|---|
| 1.1 | Vorteile der Cloud wie weltweite Infrastruktur, Verfügbarkeit und Elastizität | [1.1](../../basics/regions/), [4.2](../../scaling/auto-scaling/) |
| 1.2 | Grundsätze des Designs im Well-Architected Framework | [1.4](../../basics/well-architected/) |
| 1.3 | Migration in die Cloud und das Cloud Adoption Framework | nicht im Kurs, siehe unten |
| 1.4 | Wirtschaftlichkeit der Cloud | [1.3](../../basics/costs/), [7.4](../../operations/costs/) |
| 2.1 | Modell der geteilten Verantwortung | [1.2](../../basics/security/) |
| 2.2 | Sicherheit, Governance und Compliance mit Verschlüsselung, Logs und Überwachung | [1.5](../../basics/data-protection/), [7.1](../../operations/logs/), [7.2](../../operations/kms/) |
| 2.3 | Zugriffe mit IAM, Root-Benutzer, MFA und Geheimnissen | [1.2](../../basics/security/), [3.3](../../storage/secrets/) |
| 2.4 | Dienste für die Sicherheit wie WAF, Shield, GuardDuty und Trusted Advisor | [1.2](../../basics/security/), [7.1](../../operations/logs/), [7.4](../../operations/costs/) |
| 3.1 | Bereitstellen mit Konsole, CLI, SDK und Infrastruktur als Code | [0.3](../../start/tools/), [5.1](../../iac/opentofu/) |
| 3.2 | Regionen, Availability Zones und Edge Locations | [1.1](../../basics/regions/) |
| 3.3 | Compute mit EC2, Containern, Lambda, Auto Scaling und Load Balancern | [2.3](../../network/ec2/), [4.1](../../scaling/load-balancer/), [4.2](../../scaling/auto-scaling/), [6.1](../../containers/ecr/) bis [6.3](../../containers/lambda/) |
| 3.4 | Datenbanken mit RDS, DynamoDB und ElastiCache | [3.2](../../storage/rds/), [3.4](../../storage/dynamodb/), [Idee A](../../project/idea-a/) |
| 3.5 | Netzwerk mit VPC, Security Groups, Network ACLs und Route 53 | [2.1](../../network/vpc/), [2.2](../../network/security-groups/), [Idee D](../../project/idea-d/) |
| 3.6 | Speicher mit S3 und seinen Speicherklassen, EBS, Lifecycle-Regeln und AWS Backup | [2.3](../../network/ec2/), [3.1](../../storage/s3/), [7.3](../../operations/backup/) |
| 3.7 | Künstliche Intelligenz, maschinelles Lernen und Analyse | Athena und Glue in [Idee C](../../project/idea-c/), sonst nicht im Kurs |
| 3.8 | Weitere Dienste wie EventBridge, SNS, SQS und der Support von AWS | [1.3](../../basics/costs/), [4.3](../../scaling/alarms/), [6.3](../../containers/lambda/), [Idee B](../../project/idea-b/) |
| 4.1 | Preismodelle wie On-Demand, Reserved Instances, Spot und Savings Plans, Kosten für Datenverkehr | [1.3](../../basics/costs/) |
| 4.2 | Budgets, Cost Explorer, Pricing Calculator und Tags zur Kostenzuordnung | [0.4](../../start/tags/), [1.3](../../basics/costs/), [7.4](../../operations/costs/) |
| 4.3 | Dokumentation, Supportpläne und Trusted Advisor | [1.3](../../basics/costs/), [7.4](../../operations/costs/) |

## Begriffe ausserhalb des Kurses

Diese Begriffe der Prüfung kommen im Kurs nicht vor. Die Tabelle erklärt jeden in einem Satz.

| Begriff | Bedeutung |
|---|---|
| AWS Cloud Adoption Framework | Leitfaden von AWS für den Weg einer Organisation in die Cloud, gegliedert in die sechs Perspektiven Business, People, Governance, Platform, Security und Operations. |
| Migrationsstrategien | Die sieben R beschreiben, wie eine Anwendung in die Cloud kommt, mit Rehost, Replatform, Refactor, Repurchase, Retire, Retain und Relocate. |
| Rightsizing | Instanzen und Datenbanken nur so gross wählen, wie die gemessene Last es verlangt. |
| AWS Organizations | Fasst mehrere Konten mit einer gemeinsamen Rechnung zusammen. Service Control Policies begrenzen die Rechte ganzer Konten, auch dein Konto im Lab gehört zu einer solchen Organisation. |
| AWS IAM Identity Center | Zentrale Anmeldung für mehrere Konten und Anwendungen. |
| AWS Artifact | Portal mit den Prüfberichten und Zertifikaten von AWS, etwa nach ISO 27001 oder SOC 2. |
| AWS Firewall Manager | Verwaltet Regeln von WAF, Shield und Security Groups zentral über mehrere Konten. |
| AWS Direct Connect | Eigene Leitung zwischen dem Rechenzentrum einer Organisation und AWS, die nicht über das Internet führt. |
| AWS Site-to-Site VPN | Verschlüsselte Verbindung über das Internet zwischen einem eigenen Netz und einer VPC. |
| Instance Store | Blockspeicher auf dem Host einer Instanz. Seine Daten gehen verloren, wenn die Instanz stoppt oder endet. |
| Amazon EFS und Amazon FSx | EFS ist ein Dateisystem über NFS für Linux, FSx bietet weitere Dateisysteme wie Windows File Server oder Lustre als Dienst an. |
| AWS Storage Gateway | Verbindet Speicher im eigenen Rechenzentrum mit S3 und anderen Speichern von AWS. |
| Amazon Aurora | Datenbank von AWS, die zu MySQL und PostgreSQL kompatibel ist und ihre Daten in sechs Kopien über drei Zonen speichert. |
| AWS DMS und AWS SCT | DMS überträgt Datenbanken mit wenig Unterbruch zu AWS, SCT übersetzt das Schema zwischen verschiedenen Datenbanksystemen. |
| Amazon Kinesis | Nimmt Datenströme in Echtzeit auf, etwa Klicks oder Messwerte. |
| Amazon SageMaker AI | Plattform, um Modelle für maschinelles Lernen zu trainieren und zu betreiben. |
| Amazon Lex | Baut Chatbots für Sprache und Text. |
| Amazon Connect | Contact Center aus der Cloud. |
| Amazon SES | Versendet E-Mails aus Anwendungen. |
| AWS CodeBuild und AWS CodePipeline | CodeBuild baut und testet Code, CodePipeline verbindet Build, Test und Deployment zu einer Pipeline. |
| AWS X-Ray | Verfolgt Anfragen durch die Dienste einer Anwendung und zeigt, wo Zeit verloren geht. |
| Amazon WorkSpaces und Amazon AppStream 2.0 | Virtuelle Desktops und einzelne Anwendungen, die aus der Cloud auf den eigenen Rechner gestreamt werden. |
| AWS Amplify | Baut und hostet Web- und Mobilanwendungen. |
| AWS IoT Core | Verbindet Geräte des Internets der Dinge mit der Cloud. |
| Dedicated Hosts und Dedicated Instances | Physische Server, die nur einer Kundin oder einem Kunden dienen, etwa für Lizenzen, die an Hardware gebunden sind. |
| Capacity Reservations | Reservieren Kapazität für Instanzen in einer Zone zum Preis von On-Demand. |
| AWS Health Dashboard | Zeigt Störungen und geplante Wartungen von AWS, die dein Konto betreffen. |
| AWS re:Post und AWS Knowledge Center | Fragen und Antworten der Community und Artikel von AWS zu häufigen Problemen. |
| AWS Marketplace und AWS Partner Network | Der Marketplace verkauft Software von Drittanbietern. Im Partner Network sind Firmen, die zu AWS beraten oder Lösungen darauf bauen. |
| AWS Cost and Usage Report | Liefert die Kosten und die Nutzung eines Kontos in allen Einzelheiten als Dateien in einen Bucket. |

## Abzeichen und Gutscheine

AWS gibt Studierenden zeitweise vergünstigte oder kostenlose Gutscheine für Prüfungen ab. Seit August 2026 läuft dafür das Programm [Student Rewards im AWS Builder Center](https://builder.aws.com/student-rewards). Wer dort als Studentin oder Student bestätigt ist, erhält zwölf Monate AWS Skill Builder und nach 21 Abzeichen im Builder Center einen Gutschein für eine Prüfung der Stufe Foundational. Wer teilnehmen kann und was genau gilt, steht auf der Seite von AWS. Die Bedingungen können sich ändern.
