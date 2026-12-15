---
title: Daten des Portals (Auftrag 3)
description: Auftrag 3 schliesst Teil 3 ab. Das Portal legt seine Dateien in S3, seine Daten in PostgreSQL auf RDS mit dem Passwort aus Secrets Manager und seine Ereignisse in DynamoDB ab.
sidebar:
  label: Auftrag 3
  order: 5
---

:::message[Simone Wyss]
«Der Vorstand will wissen, ob das Portal die Daten unserer Mitglieder sicher aufbewahrt. Zeig ihm, wo welche Daten liegen, wer an sie herankommt und wie wir sie zurückholen, wenn etwas schiefgeht.»
:::

Auftrag 3 schliesst Teil 3 ab. Du baust die Übungen der [Kapitel 3.1](../s3/) bis 3.4 zu einem Ganzen zusammen. Den Auftrag löst du allein. Über Fehler und Lösungswege darfst du mit anderen sprechen.

## Weg durch den Kern

In der Sitzung gehst du diese Schritte der Reihe nach durch. Was zur Vertiefung gehört, lässt du dabei aus.

1. Lies, was RDS dir abnimmt und was das Learner Lab für Datenbanken erlaubt ([3.2 Eine verwaltete Datenbank](../rds/#eine-verwaltete-datenbank), [3.2 Im Learner Lab](../rds/#im-learner-lab)).
2. Lege zuerst die Subnetzgruppe und die Datenbank an, denn RDS braucht dafür am längsten. Damit beginnt die Übung «Datenbank anlegen» ([3.2 Die Subnetzgruppe](../rds/#die-subnetzgruppe), [3.2 Die Datenbank anlegen](../rds/#die-datenbank-anlegen)).
3. Während `aws rds wait` auf die Datenbank wartet, legst du in einem zweiten Terminal den Bucket mit seinen Tags an. Schalte seine Versionierung ein, prüfe Block Public Access und setze Bucket Policy und Lifecycle-Regel ([3.1 Buckets und Objekte](../s3/#buckets-und-objekte), [3.1 Versionierung](../s3/#versionierung), [3.1 Öffentlicher Zugriff](../s3/#öffentlicher-zugriff), [3.1 Lifecycle-Regeln](../s3/#lifecycle-regeln)).
4. Lies, welche Speicherklasse zu welchen Daten passt und wie eine Presigned URL eine Datei freigibt ([3.1 Speicherklassen](../s3/#speicherklassen), [3.1 Presigned URLs](../s3/#presigned-urls)).
5. Starte das Portal neu, trage den Bucket ein und löse die Übung «Portal mit S3» ([3.1 Das Portal speichert in S3](../s3/#das-portal-speichert-in-s3)).
6. Lies, wie Backups und Multi-AZ die Datenbank schützen und wie du sie trotz privater Adresse erreichst ([3.2 Backups und Snapshots](../rds/#backups-und-snapshots), [3.2 Multi-AZ](../rds/#multi-az), [3.2 Der Weg zur Datenbank](../rds/#der-weg-zur-datenbank)).
7. Sobald die Datenbank läuft, liest du Status, Endpunkt, öffentliche Erreichbarkeit und Aufbewahrung der Backups und schliesst die Übung «Datenbank anlegen» ab ([3.2 Die Datenbank anlegen](../rds/#die-datenbank-anlegen)).
8. Lies, wie RDS das Passwort in Secrets Manager ablegt, wer es lesen darf und was eine Rotation bewirkt ([3.3 Das Passwort von RDS](../secrets/#das-passwort-von-rds), [3.3 Rechte zum Lesen](../secrets/#rechte-zum-lesen), [3.3 Rotation](../secrets/#rotation), [3.3 Geheimnisse ausserhalb des Codes](../secrets/#geheimnisse-ausserhalb-des-codes)).
9. Trage Endpunkt und Geheimnis im Portal ein und löse die Übung «Portal mit Datenbank» ([3.3 Das Portal mit RDS](../secrets/#das-portal-mit-rds)).
10. Lies, wie DynamoDB Elemente nach ihren Schlüsseln ablegt und abrechnet ([3.4 Tabellen und Elemente](../dynamodb/#tabellen-und-elemente), [3.4 Schlüssel](../dynamodb/#schlüssel), [3.4 Kapazität und Kosten](../dynamodb/#kapazität-und-kosten)).
11. Lege die Tabelle an, trage sie im Portal ein und löse die Übung «Ereignisse des Portals» ([3.4 Die Tabelle des Portals](../dynamodb/#die-tabelle-des-portals)).
12. Lies, wann RDS und wann DynamoDB passt ([3.4 RDS oder DynamoDB](../dynamodb/#rds-oder-dynamodb)).
13. Starte den Check `part3` ([Check](#check)).
14. Beantworte die Fragen 1 und 2 und gib den Auftrag ab ([Fragen](#fragen), [Abgabe](#abgabe)).
15. Lösche nach der Abgabe die Datenbank mit einem letzten Snapshot und beende die Instanz. Bucket, Tabelle, Subnetzgruppe und VPC bleiben für Teil 4 stehen ([Kosten und Aufräumen](#kosten-und-aufräumen)).

![Das Portal in der Mitte läuft auf EC2 und liest seine Einstellungen aus /etc/portal.env. Oben rufen die Mitglieder es im Browser über HTTP auf. Links holt es mit PORTAL_DB_SECRET das Passwort aus Secrets Manager und verbindet sich mit PORTAL_DB_HOST mit der Datenbank auf RDS, die Mitglieder und Mitteilungen enthält. Rechts legt es mit PORTAL_BUCKET Dateien unter uploads/ in S3 ab und schreibt mit PORTAL_EVENTS_TABLE Ereignisse in DynamoDB. Gestrichelt holt der Browser eine Datei mit einer Presigned URL direkt aus S3. Achte darauf, dass in den Einstellungen nur Namen und Adressen stehen, das Passwort bleibt in Secrets Manager.](../../../assets/figures/de/p3c5-portal-data.svg)

:::assignment
Das Portal legt seine Daten in Diensten von AWS ab und erfüllt diese Anforderungen:

1. Der Bucket `coe-abc-files-` mit deiner Konto-ID trägt die Tags `course`, `owner` und `part`. Seine Versionierung ist eingeschaltet, ebenso Block Public Access mit allen vier Schaltern. Eine Lifecycle-Regel löscht frühere Versionen. Unter `uploads/` liegt mindestens eine Datei, die du im Portal hochgeladen hast.
2. Die Datenbank `coe-abc-db` mit PostgreSQL liegt in einer Subnetzgruppe aus privaten Subnetzen, ist nicht öffentlich zugänglich und nur aus der Gruppe `web` erreichbar. Ihre automatischen Backups bleiben mindestens sieben Tage, ihr Passwort verwaltet RDS in Secrets Manager. Sie trägt die Tags.
3. Die Tabelle `coe-abc-events` hat den Partitionsschlüssel `day` und den Sortierschlüssel `at`, rechnet pro Anfrage ab, trägt die Tags und enthält Ereignisse des Portals.
4. Das Portal läuft auf einer Instanz mit deinen Tags und nutzt PostgreSQL mit geprüftem Zertifikat, S3 und DynamoDB. `/status` meldet `ok`.
:::

## Check

Der Check `part3` prüft alle vier Anforderungen. Er liest den Bucket, die Datenbank mit ihrer Subnetzgruppe und ihren Security Groups, die Tabelle und die Antwort des Portals unter `/status`.

```bash
cd ~/coe && git pull
python3 ~/coe/checks/coe_check.py part3
```

Jede Zeile mit `[x]` ist erfüllt, eine Zeile mit `[ ]` nennt darunter, was fehlt. Unter «Kosten» listet der Bericht die laufende Datenbank und die Instanz. Den Check darfst du beliebig oft wiederholen, abgegeben wird ein Bericht, in dem alle Zeilen erfüllt sind.

## Fragen

Beantworte diese Fragen in eigenen Worten, jede in wenigen Sätzen. Die Frage mit dem Zusatz «Vertiefung» ist freiwillig:

1. Ein Kollege möchte die Datenbank öffentlich zugänglich machen, damit er sie vom Laptop aus mit einem Client bearbeiten kann. Was spricht dagegen? Wie kommt er stattdessen an die Datenbank?
2. Das Veloatelier will seinen Lagerbestand mit Artikeln, Lieferanten und Bestellungen verwalten. Die Gemeinde will zählen, wie oft jede Seite ihrer Website pro Tag aufgerufen wird. Welche Datenbank empfiehlst du jeweils, RDS oder DynamoDB? Begründe beide Entscheide.
3. Ersetzt die Versionierung des Buckets ein Backup? Nenne einen Fall, gegen den sie schützt. Gegen welchen Fall schützt sie nicht? (Vertiefung)

## Abgabe

In deinem Abgabe-Repo legst du den Ordner `part3/` an. Darin liegen der Bericht des Checks und deine Antworten in `answers.md`. Den Bericht lädst du in CloudShell mit «Actions» › «Download file» herunter, sein Pfad steht am Ende der Ausgabe des Checks. Haben dir KI-Werkzeuge geholfen, nennst du am Ende von `answers.md`, wofür. Dann setzt du das Tag `part3` und lädst es hoch:

```bash
git add part3
git commit -m "Auftrag 3"
git tag part3
git push origin main part3
```

Verbesserst du den Auftrag vor der Frist deiner Lehrperson, setzt du ein weiteres Tag `part3-2`. Es zählt das neueste.

## Kosten und Aufräumen

Der Auftrag bleibt günstig, wenn du ihn in einem Termin erledigst und danach wie unten beschrieben aufräumst. Die Datenbank kostet pro Stunde, ebenso Instanz und öffentliche Adresse. Ihr Speicher von 20 GB kostet pro Monat, auch wenn die Datenbank gestoppt ist. Lässt du sie laufen, kostet sie rund um die Uhr weiter.

Nach der Abgabe löschst du die Datenbank mit einem letzten Snapshot, aus dem du sie in Teil 4 wiederherstellst. Mit der Datenbank löscht RDS auch ihr Geheimnis. Die Instanz beendest du wie nach Auftrag 2. Bucket, Tabelle, Subnetzgruppe und VPC bleiben für Teil 4 stehen.

```bash
aws rds delete-db-instance --db-instance-identifier coe-abc-db --final-db-snapshot-identifier coe-abc-db-final
aws ec2 terminate-instances --instance-ids i-0123456789abcdef0
python3 ~/coe/tools/cleanup.py
```

Das Aufräumskript startest du diesmal ohne `--delete`, nur um nachzusehen, was noch pro Stunde kostet. Mit `--delete` würde es auch den Bucket mit dem Tag `course=coe` löschen, den du in Teil 4 wieder brauchst.
