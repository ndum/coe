---
title: Bezug zu CC
description: Die Kapitel von CoE, die an den Kurs CC anknüpfen, mit dem passenden Kapitel von CC und dem, was sich zwischen der eigenen Cloud und AWS entspricht.
sidebar:
  order: 5
---

CoE läuft parallel zum Kurs CC. Dort baust du die eigene Cloud von Wolkenwerk Bern auf drei Servern auf, hier setzt du dieselben Ideen mit den Diensten von AWS um. Wo ein Kapitel an CC anknüpft, verweist ein Kasten «Bezug zu CC» auf das passende Kapitel. Die Tabelle sammelt alle diese Verweise. Jedes Kapitel von CoE ist auch ohne CC verständlich.

| Kapitel in CoE | Kapitel in CC | Was sich entspricht |
|---|---|---|
| [0.1 Kursüberblick](../../start/overview/) | [Kursüberblick](https://cc.ndum.ch/start/overview/) | In CC baust du die eigene Cloud der Genossenschaft. In CoE prüfst du, was sie davon in eine öffentliche Cloud auslagern könnte. |
| [0.3 Werkzeuge und Abgabe-Repo](../../start/tools/) | [Das Abgabe-Repo](https://cc.ndum.ch/start/tools/) | Neben dem Abgabe-Repo von CC legst du ein zweites für CoE an. Du arbeitest auf deinem Laptop statt auf einem Server. |
| [0.4 Tags und Aufräumen](../../start/tags/) | [Showback](https://cc.ndum.ch/tenants/showback/) | Tags ordnen Ressourcen und Kosten zu, so wie Showback in CC den Verbrauch den Mitgliedern zugeordnet hat. |
| [1.2 Sicherheit und Rechte](../../basics/security/) | [Geteilte Verantwortung](https://cc.ndum.ch/basics/models/#geteilte-verantwortung) | AWS wendet die geteilte Verantwortung auf jeden Dienst einzeln an. EC2 entspricht IaaS, RDS und Lambda liegen näher bei PaaS. |
| [1.3 Kosten](../../basics/costs/) | [Souveränität, Recht und Kosten](https://cc.ndum.ch/basics/sovereignty/#kosten) | Die Gliederung in Investitionen und Betriebskosten aus CC ist die Grundlage für den Vergleich mit AWS. |
| [1.5 Datenschutz und Datenhoheit](../../basics/data-protection/) | [Souveränität, Recht und Kosten](https://cc.ndum.ch/basics/sovereignty/) | Datenschutzgesetz, Berufsgeheimnis und Schutzbedarf der Mitglieder kennst du aus CC. Das Kapitel fragt, was sich ändert, wenn die Daten bei AWS liegen. |
| [2.1 VPC und Subnetze](../../network/vpc/) | [Virtuelle Netze](https://cc.ndum.ch/iaas/networks/) | Die Route `local` verbindet die Subnetze wie die Bridge der VMs. Das NAT-Gateway tut, was in CC die Regel `masquerade` auf dem Front-end getan hat. |
| [2.3 EC2 und EBS](../../network/ec2/) | [Images, Vorlagen und Kontext](https://cc.ndum.ch/iaas/images/) | User Data entspricht dem Kontext von OpenNebula. In beiden Fällen führt cloud-init das Skript beim ersten Start aus. |
| [3.1 S3](../../storage/s3/) | [Datastores und Images](https://cc.ndum.ch/iaas/images/#datastores-und-images) | Ein Datastore hält Disks und Dateien für die VMs. S3 speichert Objekte, die Programme über eine API lesen und schreiben. |
| [3.2 RDS](../../storage/rds/) | [RPO und RTO](https://cc.ndum.ch/operations/backup/#rpo-und-rto) | Mit den automatischen Backups von RDS liegt das RPO bei wenigen Minuten. Das RTO hängt davon ab, wie schnell eine neue Datenbank aus dem Backup läuft. |
| [4.1 Load Balancer](../../scaling/load-balancer/) | [Der Webshop](https://cc.ndum.ch/platform/gitops/#der-webshop) | Der Listener des ALB übernimmt die Rolle von Traefik, sein Health Check die der Readiness-Probe. |
| [4.2 Auto Scaling](../../scaling/auto-scaling/) | [Autoscaling](https://cc.ndum.ch/observability/autoscaling/) | Die Richtlinie rechnet wie der HorizontalPodAutoscaler. Auch hier darf nur eine Stelle die Zahl bestimmen. |
| [4.3 Alarme](../../scaling/alarms/) | [Symptome und Ursachen](https://cc.ndum.ch/observability/slo/#symptome-und-ursachen) | Ein krankes Ziel ist eine Ursache. Fehler, die der Load Balancer selbst ausliefert, wären ein Symptom. |
| [4.4 Last- und Ausfalltest](../../scaling/tests/) | [Der Lasttest](https://cc.ndum.ch/observability/autoscaling/#der-lasttest) | Pods starten in Sekunden, Instanzen brauchen Minuten. Darum hilft eine geplante Skalierung vor einem bekannten Termin. |
| [5.1 OpenTofu mit AWS](../../iac/opentofu/) | [OpenTofu mit OpenNebula](https://cc.ndum.ch/platform/opentofu/), [Infrastructure as Code](https://cc.ndum.ch/platform/iac/) | Die Sprache bleibt gleich, nur spricht der Provider mit AWS. Soll-Zustand, Plan und Drift gelten genauso. |
| [6.1 Container und ECR](../../containers/ecr/) | [VMs und Container](https://cc.ndum.ch/basics/virtualization/#vms-und-container), [Der Webshop](https://cc.ndum.ch/platform/gitops/#der-webshop) | ECR übernimmt die Rolle der Registry, ECS mit Fargate die von k3s. |
| [6.2 ECS mit Fargate](../../containers/fargate/) | [Soll-Zustand und Controller](https://cc.ndum.ch/platform/kubernetes/#soll-zustand-und-controller) | Der Service von ECS hält die Tasks am Laufen wie ein Deployment die Pods. Ein Task entspricht einem Pod. |
| [7.1 Logs und Audit](../../operations/logs/) | [LogQL](https://cc.ndum.ch/observability/logs/#logql), [Alertmanager](https://cc.ndum.ch/observability/slo/#alertmanager) | CloudWatch Logs sammelt die Zeilen wie Loki, Logs Insights fragt sie ab. Ein Topic von SNS leitet die Alarme weiter. |
| [7.2 Verschlüsselung mit KMS](../../operations/kms/) | [Secrets in Git](https://cc.ndum.ch/operations/security/#secrets-in-git) | In CC hielt der Controller den Schlüssel der Sealed Secrets, in AWS hält KMS die Schlüssel. Wer einen Schlüssel löscht, verliert die Daten, die er schützt. |
| [7.3 Backup und Wiederherstellung](../../operations/backup/) | [RPO und RTO](https://cc.ndum.ch/operations/backup/#rpo-und-rto), [Snapshots sichern](https://cc.ndum.ch/operations/backup/#snapshots-sichern) | Eine Sicherung gehört nicht auf den Rechner, den sie schützt. Darum liegt der Tresor ausserhalb deines Stacks. |
| [7.4 Kosten analysieren](../../operations/costs/) | [Vollkostenrechnung](https://cc.ndum.ch/operations/cost/#vollkostenrechnung), [Ungenutzte Ressourcen](https://cc.ndum.ch/operations/cost/#ungenutzte-ressourcen) | AWS liefert die Kosten pro Dienst fertig. Deine Arbeit erscheint in keiner Abrechnung von AWS. |

Auch die Projektideen gehen vom Fall aus CC aus. In den Ideen [A](../../project/idea-a/), [B](../../project/idea-b/) und [C](../../project/idea-c/) melden sich das Veloatelier Matte, die Treuhand Aaregg und die Gemeinde Hinterbüel mit ihren Anforderungen. In [Idee D](../../project/idea-d/) fragt Beat Kläy für die Genossenschaft selbst.
