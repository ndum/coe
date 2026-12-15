---
title: State
description: Was der State festhält, warum er nicht ins Git-Repo gehört, der Bucket für den State mit Versionen und Sperre, der Umzug mit tofu init, die Übernahme der Tabelle aus Teil 3 mit import und Drift.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«Was passiert, wenn dein Laptop kaputtgeht? Findet dann jemand anderes heraus, was zum Portal gehört, oder bauen wir alles doppelt?»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, was der State festhält und warum er nicht ins Git-Repo gehört
- Den State in einen Bucket mit Versionen und Sperre verlegen
- Eine bestehende Ressource mit `import` übernehmen
- Drift erkennen und beheben
:::

## Der Inhalt des States

Ohne Backend schreibt `tofu apply` den State in die Datei `terraform.tfstate` im Ordner `tofu/`. Sie ist JSON und hält für jede Ressource fest, welche Adresse sie im Code hat und welche ID bei AWS. Dazu kommen alle Attribute, die AWS beim letzten Lesen meldete. Nur so weiss OpenTofu, dass `aws_vpc.main` im Modul `network` die VPC `vpc-0…` ist und nicht eine andere VPC in deinem Konto. Nach dem Aufbau in [Kapitel 5.3](../modules/) zeigt dir dieser Befehl ihren Eintrag.

```bash
tofu state show module.network.aws_vpc.main
```

Vor jedem Plan liest OpenTofu den State, fragt AWS nach dem Ist-Zustand jeder Ressource und vergleicht beides mit dem Code. Fehlt der State, kennt OpenTofu keine einzige Ressource mehr und plant, alles ein zweites Mal anzulegen. Bei einer Datenbank oder einem Load Balancer scheitert das an Namen, die es schon gibt. Eine VPC hingegen entsteht still ein zweites Mal, denn ihr Name ist nur ein Tag.

Der State enthält alles, was AWS über eine Ressource meldet, bei manchen Ressourcen auch Passwörter und Schlüssel im Klartext. Er gehört darum nie ins Git-Repo. Schreib diese Zeilen in die Datei `.gitignore` deines Abgabe-Repos.

```text
.terraform/
*.tfstate
*.tfstate.*
*.tfplan
```

Die Datei `.terraform.lock.hcl` gehört hingegen ins Repo, sie hält nur die Versionen der Provider fest.

## Der State gehört in einen Bucket

Ein State auf dem Laptop hat drei Schwächen. Geht der Laptop verloren, ist der State weg. Arbeitest du auf einem zweiten Rechner, kennt OpenTofu dort nichts. Laufen zwei Befehle gleichzeitig, überschreibt der eine die Änderungen des anderen. Ein Bucket in S3 löst alle drei. Er liegt bei AWS, mit Versionen bleibt jeder frühere State erhalten. Eine Sperre verhindert zwei Läufe zur selben Zeit.

![Links steht der Code, die Dateien mit der Endung .tf im Abgabe-Repo. Er beschreibt den Soll-Zustand. In der Mitte liest OpenTofu auf dem Laptop den Code und plant mit plan, was zu tun ist. Rechts liegen die Ressourcen in us-east-1. OpenTofu ruft dort die APIs von AWS auf und liest den Ist-Zustand zurück. Unter OpenTofu liegt der Bucket coe-abc-tfstate mit deiner Konto-ID. Er hält den State mit allen Versionen, OpenTofu liest ihn vor jedem Lauf und schreibt ihn danach neu. Während eines Laufs sperrt die Datei .tflock den State für andere Läufe. Eine gestrichelte Linie verbindet den State mit den Ressourcen, denn er kennt zu jeder Adresse im Code die ID bei AWS. Achte darauf, dass der State nicht im Git-Repo liegt, sondern im Bucket.](../../../assets/figures/de/p5c2-state.svg)

Den Bucket legst du mit der CLI an, denn OpenTofu kann im Learner Lab keine Buckets anlegen. Der Name endet wie in Teil 3 mit deiner Konto-ID.

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws s3api create-bucket --bucket coe-abc-tfstate-$ACCOUNT
aws s3api put-bucket-versioning --bucket coe-abc-tfstate-$ACCOUNT --versioning-configuration Status=Enabled
aws s3api put-bucket-tagging --bucket coe-abc-tfstate-$ACCOUNT \
  --tagging 'TagSet=[{Key=course,Value=coe},{Key=owner,Value=abc},{Key=part,Value=5}]'
