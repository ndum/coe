---
title: Tags und Aufräumen
description: Die Tags course, owner und part, Ressourcen mit einem Tag finden, was im Leerlauf kostet und was nichts kostet, das Aufräumskript mit seinem Probelauf und die Anzeige des Budgets.
sidebar:
  order: 4
---

:::message[Beat Kläy]
«Bei unserer eigenen Cloud wissen wir, was jedes Mitglied verbraucht. Auf AWS will der Vorstand das genauso wissen. Ich möchte nie eine Rechnung sehen, bei der niemand sagen kann, wofür sie ist.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Ressourcen mit den Tags des Kurses versehen
- Alle Ressourcen mit einem Tag mit der CLI finden
- Einschätzen, was im Leerlauf kostet und was nichts kostet
- Kostentreiber mit dem Aufräumskript finden und löschen
- Die Anzeige des Budgets richtig lesen
:::

## Tags

Ein Tag ist ein Paar aus Schlüssel und Wert, das du an eine Ressource hängst. Am Verhalten der Ressource ändert es nichts. Mit Tags findest du Ressourcen wieder und ordnest Kosten zu. Auch Berechtigungen in IAM können sich auf Tags beziehen. Der Kurs verwendet an allem, was du anlegst, drei Tags.

| Schlüssel | Wert | Wozu |
|---|---|---|
| `course` | `coe` | Das Aufräumskript und die Checks erkennen daran die Ressourcen des Kurses |
| `owner` | Dein Code, etwa `abc` | Zeigt, wem eine Ressource gehört, die Checks vergleichen ihn mit deinem Code |
| `part` | Die Nummer des Teils, etwa `0` | Zeigt, in welchem Teil die Ressource entstanden ist |

Dazu kommt bei vielen Ressourcen das Tag `Name`, das die Konsole als Namen anzeigt. Schlüssel und Werte unterscheiden Gross- und Kleinschreibung, `Course` ist ein anderes Tag als `course`.

## Ein Bucket mit Tags

Als erstes Beispiel legst du auf deinem Laptop einen leeren Bucket in S3 an. Er ist zugleich der Bucket von Auftrag 0. Ein Bucket ist ein Behälter für Dateien, mehr dazu folgt in Teil 3. Sein Name gilt für alle Konten von AWS weltweit und darf nur einmal vorkommen. Deshalb hängst du deine Kontonummer an, die die CLI dir ausliest.

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api create-bucket --bucket "coe-abc-tags-$ACCOUNT"
aws s3api put-bucket-tagging --bucket "coe-abc-tags-$ACCOUNT" \
  --tagging 'TagSet=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=0}]'
aws s3api get-bucket-tagging --bucket "coe-abc-tags-$ACCOUNT"
```

In us-east-1 braucht `create-bucket` keine weitere Angabe. In jeder anderen Region verlangt es die Region zusätzlich in `--create-bucket-configuration`. `put-bucket-tagging` ersetzt alle Tags eines Buckets auf einmal. Willst du ein Tag ergänzen, gibst du deshalb immer alle an. Instanzen und andere Ressourcen von EC2 bekommen ihre Tags gleich beim Anlegen, das zeigt Teil 2.

## Ressourcen mit einem Tag finden

Die Resource Groups Tagging API findet alle Ressourcen mit einem Tag, über alle Dienste einer Region hinweg. Diese Abfrage listet alles, was in us-east-1 zum Kurs gehört:

```bash
aws resourcegroupstaggingapi get-resources --tag-filters Key=course,Values=coe \
  --query 'ResourceTagMappingList[].ResourceARN' --output table
