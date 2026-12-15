---
title: Das Learner Lab
description: Dein AWS-Konto im Learner Lab mit Sitzungen und Timer, dem Budget und seiner Verzögerung, was nach einer Sitzung weiterläuft, den Einschränkungen des Labs, dem Reset und der Konsole.
sidebar:
  order: 2
---

:::message[Simone Wyss]
«AWS Academy stellt dir ein eigenes Konto zur Verfügung. Es hat ein festes Budget und Regeln, die ein gewöhnliches Konto nicht kennt. Lern sie kennen, bevor du darin etwas baust. Ein Fehler kann dort das ganze Konto kosten.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Eine Sitzung im Learner Lab starten, verlängern und beenden
- Erklären, was am Ende einer Sitzung stoppt und was weiterläuft
- Das Budget und seine Verzögerung richtig einschätzen
- Die wichtigsten Einschränkungen des Labs nennen
- Die Konsole in der richtigen Region öffnen und Dienste finden
:::

## Das Konto im Learner Lab

Das AWS Academy Learner Lab gibt dir ein echtes AWS-Konto für die Dauer deiner Klasse. Deine Lehrperson schreibt dich dafür in eine Klasse auf AWS Academy ein, die Einladung kommt per E-Mail. Den Kurs findest du in AWS Academy links unter «Courses». Im Kurs des Learner Labs öffnest du unter «Modules» den Eintrag «Launch AWS Academy Learner Lab». Rechts siehst du das Readme des Labs, links ein Terminal und darüber die Knöpfe, mit denen du das Lab steuerst.

Was du im Konto anlegst, bleibt zwischen den Sitzungen erhalten, bis deine Lehrperson die Klasse beendet. Du kannst also an einem Tag ein Netz bauen und am nächsten darin weiterarbeiten.

## Sitzungen und Timer

Mit «Start Lab» beginnt eine Sitzung. Sobald der Punkt neben «AWS» grün ist, ist dein Konto bereit. Ein Timer zeigt, wie lange die Sitzung noch dauert, zu Beginn vier Stunden. Klickst du vor Ablauf noch einmal auf «Start Lab», beginnt der Timer wieder bei vier Stunden. «End Lab» beendet die Sitzung sofort.

Am Ende einer Sitzung stoppt das Lab deine laufenden EC2-Instanzen. Zu Beginn der nächsten Sitzung startet es sie wieder, auch die Instanzen, die du selbst gestoppt hast. Ab dann kosten sie wieder Rechenzeit. Eine Instanz, die du nicht mehr brauchst, beendest du deshalb.

Alles andere läuft weiter und kostet weiter, auch ohne Sitzung. Dazu gehören NAT-Gateways, Elastic IPs, Load Balancer und Datenbanken von RDS. Eine Datenbank, die du gestoppt hast, startet AWS nach sieben Tagen von selbst wieder. Wie AWS diese Ressourcen im Leerlauf abrechnet, zeigt [Kapitel 0.4](../tags/).

## Das Budget

Dein Konto hat ein Budget für die ganze Dauer der Klasse. Während einer Sitzung zeigt das Lab oben an, wie viel davon verbraucht ist. Die Zahl stammt aus AWS Budgets und wird meist nur alle acht bis zwölf Stunden nachgeführt. Was du heute Nachmittag angelegt hast, siehst du dort vielleicht erst morgen.

Überschreitest du das Budget, deaktiviert AWS Academy dein Konto. Alles darin geht verloren. Was in deinem Abgabe-Repo liegt, bleibt dagegen erhalten. Deine Lehrperson kann dich einmal in eine zweite Klasse einschreiben, einen Anspruch darauf hast du nicht.

Plane deshalb im Voraus, was eine Arbeit kostet. Jeder Auftrag nennt seine Kostentreiber. Die Checks warnen vor allem, was nach Stunden kostet.

## Einschränkungen

Das Lab erlaubt nur einen Teil von AWS. Die Regeln stehen im Readme, das du im Lab über «Readme» öffnest. Für den Kurs sind diese die wichtigsten.

| Bereich | Regel im Learner Lab |
|---|---|
| Regionen | Nur us-east-1 und us-west-2. Der Kurs arbeitet in us-east-1. |
| IAM | Keine eigenen Benutzer, Gruppen oder Rollen. Für Dienste gibt es die Rolle `LabRole` und das Instanzprofil `LabInstanceProfile`. |
| EC2 | Instanzgrössen von nano bis large. Pro Region laufen höchstens neun Instanzen mit zusammen 32 vCPUs, weitere beendet das Lab sofort. Ab 20 gleichzeitig laufenden Instanzen deaktiviert es dein Konto und löscht alles darin. |
| EBS | Volumes bis 100 GB vom Typ gp2, gp3, sc1 oder standard. |
| Übrige Dienste | Nur die Dienste aus dem Readme, mit ihren eigenen Grenzen. Wer eine Grenze überschreitet, riskiert, dass das Konto sofort deaktiviert wird. |

Du arbeitest im Lab mit der Rolle `voclabs`. Sie gilt in der Konsole, in CloudShell und für die Zugangsdaten der AWS CLI gleichermassen. Was sie nicht darf, darfst auch du nicht. Meldet AWS «AccessDenied» oder «not authorized», ist im Lab deshalb meist der Dienst oder die Aktion gesperrt.

## Reset

Mit «Reset» setzt du dein Konto auf den Anfangszustand zurück. Alles, was du angelegt hast, ist danach endgültig gelöscht. Das Budget setzt der Reset nicht zurück, verbrauchtes Geld bleibt verbraucht. Setze ihn nur ein, wenn du dein Konto anders nicht mehr aufräumen kannst.

## Die Konsole

Über den Link «AWS» oben im Lab öffnest du die AWS Management Console in einem neuen Tab. Blockiert dein Browser das Fenster, erlaubst du Pop-ups für die Seite des Labs. Oben rechts wählst du die Region «US East (N. Virginia)», das ist us-east-1. Einige Dienste wie IAM sind global und zeigen keine Region. Bei allen anderen prüfst du die Region, bevor du etwas anlegst, denn eine Ressource in der falschen Region findet später kein Check.

Dienste findest du über das Suchfeld oben, auch mit der Tastenkombination Alt+S. Die Seiten des Kurses nennen die Bezeichnungen der englischen Konsole. Ist deine Konsole auf Deutsch eingestellt, stellst du sie in ihren Einstellungen auf English um. Das Kontomenü oben rechts zeigt deine Kontonummer mit zwölf Ziffern.

::::exercise[Lab starten]
Starte dein Learner Lab, öffne die Konsole und stelle die Region auf us-east-1. Suche in IAM die Rolle `LabRole`. Welche Dienste dürfen sie übernehmen? Notiere dir die Kontonummer deines Labs.

:::solution
In IAM findest du `LabRole` unter «Roles». Der Reiter «Trust relationships» listet die Dienste, die die Rolle übernehmen dürfen, darunter `ec2.amazonaws.com`, `lambda.amazonaws.com` und `ecs-tasks.amazonaws.com`. In Teil 2 gibst du sie über ein Instanzprofil einer Instanz, in Teil 6 einer Funktion in Lambda. Eigene Rollen darfst du im Lab nicht anlegen. Die Kontonummer steht im Kontomenü oben rechts.
:::
::::
