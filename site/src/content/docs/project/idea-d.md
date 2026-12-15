---
title: Notfallwiederherstellung über zwei Regionen (Idee D)
description: Das Portal läuft in us-east-1 und kopiert seine Daten und sein Image laufend nach us-west-2. Fällt us-east-1 aus, baust du es dort aus deinem Code auf und misst RTO und RPO.
sidebar:
  label: Idee D
  order: 6
---

:::message[Beat Kläy]
«Das Portal läuft in einer einzigen Region von AWS. Fällt sie aus, stehen unsere Mitglieder ohne Portal da. Niemand kann sagen, für wie lange. Der Vorstand will deshalb einen Plan, der getestet ist. Nach einem Ausfall soll das Portal innert einer Stunde in einer anderen Region laufen. Verlieren dürfen wir höchstens die Daten der letzten halben Stunde. Im Alltag darf die zweite Region aber fast nichts kosten.»
:::

Idee D bereitet das Portal aus Teil 7 auf den Ausfall einer ganzen Region vor. Der Betrieb bleibt in us-east-1. In us-west-2 liegen laufend Kopien der Dateien, der Ereignisse, der Datenbank und des Images. Fällt us-east-1 aus, baust du das Portal in us-west-2 aus deinem Code auf. Dabei misst du, wie lange das dauert und wie viele Daten verloren gehen.

Dieses Muster ist eine schlanke Form von Pilot Light. In der zweiten Region brennt nur die Zündflamme, also die Kopien der Daten. Was pro Stunde kostet, wie Load Balancer, Tasks und Datenbank, entsteht dort erst im Notfall. AWS beschreibt Pilot Light und drei weitere Muster unter [Disaster recovery options in the cloud](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html). Dort läuft bei Pilot Light auch die Datenbank schon in der zweiten Region, etwa als Lesereplik. Eine Lesereplik in us-west-2 lässt das Learner Lab nicht zu, deshalb stellt Idee D die Datenbank im Notfall aus den kopierten Backups wieder her.

## Ziel

Am Ende zeigst du dem Vorstand drei Dinge. Das Portal läuft in us-east-1 und seine Daten kommen laufend in us-west-2 an. Ein Runbook führt Schritt für Schritt vom erklärten Ausfall zum Portal in us-west-2. Und ein Ausfalltest belegt mit gemessenen Zeiten, dass RTO und RPO die Vorgaben des Vorstands einhalten.

## Anwendung

Du verwendest das Portal aus den Teilen 2 bis 7 mit dem Image `coe-abc-portal` aus Teil 6. Es liest seine Einstellungen wie bisher aus den Variablen `PORTAL_DB_HOST`, `PORTAL_DB_SECRET`, `PORTAL_BUCKET`, `PORTAL_EVENTS_TABLE` und `PORTAL_LANG`. In us-west-2 zeigen sie auf die Kopien. Seine Region findet das Portal selbst. Am Fuss jeder Seite steht die Zone der Task, die geantwortet hat, etwa `us-west-2a`. So sieht man im Screencast, welche Region antwortet.

Den Code von Auftrag 7 nimmst du als Ausgangspunkt. Den eigenen Schlüssel, den Trail und den Tresor aus Teil 7 brauchst du für Idee D nicht. Das Aufräumen von Teil 7 hat Tresor und Trail-Bucket gelöscht, der Schlüssel wartet auf seine Löschung. Lösche deshalb im Modul `operations` die Dateien `keys.tf`, `audit.tf` und `backup.tf` und in seiner Datei `outputs.tf` die Outputs `key_arn` und `trail`. Sonst sucht `tofu plan` die gelöschten Ressourcen und scheitert. `logs.tf` mit dem Alarm auf Fehler bleibt. In `default_tags` setzt du `part` auf `project`, wie es Kriterium 1 verlangt. Die Funktionen aus Teil 6 darfst du behalten. Dann gehört in deine README, ob sie im Notfall mit dem Portal zurückkommen müssen oder warten können.

## Zielarchitektur

