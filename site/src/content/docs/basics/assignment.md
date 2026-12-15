---
title: Entscheidungsgrundlage für den Vorstand (Auftrag 1)
description: Auftrag 1 schliesst Teil 1 ab. Du schätzt die Kosten des Webshops in zwei Regionen und entscheidest für das Veloatelier und die Praxis, ob ihre Daten zu AWS dürfen.
sidebar:
  label: Auftrag 1
  order: 6
---

:::message[Beat Kläy]
«An der nächsten Sitzung entscheidet der Vorstand, ob das Veloatelier als erstes Mitglied zu AWS zieht. Ich brauche eine Grundlage, die auch versteht, wer nicht Informatik studiert hat. Was kostet es? Dürfen seine Daten überhaupt zu AWS? Die Praxis Rosenweg will ausserdem wissen, ob ihr die Region Zürich genügen würde.»
:::

Auftrag 1 schliesst Teil 1 ab. Du verbindest die Kosten aus [Kapitel 1.3](../costs/) und das Recht aus [Kapitel 1.5](../data-protection/) zu einer kurzen Entscheidungsgrundlage. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus. Teil 1 folgt in derselben Sitzung auf [Teil 0](../../start/assignment/#weg-durch-den-kern). [Kapitel 1.4](../well-architected/) gehört als Ganzes zur Vertiefung.

1. Lies, was Regionen und Availability Zones sind und wie du eine Region wählst ([1.1 Regionen und Zonen](../regions/), [1.1 Eine Region wählen](../regions/#eine-region-wählen)).
2. Lies [Kapitel 1.2](../security/) ohne den Abschnitt zu den Sicherheitsdiensten und löse die Übung «Minimale Rechte» ([1.2 Geteilte Verantwortung](../security/#geteilte-verantwortung), [1.2 IAM](../security/#iam), [1.2 Minimale Rechte](../security/#minimale-rechte), [1.2 LabRole als Beispiel](../security/#labrole-als-beispiel)).
3. Lies [Kapitel 1.3](../costs/) von den Preismodellen bis zum Pricing Calculator ([1.3 Preismodelle](../costs/#preismodelle), [1.3 Kostentreiber](../costs/#kostentreiber), [1.3 Free Tier und Learner Lab](../costs/#free-tier-und-learner-lab), [1.3 Der Pricing Calculator](../costs/#der-pricing-calculator)).
4. Erstelle die Schätzung nach dem Lastprofil mit einer Gruppe pro Region, teile sie und exportiere sie. Die Schätzung darfst du zu Hause fertig machen ([Das Lastprofil des Webshops](#das-lastprofil-des-webshops)).
5. Lade den Export in CloudShell hoch und starte den Check ([Check](#check)).
6. Lies [Kapitel 1.5](../data-protection/). Für das Briefing brauchst du vor allem den CLOUD Act, das Berufsgeheimnis und das Vorgehen für den Entscheid pro Mitglied ([1.5 Der CLOUD Act](../data-protection/#der-cloud-act), [1.5 Berufs- und Amtsgeheimnis](../data-protection/#berufs--und-amtsgeheimnis), [1.5 Ein Entscheid pro Mitglied](../data-protection/#ein-entscheid-pro-mitglied)).
7. Schreibe das Briefing für den Vorstand, beantworte die Frage und gib den Auftrag ab ([Frage](#frage), [Abgabe](#abgabe)).

## Das Lastprofil des Webshops

Das Veloatelier Matte möchte seinen Webshop so betreiben. Für die Felder, die die Tabelle nicht nennt, übernimmst du die Vorgaben des Pricing Calculators.

| Dienst | Annahme |
|---|---|
| Amazon EC2 | Zwei Instanzen t3.small mit Linux, On-Demand, den ganzen Monat in Betrieb, jede mit einem Volume gp3 von 8 GB |
| Elastic Load Balancing | Ein Application Load Balancer, der 50 GB pro Monat an die Instanzen weiterleitet, mit der Einheit «GB per month» |
| Amazon RDS for PostgreSQL | Eine Instanz db.t4g.micro, Single-AZ, On-Demand, den ganzen Monat in Betrieb, 20 GB Speicher gp3, ohne RDS Proxy und ohne Database Insights |

:::assignment
Deine Entscheidungsgrundlage erfüllt diese Anforderungen:

1. Im Pricing Calculator liegt die Schätzung `coe-abc-shop` mit deinem Code. Sie enthält das Lastprofil zweimal, in einer Gruppe für us-east-1 und in einer Gruppe für die Region Europe (Zurich).
2. Der Export der Schätzung als JSON oder CSV liegt in CloudShell im Ordner `~/coe-part1/`.
3. Die Datei `briefing.md` fasst auf etwa einer halben Seite für den Vorstand zusammen, was der Shop pro Monat in beiden Regionen kostet und ob die Daten des Veloateliers Matte und der Praxis Rosenweg zu AWS dürfen. Jeder der zwei Entscheide nennt eine Begründung, die sich auf einen Gesetzesartikel oder eine Quelle aus [Kapitel 1.5](../data-protection/) stützt. Für die Praxis erklärt das Briefing auch, warum die Region Zürich allein nicht genügt.
:::

## Check

Den Export lädst du in CloudShell mit «Actions» › «Upload file» hoch. CloudShell legt die Datei in deinen Home-Ordner. Die folgenden Befehle verschieben die neuste JSON-Datei von dort nach `~/coe-part1/`. Für einen Export als CSV ersetzt du `json` durch `csv`.

```bash
mkdir -p ~/coe-part1
mv "$(ls -t ~/*.json | head -1)" ~/coe-part1/
```

Der Check `part1` prüft Anforderung 2. Er sucht im Export die drei Dienste in beiden Regionen und schreibt die Kosten, die er dort findet, in den Bericht.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part1
```

Jede Zeile mit `[x]` ist erfüllt, eine Zeile mit `[ ]` nennt darunter, was fehlt. Lädst du einen verbesserten Export hoch, liest der Check die neuste Datei im Ordner. Den Check darfst du beliebig oft wiederholen, abgegeben wird ein Bericht, in dem alle Zeilen erfüllt sind. Die Anforderungen 1 und 3 liest deine Lehrperson in deinem Repo.

## Frage

Beantworte diese Frage in eigenen Worten und in wenigen Sätzen.

Bei RDS aktualisiert AWS das Betriebssystem und die Datenbank-Software, bei PostgreSQL auf einer eigenen Instanz tust du das selbst. Welche drei Aufgaben bleiben auch bei RDS bei dir? Warum kann AWS sie nicht übernehmen?

## Abgabe

In deinem Abgabe-Repo legst du den Ordner `part1/` an. Darin liegen der Bericht des Checks, der Export der Schätzung, `briefing.md` und deine Antwort in `answers.md`. Am Anfang von `briefing.md` steht der öffentliche Link zu deiner Schätzung. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, wofür. Dann setzt du das Tag `part1` und lädst es hoch:

```bash
cd ~/coe-abc
git add part1
git commit -m "Auftrag 1"
git tag part1
git push origin main part1
```

Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part1-2`. Es zählt das neueste.

## Kosten und Aufräumen

Der Auftrag kostet nichts. Der Pricing Calculator ist kostenlos. Du legst auch keine Ressourcen an, die nach Zeit kosten. Den Link zur Schätzung brauchst du in [Kapitel 7.4](../../operations/costs/) wieder, wenn du sie mit deinen tatsächlichen Kosten vergleichst.
