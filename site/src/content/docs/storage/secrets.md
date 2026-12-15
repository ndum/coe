---
title: Secrets Manager
description: Das Passwort der Datenbank, das RDS in Secrets Manager verwaltet, Lesen über die Rechte von LabRole, Rotation, Geheimnisse ausserhalb von Code und User Data und das Portal mit PostgreSQL auf RDS.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Das Passwort der Datenbank darf weder im Code noch in einer Mail stehen. Wer es braucht, soll es holen können. Und es soll regelmässig wechseln, ohne dass das Portal dabei ausfällt.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, warum Passwörter nicht in Code, User Data oder ein Repo gehören
- Ein Geheimnis mit der CLI lesen und die Rechte dafür nennen
- Die Rotation eines Passworts auslösen und ihre Folgen einschätzen
- Das Portal mit der Datenbank auf RDS verbinden
:::

## Das Passwort von RDS

Mit `--manage-master-user-password` hat RDS in [Kapitel 3.2](../rds/) ein zufälliges Passwort für den Benutzer `postgres` erzeugt und als Geheimnis in Secrets Manager abgelegt. Niemand hat es je gesehen oder abgetippt. Das Geheimnis heisst `rds!db-` mit einer Kennung, gehört RDS und enthält Benutzername und Passwort als JSON. Secrets Manager verschlüsselt es mit dem Schlüssel `aws/secretsmanager` aus KMS.

```bash
SECRET=$(aws rds describe-db-instances --db-instance-identifier coe-abc-db \
  --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
aws secretsmanager describe-secret --secret-id $SECRET \
  --query '[Name,RotationEnabled,RotationRules.AutomaticallyAfterDays]' --output text
aws secretsmanager get-secret-value --secret-id $SECRET --query SecretString --output text
```

Der letzte Befehl zeigt das Passwort im Klartext. Führe ihn nur in deiner eigenen Shell aus und kopiere seine Ausgabe nirgends hin.

## Rechte zum Lesen

