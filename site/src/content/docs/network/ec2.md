---
title: EC2 und EBS
description: Das Mitgliederportal auf einer EC2-Instanz mit Amazon Linux 2023, Instanztypen des Learner Labs, User Data, Instanzprofil, IMDSv2, EBS-Volumes und Snapshots sowie Stoppen und Beenden.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Das Netz steht. Jetzt möchte ich das Portal darin sehen, auf einem Server, den wir jederzeit gleich wieder aufbauen können. Und sag mir, was es kostet, wenn er läuft und wenn er nur herumsteht.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine EC2-Instanz mit passendem Image und Instanztyp starten
- Mit User Data eine Anwendung beim ersten Start installieren
- Erklären, wozu das Instanzprofil und IMDSv2 dienen
- EBS-Volumes und Snapshots einsetzen und ihre Kosten abschätzen
- Stoppen und Beenden einer Instanz unterscheiden
:::

## Image und Instanztyp

Eine EC2-Instanz ist eine virtuelle Maschine. Sie startet aus einem Amazon Machine Image (AMI), das Betriebssystem und Vorgaben wie die Grösse des Startvolumes enthält. Das Portal läuft auf Amazon Linux 2023. AWS pflegt dieses System für EC2 und versorgt es bis Mitte 2029 mit Updates. Der Agent von Session Manager und die AWS CLI sind darin schon installiert.

Der Instanztyp bestimmt CPU und Arbeitsspeicher. Das Learner Lab erlaubt nur die Grössen nano, micro, small, medium und large und nur On-Demand-Instanzen. Pro Region laufen höchstens neun Instanzen mit zusammen 32 vCPUs gleichzeitig, weitere beendet das Lab sofort. Ab 20 gleichzeitig laufenden Instanzen sperrt AWS Academy das Konto und löscht alle Ressourcen darin. Das Portal braucht wenig, ein `t3.micro` mit zwei vCPUs und 1 GiB Arbeitsspeicher reicht. Er kostet, solange er läuft.

Die Typen der Familie T sind burstable. Sie dürfen dauerhaft nur einen Teil ihrer CPU nutzen, beim `t3.micro` 10 % pro vCPU. Was sie nicht nutzen, sammeln sie als Guthaben für Lastspitzen. T3 startet im Modus «unlimited». Ist das Guthaben aufgebraucht, rechnet AWS die zusätzliche Rechenzeit pro vCPU-Stunde ab. Für ein Portal mit wenigen Besuchen spielt das keine Rolle, beim Lasttest in Teil 4 schon.

## User Data

Beim ersten Start führt cloud-init das Skript aus, das du der Instanz als User Data mitgibst. Es läuft als root und darf höchstens 16 KB gross sein. Seine Ausgabe landet in `/var/log/cloud-init-output.log`. Mit User Data wird jede Instanz gleich eingerichtet, egal wie oft du sie neu startest. Das Skript des Portals installiert Python, lädt das Portal aus dem Kursrepo, liest das Tag `owner` der Instanz und startet das Portal als Dienst von systemd:

::code{file="apps/portal/deploy/user-data.sh"}

Der Dienst startet gunicorn mit dem Portal als eigener Benutzer `portal` ohne Rechte von root. Weil Ports unter 1024 sonst root vorbehalten sind, gibt ihm systemd nur das Recht, Port 80 zu öffnen:

::code{file="apps/portal/deploy/portal.service"}