![Links liegt us-east-1 mit dem Betrieb, der in jeder Sitzung läuft. Das Portal läuft mit zwei Tasks auf Fargate hinter dem Load Balancer coe-abc-alb. Es hält seine Daten in der Datenbank coe-abc-db mit sieben Tagen Backups, in der Tabelle coe-abc-events mit PITR und im Bucket coe-abc-files-<Konto> mit Versionierung. Sein Image liegt im Repository coe-abc-portal. Rechts liegt us-west-2. Dorthin gehen laufend Kopien. RDS kopiert die Backups der Datenbank mit ihren Transaktionslogs und hält den neusten Zeitpunkt einen Tag lang bereit. Die Tabelle ist eine globale Tabelle, ihre Replik in us-west-2 nimmt jede Änderung auf und schreibt ihre eigenen zurück. S3 repliziert jede neue Datei in den Bucket coe-abc-files-west-<Konto>, ECR jedes neue Image in das Repository coe-abc-portal in us-west-2. Oben rechts liegen gestrichelt Portal und Datenbank des Standby. Sie entstehen nur im Notfall mit tofu apply aus den Kopien. Unten stehen die beiden Wurzelmodule. Das Wurzelmodul primary legt seinen State in den Bucket coe-abc-tfstate-<Konto> in us-east-1, das Wurzelmodul standby in den Bucket coe-abc-tfstate-west-<Konto> in us-west-2. Achte darauf, dass der Standby nichts aus us-east-1 braucht, auch seinen State nicht.](../../../assets/figures/de/project-d-architecture.svg)

Der Code besteht aus zwei Wurzelmodulen. Das erste baut den Betrieb in us-east-1 und richtet mit einem zweiten Provider für us-west-2 die Kopien ein. Das zweite baut das Portal in us-west-2 und läuft nur im Notfall oder im Test. Es braucht nichts aus us-east-1, auch seinen State nicht. Deshalb liegt sein State in einem Bucket in us-west-2.

```hcl
# Ein zweiter Provider für die Region der Kopien
provider "aws" {
  alias  = "west"
  region = "us-west-2"

  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "project"
    }
  }
}
```

Eine Ressource in us-west-2 bekommt den Provider mit `provider = aws.west`. Ein Modul bekommt ihn mit `providers = { aws = aws.west }`.

## Kern in zwei Terminen

