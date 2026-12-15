---
title: Betriebsbereit (Auftrag 7)
description: Auftrag 7 schliesst Teil 7 ab. Logs mit Aufbewahrung, ein Alarm auf Serverfehler, ein verschlüsselter Trail, der eigene Schlüssel für die Dateien und eine getestete Wiederherstellung, danach baust du alles ab.
sidebar:
  label: Auftrag 7
  order: 5
---

:::message[Simone Wyss]
«Der Vorstand gibt das Portal für die Mitglieder frei, sobald du zeigst, dass es betriebsbereit ist. Dazu gehören die Logs, der Trail und die Verschlüsselung. Dazu kommt eine Wiederherstellung, die du wirklich gemacht hast. Danach räumst du auf, damit bis zum Projekt nichts mehr kostet.»
:::

Auftrag 7 schliesst Teil 7 und die Reihe der Aufträge ab. Du baust die Übungen der [Kapitel 7.1](../logs/) bis 7.3 zu einem Ganzen zusammen und ergänzt, was die Kapitel offen lassen. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus. [Kapitel 7.4](../costs/) zu den Kosten bearbeitest du zu Beginn des Projekts.

1. Lege den Bucket des Trails mit seinen Tags an ([7.1 Ein Trail](../logs/#ein-trail)).
2. Lege deinen Schlüssel mit Alias und Rotation an ([7.2 Der eigene Schlüssel](../kms/#der-eigene-schlüssel)).
3. Lege den Tresor an ([7.3 AWS Backup](../backup/#aws-backup)).
4. Kopiere das Modul `operations` aus `examples/tofu/modules/` im Kursrepo. Ergänze den Output `topic_arn` im Modul `service`, den Block für PITR in der Tabelle, den Aufruf des Moduls und `part = "7"` ([7.1 Metrikfilter und Alarm](../logs/#metrikfilter-und-alarm), [7.3 PITR für die Tabelle](../backup/#pitr-für-die-tabelle)).
5. Baue den Stack mit `tofu init` und einem einzigen `tofu apply` auf. Während der Aufbau läuft, liest du die [Kapitel 7.1](../logs/) bis 7.3 ([7.1 Metrikfilter und Alarm](../logs/#metrikfilter-und-alarm)).
6. Bestätige die Mail von AWS, lege im Portal ein Mitglied an und lade eine Datei hoch. `head-object` meldet für sie `aws:kms` ([7.2 Die Dateien verschlüsseln](../kms/#die-dateien-verschlüsseln)).
7. Lösche einen Eintrag aus der Tabelle, wie es die Übung «Wiederherstellung testen» zeigt ([7.3 PITR für die Tabelle](../backup/#pitr-für-die-tabelle)).
8. Starte die Sicherung auf Abruf. Sie läuft im Hintergrund, während du weiterarbeitest ([7.3 AWS Backup](../backup/#aws-backup)).
9. Zähle mit Logs Insights die Anfragen pro Status und teste das Muster des Filters mit `test-metric-filter` ([7.1 Abfragen mit Logs Insights](../logs/#abfragen-mit-logs-insights), [7.1 Metrikfilter und Alarm](../logs/#metrikfilter-und-alarm)).
10. Stelle die Tabelle mit PITR wieder her und setze ihre Tags. Der Zeitpunkt vor dem Löschen muss dafür mindestens fünf Minuten zurückliegen ([7.3 PITR für die Tabelle](../backup/#pitr-für-die-tabelle)).
11. Schalte deinen Schlüssel ab, löse mit einem Upload den Alarm aus und schalte den Schlüssel wieder ein ([7.2 Abschalten und Löschen](../kms/#abschalten-und-löschen)).
12. Lade eine neue Datei hoch und prüfe, dass der Upload wieder gelingt ([7.2 Die Dateien verschlüsseln](../kms/#die-dateien-verschlüsseln)).
13. Löse die Übung «Spurensuche im Ereignisverlauf» ([7.1 CloudTrail](../logs/#cloudtrail)).
14. Rufe den Check auf und lade seinen Bericht herunter ([Check](#check)).
15. Schreibe `plan.txt` und baue alles ab, was bis zum Projekt nicht bleiben muss. Während `tofu destroy` läuft, schreibst du deine Antworten. Nach dem Check mit `--final` gibst du ab ([Abgabe](#abgabe), [Kosten und Aufräumen](#kosten-und-aufräumen)).

:::assignment
Das Portal ist betriebsbereit und erfüllt diese Anforderungen:

1. Der Stack aus Teil 6 entsteht aus deinem Code in `tofu/`, ergänzt um das Modul `operations`. Jede Ressource im State trägt die Tags `course=coe`, `owner` und `part=7`. Die Log-Gruppen des Portals und der beiden Funktionen behalten ihre Ereignisse höchstens 30 Tage. Ein Metrikfilter zählt die Antworten des Portals mit Status 5xx. Der Alarm `coe-abc-errors` auf dieser Metrik meldet sich bei deinem Topic und ist mindestens einmal losgegangen.
2. Der Trail `coe-abc-trail` zeichnet beide Regionen auf, prüft seine Logdateien und schreibt in den Bucket `coe-abc-trail-<Konto>`, verschlüsselt mit deinem Schlüssel. Der Bucket sperrt öffentlichen Zugriff und trägt die Tags des Kurses.
3. Dein Schlüssel `alias/coe-abc` wechselt sein Material automatisch und trägt die Tags `course=coe`, `owner` und `part=7`. Der Bucket der Dateien verschlüsselt neue Dateien damit, mit einem Bucket Key. Eine Datei, die du danach über das Portal hochgeladen hast, ist mit deinem Schlüssel verschlüsselt. Ihre Prüfsumme hat die Funktion `coe-abc-files` in die Tabelle geschrieben.
4. Die Tabelle `coe-abc-events` hat PITR. Der Plan `coe-abc` sichert sie täglich in den Tresor `coe-abc`, in dem ein fertiger Wiederherstellungspunkt liegt. Die Tabelle `coe-abc-events-restored` hast du aus PITR wiederhergestellt, sie trägt die Tags `course=coe` und `owner`.
:::

Zwei Stellen findest du nicht fertig in den Kapiteln. Das Modul `service` braucht den Output `topic_arn` für das Topic, das seit Auftrag 6 dort liegt. Und die Tabelle `coe-abc-events-restored` steht nicht im State. Beim Abbau löschst du sie deshalb mit der CLI.

## Check

Der Check `part7` prüft alle vier Anforderungen. Die Kosten deines Kontos schreibt er als Hinweis ohne Bewertung in den Bericht. Er liest den State und die Tags darin, die Aufbewahrung der Log-Gruppen und die Filter der Gruppe des Portals. Jeden Filter testet er mit einer Zeile mit Status 500 und einer mit 200. Er prüft den Alarm, seine Fehler und seinen Verlauf der letzten 24 Stunden, den Schlüssel mit Rotation und Tags, den Trail mit seinem Bucket und seinen Dateien und die Verschlüsselung des Buckets der Dateien. Unter den neusten Dateien sucht er eine mit deinem Schlüssel und in der Tabelle ihren Eintrag. Dazu kommen PITR, Tresor, Plan, Auswahl und Wiederherstellungspunkt und die wiederhergestellte Tabelle. CloudTrail muss zeigen, dass Trail, Metrikfilter und Key Policy aus OpenTofu stammen.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part7
```

Rufe den Check auf, wenn du die Übungen der [Kapitel 7.2](../kms/) und 7.3 gemacht hast und der Trail seit mindestens zehn Minuten läuft. Hast du den Schlüssel eben erst wieder eingeschaltet, meldet der Trail noch eine Weile den Fehler `KMS.DisabledException`. Die Zeile zum Trail scheitert dann, rufe den Check einige Minuten später noch einmal auf. Der Check fragt einmal den Cost Explorer ab, dessen API jede Anfrage verrechnet.

## Fragen

Beantworte diese Fragen in eigenen Worten, jede in wenigen Sätzen. Die Frage mit dem Zusatz «Vertiefung» ist freiwillig:

1. Bestimme RPO und RTO des Portals für die Mitglieder, die Dateien und die Ereignisse. Stütze dich für die Ereignisse auf die Zeit, die deine Wiederherstellung gebraucht hat. Welcher Teil bestimmt das RTO des ganzen Portals?
2. Einen Bucket kannst du sofort löschen, einen Schlüssel erst nach mindestens sieben Tagen. Warum macht KMS diesen Unterschied? Was prüfst du, bevor du einen Schlüssel zum Löschen vormerkst?
3. Die Praxis Rosenweg will wissen, wer welche ihrer Dateien gelesen hat. Welche Ereignisse von CloudTrail brauchst du dafür? Was kosten sie im Monat, wenn die Praxis jeden Tag 2000 Dateien liest? In welchem Fall würden sie teuer? (Vertiefung)

## Abgabe

In deinem Abgabe-Repo liegt der Ordner `tofu/` mit deinem Code und der Datei `.terraform.lock.hcl`, ohne `.terraform/`, ohne State und ohne die Archive in `build/`. Im Ordner `part7/` liegen die beiden Berichte des Checks, deine Antworten in `answers.md` und die Ausgabe von `tofu plan` in `plan.txt`, die keine Änderungen zeigt. Die Berichte lädst du in CloudShell mit «Actions» › «Download file» herunter, ihr Pfad steht am Ende der Ausgabe des Checks. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, welche und wofür.

Den Plan schreibst du, solange der Stack noch läuft:

```bash
cd ~/coe-abc/tofu
mkdir -p ../part7
tofu plan -no-color > ../part7/plan.txt
```

Nach dem Abbau und dem zweiten Check gibst du ab:

```bash
cd ~/coe-abc
git add tofu part7
git status
git commit -m "Auftrag 7"
git tag part7
git push origin main part7
```

Prüfe vor dem Commit mit `git status`, dass weder `terraform.tfstate` noch die Ordner `.terraform/` und `build/` dabei sind. Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part7-2`. Es zählt das neueste.

## Kosten und Aufräumen

Der ganze Stack kostet wie in Teil 6 pro Stunde, solange er läuft. Dein Schlüssel kostet ab dem Anlegen anteilig pro Stunde, bis du ihn zum Löschen vormerkst. Der Trail kostet als erste Kopie der Verwaltungsereignisse nichts, PITR, Sicherung und Wiederherstellung der kleinen Tabelle zusammen kaum etwas. Erledigst du den Auftrag in einem Termin, bleibt er günstig.

Hast du den ersten Bericht heruntergeladen, baust du alles ab, was dein Konto bis zum Projekt nicht mehr braucht. Lösche zuerst die wiederhergestellte Tabelle und baue den Stack ab. Dann kopierst du die Dateien mit SSE-S3 auf sich selbst, denn was an deinem Schlüssel hängt, kann nach der Wartezeit niemand mehr lesen. Lösche danach die Wiederherstellungspunkte und den Tresor, den Bucket des Trails und den Alias. Zuletzt merkst du den Schlüssel mit sieben Tagen Wartezeit zum Löschen vor.

```bash
aws dynamodb delete-table --table-name coe-abc-events-restored
cd ~/coe-abc/tofu
tofu destroy
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3 cp s3://coe-abc-files-$ACCOUNT/uploads/ s3://coe-abc-files-$ACCOUNT/uploads/ --recursive \
  --sse AES256 --metadata-directive REPLACE
for POINT in $(aws backup list-recovery-points-by-backup-vault --backup-vault-name coe-abc \
    --query 'RecoveryPoints[].RecoveryPointArn' --output text); do
  aws backup delete-recovery-point --backup-vault-name coe-abc --recovery-point-arn $POINT
done
aws backup delete-backup-vault --backup-vault-name coe-abc
aws s3 rb s3://coe-abc-trail-$ACCOUNT --force
KEY=$(aws kms describe-key --key-id alias/coe-abc --query KeyMetadata.KeyId --output text)
aws kms delete-alias --alias-name alias/coe-abc
aws kms schedule-key-deletion --key-id $KEY --pending-window-in-days 7
python3 ~/coe/checks/coe_check.py part7 --final
```

Meldet `delete-backup-vault`, der Tresor enthalte noch Wiederherstellungspunkte, rufst du den Befehl nach einigen Sekunden noch einmal auf. AWS Backup löscht die Punkte im Hintergrund, im Test stand einer noch kurz auf `DELETING`.

Der Check mit `--final` prüft, dass der State leer ist und in beiden Regionen nichts mehr pro Stunde kostet. Dein Schlüssel muss auf das Löschen warten. Keine Datei unter `uploads/` darf ihn noch brauchen. Tresor, Trail und die wiederhergestellte Tabelle müssen weg sein. Was bleibt, nennt er mit seiner Grösse. Der Bericht heisst `part7-final-…`.

Code, Repository, die Buckets für den State und die Dateien und die zwei neusten Snapshots bleiben für das Projekt. Lösche ältere Snapshots wie in [Kapitel 5.4](../../iac/rebuild/). Die Kopie mit `--metadata-directive REPLACE` gelingt auch bei Dateien, die schon SSE-S3 nutzen. Von den Dateien aus Teil 7 bleiben die älteren Versionen mit deinem Schlüssel verschlüsselt, bis die Lifecycle-Regel aus [Kapitel 3.1](../../storage/s3/) sie nach 30 Tagen löscht. Lesen kann sie nach der Wartezeit niemand mehr. Im Test dauerte die Kopie von vier Dateien zwei Sekunden. Danach zeigte `aws s3api head-object` bei jeder `AES256`, Grösse und Inhaltstyp waren gleich wie vorher. Neue Dateien verschlüsselt der Bucket nach `tofu destroy` wieder mit SSE-S3, denn OpenTofu setzt seine Verschlüsselung beim Abbau auf den Standard zurück.
