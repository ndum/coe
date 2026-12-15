---
title: Verschlüsselung mit KMS
description: Die Arten von Schlüsseln in AWS, Verschlüsselung mit Datenschlüsseln, ein eigener Schlüssel mit Alias, Rotation und Key Policy, SSE-KMS mit Bucket Key für die Dateien und den Trail, RDS und DynamoDB, Abschalten, Löschen und Kosten.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«Die Praxis Rosenweg legt Verträge und Protokolle auf das Portal, ihre Patientendaten bleiben bei ihr. Sie fragt, wer diese Dateien lesen kann. Verschlüsselt seien sie, hast du gesagt. Aber mit wessen Schlüssel? Und kann man den Zugriff im Notfall auf einen Schlag sperren?»
:::

:::goals
Nach diesem Kapitel kannst du:

- Die Arten von Schlüsseln in AWS unterscheiden
- Erklären, wie KMS mit Datenschlüsseln verschlüsselt
- Einen eigenen Schlüssel mit Alias und Rotation anlegen und seine Key Policy als Code führen
- Neue Dateien im Bucket und die Logs des Trails mit dem eigenen Schlüssel verschlüsseln
- Erklären, warum RDS nur beim Anlegen verschlüsselt
- Abschalten, Löschen und Kosten eines Schlüssels einschätzen
:::

