---
title: OpenTofu mit AWS
description: Der Provider für AWS mit deinem Profil, Tags für alle Ressourcen mit default_tags, Data Sources für Zonen, LabRole, LabInstanceProfile und das aktuelle AMI, die Grenzen des Learner Labs und das Netz aus Teil 2 als Code.
sidebar:
  order: 1
---

:::message[Simone Wyss]
«Für jede Sitzung tippst du ein Dutzend Befehle, bis das Portal wieder läuft. Am Abend folgen noch einmal so viele, damit es über Nacht nichts kostet. Ein vergessener Schritt kostet uns Geld oder das Portal. Ich möchte, dass das Portal am Morgen mit einem Befehl steht und am Abend mit einem Befehl verschwindet. Die Daten der Mitglieder müssen das überstehen.»
:::

:::goals
Nach diesem Kapitel kannst du:

- OpenTofu mit dem Provider für AWS und deinem Profil `coe` einrichten
- Alle Ressourcen mit `default_tags` markieren
- Mit Data Sources lesen, was es im Konto schon gibt
- Die Grenzen des Learner Labs für OpenTofu umgehen
- Das Netz aus Teil 2 als Code beschreiben, planen und bauen
:::

## Code statt Befehle

In den Teilen 2 bis 4 hast du das Portal Stück für Stück mit der Konsole und der CLI gebaut. Jeder Befehl ändert etwas. Die Reihenfolge stimmt nur, weil du sie kennst. Mit Infrastruktur als Code beschreibst du stattdessen das Ergebnis. OpenTofu vergleicht diese Beschreibung mit dem, was bei AWS steht. Die nötigen Schritte rechnet es selbst aus. Der Code liegt im Git-Repo. Du kannst ihn lesen, mit einer älteren Fassung vergleichen und beliebig oft anwenden.

OpenTofu ist ein Fork von Terraform unter der Linux Foundation mit der freien Lizenz MPL 2.0. Sprache und Provider sind dieselben, eine Anleitung zu Terraform hilft dir meist auch bei OpenTofu. Installiert hast du OpenTofu in [Kapitel 0.3](../../start/tools/). Teil 5 braucht Version 1.10 oder neuer, im Test lief 1.12.0.

```bash
tofu version
```