:::cc
In CC hast du VMs mit dem Kontext von OpenNebula und cloud-init eingerichtet, siehe [Images, Vorlagen und Kontext](https://cc.ndum.ch/iaas/images/). User Data ist dasselbe Prinzip. EC2 übergibt das Skript über den Metadatendienst, cloud-init führt es beim ersten Start aus.
:::

## Instanzprofil und IMDSv2

Das Skript liest das Tag `owner` mit der AWS CLI. Dafür braucht die Instanz eine Identität in AWS. Diese bekommt sie über ein Instanzprofil, eine Hülle um eine IAM-Rolle. Im Learner Lab ist das `LabInstanceProfile` mit der Rolle `LabRole`. Programme auf der Instanz holen sich die kurzlebigen Schlüssel dieser Rolle beim Metadatendienst unter der Adresse 169.254.169.254. So liegt kein Schlüssel in einer Datei auf dem Server. Auch der Agent von Session Manager meldet sich mit dieser Rolle bei AWS.

Der Metadatendienst kennt zwei Versionen. IMDSv2 verlangt vor jeder Abfrage ein Token, das nur eine Anfrage mit der Methode PUT bekommt. Eine Webanwendung, die sich zu einer Anfrage an eine fremde Adresse verleiten lässt, kann deshalb die Schlüssel der Rolle nicht abgreifen. Bei Amazon Linux 2023 ist IMDSv2 die Vorgabe, das Skript oben holt sich darum zuerst ein Token.

## Das Portal starten

Im Dienst EC2 startest du die Instanz mit «Launch instances»:

1. Der Name ist `coe-abc-portal`. Unter «Add additional tags» ergänzt du `course`, `owner` und `part`, sie gelten für Instanz und Volume.
2. Als Image wählst du «Amazon Linux 2023» aus dem Quick Start, als Typ `t3.micro`.
3. Bei «Key pair» wählst du «Proceed without a key pair». Auf die Instanz kommst du mit Session Manager.
4. Unter «Network settings» wählst du mit «Edit» deine VPC, das Subnetz `public1` in us-east-1a, «Auto-assign public IP» auf «Enable» und die bestehende Gruppe `web`.
5. Unter «Advanced details» wählst du bei «IAM instance profile» `LabInstanceProfile`. «Metadata version» bleibt bei «V2 only (token required)».
6. In das Feld «User data» kopierst du das Skript von oben.

Nach dem Start braucht das Skript zwei bis drei Minuten. Die öffentliche Adresse und die Zone der Instanz liest du mit der CLI aus:

```bash
aws ec2 describe-instances --filters Name=tag:owner,Values=abc Name=instance-state-name,Values=running \
  --query 'Reservations[].Instances[].[InstanceId, PublicIpAddress, Placement.AvailabilityZone]' --output table
```

Unter `http://` und dieser Adresse erscheint das Portal. Seine Fusszeile nennt Version, Instanz, Zone und deinen Code. Für Programme gibt `/status` dasselbe als JSON aus, zusammen mit dem Zustand von Datenbank, Dateiablage und Ereignissen:

```bash
curl http://203.0.113.10/status
```

## EBS-Volumes und Snapshots

Das Startvolume der Instanz ist ein EBS-Volume, eine Festplatte im Netz der Zone. Amazon Linux 2023 bringt 8 GB vom Typ gp3 mit. Ein Volume liegt in einer Zone und hängt an einer Instanz derselben Zone. Im Learner Lab sind Volumes bis 100 GB und die Typen gp2, gp3, sc1 und standard erlaubt. gp3 kostet pro GB und Monat, ab dem Anlegen und auch dann, wenn die Instanz gestoppt ist.

Ein Snapshot sichert ein Volume in S3. Der erste Snapshot kopiert alle belegten Blöcke, jeder weitere nur die geänderten. Aus einem Snapshot entsteht ein neues Volume, auch in einer anderen Zone. Snapshots kosten ebenfalls pro GB und Monat. Einen Snapshot des Portals legst du mit der CLI an:

```bash
ID=i-0123456789abcdef0
VOL=$(aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].BlockDeviceMappings[0].Ebs.VolumeId' --output text)
aws ec2 create-snapshot --volume-id "$VOL" --description "Portal nach Teil 2" \
  --tag-specifications 'ResourceType=snapshot,Tags=[{Key=course,Value=coe},{Key=owner,Value=abc}]'
```

## Stoppen und Beenden

Eine gestoppte Instanz kostet keine Rechenzeit mehr, ihr Volume bleibt aber erhalten und wird weiter verrechnet. Die öffentliche IPv4-Adresse gibt AWS beim Stoppen zurück, nach dem nächsten Start hat die Instanz eine neue. Wer eine feste Adresse braucht, nimmt eine Elastic IP. Sie kostet wie jede öffentliche Adresse pro Stunde, auch während die Instanz gestoppt ist. Beenden mit «Terminate» löscht die Instanz und ihr Startvolume endgültig.

Das Learner Lab stoppt am Ende deiner Sitzung alle laufenden Instanzen und startet sie zu Beginn der nächsten Sitzung wieder. Eine Instanz, die du nicht mehr brauchst, beendest du deshalb. Das Portal ist mit seinen User Data in wenigen Minuten wieder da.

::::exercise[Portal]
Starte das Portal wie beschrieben und öffne es im Browser. Lies in der Fusszeile Instanz und Zone ab. Schau dir danach mit Session Manager aus [Kapitel 2.4](../session-manager/) die Datei `/var/log/cloud-init-output.log` an. Welche Schritte des Skripts erkennst du?

:::solution
Die Fusszeile nennt die ID der Instanz, die Zone us-east-1a und deinen Code. Im Log stehen die Pakete, die dnf für Python 3.14 installiert. Am Ende meldet cloud-init, dass das Skript fertig ist. Die Schritte mit curl und pip arbeiten leise und erscheinen nur bei einem Fehler. Ob das Portal läuft, zeigt `systemctl status portal`.
:::
::::

::::exercise[Snapshot (Vertiefung)]
Lege einen Snapshot des Volumes an und schreib im Portal eine Mitteilung. Stoppe die Instanz und starte sie wieder. Was ist mit der öffentlichen Adresse geschehen, was mit der Mitteilung? Was bliebe übrig, wenn du die Instanz beendest? Lösche den Snapshot danach mit `aws ec2 delete-snapshot --snapshot-id snap-…`.

:::solution
Nach dem Start hat die Instanz eine neue öffentliche Adresse, die Mitteilung ist noch da. Ohne Datenbank speichert das Portal alles in SQLite auf dem Startvolume. Das Volume übersteht das Stoppen. Nach dem Beenden wäre das Volume weg und mit ihm die Mitteilung, übrig bliebe nur der Snapshot ohne die neue Mitteilung. Darum legt das Portal seine Daten in Teil 3 in eine Datenbank und seine Dateien in S3.
:::
::::
