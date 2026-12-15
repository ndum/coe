---
title: Module und Variablen
description: Das Wurzelmodul mit den Modulen network, data und app, Variablen, Outputs und Locals, der Umzug mit moved, die Datenbank aus dem neusten Snapshot, die Startvorlage mit templatefile, tofu fmt und tofu validate und der ganze Stack mit einem Befehl.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Das Netz kommt jetzt aus dem Code. Ich will aber das ganze Portal, mit Datenbank, Load Balancer und Gruppe. Und zwar so, dass ich die Teile wiederfinde, wenn ich in einem Jahr etwas ändern muss.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Code in Module mit Variablen und Outputs aufteilen
- Ressourcen mit `moved` in ein Modul verschieben, ohne sie neu zu bauen
- Eine Datenbank aus dem neusten Snapshot starten und beim Abbau sichern
- Die Einstellungen des Portals mit `templatefile` in die Startvorlage schreiben
- Code mit `tofu fmt` und `tofu validate` prüfen
- Das ganze Portal mit einem Befehl bauen
:::

## Module

Ein Modul ist ein Ordner mit `.tf`-Dateien. Der Ordner, in dem du `tofu` aufrufst, ist das Wurzelmodul. Es ruft andere Module mit einem Block `module` auf, gibt ihnen Werte über Variablen und bekommt Werte über Outputs zurück. Was im Modul passiert, bleibt drinnen. So bleibt jede Datei überschaubar. Ausserdem lässt sich ein Modul ein zweites Mal verwenden, etwa für eine zweite Umgebung.

Der Stack des Portals bekommt drei Module. `network` baut das Netz aus [Kapitel 5.1](../opentofu/), `data` die Datenbank und die Tabelle, `app` den Load Balancer und die Gruppe. Die Grenzen folgen dem, was zusammen entsteht und zusammen geändert wird.

![Oben steht das Wurzelmodul im Ordner tofu mit dem Provider und seinen default_tags, dem Backend und den Variablen code und lang. Es ruft drei Module auf. Links baut das Modul network die VPC mit Internet Gateway, vier Subnetzen, zwei Routentabellen und den Gruppen alb, web und db. In der Mitte legt das Modul data die Subnetzgruppe und die Datenbank aus dem neusten Snapshot an, verwaltet die Tabelle coe-abc-events und liest den Bucket coe-abc-files. Rechts baut das Modul app Load Balancer, Zielgruppe, Listener, Startvorlage, Auto Scaling Group und Richtlinie. Unten verbinden Pfeile die Module. Das Modul network gibt die privaten Subnetze und die Gruppe db an data, die VPC, die öffentlichen Subnetze und die Gruppen alb und web an app. Das Modul data gibt Datenbank, Geheimnis, Bucket und Tabelle an app. Achte darauf, dass die Outputs eines Moduls zu Variablen des nächsten werden.](../../../assets/figures/de/p5c3-modules.svg)

```text
tofu/
  versions.tf  variables.tf  outputs.tf  main.tf  terraform.tfvars
  modules/
    network/  main.tf  variables.tf  outputs.tf
    data/     main.tf  variables.tf  outputs.tf
    app/      main.tf  variables.tf  outputs.tf  user-data.sh.tftpl
```

Das Kursrepo enthält alle Dateien dieses Kapitels unter `examples/tofu/`. Hole den neusten Stand und kopiere die drei Module `network`, `data` und `app` sowie die Dateien des Wurzelmoduls ausser `versions.tf` in deinen Ordner `tofu/`. Die übrigen Module unter `examples/tofu/modules/` folgen in den Teilen 6 und 7. Dein `versions.tf` mit dem Bucket aus [Kapitel 5.2](../state/) bleibt. Lies jede Datei, bevor du sie benutzt, die Erklärungen folgen hier.

```bash
git -C ~/coe pull
mkdir -p ~/coe-abc/tofu/modules
cp -r ~/coe/examples/tofu/modules/{network,data,app} ~/coe-abc/tofu/modules/
cp ~/coe/examples/tofu/{variables,main,outputs}.tf ~/coe-abc/tofu/
```