```

In der Konsole übernimmt diese Suche sonst der Tag Editor. Das Lab sperrt ihn. Die Konsole leitet ihn auf Resource Explorer um, dessen Suche ebenfalls gesperrt ist. Im Test vom 13. Dezember 2026 kündigte ein Hinweis in der Konsole zudem an, dass der Tag Editor 2027 verschwindet.

Gelöschte Ressourcen erscheinen in der Liste noch eine Weile, beendete Instanzen und gelöschte NAT-Gateways manchmal über eine Stunde lang. Ob es eine Ressource noch gibt, zeigt dir die Konsole ihres Dienstes.

## Kosten im Leerlauf

Viele Ressourcen kosten, solange es sie gibt, ob du sie brauchst oder nicht. Andere kosten nur, wenn sie rechnen oder Daten speichern. Die Tabelle zeigt, wie AWS sie im Leerlauf abrechnet. Für einen Monat rechnet AWS mit 730 Stunden.

| Ressource | Kosten ohne Nutzung |
|---|---|
| VPC, Subnetze, Routentabellen, Internet Gateway und Security Groups | Keine |
| Leerer Bucket in S3 | Keine, gespeicherte Daten kosten pro GB und Monat |
| Gestoppte EC2-Instanz | Keine Rechenzeit, ihr Volume gp3 kostet weiter pro GB und Monat |
| Snapshot eines Volumes | Pro GB und Monat |
| Öffentliche IPv4-Adresse oder Elastic IP | Pro Stunde |
| NAT-Gateway | Pro Stunde, dazu seine Elastic IP |
| Application Load Balancer | Pro Stunde |
| Datenbank in RDS | Kostet pro Stunde, solange sie läuft, ihr Speicher auch gestoppt |

Eine Elastic IP kostet immer, auch wenn ihre Instanz gestoppt ist. Am teuersten wird im Kurs ein vergessenes NAT-Gateway, weil es Tag und Nacht läuft. Die Teile, in denen du diese Ressourcen anlegst, nennen ihre Kosten noch einmal.

## Aufräumen mit dem Skript

Das Aufräumskript `tools/cleanup.py` aus dem Kursrepo sucht in beiden Regionen des Labs nach allem, was nach Stunden kostet. Es findet laufende Instanzen, NAT-Gateways, freie Elastic IPs, Interface-Endpunkte, Load Balancer, Datenbanken von RDS, Dienste von ECS und Cluster von EKS. Dazu kommen die Buckets mit dem Tag `course=coe`. In CloudShell startest du es so.

```bash
python3 ~/coe/tools/cleanup.py
```

Ohne weitere Angabe löscht das Skript nichts. Es zeigt nur eine Liste, das ist sein Probelauf. Erst mit `--delete` löscht es, nachdem du mit `yes` bestätigt hast.

```bash
python3 ~/coe/tools/cleanup.py --delete
```

Das Skript löscht in einer Reihenfolge, die funktioniert, etwa ein NAT-Gateway vor seiner Elastic IP. Eine Datenbank von RDS bekommt vorher einen letzten Snapshot. Ohne weitere Angabe löscht es alle Kostentreiber, auch solche ohne die Tags des Kurses. Mit `--tagged` beschränkst du es auf Ressourcen mit `course=coe`. Ressourcen des Labs selbst fasst es nie an. Auf dem Laptop startest du es im Kursrepo mit `python3 tools/cleanup.py`, das Profil `coe` gilt dort schon.

## Das Budget im Blick

Die Anzeige des Budgets im Lab hinkt um Stunden hinterher, wie [Kapitel 0.2](../lab/) zeigt. Auch der Cost Explorer in der Konsole führt die Kosten höchstens einmal am Tag nach. Verlass dich deshalb nicht auf die Anzeige. Rechne vor einer Arbeit aus, was sie kostet. Am Ende jeder Sitzung startest du den Probelauf des Aufräumskripts. Steht dort etwas, das nicht über Nacht laufen soll, löschst du es.

:::cc
In CC hast du jedem Mitglied mit Showback seinen Verbrauch zugeordnet, siehe [Showback](https://cc.ndum.ch/tenants/showback/). Auf AWS übernehmen Tags diese Aufgabe. Damit die Abrechnung die Kosten nach einem Tag aufteilt, aktiviert es jemand mit Zugriff auf die Abrechnung als «Cost allocation tag».
:::

::::exercise[Bucket mit Tags]
Lege auf deinem Laptop den Bucket `coe-abc-tags-…` mit den drei Tags an. Finde ihn mit der CLI über seine Tags. Starte in CloudShell den Probelauf des Aufräumskripts. Erscheint der Bucket? Lösche ihn noch nicht, denn er ist der Bucket von Auftrag 0.

:::solution
Die Abfrage zeigt den ARN des Buckets, mit `--query 'ResourceTagMappingList[].Tags'` auch seine drei Tags. Der Probelauf listet ihn als «S3 bucket» mit `course=coe`, denn das Skript sucht Buckets an diesem Tag. Ein leerer Bucket kostet nichts und darf deshalb bis zur Abgabe von Auftrag 0 stehen bleiben. Danach löscht ihn das Skript mit `--delete` und `yes` samt Inhalt. In der Konsole von S3 ist er dann sofort verschwunden, in der Liste der Tagging API kann er noch eine Weile erscheinen.
:::
::::

::::exercise[Ein Wochenende im Leerlauf (Vertiefung)]
Am Freitag um 17 Uhr endet deine Sitzung. In deinem Konto stehen eine Instanz t3.micro mit einem Volume von 8 GB, ein NAT-Gateway mit seiner Elastic IP und ein leerer Bucket. Was davon kostet bis Montag um 8 Uhr? Was geschieht beim Start des Labs am Montag?

:::solution
Bis Montag um 8 Uhr vergehen 63 Stunden. Die Instanz ist gestoppt und kostet keine Rechenzeit, ihr Volume kostet aber weiter. Das NAT-Gateway kostet für jede der 63 Stunden, seine Elastic IP ebenso. Der leere Bucket kostet nichts. Den grössten Teil der Kosten verursacht das NAT-Gateway. Beim Start des Labs am Montag startet die Instanz wieder und kostet ab dann auch Rechenzeit. Das NAT-Gateway löschst du deshalb vor dem Wochenende. Die Instanz beendest du, sobald du sie nicht mehr brauchst.
:::
::::