:::cc
In CC hast du mit OpenTofu zwei VMs auf OpenNebula angelegt, siehe [OpenTofu mit OpenNebula](https://cc.ndum.ch/platform/opentofu/). Die Sprache bleibt gleich, nur spricht der Provider jetzt mit AWS. Soll-Zustand, Plan und Drift aus [Infrastructure as Code](https://cc.ndum.ch/platform/iac/) gelten hier genauso.
:::

## Der Ordner für den Code

Der Code liegt in deinem Abgabe-Repo im Ordner `tofu/`. Er wächst in den Teilen 6 und 7 weiter, Bericht und Antworten kommen wie bisher in den Ordner `part5/`. OpenTofu liest alle Dateien mit der Endung `.tf` eines Ordners zusammen, die Aufteilung in Dateien dient nur der Übersicht.

```bash
cd ~/coe-abc
mkdir tofu
cd tofu
```

| Datei | Inhalt |
|---|---|
| `versions.tf` | die Version von OpenTofu und der Provider |
| `variables.tf` | die Variablen mit Beschreibung und Prüfung |
| `terraform.tfvars` | deine Werte für die Variablen |
| `main.tf` | Provider, Data Sources und Ressourcen |

## Der Provider

Ein Provider übersetzt die Blöcke im Code in Aufrufe einer API. Der Provider `hashicorp/aws` kennt in Version 6.75.0 genau 1775 Arten von Ressourcen und 690 Data Sources. Lege `versions.tf` an.

```hcl
terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
```

`~> 6.0` erlaubt jede Version 6, aber keine 7. Welche Version `tofu init` tatsächlich holt, hält es in der Datei `.terraform.lock.hcl` fest. Sie gehört ins Repo, damit jeder Lauf mit derselben Version arbeitet. Im Test vom 10.12.2026 war das 6.75.0.

Schlüssel stehen nie im Code. Der Provider liest sie wie die AWS CLI aus dem Profil, das `AWS_PROFILE` nennt. Seit [Kapitel 0.3](../../start/tools/) steht dort `coe`. In dieses Profil schreibt `coe-creds.py` die Schlüssel jeder Sitzung. Läuft die Sitzung ab, bricht OpenTofu mit `ExpiredToken` ab. Dann startest du das Lab neu, holst die neuen Schlüssel mit `coe-creds.py` und rufst denselben Befehl noch einmal auf.

## Tags für alles

Im Block `provider` legst du die Region fest und die Tags, die jede Ressource tragen soll. `default_tags` hängt sie an alles, was Tags kennt. So fehlen sie nie mehr, wie es mit der CLI leicht geschah.

```hcl
provider "aws" {
  region = "us-east-1"

  default_tags {
    tags = {
      course = "coe"
      owner  = var.code
      part   = "5"
    }
  }
}
```

`var.code` ist eine Variable. Du beschreibst sie in `variables.tf`, die Prüfung weist einen Tippfehler ab, bevor er in einem Namen landet.

::code{file="examples/tofu/variables.tf" lines="1-9"}

Deinen Wert schreibst du in `terraform.tfvars`, die Datei liest OpenTofu von selbst.

```hcl
code = "abc"
```

Einige Ressourcen erreicht `default_tags` nicht. Eine Auto Scaling Group hat eigene Blöcke `tag`. Die Instanzen und Volumes, die sie startet, bekommen ihre Tags aus der Startvorlage. Das Modul `app` in [Kapitel 5.3](../modules/) gibt ihnen deshalb die Tags des Providers selbst weiter.

## Data Sources

Eine Data Source liest etwas, das es schon gibt. OpenTofu legt es nie an und löscht es nie. Vier Data Sources braucht der Kurs immer wieder. In der Übung «Data Sources» schreibst du sie mit dem Provider in `main.tf` und liest sie mit `tofu apply`.

```hcl
data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_iam_role" "lab" {
  name = "LabRole"
}

data "aws_iam_instance_profile" "lab" {
  name = "LabInstanceProfile"
}

data "aws_ssm_parameter" "al2023" {
  name = "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64"
}

output "zones" {
  value = data.aws_availability_zones.available.names
}

output "lab_role" {
  value = data.aws_iam_role.lab.arn
}

output "instance_profile" {
  value = data.aws_iam_instance_profile.lab.role_name
}

output "ami" {
  value = data.aws_ssm_parameter.al2023.insecure_value
}
```

Der Wert eines Parameters gilt in OpenTofu als geheim und erscheint nicht in der Ausgabe. Das AMI ist öffentlich, `insecure_value` zeigt es trotzdem. `tofu init` lädt den Provider, mit dem Cache aus [Kapitel 0.3](../../start/tools/) nur beim ersten Mal. `tofu apply` liest die Data Sources und zeigt die Outputs.

```bash
tofu init
tofu apply
```

```text
Apply complete! Resources: 0 added, 0 changed, 0 destroyed.

Outputs:

ami = "ami-0f9601fd6d013c5fe"
instance_profile = "LabRole"
lab_role = "arn:aws:iam::123456789012:role/LabRole"
zones = tolist([
  "us-east-1a",
  "us-east-1b",
  "us-east-1c",
  "us-east-1d",
  "us-east-1e",
  "us-east-1f",
])
```

Statt deiner Konto-ID steht hier `123456789012`. `tofu apply` hat nichts angelegt, denn der Code enthält noch keine Ressource. Lesen kostet nichts.

## Grenzen des Learner Labs

Das Learner Lab verbietet einiges, was OpenTofu sonst selbstverständlich anlegt. Für alles gibt es einen Ausweg.

| Vorhaben | Im Learner Lab | Ausweg |
|---|---|---|
| Bucket mit `aws_s3_bucket` | scheitert, weil der Provider nach dem Anlegen die Einstellung für Object Lock liest, was das Lab verbietet | Bucket mit der CLI anlegen, mit `data "aws_s3_bucket"` lesen, Versionierung und Regeln als eigene Ressourcen |
| eigene IAM-Rollen und Benutzer | verboten | `LabRole` und `LabInstanceProfile` mit Data Sources lesen |
| Instance Refresh einer Gruppe | verboten, siehe [Kapitel 4.2](../../scaling/auto-scaling/) | kein Block `instance_refresh`, Instanzen von Hand ersetzen |
| Arbeit nach dem Ende der Sitzung | die Schlüssel laufen ab | Lab neu starten, `coe-creds.py`, Befehl wiederholen |
| OpenTofu in CloudShell | 1 GB reichen nicht für den Provider | OpenTofu auf dem Laptop |

## Das alte Netz abbauen

Das Netz aus Teil 2 hast du in der Konsole gebaut. Ab jetzt entsteht es aus Code, darum löschst du das alte. Bucket, Tabelle und Snapshot aus den Teilen 3 und 4 bleiben stehen. Zuerst geht die Subnetzgruppe der Datenbank, denn RDS löscht sie nicht mit der VPC.

```bash
aws rds delete-db-subnet-group --db-subnet-group-name coe-abc-db
```

Die VPC löschst du in der Konsole unter VPC › Your VPCs. Wähle `coe-abc-vpc`, dann Actions › Delete VPC. Bestätige mit `delete`. Die Konsole löscht Subnetze, Routentabellen, Internet Gateway, Network ACLs und Security Groups mit. Mit der CLI bräuchtest du dafür ein Dutzend Befehle in der richtigen Reihenfolge.

## Das Netz als Code

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Auf dem Weg durch den Kern entsteht das Netz erst in [Kapitel 5.3](../modules/) aus dem Modul `network`. Hier baust du es zuerst im Wurzelmodul. Hänge es an `main.tf` an. Die Data Source für die Zonen hast du aus der Übung «Data Sources» schon, der Code beginnt bei `locals`.

::code{file="examples/tofu/modules/network/main.tf" lines="6-140"}

Ein Ausdruck wie `aws_vpc.main.id` verweist auf eine andere Ressource. Daraus weiss OpenTofu, dass die VPC vor den Subnetzen entstehen muss. `count = 2` legt zwei Subnetze an, `count.index` ist 0 und 1. `cidrsubnet()` rechnet die Bereiche aus, `10.0.0.0/20` und `10.0.16.0/20` für die öffentlichen, `10.0.128.0/20` und `10.0.144.0/20` für die privaten Subnetze wie in Teil 2. Die Gruppen `alb`, `web` und `db` kennst du aus Teil 4, ihre Regeln sind eigene Ressourcen.

Eine Eigenheit des Providers betrifft die Regeln für ausgehenden Verkehr. AWS gibt jeder neuen Gruppe eine Regel, die allen ausgehenden Verkehr erlaubt. Der Provider entfernt sie, alles soll im Code stehen. Die Gruppen `alb` und `web` brauchen darum eine eigene Regel `egress`, sonst erreicht der Load Balancer die Instanzen nicht und die Instanzen nicht das Internet. Die Gruppe `db` sendet nichts von sich aus und braucht keine.

```bash
tofu plan
tofu apply
```

`tofu plan` zeigt jede Ressource mit `+` und am Ende `Plan: 20 to add, 0 to change, 0 to destroy.` `tofu apply` zeigt denselben Plan und fragt, ob es ihn ausführen soll. Erst nach `yes` legt es an, im Test dauerte das 22 Sekunden. Danach listet `tofu state list` alle Ressourcen, die OpenTofu jetzt verwaltet.

```bash
tofu state list
```

::::exercise[Data Sources (Vertiefung)]
Lies die vier Data Sources mit `tofu apply`. Welche Rolle steckt in `LabInstanceProfile`? Warum legt `tofu apply` dabei nichts an? Was ändert sich am Output `ami`, wenn AWS ein neues Amazon Linux veröffentlicht?

:::solution
In `LabInstanceProfile` steckt die Rolle `LabRole`, Instanzen bekommen also dieselben Rechte wie Lambda oder ECS mit `LabRole`. `tofu apply` legt nichts an, weil der Code nur Data Sources und Outputs enthält. Data Sources liest OpenTofu bei jedem Lauf neu. Veröffentlicht AWS ein neues AMI, zeigt der nächste Lauf dessen ID.
:::
::::

::::exercise[Netz als Code (Vertiefung)]
Baue das Netz nach dem Löschen des alten im Wurzelmodul mit OpenTofu. Wie lange dauert `tofu apply`? Rufe danach `tofu plan` noch einmal auf. Was meldet es und warum? Vergleiche die neue VPC in der Konsole mit der alten aus Teil 2.

:::solution
Im Test stand das Netz nach 22 Sekunden. Der zweite Plan meldet `No changes. Your infrastructure matches the configuration.` Code, State und AWS stimmen überein, OpenTofu hat nichts zu tun. Die neue VPC hat dieselben Bereiche und Namen wie die alte. Statt einer Routentabelle pro privatem Subnetz wie im Assistenten teilen sich beide private Subnetze eine. Jede Ressource trägt die Tags `course`, `owner` und `part`, auch Routentabellen und Regeln, die du in Teil 2 nie markiert hast.
:::
::::