echo coe-abc-tfstate-$ACCOUNT
```

Block Public Access und die Verschlüsselung mit SSE-S3 sind bei jedem neuen Bucket schon eingeschaltet, im Test zeigte `get-public-access-block` alle vier Schalter auf `True`. Die Versionierung schaltest du selbst ein. Sie ist deine Rückversicherung, wenn ein State kaputtgeht.

## Das Backend

Welcher Bucket den State aufnimmt, steht im Block `backend` in `versions.tf`. Trage den Namen aus der letzten Zeile oben ein.

::code{file="examples/tofu/versions.tf"}

`key` ist der Pfad des States im Bucket. `encrypt` verschlüsselt ihn beim Ablegen. `use_lockfile` legt während eines Laufs die Datei `portal/terraform.tfstate.tflock` neben den State. Startest du einen zweiten Lauf, bricht er mit `Error acquiring the state lock` ab. Früher brauchte die Sperre eine Tabelle in DynamoDB, seit Version 1.10 genügt dieses Feld. Jedes `tofu apply` legt eine neue Version des States an. In der Konsole siehst du sie beim Objekt im Reiter «Versions».

OpenTofu wertet den Block `backend` schon bei `tofu init` aus, bevor es etwas bei AWS liest. Variablen sind darin erlaubt, Data Sources wie die Konto-ID aus `aws_caller_identity` nicht. Die Konto-ID steht darum ausgeschrieben im Code. Sie ist kein Geheimnis, du musst sie aber auch nicht öffentlich zeigen. Mit dem Block `backend` liegt der State von Anfang an im Bucket. `tofu init` rufst du in [Kapitel 5.3](../modules/) auf, sobald die Module in deinem Ordner liegen.

## Den State umziehen

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Hast du in [Kapitel 5.1](../opentofu/) die Übung «Data Sources» gelöst oder das Netz im Wurzelmodul gebaut, liegt schon ein State im Ordner `tofu/`. `tofu init -migrate-state` verlegt ihn in den Bucket.

```bash
tofu init -migrate-state
```

OpenTofu fragt, ob es den bestehenden State in das neue Backend kopieren soll, du antwortest mit `yes`. Im Test lag danach `portal/terraform.tfstate` im Bucket. Im Ordner blieben eine leere `terraform.tfstate` und eine Kopie in `terraform.tfstate.backup` zurück. Lösche beide, sonst verwirren sie dich später.

```bash
aws s3 ls s3://coe-abc-tfstate-$ACCOUNT/portal/
rm terraform.tfstate terraform.tfstate.backup
```

## Bestehende Ressourcen übernehmen

Die Tabelle `coe-abc-events` aus Teil 3 gibt es schon. Beschreibst du sie im Code, plant OpenTofu sie neu anzulegen. AWS lehnt das ab, weil der Name vergeben ist. Der Befehl `tofu import` übernimmt sie stattdessen in den State. Das Modul `data` aus [Kapitel 5.3](../modules/) beschreibt die Tabelle so.

::code{file="examples/tofu/modules/data/main.tf" lines="9-25"}

Sobald die Module in deinem Ordner liegen und `tofu init` gelaufen ist, übernimmst du die Tabelle an ihre Adresse im Modul `data`. Der Befehl nennt zuerst die Adresse im Code, dann die ID bei AWS, bei einer Tabelle ihren Namen.

```bash
tofu import module.data.aws_dynamodb_table.events coe-abc-events
```

`tofu import` trägt die Tabelle nur im State ein und ändert bei AWS nichts. Der nächste Plan zeigt bei ihr eine Änderung. Die Tabelle trug seit Teil 3 das Tag `part=3`, `default_tags` setzt es auf `5`. Weicht deine Beschreibung von der echten Tabelle ab, etwa bei einem Schlüssel, zeigt der Plan statt einer Änderung einen Ersatz mit `-/+`. Dann passt du den Code an, bis nur noch harmlose Änderungen übrig bleiben, denn ein Ersatz löscht die Tabelle mit allen Einträgen.

## Der Block import

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Statt des Befehls kann auch ein Block `import` eine Ressource übernehmen. Er wirkt erst mit dem nächsten `tofu apply`. Hast du das Netz in [Kapitel 5.1](../opentofu/) im Wurzelmodul gebaut, übernimmst du die Tabelle so zuerst ins Wurzelmodul. Hänge den Block mit der Beschreibung der Tabelle von oben an `main.tf` an.

```hcl
import {
  to = aws_dynamodb_table.events
  id = "coe-${var.code}-events"
}
```

`to` nennt die Adresse im Code, `id` die ID bei AWS. Der Plan zeigt die Übernahme und dieselbe Änderung der Tags.

```bash
tofu plan
tofu apply
```

```text
Apply complete! Resources: 1 imported, 0 added, 1 changed, 0 destroyed.
```

Der Block `import` hat seine Arbeit getan, lösche ihn wieder aus `main.tf`. In [Kapitel 5.3](../modules/) zieht die Tabelle dann mit einem Block `moved` ins Modul `data`. Für grössere Übernahmen schreibt `tofu plan -generate-config-out=generated.tf` den Code der importierten Ressourcen selbst.

## Drift

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. Ändert jemand eine Ressource ausserhalb von OpenTofu, weicht sie vom Code ab. Diese Abweichung heisst Drift. Du brauchst dafür ein Netz aus OpenTofu, aus «Das Netz als Code» oder aus [Kapitel 5.3](../modules/). Setze das Tag `part` der VPC mit der CLI auf `2` und frage dann OpenTofu.

```bash
VPC=$(aws ec2 describe-vpcs --filters Name=tag:Name,Values=coe-abc-vpc --query 'Vpcs[0].VpcId' --output text)
aws ec2 create-tags --resources $VPC --tags Key=part,Value=2
tofu plan
```

```text
  # aws_vpc.main will be updated in-place
  ~ resource "aws_vpc" "main" {
        id                                   = "vpc-0…"
      ~ tags                                 = {
            "Name" = "coe-abc-vpc"
          - "part" = "2" -> null
        }
      ~ tags_all                             = {
          ~ "part"   = "2" -> "5"
            # (3 unchanged elements hidden)
        }
        # (16 unchanged attributes hidden)
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

OpenTofu bemerkt die Änderung beim Lesen. Ein Tag, das von aussen kommt, zählt der Provider zu den eigenen Tags der VPC und plant, es dort zu entfernen. In `tags_all`, der Summe aus eigenen Tags und `default_tags`, kehrt `part` zu `5` zurück. `tofu apply` stellt so den Zustand des Codes wieder her. Soll die Änderung bleiben, gehört sie in den Code. Ist sie richtig und nur der State veraltet, übernimmt `tofu apply -refresh-only` den Ist-Zustand in den State, ohne etwas bei AWS zu ändern.

::::exercise[Backend (Vertiefung)]
Lege den Bucket an, trage ihn im Block `backend` ein und verlege den State mit `tofu init -migrate-state`. Öffne den State im Bucket in der Konsole unter S3. Wie viele Versionen zeigt «Show versions» nach dem Import der Tabelle?

:::solution
Nach Umzug und Import zeigte der Bucket im Test zwei Versionen von `terraform.tfstate`. Jeder Lauf, der etwas ändert, schreibt den State neu und legt damit eine Version an, der Umzug war die erste. Dazu kommen viele Versionen und Löschmarker von `terraform.tfstate.tflock`. Jeder Lauf, auch `tofu plan`, legt die Sperre an und löscht sie danach wieder.
:::
::::

::::exercise[Import]
Übernimm die Tabelle `coe-abc-events` mit `tofu import` in das Modul `data`, sobald die Module in deinem Ordner liegen. Was zeigt `tofu plan` für die Tabelle vor dem Import und was danach? Ist der Inhalt der Tabelle nach dem Import noch da?

:::solution
Vor dem Import plant OpenTofu, die Tabelle anzulegen. Ein `tofu apply` scheiterte dann mit `ResourceInUseException`, weil der Name vergeben ist. Nach dem Import zeigt der Plan bei der Tabelle nur eine Änderung der Tags. Die Einträge aus den Teilen 3 und 4 bleiben erhalten, der Import ändert die Tabelle nicht, er trägt sie nur im State ein.
:::
::::

::::exercise[Drift (Vertiefung)]
Ändere das Tag `part` der VPC mit der CLI und rufe `tofu plan` auf. Setze es danach mit `tofu apply` zurück. Was hätte `tofu apply -refresh-only` stattdessen getan?

:::solution
Der Plan zeigt `1 to change`, in `tags_all` wechselt `part` von `2` zu `5`. `tofu apply` setzt das Tag zurück. `tofu apply -refresh-only` hätte nur den State an AWS angepasst. Das Tag wäre `2` geblieben. Der nächste normale Plan hätte die Abweichung wieder gemeldet, weil der Code `5` verlangt.
:::
::::
