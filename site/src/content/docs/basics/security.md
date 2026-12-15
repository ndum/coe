---
title: Sicherheit und Rechte
description: Das Modell der geteilten Verantwortung für EC2, RDS und Lambda, IAM mit Root-Benutzer, Benutzern, Gruppen, Rollen und Richtlinien, minimale Rechte, LabRole als Beispiel und die Sicherheitsdienste von AWS.
sidebar:
  order: 2
---

:::message[Beat Kläy]
«Wenn bei uns etwas schiefgeht, weiss ich, wen ich anrufe. Wer ist bei AWS für was zuständig? Und wer darf in unserem Konto überhaupt etwas tun?»
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, wofür AWS und wofür du bei EC2, RDS und Lambda verantwortlich bist
- Root-Benutzer, Benutzer, Gruppen, Rollen und Richtlinien in IAM unterscheiden
- Eine Richtlinie mit minimalen Rechten schreiben und mit der CLI prüfen
- Begründen, warum LabRole kein Vorbild für ein eigenes Konto ist
- Die wichtigsten Sicherheitsdienste von AWS einordnen
:::

## Geteilte Verantwortung

AWS teilt die Verantwortung für die Sicherheit mit seiner Kundschaft. AWS ist für die Sicherheit **der** Cloud zuständig, also für Rechenzentren, Hardware, das Netz zwischen ihnen und die Virtualisierung. Du bist für die Sicherheit **in** der Cloud zuständig, also für deine Daten, die Rechte in deinem Konto und alles, was du selbst einrichtest. Wo die Grenze liegt, hängt vom Dienst ab.

![Die geteilte Verantwortung bei drei Diensten in sechs Schichten von den Daten oben bis zu den Rechenzentren unten. Bei EC2 bist du für Daten und Zugriffe, den Code der Anwendung, die installierte Software und das Betriebssystem verantwortlich, AWS für Virtualisierung und Rechenzentren. Bei RDS bist du für Daten und Zugriffe und für Tabellen und Abfragen verantwortlich. AWS aktualisiert die Datenbank-Software in einem Wartungsfenster nach deiner Wahl und betreut alles darunter. Bei Lambda bist du für Daten und Zugriffe und den Code der Funktion verantwortlich, AWS für Laufzeit, Betriebssystem, Virtualisierung und Rechenzentren. Achte darauf, dass Daten und Zugriffe bei jedem Dienst bei dir bleiben.](../../../assets/figures/de/p1c2-responsibility.svg)

Je mehr ein Dienst verwaltet, desto weniger musst du selbst pflegen. Bei EC2 aktualisierst du das Betriebssystem, bei RDS wählst du nur das Wartungsfenster, in dem AWS die Updates einspielt. Bei jedem der drei Dienste bleiben die Rechte in IAM und die Verschlüsselung deiner Daten bei dir. Läuft ein Dienst in deiner VPC, gehören auch seine Netzregeln wie Security Groups dazu. RDS bietet automatische Backups an, wie lange sie aufbewahrt werden, legst aber du fest.

