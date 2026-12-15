---
title: Abbauen und neu aufbauen
description: tofu destroy am Ende jeder Sitzung und tofu apply zu Beginn der nächsten, was der Abbau löscht und was bleibt, die Datenbank aus dem Snapshot oder neu, Ressourcen mit Wartezeit und die Kosten einer Sitzung.
sidebar:
  order: 4
---

:::message[Simone Wyss]
«Am Abend weg, am Morgen wieder da, das war die Idee. Zeig mir, dass das wirklich klappt und dass die Mitglieder danach noch alle im Portal stehen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine Sitzung mit `tofu destroy` beenden und die nächste mit `tofu apply` beginnen
- Sagen, was der Abbau löscht und was bleibt
- Die Datenbank mit ihren Daten über den Abbau retten
- Ressourcen erkennen, die sich nicht sofort neu anlegen lassen
- Die Kosten einer Sitzung abschätzen
:::

## Eine Sitzung mit zwei Befehlen

In Teil 4 hast du am Ende jeder Sitzung die Gruppe auf 0 gesetzt, den Load Balancer gelöscht und die Datenbank gestoppt. Zu Beginn der nächsten hast du alles in umgekehrter Reihenfolge wiederholt. Jetzt beendest du eine Sitzung mit einem Befehl.

```bash
tofu destroy
```

Am nächsten Morgen baut ein zweiter Befehl alles aus dem Code wieder auf.

```bash
tofu apply
```

Über Nacht kostet dann nur noch, was den Abbau übersteht. Was das ist, hängt davon ab, was OpenTofu verwaltet und was es nur liest.

## Abgebaut und geblieben

![Links stehen die Ressourcen, die tofu destroy am Ende einer Sitzung abbaut. Das sind die VPC mit Subnetzen und Gruppen, Load Balancer, Auto Scaling Group und Instanzen, die Datenbank, die Tabelle coe-abc-events mit allen Einträgen sowie Alarm, Topic und Abonnement. Rechts steht, was bleibt. Das sind der Bucket für den State mit allen Versionen, der Bucket coe-abc-files mit den Dateien der Mitglieder, die Snapshots der Datenbank und der Code im Abgabe-Repo. Ein Pfeil führt von der Datenbank zu den Snapshots, denn vor dem Löschen legt RDS einen letzten Snapshot mit Datum und Uhrzeit im Namen an. Ein zweiter Pfeil führt von den Snapshots zurück, denn das nächste tofu apply startet die Datenbank aus dem neusten. Achte darauf, dass die Einträge der Tabelle keinen solchen Weg haben.](../../../assets/figures/de/p5c4-teardown.svg)

`tofu destroy` löscht jede Ressource im State, in umgekehrter Reihenfolge. Zuerst gehen Gruppe, Load Balancer und Datenbank, zuletzt das Netz. Alles, was OpenTofu nur mit einer Data Source liest, bleibt stehen.

| Teil | Beim Abbau | Beim nächsten `tofu apply` |
|---|---|---|
| Netz, Load Balancer, Gruppe, Instanzen | gelöscht | neu, mit neuen IDs und einer neuen Adresse des Load Balancers |
| Datenbank | gelöscht, vorher ein letzter Snapshot | neu aus dem neusten Snapshot, mit allen Mitgliedern |
| Geheimnis der Datenbank | mit der Datenbank sofort gelöscht | neu, mit neuem Namen, den die Startvorlage von selbst erhält |
| Tabelle `coe-abc-events` | gelöscht, mit allen Einträgen | neu und leer |
| Bucket `coe-abc-files-…` | bleibt, OpenTofu liest ihn nur | unverändert, mit allen Dateien |
| Bucket für den State | bleibt, er gehört nicht zum Code | der State darin kennt alles neu |
| Snapshots der Datenbank | bleiben, einer mehr pro Abbau | der neuste ist der Start |

