---
title: Backup und Wiederherstellung
description: RPO und RTO für das Portal, die Backups von RDS, PITR für die Tabelle mit einer getesteten Wiederherstellung, AWS Backup mit Tresor, Plan und Sicherung auf Abruf und was Sicherungen kosten.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Letztes Jahr hat ein Vorstandsmitglied aus Versehen die Mitgliederliste in der alten Tabellenkalkulation gelöscht. Die letzte Sicherung war drei Wochen alt. Das will der Vorstand nicht noch einmal erleben. Zeig mir, wie viel wir im schlimmsten Fall verlieren und wie lange es dauert, bis alles wieder läuft. Und zwar mit einer Wiederherstellung, die du wirklich gemacht hast.»
:::

:::goals
Nach diesem Kapitel kannst du:

- RPO und RTO für die Daten des Portals bestimmen
- Die Backups von RDS und ihre Grenzen erklären
- PITR für eine Tabelle von DynamoDB einschalten
- Eine Tabelle auf eine bestimmte Sekunde wiederherstellen und das Ergebnis prüfen
- Einen Plan von AWS Backup mit Tresor und Auswahl anlegen
- Erklären, warum eine Sicherung ausserhalb dessen liegen muss, was sie schützt
:::

:::cc
In CC hast du RPO und RTO und die Regel 3-2-1 kennengelernt, siehe [RPO und RTO](https://cc.ndum.ch/operations/backup/#rpo-und-rto). Ein Skript hat die Snapshots von etcd vom Server auf das Front-end kopiert, denn ein Snapshot auf dem Server hilft nicht, wenn der Server verloren ist, siehe [Snapshots sichern](https://cc.ndum.ch/operations/backup/#snapshots-sichern). Aus demselben Grund liegt der Tresor in diesem Kapitel ausserhalb deines Stacks.
:::

## RPO und RTO

Das **RPO** (Recovery Point Objective) sagt, wie viele Daten ein Ausfall höchstens kosten darf, gemessen als Zeit vor dem Ausfall. Das **RTO** (Recovery Time Objective) sagt, wie lange es höchstens dauern darf, bis der Dienst wieder läuft. Wer nur jede Nacht sichert, verliert im schlimmsten Fall die Daten eines ganzen Tages. Wer die Sicherung noch nie zurückgespielt hat, kennt sein RTO nicht.

![Oben läuft eine Zeitachse von links nach rechts, nicht massstäblich. Um 5 Uhr UTC sichert der Plan die Tabelle. Um 14.10 Uhr löscht ein Fehler Einträge, um 14.40 Uhr läuft das Portal wieder. Unter der Achse stehen drei Spannen. Mit der täglichen Sicherung allein gehen die Daten von 5 bis 14.10 Uhr verloren, das RPO beträgt also 9 Stunden und 10 Minuten. Mit PITR stellst du die Tabelle auf eine Sekunde vor dem Fehler her, das RPO schrumpft auf Sekunden. Die 30 Minuten vom Fehler bis zum Betrieb sind das RTO. Unten stehen zwei Wege zurück. Im ersten hält PITR jede Änderung der Tabelle coe-abc-events 35 Tage lang fest. Der Befehl restore-table-to-point-in-time legt daraus die neue Tabelle coe-abc-events-restored an. Im zweiten sichert der Plan coe-abc die Tabelle täglich um 5 Uhr UTC in den Tresor coe-abc, der aus der CLI stammt und jeden tofu destroy übersteht. Jeder Wiederherstellungspunkt bleibt dort sieben Tage. Achte darauf, dass jede Wiederherstellung eine neue Tabelle anlegt und die alte stehen lässt.](../../../assets/figures/de/p7c3-backup.svg)

Das Portal hält seine Daten an drei Orten. Jeder hat seinen eigenen Weg zurück:

| Daten | Sicherung | RPO | Weg zurück |
|---|---|---|---|
| Mitglieder und Ankündigungen in RDS | Automatische Backups mit Logs alle fünf Minuten, sieben Tage lang, dazu der letzte Snapshot bei jedem `tofu destroy` | etwa fünf Minuten | Eine neue Datenbank auf einen Zeitpunkt, dann das Portal auf sie umstellen |
| Dateien in S3 | Versionierung seit Teil 3 | null für gelöschte und überschriebene Dateien | Die frühere Version zurückkopieren |
| Ereignisse in DynamoDB | PITR und AWS Backup aus diesem Kapitel | Sekunden | Eine neue Tabelle auf einen Zeitpunkt, dann das Portal auf sie umstellen oder die fehlenden Einträge zurückschreiben |

Dazu kommt der Stack selbst. Sein Code liegt in Git, `tofu apply` baut ihn neu auf, in Teil 6 in rund zwölf Minuten. Das RTO des ganzen Portals kann darum nicht kürzer sein als ein Aufbau, wenn der Stack verloren ist.

## Backups von RDS

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Die automatischen Backups von RDS kennst du aus [Kapitel 3.2](../../storage/rds/). RDS sichert die Datenbank einmal am Tag und speichert die Logs der Änderungen alle fünf Minuten. Dein Code behält sie sieben Tage, mit `backup_retention_period = 7`. Daraus legst du eine neue Datenbank mit dem Stand einer bestimmten Sekunde an:

```bash
aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].[BackupRetentionPeriod,LatestRestorableTime]' --output text
aws rds restore-db-instance-to-point-in-time --source-db-instance-identifier coe-abc-db \
  --target-db-instance-identifier coe-abc-db-restored --restore-time 2026-12-10T13:09:00Z \
  --db-subnet-group-name coe-abc-db --no-publicly-accessible
```

Den zweiten Befehl führst du nicht aus. Er legt eine zweite Datenbank an, die mehr als zehn Minuten braucht und so viel kostet wie die erste. Die neue Datenbank hat einen eigenen Endpunkt. Das Portal arbeitet erst mit ihr, wenn du es auf sie umstellst. Die automatischen Backups löscht RDS mit der Datenbank. Bei jedem `tofu destroy` bleibt darum nur der letzte Snapshot, den dein Code anlegt.

## PITR für die Tabelle

Mit **PITR** (Point-in-Time Recovery) hält DynamoDB jede Änderung einer Tabelle fest. Du kannst sie danach auf jede Sekunde der letzten 35 Tage wiederherstellen. Der späteste Zeitpunkt liegt etwa fünf Minuten zurück. In deinem Code ist PITR ein Block in der Tabelle im Modul `data`:

```hcl
  point_in_time_recovery {
    enabled = true
  }
```

Nach `tofu apply` zeigt die CLI, ab wann die Tabelle wiederherstellbar ist:

```bash
aws dynamodb describe-continuous-backups --table-name coe-abc-events \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription'
```

Eine Wiederherstellung legt immer eine neue Tabelle an. Die alte bleibt, wie sie ist. Tags, PITR, Alarme und Rechte übernimmt die neue Tabelle nicht, du setzt sie selbst.

Auch eine gelöschte Tabelle lässt sich zurückholen. Löschst du eine Tabelle mit PITR, legt DynamoDB eine Systemsicherung an und behält sie laut der [Anleitung zu PITR](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery_Howitworks.html) 35 Tage ohne Kosten. Sie heisst wie die Tabelle mit der Endung `$DeletedTableBackup`. Aus ihr stellst du die Tabelle mit dem Stand vor dem Löschen wieder her. Löschen kannst du sie nicht, im Test lehnte `aws dynamodb delete-backup` mit «User is not allowed to delete the system backup» ab. Nach dem Abbau in Auftrag 7 zeigt `aws dynamodb list-backups --backup-type SYSTEM` deshalb noch eine Sicherung deiner Tabelle.

PITR kostet pro GB und Monat, gemessen an der Grösse der Tabelle, eine Wiederherstellung kostet pro GB. Die Tabelle des Portals ist wenige KB gross, beides kostet also fast nichts.

::::exercise[Wiederherstellung testen]
Lösche einen Eintrag aus der Tabelle und stelle sie auf den Zeitpunkt davor wieder her. Erzeuge vorher im Portal ein paar Ereignisse, etwa mit einem neuen Mitglied und einem Upload. Notiere dann die Zeit und lösche den ältesten Eintrag von heute:

```bash
BEFORE=$(date -u +%Y-%m-%dT%H:%M:%SZ)
DAY=$(date -u +%Y-%m-%d)
AT=$(aws dynamodb query --table-name coe-abc-events --key-condition-expression '#d = :d' \
  --expression-attribute-names '{"#d":"day"}' --expression-attribute-values "{\":d\":{\"S\":\"$DAY\"}}" \
  --limit 1 --query 'Items[0].at.S' --output text)
aws dynamodb delete-item --table-name coe-abc-events \
  --key "{\"day\":{\"S\":\"$DAY\"},\"at\":{\"S\":\"$AT\"}}"
```

Warte fünf Minuten, bis der Zeitpunkt wiederherstellbar ist. Stelle die Tabelle dann her und miss die Zeit:

```bash
START=$(date +%s)
aws dynamodb restore-table-to-point-in-time --source-table-name coe-abc-events \
  --target-table-name coe-abc-events-restored --restore-date-time $BEFORE \
  --query 'TableDescription.TableStatus'
aws dynamodb wait table-exists --table-name coe-abc-events-restored
echo "$(( $(date +%s) - START )) Sekunden"
```

Setze die Tags und vergleiche die Zahl der Einträge in beiden Tabellen. Findest du den gelöschten Eintrag in der neuen Tabelle?

```bash
ARN=$(aws dynamodb describe-table --table-name coe-abc-events-restored --query Table.TableArn --output text)
aws dynamodb tag-resource --resource-arn $ARN \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=7
for TABLE in coe-abc-events coe-abc-events-restored; do
  aws dynamodb scan --table-name $TABLE --select COUNT --query Count
done
aws dynamodb get-item --table-name coe-abc-events-restored \
  --key "{\"day\":{\"S\":\"$DAY\"},\"at\":{\"S\":\"$AT\"}}" --query 'Item.detail.S'
```

:::solution
Im Test war der Zeitpunkt vor dem Löschen nach gut fünf Minuten wiederherstellbar. Die Wiederherstellung brauchte in den Tests 193 bis 207 Sekunden, bis die neue Tabelle bereit war. Sie hatte einen Eintrag mehr als die alte nach dem Löschen. `get-item` fand den gelöschten Eintrag wieder. Tags und PITR hatte die neue Tabelle keine. Meldet `wait` nach gut acht Minuten «Max attempts exceeded», ist die Tabelle noch nicht fertig. Rufe den Befehl dann noch einmal auf und zähle die Zeit dazu.
:::
::::

## AWS Backup

PITR gehört zur Tabelle. Löschst du die Tabelle, verlierst du ihre Wiederherstellungspunkte mit ihr. **AWS Backup** sichert Ressourcen vieler Dienste nach einem Plan in einen **Tresor**, einen eigenen Speicher für Sicherungen. Ein Plan enthält Regeln mit Zeitplan und Aufbewahrung. Eine Auswahl legt fest, welche Ressourcen der Plan sichert, nach ihrer Adresse oder nach Tags.

Den Tresor legst du wie den Schlüssel mit der CLI an, denn die Sicherungen darin müssen jeden `tofu destroy` überstehen. Ein Tresor im Stack verschwände beim Abbau mit allen Sicherungen, zusammen mit der Tabelle, die sie schützen sollen.

```bash
aws backup create-backup-vault --backup-vault-name coe-abc \
  --backup-vault-tags course=coe,owner=abc,part=7
```

Plan und Auswahl stehen in der Datei `backup.tf` des Moduls `operations`:

::code{file="examples/tofu/modules/operations/backup.tf"}

Die Regel `daily` sichert die Tabelle jeden Tag um 5 Uhr UTC und löscht jede Sicherung nach sieben Tagen. AWS Backup arbeitet dabei mit `LabRole`, so wie die Tasks und Funktionen. Die Auswahl nennt die Tabelle über ihre Adresse, die das Modul aus dem Namen zusammensetzt. So kennt OpenTofu die Adresse schon, bevor die Tabelle beim ersten Aufbau existiert.

Um 5 Uhr UTC läuft dein Stack selten. Eine Sicherung startest du deshalb auf Abruf:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
JOB=$(aws backup start-backup-job --backup-vault-name coe-abc \
  --resource-arn arn:aws:dynamodb:us-east-1:$ACCOUNT:table/coe-abc-events \
  --iam-role-arn arn:aws:iam::$ACCOUNT:role/LabRole --query BackupJobId --output text)
aws backup describe-backup-job --backup-job-id $JOB --query '[State,PercentDone,BackupSizeInBytes]'
aws backup list-recovery-points-by-backup-vault --backup-vault-name coe-abc \
  --query 'RecoveryPoints[].[CreationDate,Status,BackupSizeInBytes]' --output table
```

Im Test meldete die Sicherung nach rund vier Minuten `COMPLETED`. Als Grösse zeigte AWS Backup 0 Bytes, so klein ist die Tabelle. Aus einem Wiederherstellungspunkt stellt `aws backup start-restore-job` die Tabelle wieder her, ebenfalls als neue Tabelle. Den Test machst du mit PITR, der Weg über den Tresor ist derselbe.

Gesicherte Tabellen kosten im Tresor pro GB und Monat, eine Wiederherstellung kostet pro GB. Der Tresor selbst kostet nichts. In einem Betrieb mit echten Daten kopiert ein Plan die Sicherungen zusätzlich in eine zweite Region oder ein zweites Konto. Dann übersteht eine Sicherung auch den Verlust des ganzen Kontos.