## Variablen, Outputs und Locals

Eine Variable ist der Eingang eines Moduls. Im Modul `network` genügt eine, der Code für die Namen.

::code{file="examples/tofu/modules/network/variables.tf"}

Ein Output ist sein Ausgang. `aws_subnet.public[*].id` sammelt die IDs aller Subnetze, die `count` angelegt hat, in einer Liste.

::code{file="examples/tofu/modules/network/outputs.tf" lines="1-11"}

Ein Local ist ein Zwischenwert innerhalb eines Moduls, etwa `local.zones` mit den ersten zwei Zonen der Region. Variablen kommen von aussen, Locals rechnet das Modul selbst aus. Im Wurzelmodul kommt zur Variable `code` die Sprache des Portals dazu, `de` oder `en`.

::code{file="examples/tofu/variables.tf"}

## Das Wurzelmodul

Das Wurzelmodul enthält jetzt nur noch den Provider und die Aufrufe der Module. Die Werte fliessen von Modul zu Modul. `module.network.private_subnet_ids` ist der Output des Netzes, er wird zur Variable `private_subnet_ids` des Moduls `data`. Daraus erkennt OpenTofu die Reihenfolge, die Datenbank wartet auf die Subnetze.

::code{file="examples/tofu/main.tf"}

Am Ende steht ein Block `moved`. Er betrifft nur, wer die Tabelle in der Vertiefung von [Kapitel 5.2](../state/) mit einem Block `import` ins Wurzelmodul übernommen hat. Übernimmst du sie mit `tofu import` gleich ins Modul `data`, findet OpenTofu unter der alten Adresse nichts und übergeht den Block.

Die Outputs am Ende nennen die Adresse des Portals und den Endpunkt der Datenbank.

::code{file="examples/tofu/outputs.tf"}

## Umzug mit moved

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Er gilt, wenn du das Netz in [Kapitel 5.1](../opentofu/) und die Tabelle in [Kapitel 5.2](../state/) im Wurzelmodul angelegt hast. Die Tabelle steckte seit dem Import unter der Adresse `aws_dynamodb_table.events`, jetzt liegt sie im Modul `data`. Ohne `moved` sähe OpenTofu unter der alten Adresse eine verschwundene Ressource und unter der neuen eine neue. Es würde die Tabelle mit allen Einträgen löschen und leer neu anlegen wollen. Mit `moved` versteht es den Umzug und ändert bei AWS nichts.

Für das Netz fehlt ein solcher Block. Der Plan baut es deshalb ab und im Modul neu auf, in diesem Moment ohne Folgen. Im Netz liegen keine Daten und noch keine Instanzen. Der Neubau dauert eine halbe Minute. Mit 20 Blöcken `moved`, einem pro Ressource, bliebe das Netz stehen. Sobald darin etwas läuft, ist das der richtige Weg.

Mit den Modulen aus dem Kursrepo endet der Plan in «Der ganze Stack» dann mit `Plan: 29 to add, 0 to change, 20 to destroy.` Die 20 sind das Netz im Wurzelmodul, das im Modul `network` neu entsteht. Die Zeile zur Tabelle sagt `has moved to module.data.aws_dynamodb_table.events`. Prüfe, dass sie keinen Ersatz zeigt, bevor du `tofu apply` aufrufst.

## Das Modul data

Die Datenbank entsteht aus dem neusten manuellen Snapshot. Beim ersten Mal ist das `coe-abc-db-final` aus Auftrag 4, später der Snapshot, den der letzte Abbau angelegt hat.

::code{file="examples/tofu/modules/data/main.tf" lines="26-72"}