:::cc
In CC hast du Passwörter mit Sealed Secrets verschlüsselt, damit sie in Git liegen dürfen, siehe [Secrets in Git](https://cc.ndum.ch/operations/security/#secrets-in-git). Den privaten Schlüssel dazu hielt der Controller im Cluster. Du hast ihn gesichert, weil ohne ihn niemand mehr ein SealedSecret öffnet. In AWS hält KMS die Schlüssel. Wer dort einen Schlüssel löscht, verliert ebenso alle Daten, die er schützt.
:::

## Schlüssel in AWS

Vieles in deinem Konto ist schon verschlüsselt. S3 verschlüsselt jedes neue Objekt mit SSE-S3, wie [Kapitel 1.5](../../basics/data-protection/) zeigt. Die Datenbank hast du in [Kapitel 3.2](../../storage/rds/) mit `--storage-encrypted` angelegt, sie nutzt den Schlüssel `aws/rds`. DynamoDB verschlüsselt jede Tabelle, Secrets Manager jedes Geheimnis. AWS kennt drei Arten von Schlüsseln:

| Art | Wer ihn verwaltet | Was du einstellen kannst | Kosten |
|---|---|---|---|
| Schlüssel im Besitz von AWS | Ein Dienst, du siehst ihn in deinem Konto nicht | Nichts | Keine |
| Von AWS verwalteter Schlüssel | Ein Dienst legt ihn bei der ersten Nutzung in deinem Konto an, mit einem Alias wie `aws/rds` | Nichts, AWS wechselt sein Material jedes Jahr | Keine Gebühr pro Monat, nur die Anfragen |
| Eigener Schlüssel | Du legst ihn an | Key Policy, Rotation, Abschalten, Löschen | Eine Gebühr pro Monat und die Anfragen |

Welche von AWS verwalteten Schlüssel es in deinem Konto schon gibt, zeigt die CLI:

```bash
aws kms list-aliases --query 'Aliases[?starts_with(AliasName, `alias/aws/`)].AliasName' --output text
```

Mit SSE-S3 kann jede Rolle, die `s3:GetObject` für einen Bucket hat, seine Dateien lesen. Mit einem eigenen Schlüssel braucht sie zusätzlich das Recht `kms:Decrypt` für diesen Schlüssel. Diese Rechte regelst du selbst. Schaltest du den Schlüssel ab, kann nach wenigen Minuten niemand mehr eine Datei lesen, die er schützt. Und jede Nutzung des Schlüssels erscheint in CloudTrail. Den Schlüssel selbst verwahrt aber AWS in KMS. Für Patientendaten genügt das nicht, wie die Übung [«Schlüssel für die Praxis»](../../basics/data-protection/#ein-entscheid-pro-mitglied) in [Kapitel 1.5](../../basics/data-protection/) zeigt.

## Datenschlüssel

Ein Schlüssel von KMS verlässt KMS nie. KMS verschlüsselt damit direkt höchstens 4 KB. Für eine Datei holt S3 deshalb bei KMS mit `GenerateDataKey` einen **Datenschlüssel**. KMS gibt ihn zweimal zurück, einmal im Klartext und einmal mit dem KMS-Schlüssel verschlüsselt. S3 verschlüsselt die Datei mit dem Klartext, vergisst ihn und legt den verschlüsselten Datenschlüssel neben die Datei. Zum Lesen schickt S3 den verschlüsselten Datenschlüssel mit `Decrypt` an KMS. KMS prüft die Rechte der lesenden Rolle und gibt den Datenschlüssel nur dann im Klartext zurück. Dieses Verfahren heisst Envelope Encryption.

Ohne weitere Einstellung fragt S3 für jede Datei bei KMS an. Mit einem **Bucket Key** holt S3 bei KMS einen Zwischenschlüssel für den Bucket und leitet daraus eine Zeit lang die Datenschlüssel vieler Dateien ab. Laut AWS sinken die Kosten der Anfragen an KMS damit deutlich.

![Links stehen das Portal und die Funktion coe-abc-files. Das Portal lädt eine Datei hoch, die Funktion liest jede neue Datei. Beide arbeiten mit LabRole. In der Mitte liegt der Bucket coe-abc-files in S3 mit der Standardverschlüsselung SSE-KMS und einem Bucket Key. Lädt das Portal mit PutObject eine Datei hoch, holt S3 bei KMS mit GenerateDataKey einen Datenschlüssel. KMS gibt ihn einmal im Klartext und einmal verschlüsselt zurück. S3 verschlüsselt den Inhalt mit dem Datenschlüssel und legt den verschlüsselten Datenschlüssel neben das Objekt. Den Klartext vergisst S3. Liest die Funktion die Datei mit GetObject, schickt S3 den verschlüsselten Datenschlüssel mit Decrypt an KMS. KMS prüft die Rechte und gibt den Datenschlüssel nur dann zurück. Rechts liegt der KMS-Schlüssel alias/coe-abc. Er verlässt KMS nie. Seine Key Policy erlaubt dem Konto und CloudTrail den Zugriff, sein Material wechselt einmal im Jahr und er kostet pro Monat. KMS löscht ihn erst nach einer Wartezeit von 7 bis 30 Tagen. Achte darauf, dass der Bucket Key viele Anfragen an KMS spart, weil S3 einen Zwischenschlüssel für viele Objekte verwendet.](../../../assets/figures/de/p7c2-keys.svg)

## Der eigene Schlüssel

Deinen Schlüssel legst du mit der CLI an, so wie in Teil 6 das Repository. Er muss jeden `tofu destroy` überstehen, denn die Dateien im Bucket bleiben über alle Sitzungen. Läge er im Stack, käme er bei jedem Abbau in die Wartezeit für das Löschen. Danach könnte niemand mehr die Dateien der früheren Sitzungen lesen.

```bash
KEY=$(aws kms create-key --description "Files and trail of coe-abc" \
  --tags TagKey=course,TagValue=coe TagKey=owner,TagValue=abc TagKey=part,TagValue=7 \
  --query KeyMetadata.KeyId --output text)
aws kms create-alias --alias-name alias/coe-abc --target-key-id $KEY
aws kms enable-key-rotation --key-id $KEY
aws kms get-key-rotation-status --key-id $KEY
```

Der **Alias** `alias/coe-abc` ist ein Name für den Schlüssel, den du in Code und Befehlen statt der ID verwendest. Mit der **Rotation** erzeugt KMS jedes Jahr neues Schlüsselmaterial. Neue Daten verschlüsselt KMS mit dem neuen Material, das alte behält es zum Entschlüsseln. Die ID des Schlüssels bleibt gleich, du musst also nichts umstellen.

Wer einen Schlüssel benutzen darf, regelt seine **Key Policy**. Sie ist die einzige Policy, die für KMS immer gilt. Ohne eine Aussage darin, die IAM einbezieht, hilft einer Rolle kein Recht in IAM. Die Policy führst du als Code in der Datei `keys.tf` des Moduls `operations`. Den Schlüssel selbst liest das Modul mit einer Data Source:

::code{file="examples/tofu/modules/operations/keys.tf"}

Die Aussage `Account` gibt dem Konto alle Rechte am Schlüssel und überlässt den Rest IAM. Im Lab haben deine Rolle `voclabs` und `LabRole` damit Zugriff. Fehlte diese Aussage, könntest nicht einmal du den Schlüssel noch verwalten. KMS lehnt deshalb jede Policy ab, die dich selbst aussperren würde, solange du diese Sicherung nicht ausdrücklich abschaltest. Die beiden Aussagen für CloudTrail erlauben dem Dienst, Datenschlüssel zu holen und den Schlüssel zu beschreiben. Die Bedingungen beschränken das auf deinen Trail und auf Trails deines Kontos. Baust du den Stack ab, setzt OpenTofu die Policy auf die Vorgabe zurück, die nur noch die Aussage für das Konto enthält.

## Die Dateien verschlüsseln

Die Ressource `aws_s3_bucket_server_side_encryption_configuration` am Ende von `keys.tf` stellt den Bucket der Dateien auf SSE-KMS mit deinem Schlüssel und einem Bucket Key um. Das gilt nur für Dateien, die danach ankommen. Bestehende Dateien behalten ihre Verschlüsselung, bis du sie neu schreibst. Lade nach `tofu apply` eine Datei über das Portal hoch und vergleiche sie mit einer älteren:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api list-objects-v2 --bucket coe-abc-files-$ACCOUNT --prefix uploads/ \
  --query 'sort_by(Contents, &LastModified)[].[LastModified,Key]' --output text | tail -3
aws s3api head-object --bucket coe-abc-files-$ACCOUNT --key uploads/protokoll.pdf \
  --query '[ServerSideEncryption,SSEKMSKeyId,BucketKeyEnabled]'
```

Die neue Datei meldet `aws:kms`, die Adresse deines Schlüssels und `true` für den Bucket Key, eine ältere `AES256` für SSE-S3. Bei ihr fehlen die beiden anderen Angaben, die CLI zeigt dort `null`. Im Test stand die Prüfsumme der neuen Datei wenige Sekunden nach dem Upload in der Tabelle.

Das Portal und die Funktion `coe-abc-files` arbeiten mit `LabRole`. Um die Prüfsumme jeder neuen Datei zu berechnen, liest die Funktion die Datei und braucht dafür das Recht `kms:Decrypt`. `LabRole` hat es über IAM, die Aussage `Account` der Key Policy lässt das zu. Auch das Herunterladen funktioniert weiter. Das Portal gibt dem Browser einen signierten Link. S3 entschlüsselt die Datei dann mit den Rechten der Rolle, die den Link signiert hat.

## Den Trail verschlüsseln

Hast du den Trail in [Kapitel 7.1](../logs/) ohne Schlüssel angelegt, stellst du ihn jetzt auf deinen Schlüssel um. Ergänze in `audit.tf` die Zeile `kms_key_id` und in `depends_on` den Eintrag `aws_kms_key_policy.main`, so wie in der Datei des Kursrepos. CloudTrail prüft beim Ändern des Trails, ob die Key Policy ihm den Schlüssel erlaubt. Darum muss OpenTofu zuerst die Policy setzen.

Danach legt CloudTrail jede Logdatei mit SSE-KMS unter deinem Schlüssel ab. Wer die Logs lesen will, braucht neben dem Recht auf den Bucket auch `kms:Decrypt` für deinen Schlüssel. Die Befehle aus der Übung «Spur im Bucket» funktionieren für dich weiter, denn S3 entschlüsselt beim Herunterladen für deine Rolle.

## Datenbank und Tabelle

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. RDS verschlüsselt eine Datenbank nur beim Anlegen. Eine bestehende Datenbank ohne Verschlüsselung lässt sich nicht nachträglich verschlüsseln. Auch ihr Schlüssel lässt sich nicht tauschen. Snapshots erben die Verschlüsselung der Datenbank. Eine Datenbank aus einem Snapshot erbt die des Snapshots. Für einen anderen Schlüssel kopierst du einen Snapshot mit `aws rds copy-db-snapshot` und der Option `--kms-key-id` und startest die Datenbank aus der Kopie. Deine Datenbank bleibt bei `aws/rds`. Ihr letzter Snapshot muss lesbar bleiben, solange du ihn für den nächsten Aufbau brauchst.

DynamoDB verschlüsselt jede Tabelle ohne Einstellung mit einem Schlüssel im Besitz von AWS. Anders als bei RDS kannst du den Schlüssel einer Tabelle jederzeit wechseln, auch auf einen eigenen. Die Tabelle des Portals enthält keine Daten, die das nötig machen.

## Abschalten und Löschen

Ein abgeschalteter Schlüssel lässt sich nicht benutzen, bis du ihn wieder einschaltest. Das ist der Notschalter, nach dem Simone Wyss fragt. Mit `aws kms disable-key` sperrst du alle Dateien unter dem Schlüssel, mit `aws kms enable-key` gibst du sie wieder frei. Beide Befehle brauchen die ID oder die Adresse des Schlüssels, der Alias genügt nicht. Neue Uploads scheitern sofort. Einen Bucket Key verwendet S3 aber eine begrenzte Zeit weiter, ohne KMS zu fragen. Im Test gelangen deshalb in den ersten drei Minuten noch einzelne Downloads, danach scheiterte jeder. Auch der Trail konnte in dieser Zeit keine Logdatei schreiben, `aws cloudtrail get-trail-status` meldete `KMS.DisabledException`. Im Ereignisverlauf standen die Aufrufe dieser Zeit trotzdem, darunter die gescheiterten Aufrufe `Decrypt` von S3 und `GenerateDataKey` von CloudTrail, alle mit `DisabledException`. Nach dem Einschalten lieferte der Trail nur einen Teil nach. Aus einem Fenster von 15 Minuten kamen bis 27 Minuten später einzelne Ereignisse der letzten sieben Minuten an, die ersten acht Minuten fehlten ganz. Für die Zeit mit abgeschaltetem Schlüssel bleibt deshalb der Ereignisverlauf die verlässliche Quelle, 90 Tage lang.

Löschen ist endgültig. Darum wartet KMS nach `aws kms schedule-key-deletion` 7 bis 30 Tage, bevor es den Schlüssel löscht, ohne Angabe 30 Tage. In dieser Zeit steht der Schlüssel auf `PendingDeletion`. Niemand kann ihn benutzen, auch nicht zum Entschlüsseln. Bemerkt jemand, dass noch Daten daran hängen, holt `aws kms cancel-key-deletion` ihn zurück, danach ist er abgeschaltet. Nach der Wartezeit sind alle Daten, die nur unter diesem Schlüssel verschlüsselt sind, für immer verloren. Auch AWS kann sie nicht mehr entschlüsseln. Am Ende von Auftrag 7 merkst du deinen Schlüssel zum Löschen vor.

::::exercise[Schlüssel abschalten]
Schalte deinen Schlüssel ab und lade eine Datei über das Portal hoch. Was zeigt das Portal? Was meldet `/status`? Schau ab einer Minute nach dem Upload jede halbe Minute nach, in welchem Zustand der Alarm `coe-abc-errors` ist, bis er wieder `OK` zeigt. Schalte den Schlüssel danach wieder ein.

```bash
KEY=$(aws kms describe-key --key-id alias/coe-abc --query KeyMetadata.KeyId --output text)
aws kms disable-key --key-id $KEY
aws cloudwatch describe-alarms --alarm-names coe-abc-errors --query 'MetricAlarms[0].StateValue'
aws kms enable-key --key-id $KEY
```

:::solution
Das Portal zeigt nach dem Upload die Fehlerseite «Internal Server Error». Im Log steht dazu `KMS.DisabledException` bei `PutObject`. `/status` meldet weiter `ok`, denn es prüft den Bucket mit `head_bucket` und verschlüsselt dabei nichts. In den Tests scheiterte schon der erste Upload wenige Sekunden nach `disable-key`. Der Alarm ging 65 bis 91 Sekunden nach dem Upload los und stand eine Minute später wieder auf `OK`, auch bei abgeschaltetem Schlüssel. Er zählt die Fehler jeder Minute. Ohne einen weiteren Upload kam kein Fehler dazu. Der erste Upload nach `enable-key` gelang sofort.
:::
::::

## Kosten

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Ein eigener Schlüssel kostet eine Gebühr pro Monat, anteilig pro Stunde. Die ersten beiden Rotationen erhöhen diese Gebühr, jede weitere kostet nichts. Anfragen rechnet KMS pro 10’000 ab. Ein Schlüssel, der auf das Löschen wartet, kostet nichts. Mit dem Bucket Key fallen die Anfragen des Portals in einer Sitzung kaum ins Gewicht.