Der Kern von Idee D ist die ganze Idee ohne ihre Erweiterungen. Er beginnt mit deinem Code von Auftrag 7 ohne Schlüssel, Trail und Tresor, wie es unter [Anwendung](#anwendung) steht. Daraus werden die beiden Wurzelmodule für us-east-1 und us-west-2.

Dein Projekt ist fertig, wenn es diese Abnahmekriterien erfüllt:

1. Das Portal läuft in us-east-1 wie in Auftrag 7 hinter dem Load Balancer, mit der Datenbank, dem Bucket der Dateien und der Tabelle der Ereignisse. Alles entsteht aus deinem Code, jede Ressource trägt `part=project`.
2. Jede neue Datei kommt nach höchstens 15 Minuten im Bucket `coe-abc-files-west-<Konto>` in us-west-2 an. Der Bucket hat eine Versionierung.
3. Die Tabelle `coe-abc-events` ist eine globale Tabelle mit einer aktiven Replik in us-west-2.
4. Die Datenbank lässt sich in us-west-2 wiederherstellen. Ihr neuster Zeitpunkt dort ist höchstens 30 Minuten alt.
5. Das Image, mit dem das Portal in us-east-1 läuft, liegt auch im Repository `coe-abc-portal` in us-west-2.
6. Ein zweites Wurzelmodul baut das Portal in us-west-2 aus den Kopien auf. Sein State liegt in einem Bucket in us-west-2.
7. Das Runbook in deiner README führt vom erklärten Ausfall bis zum Portal in us-west-2, dessen `/status` mit `ok` antwortet. Im Ausfalltest misst du RTO und RPO. Das RTO ist höchstens 60 Minuten, das RPO höchstens 30 Minuten.

Die Kriterien 2 bis 6 prüft der Check mit `--idea d`. Kriterium 7 ist dein Test, der [Ausfalltest](#der-ausfalltest) mit zwei Grenzen, dem RTO und dem RPO. Runbook und Messwerte gehören in deine README. Im zweiten Termin löst du zudem den Alarm aus und zeigst seine Mail im Screencast.

Am Ende des ersten Termins steht der Betrieb in us-east-1 und die Kopien kommen in us-west-2 an. Sobald sie angekommen sind, erfüllt der Check mit `--idea d` alle Zeilen ausser der zum State in us-west-2. Diesen State legt erst das erste `tofu apply` des zweiten Wurzelmoduls an, also der Ausfalltest. Der zweite Termin hat bei Idee D die längsten Wartezeiten. Starte `tofu apply` deshalb gleich zu Beginn.

## Pflichtblöcke

| Block | Bei Idee D |
|---|---|
| 1 Alles in OpenTofu | Zwei Wurzelmodule, eines für den Betrieb in us-east-1 und eines für das Portal in us-west-2. Die Buckets und das Repository in us-west-2 legst du mit der CLI an. |
| 2 Zugriff | Wie in Auftrag 7, in beiden Regionen. Die Datenbank liegt in privaten Subnetzen, ihr Passwort verwaltet Secrets Manager in der Region, in der sie läuft. |
| 3 Datenspeicher mit Backup | Backups der Datenbank mit ihrer Kopie in us-west-2, PITR auf der Tabelle und ihrer Replik, die Versionierung in beiden Buckets der Dateien. |
| 4 Alarm und Logs | Ein Alarm auf die Antworten 5xx des Load Balancers meldet sich in beiden Regionen bei einem Topic. Die Logs der Tasks liegen in jeder Region in einer Log-Gruppe mit Aufbewahrung. |
| 5 Test | Der Ausfalltest unten mit gemessenem RTO und RPO. |
| 6 Kosten | Die Schätzung nennt den Betrieb in us-east-1 und die Kopien in us-west-2 pro Monat. Daneben stehen die gemessenen Kosten im Lab, auch die des Tests. |
| 7 Dokumentation und Screencast | Die README enthält das Runbook und die Messwerte des Tests. Der Screencast zeigt das Ergebnis des Ausfalltests und die Mail des Alarms. |

## Die Kopien

Jeder Datenspeicher kopiert sich auf seine eigene Art und mit seiner eigenen Verzögerung. Davon hängt dein RPO ab.

| Daten | Kopie nach us-west-2 | Was du dafür brauchst |
|---|---|---|
| Dateien in S3 | Die Replikation von S3 kopiert jede neue Version | Versionierung in beiden Buckets, eine Regel mit `aws_s3_bucket_replication_configuration` und `LabRole` als Rolle |
| Ereignisse in DynamoDB | Die globale Tabelle schreibt jede Änderung auch in die Replik und umgekehrt | einen Block `replica` in der Tabelle und den Stream mit `NEW_AND_OLD_IMAGES` |
| Datenbank in RDS | RDS kopiert die automatischen Backups mit den Transaktionslogs | `aws_db_instance_automated_backups_replication` mit dem Schlüssel `alias/aws/rds` aus us-west-2 |
| Image in ECR | Die Replikation von ECR kopiert jedes neue Image | eine Regel mit `aws_ecr_replication_configuration` |

Statt der Backups der Datenbank kannst du auch Snapshots nach us-west-2 kopieren. Damit das RPO unter 30 Minuten bleibt, brauchst du dann etwa alle 20 Minuten einen neuen Snapshot, zum Beispiel von einer Funktion, die EventBridge Scheduler startet. Statt der Replikation von ECR kannst du das Image bei jeder Version in beide Regionen hochladen. Beide Varianten sind erlaubt, begründe deine Wahl in der README.

S3 und ECR kopieren nur, was nach dem Einrichten der Regel neu dazukommt. Ältere Dateien und das Image aus Teil 6 kopierst du einmal mit der CLI.

## Der Ausfalltest

Eine Region von AWS kannst du nicht abschalten. Den Ausfall erklärst du deshalb selbst. Ab diesem Moment verwendest du nichts mehr aus us-east-1.

Den Ausfall des ganzen Portals meldet nur ein Alarm auf die Antworten 5xx des Load Balancers. Ohne Tasks gibt es keine kranken Ziele. Gestoppte Tasks schreiben auch keine Logs. Der Alarm zählt `HTTPCode_ELB_5XX_Count` mit der Dimension `LoadBalancer` pro Minute als Summe, schlägt ab einer Antwort an und wertet fehlende Daten als OK. Im Test vom 14. Dezember 2026 meldete er sich 2,4 bis 3,1 Minuten nach dem Ausfall, auch bei einem Ausfall von 37 Sekunden. Rund 9 Minuten nach dem Ende des Ausfalls stand er wieder auf OK. Dafür müssen während des Ausfalls Anfragen ankommen, etwa die Marken unten oder ein Neuladen im Browser. Gleich nach dem Aufbau meldet er sich einmal, denn bis der erste Task gesund ist, antwortet der Load Balancer mit 503.

1. Schreibe einige Minuten lang jede Minute eine Marke ins Portal in us-east-1. Eine Marke besteht aus einer Mitteilung und einer kleinen Datei. Die Mitteilung landet in der Datenbank und als Ereignis in der Tabelle. Notiere die Zeit jeder Marke.
2. Erkläre den Ausfall. Halte die Marken an und notiere die Zeit. Ab hier läuft die Uhr für das RTO.
3. Folge deinem Runbook. Suche die kopierten Backups der Datenbank in us-west-2 und baue das Portal dort mit deinem zweiten Wurzelmodul auf.
4. Sobald `/status` in us-west-2 mit `ok` antwortet, hältst du die Uhr an. Die Zeit seit dem Ausfall ist dein RTO.
5. Suche im Portal in us-west-2 die neuste Marke in jedem Datenspeicher. Der Abstand zur letzten Marke vor dem Ausfall ist das RPO dieses Datenspeichers. Das RPO des Portals ist das grösste der drei.

Die kopierten Backups findest du so:

```bash
aws rds describe-db-instance-automated-backups --region us-west-2 \
  --db-instance-identifier coe-abc-db \
  --query 'DBInstanceAutomatedBackups[].[Status,RestoreWindow.LatestTime,DBInstanceAutomatedBackupsArn]' \
  --output table
```

`RestoreWindow.LatestTime` ist der neuste Zeitpunkt, den du in us-west-2 wiederherstellen kannst. Die ARN gibst du deinem zweiten Wurzelmodul, etwa als Variable für den Block `restore_to_point_in_time` der Datenbank.

Im Test vom 11. Dezember 2026 antwortete das Portal in us-west-2 gut 13 Minuten nach dem erklärten Ausfall mit `ok`. Den grössten Teil davon brauchte die Datenbank. RDS stellte sie wieder her, sicherte sie und übergab danach das Passwort an Secrets Manager. Tabelle und Bucket hatten die letzte Marke vor dem Ausfall, die Datenbank nur die Marke von 13 Minuten davor. In us-east-1 entsteht alle fünf Minuten ein neuer wiederherstellbarer Zeitpunkt. RDS kopierte jeden erst rund elf Minuten später nach us-west-2. Die Kopie lag deshalb 12 bis 17 Minuten hinter der Uhr. Das Ziel von 30 Minuten für das RPO lässt dafür genug Reserve.

## Erweiterungen

Für eine Note über 5,0 baust du eine dieser Erweiterungen. Alle drei brauchen einen dritten Termin, denn der Ausfalltest füllt schon den zweiten:

- Pilot Light mit vorbereiteter Infrastruktur. Netz, Load Balancer und der Dienst ohne Tasks laufen dauernd in us-west-2. Im Notfall stellst du nur noch die Datenbank wieder her und startest die Tasks. Du misst, um wie viel das RTO gegenüber der schlanken Variante sinkt. Den Gewinn stellst du den zusätzlichen Kosten pro Tag gegenüber, vor allem denen des Load Balancers.
- AWS Backup mit Kopien nach us-west-2. Ein Plan sichert Datenbank und Tabelle und kopiert jeden Wiederherstellungspunkt in einen Tresor in us-west-2. Du stellst die Datenbank im Test aus einer solchen Kopie wieder her.
- Failback mit gemessenen Zeiten. Nach dem Test holst du den Betrieb mit allen Daten aus us-west-2 nach us-east-1 zurück, auch mit den Marken, die erst in us-west-2 entstanden sind. Du misst, wie lange das dauert und ob Daten verloren gehen.

## Hinweise zum Learner Lab

- Das Lab erlaubt us-east-1 und us-west-2. Andere Regionen kannst du nicht verwenden.
- Domains kannst du im Lab nicht registrieren, ein Failover mit Route 53 fällt deshalb weg. Nach dem Failover hat das Portal eine neue Adresse, den Namen des Load Balancers in us-west-2. In deinem Runbook steht, wie die Mitglieder davon erfahren.
- Buckets und Repositories legst du in beiden Regionen mit der CLI an. Ein Bucket in us-west-2 braucht bei `create-bucket` die Option `--create-bucket-configuration LocationConstraint=us-west-2`.
- RDS kann bei PostgreSQL das Passwort nicht schon beim Wiederherstellen an Secrets Manager übergeben. Mit `manage_master_user_password = true` stellt der Provider die Datenbank zuerst wieder her und ändert sie danach. Das kostet einige Minuten mehr.
- Der Aufbau in us-east-1 dauerte in den Tests gut 17 Minuten. Die Datenbank aus dem Snapshot brauchte knapp 10 bis gut 11,5 Minuten, danach dauerte es 5 bis 7 Minuten, bis ihre Backups in us-west-2 wiederherstellbar waren.
- Eine wiederhergestellte Datenbank übernimmt die Aufbewahrung der Kopien, also einen Tag. `tofu plan` zeigt deshalb nach dem Wechsel eine Änderung an `backup_retention_period`. Ein zweites `tofu apply` setzt die Aufbewahrung aus deinem Code, im Test dauerte das anderthalb Minuten.
- Beendest du die Replikation der Backups, bleiben die Kopien in us-west-2 bis zum Ende ihrer Aufbewahrung wiederherstellbar.
- AWS Backup arbeitet wie in Teil 7 mit `LabRole`, auch für Kopien in die andere Region und für Wiederherstellungen. Im Test brauchten Sicherung und Kopie der Datenbank zusammen 7 bis 8 Minuten, die Wiederherstellung mit `aws backup start-restore-job` knapp 9 Minuten.
- Die Werte für `start-restore-job` liefert `aws backup get-recovery-point-restore-metadata`. Bei einem kopierten Wiederherstellungspunkt nennen sie die Zone, die Subnetzgruppe und die Security Group der Region, in der die Sicherung entstand. Stellst du in der anderen Region wieder her, ersetzt du diese drei Werte. `VpcSecurityGroupIds` ist dabei eine Liste in einem String, etwa `"[\"sg-0123abcd\"]"`.
- Eine Datenbank aus `start-restore-job` hat weder Tags noch ein Geheimnis in Secrets Manager. `tofu import` bricht deshalb mit `Invalid index` ab, wenn ein Output `master_user_secret[0]` liest, wie es das Modul `data` aus Teil 5 tut. Übergib das Passwort vor dem Import mit `aws rds modify-db-instance --manage-master-user-password --apply-immediately` an Secrets Manager und warte, bis das Geheimnis aktiv ist. Im Test dauerte das gut eine Minute.
- Nach dem Import fehlt im State der Name des letzten Snapshots. Das nächste `tofu apply` setzt die Tags und trägt den Namen ein, den das Modul `data` aus Teil 5 mit `terraform_data` bildet. Rufe `tofu destroy` deshalb erst danach auf. Hält dein Code den Namen mit `ignore_changes` fest, bleibt er leer. `tofu destroy` bricht dann mit `final_snapshot_identifier is required when skip_final_snapshot is false` ab.
- Eine Lesereplik der Datenbank in us-west-2 verweigert das Lab. Auch in us-east-1 legt RDS keine Lesereplik einer PostgreSQL-Datenbank an, deren Passwort Secrets Manager verwaltet.

## Kosten pro Sitzung

Der Betrieb in us-east-1 kostet wie in Teil 7 pro Stunde. Die Kopien kosten bei den kleinen Datenmengen des Portals wenig, vor allem für die Übertragung der Backups zwischen den Regionen. Für den Ausfalltest läuft das Portal etwa eine Stunde zusätzlich in us-west-2 und kostet dort ebenfalls pro Stunde. Beende jede Sitzung mit `tofu destroy`, zuerst in us-west-2 und dann in us-east-1.