Wer ein Geheimnis lesen will, braucht das Recht `secretsmanager:GetSecretValue` für dieses Geheimnis. Ist es mit einem eigenen Schlüssel aus KMS verschlüsselt, braucht er zusätzlich `kms:Decrypt` für diesen Schlüssel. Im Learner Lab darf `LabRole` die Geheimnisse des Kontos lesen, jede Instanz mit `LabInstanceProfile` kommt also an jedes Passwort in Secrets Manager. In einem eigenen Konto bekäme das Portal eine Rolle, die nur dieses eine Geheimnis lesen darf, nach dem Prinzip der [minimalen Rechte](../../basics/security/#minimale-rechte) aus [Kapitel 1.2](../../basics/security/). Jeder Zugriff landet zudem im Ereignisverlauf von CloudTrail.

## Rotation

RDS wechselt das Passwort eines verwalteten Geheimnisses von selbst, standardmässig alle sieben Tage. Danach gilt nur noch das neue Passwort. Eine Anwendung, die das Passwort einmal beim Start liest und dann behält, kann nach der Rotation keine neue Verbindung mehr öffnen. Das Portal liest das Geheimnis deshalb bei der ersten Verbindung und noch einmal, wenn eine Anmeldung scheitert. So übersteht es eine Rotation ohne Neustart. Eine Rotation löst du auch sofort aus. Im Test vom 9.12.2026 dauerte sie gut eine Minute, danach zeigte `describe-secret` unter `LastRotatedDate` die neue Zeit.

```bash
aws secretsmanager rotate-secret --secret-id $SECRET
aws secretsmanager describe-secret --secret-id $SECRET --query LastRotatedDate --output text
```

## Geheimnisse ausserhalb des Codes

Passwörter, Schlüssel und Tokens gehören nicht in Code, nicht in ein Repo und nicht in User Data. Ein Repo vergisst nichts, ein Passwort bleibt in seiner Geschichte, auch wenn du es im nächsten Commit löschst. User Data kann jede Person lesen, die in der Konsole Leserechte auf die Instanz hat. Auch jedes Programm auf der Instanz liest sie über den Metadatendienst. In `/etc/portal.env` steht deshalb nur der ARN des Geheimnisses, nicht das Passwort. Einstellungen ohne Geheimnis wie den Namen des Buckets darf die Datei enthalten.

AWS verrechnet ein Geheimnis pro Monat, anteilig nach Stunden. Für Einstellungen, die nicht geheim sind, gibt es den Parameter Store von Systems Manager, dessen Standardparameter nichts kosten.

## Das Portal mit RDS

Mit `PORTAL_DB_HOST` und `PORTAL_DB_SECRET` legt das Portal seine Daten in PostgreSQL statt in SQLite ab. Beim ersten Start legt es seine Datenbank `portal` mit den Tabellen und den vier Mitgliedern des Falls an. Es verbindet sich über TLS und prüft das Zertifikat der Datenbank mit den Zertifikaten von RDS, die das Skript der User Data in [Kapitel 2.3](../../network/ec2/) heruntergeladen hat. In der Shell von Session Manager auf der Instanz trägst du beides ein.

```bash
DB=coe-abc-db
HOST=$(aws rds describe-db-instances --db-instance-identifier $DB --query 'DBInstances[0].Endpoint.Address' --output text)
SECRET=$(aws rds describe-db-instances --db-instance-identifier $DB --query 'DBInstances[0].MasterUserSecret.SecretArn' --output text)
printf 'PORTAL_DB_HOST=%s\nPORTAL_DB_SECRET=%s\n' $HOST $SECRET | sudo tee -a /etc/portal.env
sudo systemctl restart portal
curl -s localhost/status
```

## Der Client psql

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Mit dem Client `psql` schaust du in die Datenbank. Das Passwort holt Python aus dem JSON des Geheimnisses und legt es in die Variable `PGPASSWORD`, die `psql` liest.

```bash
sudo dnf install -y postgresql18
export PGPASSWORD=$(aws secretsmanager get-secret-value --secret-id $SECRET --query SecretString --output text \
  | python3 -c 'import json, sys; print(json.load(sys.stdin)["password"])')
psql "host=$HOST dbname=portal user=postgres sslmode=verify-full sslrootcert=/opt/portal/rds-ca.pem" \
  -c 'SELECT name, sector FROM members'
```

::::exercise[Portal mit Datenbank]
Trage Endpunkt und Geheimnis in `/etc/portal.env` ein und starte das Portal neu. Was meldet `/status` für die Datenbank? Lege im Portal unter «Mitglieder» ein neues Mitglied an. Was geschieht mit den Mitteilungen, die du vor dem Umstellen im Portal geschrieben hast?

:::solution
`/status` meldet bei `database` die Art `postgresql`, `ok` und `verified` für TLS. Das neue Mitglied erscheint unter «Mitglieder» neben den vier Mitgliedern des Falls. Die früheren Mitteilungen zeigt das Portal nicht mehr. Sie bleiben in der Datei von SQLite auf dem Volume der Instanz, während das Portal in PostgreSQL mit den vier Mitgliedern und der ersten Mitteilung des Falls neu beginnt. Wer alte Daten übernehmen will, muss sie selbst übertragen.
:::
::::

::::exercise[Mitglieder in PostgreSQL (Vertiefung)]
Installiere `psql` auf der Instanz wie in «Der Client psql» und suche das Mitglied, das du in der Übung «Portal mit Datenbank» angelegt hast. In welcher Tabelle steht es?

:::solution
Das neue Mitglied steht mit Name und Branche in der Tabelle `members` der Datenbank `portal`, neben den vier Mitgliedern des Falls. `psql` prüft dabei auf der Instanz mit `sslmode=verify-full` auch den Namen im Zertifikat der Datenbank.
:::
::::

::::exercise[Rotation (Vertiefung)]
Löse eine Rotation aus und warte, bis `LastRotatedDate` die neue Zeit zeigt. Lege danach im Portal ein weiteres Mitglied an. Klappt das? Was steht in `sudo journalctl -u portal -n 20`? Was geschieht mit `psql` und dem Passwort, das noch in `PGPASSWORD` steht?

:::solution
Das neue Mitglied erscheint wie vorher. Im Protokoll steht die Zeile `login failed, reading the password again from Secrets Manager`. Die erste Anmeldung mit dem alten Passwort ist gescheitert, darauf hat das Portal das neue Passwort geholt und sich damit angemeldet. `psql` meldet dagegen `password authentication failed for user "postgres"`, denn das alte Passwort in `PGPASSWORD` gilt nicht mehr. Du liest es mit dem Befehl von oben neu aus Secrets Manager.
:::
::::