Die Tabelle trifft es hart. Seit dem Import gehört sie OpenTofu, also löscht `tofu destroy` sie wie jede andere Ressource. Ein `prevent_destroy` im Code würde den ganzen Abbau abbrechen. In der Tabelle hält das Portal fest, wann jemand eine Mitteilung, ein Mitglied oder eine Datei hinzugefügt hat. Im Learner Lab kannst du ihren Verlust hinnehmen. Daten, die bleiben sollen, gehören in eine eigene Konfiguration mit eigenem State, die du nicht jeden Abend abbaust, oder in eine Sicherung wie in Teil 7.

## Abbauen

```bash
tofu destroy
```

OpenTofu zeigt den Plan mit einem `-` vor jeder Ressource und fragt nach `yes`. Mit dem Alarm aus Auftrag 5 umfasst der Stack 33 Ressourcen. Der Abbau dauerte in den Tests 6 Minuten 20 Sekunden bis 6 Minuten 40 Sekunden. Am längsten brauchte die Datenbank mit knapp fünf Minuten, denn RDS legt zuerst den letzten Snapshot an. Die Gruppe brauchte anderthalb Minuten, bis ihre Instanzen beendet waren, das Internet Gateway eine Minute, bis im Netz keine öffentliche Adresse mehr hing. Danach lag im Bucket ein State ohne Ressourcen mit 349 Bytes. Der neue Snapshot hiess `coe-abc-db-20261210-1832` und trug wie die Datenbank das Tag `part=5`.

## Neu aufbauen

```bash
tofu apply
```

Im Test vom 10.12.2026 legte `tofu apply` den Stack in gut 15 Minuten wieder an. Die Datenbank brauchte diesmal 14,5 Minuten. RDS hatte sie nach knapp vier Minuten aus dem Snapshot hergestellt, machte dann aber zuerst eine Sicherung, bevor es das Passwort wieder verwaltete. Beim ersten Aufbau in [Kapitel 5.3](../modules/) waren es knapp neun Minuten. Im Test vom 14.12.2026 machte RDS diese Sicherung bei beiden Aufbauten, der Neuaufbau dauerte mit gut neuneinhalb Minuten nicht länger als der erste. Knapp eine Minute nach dem Ende von `tofu apply` antwortete das Portal. Ein Mitglied, das im Test vor dem Abbau dazukam, stand danach wieder in der Liste, die Tabelle der Ereignisse war leer.

Ein neuer Load Balancer bekommt eine neue Adresse, `tofu output url` nennt sie. Das Abonnement für die Mails des Alarms aus Auftrag 5 entsteht ebenfalls neu. AWS schickt dir nach jedem Aufbau wieder eine Mail mit einem Link, den du bestätigst.

Nach dem Aufbau muss ein Plan leer sein. Code, State und AWS stimmen dann überein, der Code beschreibt das Portal vollständig.

```bash
tofu plan
```

```text
No changes. Your infrastructure matches the configuration.
```

Zeigt der Plan trotzdem Änderungen, hat der Code eine Stelle, die sich bei jedem Lauf anders ergibt. Typisch sind ein Zeitstempel ohne `ignore_changes`, eine Einstellung, die AWS von selbst setzt, wie die Verschlüsselung einer Datenbank aus einem verschlüsselten Snapshot, das AMI aus einer Data Source in der Startvorlage oder ein `desired_capacity` in der Gruppe, den Target Tracking verändert hat. Zeigt der Plan `must be replaced` bei der Datenbank, rufe auf keinen Fall `tofu apply` auf. Die Zeile mit `# forces replacement` nennt die Einstellung, die im Code fehlt.

## Datenbank aus dem Snapshot oder neu

Der Code startet die Datenbank aus dem neusten Snapshot. Die Wiederherstellung dauerte im Test 9 bis 15 Minuten, die Daten der Mitglieder blieben erhalten. Eine leere neue Datenbank wäre kaum schneller gewesen, in Teil 3 lief sie nach 10,5 Minuten. Das Portal legt seine Tabellen beim ersten Start an, mit einer leeren Datenbank stünden darin nur die vier Mitglieder aus dem Fall.

