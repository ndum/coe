---
title: Kompetenzraster für Teil 2
description: Was du nach Teil 2 kannst und wie du es selbst prüfst.
sidebar:
  label: Kompetenzraster
  order: 6
---

Mit diesem Raster schätzt du ein, ob du Netz und Server auf AWS verstehst. Lies jede Zeile und löse die Prüfaufgabe daneben, ohne nachzuschauen. Fällt sie dir leicht, hast du das Ziel erreicht. Wenn nicht, führt dich der Link in der letzten Spalte zur passenden Stelle. Teil 2 dient im Rahmenlehrplan vor allem den Kompetenzen B7.3 (technische Anforderungen), B9.1 (Sicherheitskonzepte), B12.2 (Netzarchitektur) und B4.6 (Entwicklungswerkzeuge).

| Ich kann … | Prüfaufgabe | Nachschlagen |
|---|---|---|
| einen Adressplan für eine VPC über zwei Zonen entwerfen | Teile 10.20.0.0/16 in vier Subnetze für zwei Zonen auf und nenne die nutzbaren Adressen pro Subnetz. | [VPC und Subnetze](../vpc/#adressplan) |
| öffentliche und private Subnetze unterscheiden | Zeige mit der CLI, welche Routentabelle ein Subnetz öffentlich macht. | [VPC und Subnetze](../vpc/#öffentliche-und-private-subnetze) |
| die Kosten von NAT-Gateway und Endpunkten abschätzen | Erkläre, wie AWS ein NAT-Gateway abrechnet und wie du die Kosten eines Gateways pro Zone für einen Monat ausrechnest. | [VPC und Subnetze](../vpc/#nat-gateway) |
| Security Groups mit Verweisen auf Gruppen einsetzen | Erkläre, warum eine neue Instanz in der Gruppe `web` die Datenbank sofort erreicht. | [Security Groups](../security-groups/#die-gruppen-web-und-db) |
| Security Groups und Network ACLs unterscheiden | Nenne zwei Unterschiede und die Regel, die eine Network ACL für Antworten braucht. | [Security Groups](../security-groups/#network-acls) |
| eine Instanz mit User Data einrichten | Erkläre, was das Skript des Portals tut und wo du seine Ausgabe findest. | [EC2 und EBS](../ec2/#user-data) |
| Instanzprofil und IMDSv2 erklären | Beschreibe, wie das Skript ohne gespeicherten Schlüssel das Tag `owner` liest. | [EC2 und EBS](../ec2/#instanzprofil-und-imdsv2) |
| Stoppen und Beenden unterscheiden | Sag voraus, was mit Adresse, Volume und Daten des Portals bei beidem geschieht. | [EC2 und EBS](../ec2/#stoppen-und-beenden) |
| ohne offenen Port auf eine Instanz zugreifen | Öffne eine Shell und eine Port-Weiterleitung vom Laptop aus. | [Session Manager](../session-manager/#vom-laptop) |
| den Weg des Agenten zu AWS wählen | Begründe für eine Instanz im privaten Subnetz, ob du NAT-Gateway oder Endpunkte nimmst. | [Session Manager](../session-manager/#der-weg-zu-aws) |

In Teil 3 bekommt das Portal eine Datenbank in den privaten Subnetzen und legt seine Dateien in S3 ab.