:::cc
In CC hast du die geteilte Verantwortung für die Servicemodelle IaaS, PaaS und SaaS kennengelernt, siehe [Geteilte Verantwortung](https://cc.ndum.ch/basics/models/#geteilte-verantwortung). AWS wendet dasselbe Modell auf jeden Dienst einzeln an. EC2 entspricht IaaS, RDS und Lambda liegen näher bei PaaS. Daten und Zugriffe bleiben in beiden Kursen bei dir.
:::

## IAM

AWS Identity and Access Management (IAM) regelt, wer in einem Konto was tun darf. Jede Anfrage an AWS prüft IAM, bevor sie ausgeführt wird.

Der **Root-Benutzer** entsteht mit dem Konto und meldet sich mit der E-Mail-Adresse und dem Passwort an, mit denen das Konto eröffnet wurde. Er darf alles, auch das Konto schliessen. Deshalb schützt du ihn mit einer Mehrfaktor-Authentifizierung (MFA), die AWS inzwischen von jedem Konto verlangt, gibst ihm keine Zugriffsschlüssel und brauchst ihn nur für die wenigen Aufgaben, die nur er erledigen kann. Im Learner Lab hast du keinen Zugang zum Root-Benutzer.

Ein **IAM-Benutzer** steht für eine Person oder eine Anwendung mit dauerhaften Zugangsdaten, also einem Passwort oder Zugriffsschlüsseln. Benutzer fasst du in **Gruppen** zusammen und gibst die Rechte der Gruppe. Eine **Rolle** hat dagegen keine dauerhaften Zugangsdaten. Wer sie übernimmt, bekommt Schlüssel, die nach kurzer Zeit verfallen. Das kennst du bereits aus Teil 0. Die Schlüssel aus «AWS Details» gehören zur Rolle `voclabs` und gelten nur für die Sitzung. Für Personen und Dienste empfiehlt AWS Rollen statt Benutzern, weil kurzlebige Schlüssel weniger Schaden anrichten, wenn sie in falsche Hände geraten.

Die Rechte selbst stehen in **Richtlinien**, das sind JSON-Dokumente mit Anweisungen. Jede Anweisung nennt eine Wirkung (`Allow` oder `Deny`), Aktionen wie `s3:GetObject` und die Ressourcen, auf die sie sich bezieht. IAM wertet sie nach einer einfachen Regel aus. Was keine Richtlinie erlaubt, ist verboten. Ein ausdrückliches `Deny` gilt immer, auch wenn eine andere Richtlinie dasselbe erlaubt.

## Minimale Rechte

Nach dem Prinzip der minimalen Rechte bekommt jede Identität nur die Aktionen auf den Ressourcen, die sie für ihre Aufgabe braucht. Das Mitgliederportal muss zum Beispiel Dateien im Ordner `uploads/` seines Buckets lesen und schreiben. Löschen muss es sie nicht, andere Buckets gehen es nichts an.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "UploadsOfThePortal",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::coe-abc-files-*/uploads/*"
    }
  ]
}
```

Eine Richtlinie wirkt erst, wenn sie an einem Benutzer, einer Gruppe oder einer Rolle hängt. Diese darfst du im Learner Lab nicht anlegen. IAM kann eine Richtlinie aber simulieren, ohne dass du sie speicherst. Speichere die Richtlinie als `policy.json` und übergib ihren Text direkt. Mit `file://` liest die CLI die Datei bei diesem Befehl falsch ein. IAM lehnt die Richtlinie dann ab.

```bash
aws iam simulate-custom-policy --policy-input-list "$(cat policy.json)" \
  --action-names s3:GetObject s3:PutObject s3:DeleteObject \
  --resource-arns arn:aws:s3:::coe-abc-files-123456789012/uploads/rechnung.pdf \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output table
```

`allowed` heisst erlaubt. `implicitDeny` heisst, dass keine Anweisung die Aktion erlaubt, sie ist also verboten.

## LabRole als Beispiel

Im Learner Lab siehst du ein Gegenbeispiel. Weil du keine Rollen anlegen darfst, übernehmen alle Dienste dieselbe Rolle `LabRole`. Ihre Rechte gleichen laut Readme etwa denen, die du in der Konsole hast. Eine Instanz des Portals mit dieser Rolle könnte also auch Datenbanken löschen oder Buckets leeren. Für den Kurs ist das bequem, in einem eigenen Konto bekäme jeder Dienst eine eigene Rolle mit genau den Rechten, die er braucht.

```bash
aws iam get-role --role-name LabRole --query 'Role.AssumeRolePolicyDocument.Statement[].Principal.Service[]'
aws iam list-attached-role-policies --role-name LabRole --query 'AttachedPolicies[].PolicyName' --output table
```

Der erste Befehl zeigt, welche Dienste die Rolle übernehmen dürfen, der zweite, welche Richtlinien an ihr hängen.

## Sicherheitsdienste

Dieser Abschnitt gehört zur Vertiefung, für den Auftrag brauchst du ihn nicht. AWS bietet eine Reihe von Diensten rund um die Sicherheit. Einige setzt du im Kurs selbst ein, die anderen solltest du kennen.

| Dienst | Wofür | Im Kurs |
|---|---|---|
| IAM | Identitäten, Rollen und Rechte | Überall |
| AWS IAM Identity Center | Anmeldung von Personen in mehreren Konten | Nur im Überblick |
| AWS KMS | Schlüssel für die Verschlüsselung | Teil 7 |
| AWS Secrets Manager | Passwörter und Schlüssel von Anwendungen | Teil 3 |
| AWS CloudTrail | Protokoll aller Aufrufe an AWS | Teile 0 und 7 |
| Amazon GuardDuty | Erkennt verdächtiges Verhalten im Konto und im Netz | Kurz in Teil 7 |
| AWS Security Hub | Sammelt Befunde und prüft das Konto gegen Standards | Kurz in Teil 7 |
| AWS Config | Zeichnet Konfigurationen auf und prüft sie gegen Regeln | Nur im Überblick |
| Amazon Inspector | Sucht Schwachstellen in Instanzen, Container-Images und Funktionen | Nur im Überblick |
| Amazon Macie | Findet sensible Daten in S3 | Nur im Überblick |
| AWS WAF | Filtert Anfragen an Webanwendungen | Nur im Überblick |
| AWS Shield | Schützt vor DDoS-Angriffen, die Stufe Standard ohne Aufpreis | Nur im Überblick |

::::exercise[LabRole lesen (Vertiefung)]
Lies mit den zwei Befehlen oben die Vertrauensbeziehung und die Richtlinien von `LabRole`. Wie viele Dienste dürfen die Rolle übernehmen? Warum widerspricht die Rolle dem Prinzip der minimalen Rechte?

:::solution
Im Testkonto des Kurses durften am 9. Dezember 2026 52 Dienste `LabRole` übernehmen, darunter EC2, Lambda und ECS. An der Rolle hingen sieben Richtlinien, vier von AWS verwaltete und drei des Labs. Zusammen erlauben sie fast alles, was du in der Konsole darfst. Jeder Dienst mit dieser Rolle bekommt damit weit mehr Rechte, als er braucht. Wer eine Lücke im Portal ausnutzt, erhält über die Rolle Zugriff auf fast das ganze Konto. Nach dem Prinzip der minimalen Rechte bekäme jeder Dienst eine eigene Rolle.
:::
::::

::::exercise[Minimale Rechte]
Prüfe die Richtlinie des Portals mit `simulate-custom-policy` für `s3:GetObject`, `s3:PutObject` und `s3:DeleteObject`. Prüfe danach `s3:GetObject` für eine Datei ausserhalb von `uploads/`. Was ändert sich, wenn du der Richtlinie eine Anweisung mit `"Effect": "Deny"` für `s3:PutObject` hinzufügst?

:::solution
Lesen und Schreiben in `uploads/` sind `allowed`, Löschen ist `implicitDeny`, weil keine Anweisung es erlaubt. Eine Datei ausserhalb von `uploads/` passt nicht zur Ressource der Anweisung, auch dort lautet das Ergebnis `implicitDeny`. Mit der zusätzlichen Anweisung wird `s3:PutObject` zu `explicitDeny`. Ein ausdrückliches Verbot gilt immer, auch wenn eine andere Anweisung dieselbe Aktion erlaubt.
:::
::::