Die Data Source `aws_db_snapshot` sucht den neusten manuellen Snapshot der Datenbank `coe-abc-db`. `snapshot_type = "manual"` lässt die täglichen Snapshots der automatischen Sicherung aus. Die Einstellungen entsprechen der Wiederherstellung aus [Kapitel 4.1](../../scaling/load-balancer/), gp2, privat, sieben Tage Sicherung. `storage_encrypted = true` muss im Code stehen, obwohl RDS die Verschlüsselung ohnehin vom Snapshot übernimmt. Fehlt die Zeile, sieht der nächste Plan eine unverschlüsselte Datenbank im Code und will die echte ersetzen. `manage_master_user_password` lässt RDS das Passwort wieder in Secrets Manager verwalten. Der Provider holt dafür nach der Wiederherstellung die Änderung aus Kapitel 4.1 von selbst nach.

Wird die Datenbank gelöscht, legt RDS zuerst einen letzten Snapshot an. Sein Name muss neu sein, denn RDS überschreibt keinen Snapshot. `timestamp()` setzt Datum und Uhrzeit in UTC ein, etwa `coe-abc-db-20261210-1832`, ergibt aber bei jedem Lauf eine neue Zeit. Die Ressource `terraform_data` hält sie deshalb fest. Sie legt bei AWS nichts an, nur einen Wert im State. Nach dem ersten `tofu apply` lässt `ignore_changes` diesen Wert unverändert. Der Name nennt so den Moment, in dem `tofu apply` den Stack aufbaute. Nach einem Abbau beginnt der nächste Aufbau mit einer neuen Zeit.

Bei der Datenbank steht in `ignore_changes` nur `snapshot_identifier`, denn RDS braucht den Snapshot einmal, beim Anlegen. Sobald ein neuerer Snapshot da ist, sähe OpenTofu sonst einen anderen Namen und plante, die Datenbank zu ersetzen. Den Namen des letzten Snapshots vergleicht OpenTofu weiterhin. Übernimmst du die Datenbank einmal mit `tofu import`, fehlt er im State, bis das nächste `tofu apply` ihn einträgt. Stünde der Name in `ignore_changes`, bliebe er leer. Dann bräche `tofu destroy` ab.

Davor stehen die Tabelle aus [Kapitel 5.2](../state/) und die Data Source für den Bucket aus Teil 3. OpenTofu liest den Bucket nur und lässt seine Einstellungen in Ruhe.

::code{file="examples/tofu/modules/data/main.tf" lines="1-7"}

## Das Modul app

Das Modul `app` baut, was du in Teil 4 mit der CLI angelegt hast. Load Balancer, Zielgruppe und Listener haben dieselben Einstellungen wie in [Kapitel 4.1](../../scaling/load-balancer/), die Gruppe und ihre Richtlinie wie in [Kapitel 4.2](../../scaling/auto-scaling/).

::code{file="examples/tofu/modules/app/main.tf"}

Die Startvorlage holt das AMI mit `resolve:ssm:` wie in Teil 4. EC2 löst den Parameter erst beim Start einer Instanz auf. Ein neues AMI ändert deshalb nichts am Code und nichts am Plan. Mit der Data Source aus [Kapitel 5.1](../opentofu/) sähe OpenTofu nach jedem neuen AMI eine neue Version der Vorlage.

`default_tags` erreicht weder die Gruppe noch die Instanzen und Volumes, die sie startet. Die Data Source `aws_default_tags` liest darum die Tags des Providers. Die beiden Blöcke `tag_specifications` der Startvorlage geben sie jeder neuen Instanz und ihrem Volume mit, die Instanz bekommt dazu ihren Namen. Der Block `dynamic "tag"` schreibt für jedes Tag einen Block `tag` in die Gruppe. Mit `propagate_at_launch = false` bleiben diese Tags bei der Gruppe, denn ihre Instanzen bekommen die Tags schon aus der Vorlage.

Die Einstellungen des Portals schreibt `templatefile` in die User Data. Die Vorlage `user-data.sh.tftpl` ist die User Data aus Teil 2, nur stehen in den fünf Einstellungen Platzhalter wie `${db_host}`. OpenTofu liest jedes `${` als Platzhalter. Wo das Skript selbst `${` braucht, steht darum `$${`, daraus wird beim Einsetzen wieder `${`.

::code{file="examples/tofu/modules/app/user-data.sh.tftpl" lines="10-16"}

