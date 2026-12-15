---
title: Well-Architected
description: Das AWS Well-Architected Framework mit seinen sechs Säulen und Designprinzipien und das Well-Architected Tool, in dem du das Mitgliederportal als Workload prüfst.
sidebar:
  order: 4
---

:::message[Simone Wyss]
«In Teil 2 bauen wir das Portal auf AWS. Bevor es so weit ist, will ich wissen, wo seine Schwächen liegen. AWS hat dafür einen Fragenkatalog. Geh das Portal damit durch, so wie wir es planen. Dann zeig mir die grössten Risiken.»
:::

Dieses Kapitel gehört zur Vertiefung, für den Auftrag brauchst du es nicht.

:::goals
Nach diesem Kapitel kannst du:

- Die sechs Säulen des Well-Architected Framework nennen und je ein Designprinzip erklären
- Einen Workload im Well-Architected Tool anlegen und seine Fragen beantworten
- Hohe und mittlere Risiken lesen und daraus Massnahmen ableiten
- Den Stand einer Prüfung als Meilenstein festhalten
:::

## Das Framework

Im AWS Well-Architected Framework hat AWS zusammengetragen, wie man Anwendungen in der Cloud sicher, zuverlässig, effizient und kostengünstig betreibt. Es ist in sechs Säulen gegliedert. Jede Säule hat Designprinzipien, die die Richtung vorgeben. Dazu kommen bewährte Praktiken mit Fragen, an denen du eine Anwendung misst. Die Dokumente sind öffentlich und kostenlos.

| Säule | Worum es geht | Ein Designprinzip | Fragen im Tool |
|---|---|---|---|
| Operative Exzellenz (Operational Excellence) | Betreiben, überwachen und laufend verbessern | Häufig kleine, umkehrbare Änderungen machen | 11 |
| Sicherheit (Security) | Daten, Systeme und Konten schützen | Eine starke Grundlage für Identitäten schaffen | 11 |
| Zuverlässigkeit (Reliability) | Wie erwartet funktionieren und sich nach Fehlern erholen | Nach Fehlern automatisch wiederherstellen | 13 |
| Leistungseffizienz (Performance Efficiency) | Ressourcen passend zur Last wählen | Öfter experimentieren | 5 |
| Kostenoptimierung (Cost Optimization) | Nur für das zahlen, was Nutzen bringt | Nach Verbrauch zahlen statt auf Vorrat | 11 |
| Nachhaltigkeit (Sustainability) | Energie und Hardware sparsam einsetzen | Die Auslastung maximieren | 6 |

Am 16. November 2026 hat AWS das Framework neu gegliedert, in Cloud Foundations mit 45 und Cloud Workloads mit 216 bewährten Praktiken. Die sechs Säulen gehören zu Cloud Workloads, einige ihrer Designprinzipien tragen seither neue Namen. Die Tabelle nennt die neuen Namen. Das Tool fragte im Dezember 2026 noch nach der Ausgabe vom 25. Februar 2025, von ihr stammen die 57 Fragen der letzten Spalte.

## Das Well-Architected Tool

Das Well-Architected Tool in der Konsole führt dich durch die Fragen. Es kostet nichts, du zahlst nur für die Dienste, die dein Workload selbst nutzt. Es arbeitet mit diesen Begriffen.

| Begriff | Bedeutung |
|---|---|
| Workload | Eine Anwendung mit allem, was zu ihr gehört, etwa Server, Datenbanken, Netz und Abläufe |
| Linse (Lens) | Ein Fragenkatalog. Die Linse AWS Well-Architected Framework ist immer dabei, weitere gibt es etwa für Serverless oder SaaS. |
| Risiko | Ein hohes Risiko (High Risk Issue, HRI) ist ein Entscheid, der nach der Erfahrung von AWS einer Organisation erheblich schaden kann, ein mittleres Risiko (Medium Risk Issue, MRI) schadet weniger. Das Tool leitet beide aus den Praktiken ab, die du bei einer Frage nicht auswählst. |
| Verbesserungsplan | Die Liste der fehlenden Praktiken, sortiert nach Risiko und mit Links zur Anleitung |
| Meilenstein | Ein gespeicherter Stand der Prüfung, mit dem du später vergleichen kannst |

Ein Risiko ist keine Note. Für einen Prototyp kann ein Team ein hohes Risiko bewusst eingehen, etwa einen einzigen Server ohne Ersatz, solange es den Entscheid kennt und festhält. Im Notizfeld jeder Frage schreibst du deshalb kurz, warum du so geantwortet hast.

## Das Portal als Workload

Du prüfst das Mitgliederportal so, wie es am Ende von Teil 2 läuft. Eine Instanz t3.micro steht in einem öffentlichen Subnetz in us-east-1 und beantwortet Anfragen über HTTP auf Port 80, ohne TLS. Die Daten liegen in SQLite auf dem Volume der Instanz, die Dateien in einem Ordner daneben. Das Plattform-Team verbindet sich über Session Manager, Backups und Überwachung gibt es noch nicht. Die späteren Teile schliessen diese Lücken nach und nach.

