---
title: Kursüberblick
description: Wie das Praktikum mit Kapiteln, Übungen, Aufträgen und Projekt aufgebaut ist, der Fall Wolkenwerk Bern, das Resultat besucht und die Regeln für KI-Werkzeuge.
sidebar:
  order: 1
---

:::message[Simone Wyss]
«Unsere eigene Cloud trägt den Alltag der Mitglieder gut. An Frühlingssamstagen reicht sie aber für den Webshop des Veloateliers Matte nicht mehr. Andere Mitglieder fragen, ob ihre Dienste an einem zweiten Ort weiterlaufen, wenn bei uns etwas ausfällt. Bevor der Vorstand entscheidet, probieren wir AWS mit unserem Mitgliederportal aus. Du bekommst dafür ein eigenes Konto.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Beschreiben, wie das Praktikum mit Kapiteln, Übungen, Aufträgen und Projekt aufgebaut ist
- Erklären, wofür Wolkenwerk Bern AWS prüft
- Sagen, was du für das Resultat «besucht» brauchst
- KI-Werkzeuge so einsetzen, wie es die Regeln verlangen
:::

## Das Praktikum im Überblick

In diesem Praktikum stellst du das Mitgliederportal von Wolkenwerk Bern auf AWS bereit und betreibst es. Du arbeitest in deinem Learner Lab, das dir ein eigenes AWS-Konto mit einem Budget gibt. Jeder Teil fügt dem Portal etwas hinzu. Netz, Server und Datenbanken richtest du zuerst in der Konsole und mit der AWS CLI ein, damit du jeden Baustein einmal von Hand kennenlernst. Ab Teil 5 beschreibst du alles mit OpenTofu als Code.

| Teil | Das machst du | Auftrag |
|---|---|---|
| 0 Start | Du lernst das Learner Lab kennen, richtest die Werkzeuge auf deinem Laptop ein und legst dein Abgabe-Repo an. | Auftrag 0 «Arbeitsplatz einrichten» |
| 1 Grundlagen | Du klärst, wo die Daten der Mitglieder lägen, wer wofür verantwortlich ist, was der Betrieb kostet und was das Recht erlaubt. | Auftrag 1 «Entscheidungsgrundlage für den Vorstand» |
| 2 Netzwerk und Compute | Das Portal läuft in einer eigenen VPC auf einem Server, erreichbar über HTTP und Session Manager. | Auftrag 2 «Portal im eigenen Netz» |
| 3 Speicher und Datenbanken | Das Portal legt Dateien in S3 und seine Daten in einer Datenbank von RDS ab, die aus dem Internet niemand erreicht. | Auftrag 3 «Daten des Portals» |
| 4 Skalierung und Verfügbarkeit | Hinter einem Load Balancer wächst das Portal unter Last und übersteht den Ausfall eines Servers. | Auftrag 4 «Generalversammlung online» |
| 5 Infrastruktur als Code | Du beschreibst alles bisher Gebaute mit OpenTofu und baust es mit einem Befehl ab und wieder auf. | Auftrag 5 «Portal als Code» |
| 6 Container und Serverless | Das Portal zieht in Container auf ECS mit Fargate, kleine Aufgaben laufen als Funktionen in Lambda. | Auftrag 6 «Portal in Containern und Funktionen» |
| 7 Betrieb | Logs, ein Audit-Trail, Verschlüsselung und ein getestetes Backup machen das Portal betriebsbereit. Die Analyse der Kosten folgt zu Beginn des Projekts. | Auftrag 7 «Betriebsbereit» |

Nach den Aufträgen setzt du ein Projekt um. Du wählst eine von vier Projektideen aus dem Fall oder schlägst ein eigenes Projekt vor. Die Abbildung zeigt, wie Aufträge und Projekt zusammen das Resultat ergeben.

![Der Weg durch das Praktikum in drei Stufen. Oben steht der Pflichtteil mit acht Teilen von 0 Start bis 7 Betrieb. Jeder Teil schliesst mit einem Auftrag ab, der bestanden oder nicht bestanden ist. Darunter steht das Projekt mit den vier Ideen A bis D und dem eigenen Projekt, das die Lehrperson bewilligt. Das Projekt bekommt eine Note. Zuunterst steht das Resultat besucht, wenn alle Aufträge bestanden sind und die Projektnote mindestens 4,0 beträgt. Achte darauf, dass nur das Projekt eine Note bekommt.](../../../assets/figures/de/p0c1-course.svg)

## So lernst du in diesem Praktikum

Jedes Kapitel beginnt mit einer Nachricht aus der Genossenschaft. Danach folgen die Lernziele, die Erklärung mit Abbildungen und Befehlen und am Ende Übungen in deinem Learner Lab. Eine Übung ist kurz und angeleitet, ihre Lösung klappst du erst auf, wenn du es selbst versucht hast. Jeder Teil schliesst mit einem Auftrag ab. Er leitet dich weniger an und verlangt eigene Entscheidungen. Für das Resultat zählen nur die Aufträge, die Übungen bereiten dich auf sie vor. Auf der letzten Seite jedes Teils prüfst du mit einem Kompetenzraster selbst, was du kannst.