Jeder Abbau legt einen Snapshot mehr an. Snapshots zählen zum Backup-Speicher, den RDS pro Gigabyte und Monat verrechnet. Behalte die zwei neusten und lösche ältere, sobald der neue Aufbau geklappt hat.

```bash
aws rds describe-db-snapshots --db-instance-identifier coe-abc-db --snapshot-type manual \
  --query 'DBSnapshots[].[SnapshotCreateTime,DBSnapshotIdentifier]' --output text | sort
aws rds delete-db-snapshot --db-snapshot-identifier coe-abc-db-final
```

## Ressourcen mit Wartezeit

Manche Ressourcen verschwinden bei AWS nicht sofort. Legst du sie neu an, stösst OpenTofu auf das, was von ihnen übrig ist.

| Ressource | Beim Löschen | Im Code |
|---|---|---|
| Geheimnis in Secrets Manager | wartet 7 bis 30 Tage, Standard 30, der Name bleibt so lange belegt | `recovery_window_in_days = 0` löscht sofort, oder ein Name, der sich ändert |
| Schlüssel in KMS | wartet 7 bis 30 Tage, bis er gelöscht ist | `deletion_window_in_days = 7`, der Alias ist sofort wieder frei |
| Bucket mit Objekten | S3 löscht nur leere Buckets | Buckets kommen im Lab aus der CLI und bleiben, das Aufräumskript leert und löscht sie am Ende |
| Datenbank | wartet auf den letzten Snapshot, im Test knapp fünf Minuten | ein neuer Name für jeden letzten Snapshot |

Das Geheimnis der Datenbank betrifft die Wartezeit nicht. RDS löscht es mit der Datenbank ohne Wartezeit, im Test führte Secrets Manager es danach auch nicht unter den vorgemerkten Geheimnissen. Jedes neue Geheimnis bekommt einen neuen Namen, der mit `rds!db-` beginnt.

## Kosten einer Sitzung

Während du arbeitest, kostet der Stack so viel wie das Portal in Teil 4. Load Balancer, zwei Instanzen, ihre öffentlichen Adressen und die Datenbank kosten für jede Stunde, die sie laufen. Abbau und Aufbau verlängern jede Sitzung um rund 20 Minuten. Über Nacht kosten nur die Snapshots und die beiden Buckets. Den Speicher einer gestoppten Datenbank wie in Teil 4 bezahlst du nicht mehr.

Vergisst du `tofu destroy`, läuft der Stack weiter. Das Lab stoppt am Ende der Sitzung zwar die Instanzen, die Gruppe ersetzt sie aber gleich durch neue. Load Balancer und Datenbank laufen ohnehin durch. Der ganze Stack kostet dann jede Stunde weiter, auch über Nacht. Das Aufräumskript aus Teil 0 zeigt dir, was noch läuft.

::::exercise[Abbau und Neuaufbau]
Lege unter «Mitglieder» im Portal ein Mitglied mit deinem Vornamen an. Baue den Stack dann mit `tofu destroy` ab. Was steht danach noch in deinem Konto? Prüfe Snapshots, Tabelle und die beiden Buckets mit der CLI. Baue ihn dann mit `tofu apply` wieder auf und miss die Zeit. Steht dein Mitglied wieder in der Liste? Was zeigt `tofu plan` danach?

:::solution
Nach dem Abbau stehen noch der Bucket für den State, der Bucket mit den Dateien und die Snapshots der Datenbank, einer mehr als vorher. Die Tabelle ist weg, `aws dynamodb describe-table` meldet `ResourceNotFoundException`. In den Tests dauerte der Neuaufbau je nach Datenbank gut neuneinhalb bis gut 15 Minuten. Dein Mitglied steht wieder in der Liste, zusammen mit den Mitgliedern aus Teil 4. Eine leere neue Datenbank zeigte nur die vier Mitglieder aus dem Fall. Die Ereignisse fehlen. `tofu plan` meldet danach `No changes. Your infrastructure matches the configuration.`
:::
::::