Den Workload legst du mit der CLI an. So stimmen Name und Tags genau.

```bash
aws wellarchitected create-workload --workload-name coe-abc-portal \
  --description "Mitgliederportal von Wolkenwerk Bern" --environment PREPRODUCTION \
  --review-owner "Plattform-Team Wolkenwerk" --aws-regions us-east-1 \
  --lenses wellarchitected --tags course=coe,owner=abc,part=1
```

`PREPRODUCTION` sagt, dass das Portal noch nicht für die Mitglieder läuft. Die Fragen beantwortest du in der Konsole, denn dort steht zu jeder Frage und jeder Auswahl eine Erklärung. Öffne den Dienst Well-Architected Tool, wähle unter den Workloads `coe-abc-portal` und beginne die Prüfung mit der Linse AWS Well-Architected Framework. Du kannst die Säulen in beliebiger Reihenfolge bearbeiten und jederzeit unterbrechen.

Den Stand liest du mit der CLI. Die erste Zeile sucht die ID deines Workloads, die zweite zählt pro Säule die offenen Fragen und die Risiken.

```bash
WORKLOAD=$(aws wellarchitected list-workloads --workload-name-prefix coe-abc-portal \
  --query 'WorkloadSummaries[0].WorkloadId' --output text)
aws wellarchitected get-lens-review --workload-id "$WORKLOAD" --lens-alias wellarchitected \
  --query 'LensReview.PillarReviewSummaries[].[PillarName,RiskCounts.UNANSWERED,RiskCounts.HIGH,RiskCounts.MEDIUM]' \
  --output table
```

Die Spalten zeigen die offenen Fragen, die hohen und die mittleren Risiken. Bist du mit einer Säule fertig, hältst du den Stand als Meilenstein fest, in der Konsole oder mit der CLI.

```bash
aws wellarchitected create-milestone --workload-id "$WORKLOAD" --milestone-name "Teil 1"
```

Meldet AWS dabei einen Konflikt, bearbeitet das Tool deine letzten Antworten noch. Warte dann einige Sekunden und versuche es noch einmal.

::::exercise[Das Portal als Workload (Vertiefung)]
Lege den Workload `coe-abc-portal` mit deinem Code an. Beantworte die fünf Fragen der Säule Leistungseffizienz für das Portal, wie es am Ende von Teil 2 läuft. Schreibe zu jeder Frage eine Notiz. Wie viele hohe und mittlere Risiken zeigt das Tool? Welches Risiko würdest du zuerst angehen und in welchem Teil des Kurses geschieht das?

:::solution
Die Zahl der Risiken hängt von deinen Antworten ab. Ehrliche Antworten ergeben für das geplante Portal mehrere hohe Risiken. Der Instanztyp t3.micro ist geschätzt und nicht gemessen, es gibt keine Kennzahlen zur Leistung und niemand prüft sie regelmässig. Zuerst lohnen sich Messungen, denn ohne sie lässt sich keine andere Frage gut beantworten. Teil 4 misst die Last mit einem Lasttest und skaliert das Portal danach, Teil 7 überwacht es mit CloudWatch.
:::
::::

::::exercise[Designprinzipien zuordnen (Vertiefung)]
Ordne jede Aussage aus dem Plattform-Team einer Säule zu und begründe kurz.

1. «Einmal im Quartal stellen wir die Datenbank aus dem Backup in einer leeren Umgebung wieder her.»
2. «Jede Instanz hat nur die Rechte, die ihre Anwendung braucht.»
3. «Die Testumgebung schalten wir jeden Abend ab.»
4. «Änderungen am Portal spielen wir in kleinen Schritten ein, die wir zurücknehmen können.»
5. «Für einen neuen Dienst wählen wir unter den erlaubten Regionen diejenige mit dem kleinsten CO₂-Fussabdruck.»

:::solution
1. Zuverlässigkeit, eine Wiederherstellung gilt erst als gesichert, wenn sie geübt ist.
2. Sicherheit, das ist das Prinzip der minimalen Rechte aus [Kapitel 1.2](../security/).
3. Kostenoptimierung, eine Umgebung kostet nur, solange sie läuft. Weil abgeschaltete Server auch keine Energie brauchen, passt die Aussage ebenso zur Nachhaltigkeit.
4. Operative Exzellenz, kleine Schritte machen Fehler selten und leicht umkehrbar.
5. Nachhaltigkeit, die Frage nach der Wahl der Region gehört zu dieser Säule. Welche Regionen erlaubt sind, entscheidet aber zuerst das Recht, mehr dazu in [Kapitel 1.5](../data-protection/).
:::
::::
