---
title: Kompetenzraster für Teil 4
description: Was du nach Teil 4 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 6
---

Mit diesem Raster schätzt du ein, ob du Anwendungen auf AWS skalierbar und ausfallsicher betreibst. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 4 dient im Rahmenlehrplan vor allem den Kompetenzen B7.1 (ICT-Architektur beurteilen), B13.4 (Anforderungen aus dem Service-Management) und B14.4 (Betriebsrisiken).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| eine Datenbank aus einem Snapshot zurückholen | Nenne die zwei Schritte, nach denen das Portal die wiederhergestellte Datenbank wieder nutzen kann. | [Load Balancer](../load-balancer/#die-datenbank-zurückholen) |
| den passenden Load Balancer wählen | Begründe, welchen Typ du für einen Spieleserver mit UDP und welchen für eine Website wählst. | [Load Balancer](../load-balancer/#lastverteilung-bei-aws) |
| einen Health Check festlegen | Erkläre, warum der Health Check `/healthz` fragt und nicht `/status`. | [Load Balancer](../load-balancer/#listener-zielgruppe-und-health-check) |
| Instanzen nur über den Load Balancer erreichbar machen | Beschreibe die Regeln der Gruppen `alb` und `web`. | [Load Balancer](../load-balancer/#die-gruppen-für-load-balancer-und-instanzen) |
| gleiche Instanzen aus einer Vorlage starten | Nenne vier Angaben einer Startvorlage und erkläre, wie die Einstellungen des Portals hineinkommen. | [Load Balancer](../load-balancer/#die-startvorlage) |
| eine Auto Scaling Group anlegen | Erkläre Minimum, Wunsch und Maximum an der Gruppe des Portals. | [Auto Scaling](../auto-scaling/#die-auto-scaling-group) |
| Health Checks und Karenzzeit einstellen | Erkläre, was mit einer neuen Instanz geschieht, wenn die Karenzzeit 0 Sekunden beträgt. | [Auto Scaling](../auto-scaling/#health-checks-und-karenzzeit) |
| eine Gruppe nach Last skalieren | Rechne aus, wie viele Instanzen Target Tracking bei drei Instanzen mit 80 % CPU und einem Ziel von 50 % wünscht. | [Auto Scaling](../auto-scaling/#target-tracking) |
| eine Gruppe im Learner Lab sicher anhalten | Beschreibe, was am Ende einer Sitzung mit einer Gruppe geschieht, die du nicht auf 0 setzt. | [Auto Scaling](../auto-scaling/#im-learner-lab) |
| eine Metrik eindeutig beschreiben | Nenne Namespace, Metrik, Dimensionen und Statistik des Alarms für kranke Ziele. | [Alarme](../alarms/#metriken-in-cloudwatch) |
| einen Alarm mit Benachrichtigung anlegen | Erkläre, warum ein neues Abonnement per Mail noch keine Alarme zustellt. | [Alarme](../alarms/#benachrichtigung-mit-sns) |
| Ursachen und Symptome unterscheiden | Nenne eine Metrik, die zeigt, was die Mitglieder merken. | [Alarme](../alarms/#der-alarm-des-portals) |
| einen Last- und Ausfalltest durchführen | Beschreibe deine Erwartung, deine Messung und dein Ergebnis für den Ausfall einer Instanz. | [Last- und Ausfalltest](../tests/#der-ausfalltest) |
| Single Points of Failure erkennen | Nenne den Teil des Portals, den die Gruppe bei einem Ausfall nicht ersetzt. Welche Massnahme hilft dagegen? | [Last- und Ausfalltest](../tests/#grenzen-der-tests) |

In Teil 5 entsteht alles, was du bisher mit der Konsole und der CLI gebaut hast, mit OpenTofu als Code und kommt mit einem Befehl zurück.