Jeder Teil hat einen Kern, den du im Unterricht durcharbeitest. Die Seite des Auftrags nennt gleich zu Beginn den Weg durch den Kern. Er führt die Abschnitte, Übungen und Schritte des Auftrags in der Reihenfolge der Sitzung auf. Übungen und Fragen mit dem Zusatz «Vertiefung» gehen über den Kern hinaus, ebenso Abschnitte und Kapitel, die mit einem Hinweis darauf beginnen. Für den Auftrag brauchst du sie nicht. Sie führen ein Thema weiter, wenn du es genauer verstehen willst.

Wo ein Kapitel an den Kurs CC anknüpft, verweist ein Kasten «Bezug zu CC» auf das passende Kapitel. Dort siehst du, wie AWS eine Idee umsetzt, die du in der eigenen Cloud von Hand gebaut hast. Jedes Kapitel ist aber auch ohne CC verständlich. Die Seite [Bezug zu CC](../../reference/cc/) stellt alle diese Verweise in einer Tabelle zusammen.

In der Gruppe «Nachschlagen» am Ende der Navigation findest du ausserdem die Regeln des Learner Labs, das Glossar und das freiwillige Angebot zur Zertifizierung Cloud Practitioner.

## Aufträge und Projekt

Jeder Auftrag nennt seine Anforderungen, einen Check und eine bis drei Fragen. Der Check ist ein Python-Skript des Kurses. Er läuft in CloudShell, liest dein Konto nur und schreibt einen Bericht mit deinem persönlichen Code und einem Hash. Den Bericht und deine Antworten legst du in dein Abgabe-Repo und setzt ein Git-Tag, damit ist der Auftrag abgegeben. Bis zur Frist deiner Lehrperson darfst du ihn verbessern und neu abgeben.

Mit dem Projekt darfst du beginnen, bevor alle Aufträge bestanden sind. Bei der Abgabe des Projekts müssen sie es aber sein. Statt eines Gesprächs zeigst du dein Projekt in einem Screencast von höchstens fünf Minuten. Wie die Projektideen aussehen, beschreibt [Das Projekt](../../project/overview/). Wie das Projekt bewertet wird, steht unter [Bewertung](../../project/assessment/).

Besucht hast du das Praktikum, wenn alle deine Aufträge bestanden sind und dein Projekt mindestens die Note 4,0 erreicht. Aufträge und Projekt löst du allein. Gemeinsam lernen und zusammen Fehler suchen ist erwünscht, umsetzen und abgeben tust du selbst.

## Der Fall

Wolkenwerk Bern ist eine junge Genossenschaft. Kleine Organisationen aus der Region haben sie gegründet, weil sie eine Cloud wollen, deren Daten in der Schweiz und unter ihrer eigenen Kontrolle bleiben. Die meisten Aufträge bringt dir die Geschäftsführerin Simone Wyss, die Fragen des Vorstands stellt sein Präsident Beat Kläy. Die Genossenschaft und alle Personen sind erfunden.

Die ersten vier Mitglieder haben unterschiedliche Anforderungen. Die Praxis Rosenweg führt Patientendaten und untersteht dem Berufsgeheimnis. Die Treuhand Aaregg hat am Monatsende und in der Steuersaison viel mehr Last als sonst. Das Veloatelier Matte verkauft über einen Webshop, der an Frühlingssamstagen überläuft. Die Gemeinde Hinterbüel braucht verlässliche Schalterdienste und hat ein festes Budget.

Die Genossenschaft betreibt eine eigene Cloud. Für Lastspitzen und einen zweiten Standort prüft sie nun AWS als öffentliche Cloud. Die Patientendaten der Praxis Rosenweg bleiben wegen des Berufsgeheimnisses in der eigenen Cloud. Für die anderen Mitglieder soll das Plattform-Team zeigen, was AWS kann, was es kostet und wo seine Grenzen liegen. Geprüft wird das am Mitgliederportal der Genossenschaft, einer kleinen Webanwendung des Kurses in Python. Sie zeigt Mitteilungen, die Liste der Mitglieder und ihre Dateien. Das Portal startet in Teil 2 auf einem einzigen Server und läuft in Teil 6 in Containern und Funktionen.

:::cc
CoE läuft parallel zum Kurs CC. Dort baust du die eigene Cloud von Wolkenwerk Bern auf drei Servern auf, siehe [Kursüberblick](https://cc.ndum.ch/start/overview/). Hier prüfst du, was die Genossenschaft davon in eine öffentliche Cloud auslagern könnte.
:::

## KI-Werkzeuge

Du darfst KI-Assistenten in den Aufträgen und im Projekt verwenden, etwa für Befehle der AWS CLI, Code für OpenTofu oder die Fehlersuche. Gib an, wofür du sie eingesetzt hast, bei einem Auftrag am Ende deiner Antworten in `answers.md`, im Projekt in der README. Gib nur ab, was du selbst erklären kannst. Im Screencast des Projekts zeigst und begründest du deine Lösung in eigenen Worten.

Einem KI-Agenten, der selbständig Befehle ausführt, gibst du keine Zugangsdaten deines Learner Labs. Er kann in kurzer Zeit Ressourcen anlegen, die dein Budget aufbrauchen. Überschreitest du das Budget, wird dein Konto deaktiviert und alles darin geht verloren.
