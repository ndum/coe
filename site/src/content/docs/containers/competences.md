---
title: Kompetenzraster für Teil 6
description: Was du nach Teil 6 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 6
---

Mit diesem Raster schätzt du ein, ob du eine Anwendung in Containern und Funktionen auf AWS betreibst. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 6 dient im Rahmenlehrplan vor allem den Kompetenzen B4.2 (aktuelle Technologien anwenden), B7.1 (ICT-Architektur beurteilen) und B4.6 (Entwicklungswerkzeuge).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| ein Image bauen | Erkläre, warum im Dockerfile des Portals die Pakete vor dem Code stehen. | [Container und ECR](../ecr/#das-dockerfile-des-portals) |
| Images in ECR verwalten | Begründe, warum das Repository nicht im Code von OpenTofu steht und was unveränderliche Tags bringen. | [Container und ECR](../ecr/#das-repository-in-ecr) |
| ein Image pushen | Nenne die Schritte von `docker build` bis zum Image in ECR. | [Container und ECR](../ecr/#anmelden-und-pushen) |
| Befunde eines Scans einordnen | Beschreibe, wie du entscheidest, ob ein Befund der Stufe `HIGH` das Portal betrifft. | [Container und ECR](../ecr/#der-scan) |
| die Bausteine von ECS unterscheiden | Erkläre den Unterschied zwischen Aufgabendefinition, Task und Service. | [ECS mit Fargate](../fargate/#ecs-und-fargate) |
| die Rollen eines Tasks einsetzen | Nenne, wofür ECS die Ausführungsrolle und wofür das Portal die Task-Rolle braucht. | [ECS mit Fargate](../fargate/#labrole-als-rolle-der-tasks) |
| Tasks hinter einen Load Balancer stellen | Erkläre, warum die Zielgruppe den Typ `ip` hat und warum die Tasks eine öffentliche Adresse bekommen. | [ECS mit Fargate](../fargate/#load-balancer-und-zielgruppe) |
| neue Versionen sicher ausrollen | Beschreibe, was ECS tut, wenn die Tasks einer neuen Version nicht starten. | [ECS mit Fargate](../fargate/#der-circuit-breaker) |
| die Zahl der Tasks steuern (Vertiefung) | Erkläre, warum der Service `ignore_changes` für `desired_count` braucht. | [ECS mit Fargate](../fargate/#autoscaling-des-services) |
| eine Funktion bereitstellen | Erkläre, wann OpenTofu eine neue Version der Funktion hochlädt. | [Lambda und Ereignisse](../lambda/#verpacken-mit-opentofu) |
| Kaltstarts erkennen | Nenne, woran du im Log einen Kaltstart erkennst und welcher Code dabei läuft. | [Lambda und Ereignisse](../lambda/#handler-und-ausführungsumgebung) |
| eine Funktion an Ereignisse binden | Nenne die beiden Ressourcen, die eine Datei in S3 mit der Funktion verbinden. | [Lambda und Ereignisse](../lambda/#der-auslöser-von-s3) |
| die Grenzen des Labs einhalten | Rechne vor, wie viele Umgebungen deine Funktionen höchstens belegen. | [Lambda und Ereignisse](../lambda/#gleichzeitige-ausführungen-im-lab) |
| eine HTTP API bauen | Zähle die vier Teile einer HTTP API auf und was jeder tut. | [API Gateway](../api/#http-api) |
| CORS einstellen | Erkläre, warum `curl` die Antwort auch von fremder Herkunft bekommt, ein Browser auf einer fremden Seite aber nicht. | [API Gateway](../api/#cors) |
| eine API vor Last schützen | Beschreibe, was bei mehr als zehn Anfragen auf einmal geschieht. | [API Gateway](../api/#drosselung) |

In Teil 7 betreibst du das Portal. Du überwachst es, sicherst seine Daten und behältst die Kosten im Blick.