Zwei Dinge fehlen in der Gruppe mit Absicht. Ohne `desired_capacity` startet sie mit dem Minimum von zwei Instanzen. Hat Target Tracking den Wunsch erhöht, setzt ihn der nächste Plan nicht wieder zurück. Ein Block `instance_refresh` fehlt, weil das Lab den Instance Refresh verbietet. `tofu apply` bräche sonst bei jeder neuen Version der Vorlage ab.

## Formatieren und prüfen

`tofu fmt` rückt alle Dateien einheitlich ein und richtet die Gleichheitszeichen aus. `tofu validate` prüft, ob der Code gültig ist, ohne AWS zu fragen. Neue Module lädt erst `tofu init`.

```bash
tofu init
tofu fmt -recursive
tofu validate
```

## Der ganze Stack

Bevor du planst, übernimmst du die Tabelle wie in [Kapitel 5.2](../state/) mit `tofu import` in das Modul `data`. Dann zeigt der Plan jede Ressource, die entsteht.

```bash
tofu plan
```

Mit den Modulen aus dem Kursrepo endet der Plan mit `Plan: 29 to add, 1 to change, 0 to destroy.` Neu entstehen das Netz, die Datenbank mit ihrer Subnetzgruppe sowie Load Balancer und Gruppe. Bei der Tabelle ändert sich nur das Tag `part`. Will der Plan die Tabelle anlegen oder mit `-/+` ersetzen, fehlt der Import oder er traf eine andere Adresse. Rufe `tofu apply` erst auf, wenn das nicht mehr der Fall ist.

```bash
tofu apply
```

In den Tests dauerte `tofu apply` gut neuneinhalb bis gut zehn Minuten. Das Netz stand nach einer knappen halben Minute, der Load Balancer nach gut zwei Minuten. Am längsten brauchte die Datenbank mit knapp neun bis gut neuneinhalb Minuten. RDS stellt sie zuerst aus dem Snapshot her und schaltet danach die Verwaltung des Passworts ein. Erst dann entstehen Startvorlage und Gruppe, denn die User Data braucht den Endpunkt der Datenbank und den Namen des Geheimnisses. Eine knappe Minute nach dem Ende von `tofu apply` antwortete das Portal über den Load Balancer.

```bash
tofu output
curl $(tofu output -raw url)/status
```

::::exercise[Module (Vertiefung)]
Hast du die Tabelle in der Vertiefung von [Kapitel 5.2](../state/) mit einem Block `import` ins Wurzelmodul übernommen, baust du `main.tf` zum Wurzelmodul mit dem Block `moved` um. Was zeigt `tofu plan` für die Tabelle mit dem Block und was ohne ihn? Rufe `tofu apply` erst auf, wenn der Plan stimmt.

:::solution
Mit dem Block meldet der Plan `aws_dynamodb_table.events has moved to module.data.aws_dynamodb_table.events` und keine Änderung an der Tabelle. Ohne den Block zeigt er `aws_dynamodb_table.events will be destroyed` und `module.data.aws_dynamodb_table.events will be created`. Ein `tofu apply` hätte die Tabelle gelöscht und leer neu angelegt, die Einträge aus den Teilen 3 und 4 wären verloren.
:::
::::

::::exercise[Der ganze Stack]
Baue den ganzen Stack mit `tofu apply`. Welche Ressource braucht am längsten? Rufe danach `/status` über den Load Balancer auf und vergleiche die Mitglieder mit denen aus Teil 4.

:::solution
Am längsten braucht die Datenbank, in den Tests waren es knapp neun bis gut neuneinhalb Minuten für die Wiederherstellung und das verwaltete Passwort. Der Load Balancer brauchte gut zwei Minuten. `/status` meldet PostgreSQL mit geprüftem TLS, S3 und DynamoDB mit `ok`. Unter «Mitglieder» stehen dieselben Mitglieder wie am Ende von Teil 4, denn die Datenbank stammt aus dem letzten Snapshot von Auftrag 4.
:::
::::
