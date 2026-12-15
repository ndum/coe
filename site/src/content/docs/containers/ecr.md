---
title: Container und ECR
description: Das Dockerfile des Portals, Schichten und Cache, der Bau in CloudShell, ein privates Repository in ECR mit unveränderlichen Tags, Lifecycle Policy und Scan, Anmelden und Pushen.
sidebar:
  order: 1
---

:::message[Simone Wyss]
«Die Mitglieder wünschen sich öfter etwas Neues im Portal. Jede neue Version heisst bei dir neue Instanzen. Bis die laufen, vergehen Minuten. Man hat mir gesagt, mit Containern gehe das in Sekunden. Zeig mir, was dahintersteckt.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Ein Image aus einem Dockerfile bauen und seine Schichten erklären
- Ein privates Repository in ECR mit unveränderlichen Tags anlegen
- Alte Images mit einer Lifecycle Policy aufräumen
- Ein Image in CloudShell bauen und nach ECR pushen
- Die Befunde eines Scans einordnen
:::

:::cc
In CC hast du VMs und Container verglichen, siehe [VMs und Container](https://cc.ndum.ch/basics/virtualization/#vms-und-container). Der Webshop lief als Image aus der Registry von GitHub auf k3s, siehe [Der Webshop](https://cc.ndum.ch/platform/gitops/#der-webshop). In Teil 6 übernimmt ECR die Rolle der Registry und ECS mit Fargate die von k3s.
:::

## Container statt Instanzen

Bis jetzt startete jede Instanz des Portals ein frisches Amazon Linux. Das Skript der User Data installierte Python, legte eine virtuelle Umgebung an, lud die Pakete mit `pip` und holte die Zertifikate von RDS. Erst danach beantwortete die Instanz die erste Anfrage. Jede neue Version und jede Ersatzinstanz wiederholte diese Arbeit.

Ein Container bringt das alles schon mit. Er ist ein Prozess mit eigener Sicht auf Dateisystem, Netz und Prozesse und teilt sich den Kernel mit dem Rechner, auf dem er läuft. Sein Dateisystem stammt aus einem **Image**. Du baust es einmal und startest es danach überall gleich, auf deinem Laptop, in CloudShell und in AWS. Scheitert eine Installation, merkst du es beim Bau und nicht erst beim Start einer Instanz. Eine neue Version des Portals ist ein neues Image.

## Das Dockerfile des Portals

Das Kursrepo enthält im Ordner `apps/portal` ein Dockerfile. Es beschreibt Schritt für Schritt, wie das Image entsteht:

::code{file="apps/portal/Dockerfile"}

`FROM` wählt das Basis-Image, hier das offizielle Image von Python 3.14 in der schlanken Variante auf Debian. `COPY` und `RUN` kopieren zuerst nur `requirements.txt` und installieren die Pakete. Erst danach folgt der Code des Portals. `ADD` lädt die Zertifikate von RDS herunter, mit denen das Portal die Datenbank erkennt. `USER 10001` lässt das Portal ohne Rechte von root laufen. `ENV` setzt den Port 8080 und die Pfade, `EXPOSE` dokumentiert den Port. `CMD` startet gunicorn, das seine Einstellungen aus `gunicorn.conf.py` liest.

Jeder Schritt, der Dateien ändert, legt eine **Schicht** über die vorherige. Docker merkt sich die Schichten. Änderst du nur `portal.py`, baut Docker ab dem Schritt `COPY portal.py` neu und nimmt alles darunter aus dem Cache. Darum stehen die Pakete vor dem Code. Sie ändern sich selten und brauchen beim Bau am meisten Zeit.

![Links steht CloudShell. Dort liegt das Dockerfile des Portals im Kursrepo unter apps/portal. Der Befehl docker build macht daraus das Image coe-abc-portal:1.0.0. Das Image besteht aus Schichten, von unten nach oben das Basis-Image python:3.14-slim, die Pakete aus requirements.txt, die Zertifikate von RDS und der Code des Portals. Obenauf liegen die Einstellungen, Benutzer 10001, Port 8080 und der Befehl gunicorn. In der Mitte nimmt das Repository coe-abc-portal in ECR das Image mit docker push an. Seine Tags sind unveränderlich. Jedes neue Image prüft ein Scan, alte Images räumt eine Lifecycle Policy weg. Rechts holt ein Task auf Fargate das Image über seine öffentliche Adresse und startet daraus einen Container. Achte darauf, dass in ECR nur Schichten landen, die das Repository noch nicht hat.](../../../assets/figures/de/p6c1-image.svg)

## Bauen in CloudShell

In CloudShell ist Docker schon installiert. Im Test vom 13. Dezember 2026 meldete die Umgebung zwei vCPUs und 3,7 GB Arbeitsspeicher, das reicht für das Portal. Ein Build des Portals dauerte dort 26 Sekunden. Dauerhaft bleibt nur dein Home-Verzeichnis mit 1 GB. Images liegen ausserhalb davon und sind nach dem Ende der Sitzung weg. Das ist kein Verlust, denn das fertige Image liegt dann schon in ECR.

```bash
cd ~/coe && git pull
docker build --provenance=false -t coe-abc-portal:1.0.0 apps/portal
docker images coe-abc-portal
```

Der erste Bau dauert weniger als eine Minute. Das Image ist ausgepackt rund 190 MB gross. `--provenance=false` verhindert, dass Docker eine Beschreibung des Baus als zweites Manifest anhängt. ECR würde sie als eigenes Artefakt ohne Tag anzeigen.

Ein Tag wie `1.0.0` nennt die Version. Den Namen `latest` vermeidest du. Er sagt nicht, welche Version läuft. Nach jedem Push zeigt er auf ein anderes Image.

::::exercise[Portal im Container (Vertiefung)]
Starte das Image in CloudShell mit `docker run -d --name portal -p 8080:8080 coe-abc-portal:1.0.0`. Rufe `curl -s localhost:8080/status` auf und finde mit `docker exec portal id` heraus, unter welchem Benutzer das Portal läuft. Wo speichert das Portal jetzt Mitglieder, Dateien und Ereignisse? Lösche den Container danach mit `docker rm -f portal`.

:::solution
`/status` meldet `"status":"ok"`, als Datenbank `sqlite`, für die Dateien `local` und für die Ereignisse `off`. Als Name der Instanz steht der Name des Containers da, als Zone `local`. Ohne die Umgebungsvariablen für RDS, S3 und DynamoDB legt das Portal seine Daten unter `/tmp/portal` im Container ab. Sie verschwinden mit dem Container. `id` zeigt `uid=10001`. Das Portal läuft also nicht als root.
:::
::::

## Das Repository in ECR

Amazon ECR (Elastic Container Registry) speichert Images in privaten Repositories deines Kontos. Für das Portal legst du eines an:

```bash
aws ecr create-repository --repository-name coe-abc-portal \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true \
  --tags Key=course,Value=coe Key=owner,Value=abc Key=part,Value=6
```

Das Repository entsteht mit der CLI und nicht im Code von OpenTofu. Es muss jeden `tofu destroy` überstehen, so wie der Bucket mit dem State. Löschte OpenTofu es beim Abbau, wären alle Images weg. Der nächste Aufbau fände kein Image zum Starten. Der Code liest das Repository später nur, mit einer Data Source.

`IMMUTABLE` macht die Tags unveränderlich. Unter `1.0.0` liegt dann für immer dasselbe Image. Pushst du ein anderes Image unter einem Tag, das schon existiert, lehnt ECR es ab:

```text
The image tag '1.0.0' already exists in the 'coe-abc-portal' repository and cannot be overwritten because the tag is immutable.
```

Dasselbe Image unter demselben Tag nimmt ECR dagegen ohne Fehler an. Eine neue Version bekommt ein neues Tag wie `1.0.1`. So weisst du bei jedem Task, welcher Code darin läuft. Bei Bedarf kehrst du zu einer früheren Version zurück.

### Lifecycle Policy

Jede Version bleibt im Repository, bis du sie löschst. Eine Lifecycle Policy räumt für dich auf. Die Regeln im Ordner `examples/ecr` löschen Images ohne Tag nach einem Tag und behalten sonst die fünf neusten:

::code{file="examples/ecr/lifecycle.json"}

```bash
aws ecr put-lifecycle-policy --repository-name coe-abc-portal \
  --lifecycle-policy-text file://$HOME/coe/examples/ecr/lifecycle.json
```

ECR wendet die Regeln mit etwas Verzögerung an, meist innert eines Tages.

## Anmelden und pushen

Docker meldet sich bei ECR mit einem Passwort an, das die CLI holt und das zwölf Stunden gilt. Die Adresse der Registry enthält deine Konto-ID und die Region:

```bash
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGISTRY=$ACCOUNT.dkr.ecr.us-east-1.amazonaws.com
aws ecr get-login-password | docker login --username AWS --password-stdin $REGISTRY
docker tag coe-abc-portal:1.0.0 $REGISTRY/coe-abc-portal:1.0.0
docker push $REGISTRY/coe-abc-portal:1.0.0
aws ecr describe-images --repository-name coe-abc-portal \
  --query 'imageDetails[].[imageTags[0],imageSizeInBytes,imagePushedAt]' --output table
```

`docker tag` gibt dem Image einen zweiten Namen mit der Adresse des Repositorys. `docker push` lädt nur Schichten hoch, die ECR noch nicht hat. Im Test dauerte der Push weniger als fünf Sekunden. ECR speichert das Image komprimiert mit 79 MB. Kostenpflichtig ist nur dieser Speicher, den AWS pro GB und Monat verrechnet.

Das Recht zum Pushen hast du in CloudShell, weil die CLI dort mit deiner Rolle im Lab arbeitet. `LabRole` darf ECR nur lesen. Für die Tasks in [Kapitel 6.2](../fargate/) genügt das, denn sie holen das Image nur ab.

## Der Scan

Mit `scanOnPush=true` prüft ECR jedes neue Image auf bekannte Schwachstellen. Dieser einfache Scan kostet nichts und läuft für jedes Image höchstens einmal in 24 Stunden. Er vergleicht die Pakete des Betriebssystems im Image mit öffentlichen Listen von Schwachstellen (CVE). Pakete, die `pip` installiert hat, prüft erst der kostenpflichtige erweiterte Scan mit Amazon Inspector.

```bash
aws ecr describe-image-scan-findings --repository-name coe-abc-portal --image-id imageTag=1.0.0 \
  --query 'imageScanFindings.findings[].[severity,name,attributes[?key==`package_name`].value|[0]]' --output table
```

Im Test lag das Ergebnis zwölf Sekunden nach dem Push vor. Es meldete fünf hohe und drei mittlere Befunde, alle in Paketen von Debian im Basis-Image, etwa in `util-linux` und `perl`. `aws ecr describe-images` zeigt beim einfachen Scan keinen Status an. Fragst du direkt nach dem Push nach den Befunden, meldet ECR `ScanNotFoundException`. Warte dann eine Minute.

Ein Befund heisst nicht, dass das Portal angreifbar ist. Du prüfst, ob das betroffene Programm im Container überhaupt läuft und ob ein Angreifer es erreicht. Behoben ist er erst, wenn Debian ein korrigiertes Paket liefert und du das Image mit `docker build --pull` neu baust. Das neue Image bekommt ein neues Tag.

::::exercise[Unveränderliche Tags (Vertiefung)]
Baue das Image mit `docker build --no-cache --provenance=false -t coe-abc-portal:1.0.0 apps/portal` neu und pushe es wieder unter `1.0.0`. Was meldet ECR? Pushe es danach unter `1.0.1` und lass dir die Images im Repository anzeigen.

:::solution
Der neue Bau ergibt ein anderes Image mit anderem Digest, weil Docker die Pakete neu herunterlädt und jede Schicht neue Zeitstempel trägt. ECR lehnt den Push unter `1.0.0` ab, das Tag ist unveränderlich. Unter `1.0.1` nimmt ECR das Image an, `describe-images` zeigt danach zwei Images. Hast du das Image nicht neu gebaut, nimmt ECR den Push unter `1.0.0` an, weil es dasselbe Image ist.
:::
::::

::::exercise[Befunde einordnen (Vertiefung)]
Lass dir die Befunde deines Images mit `describe-image-scan-findings` anzeigen. Wähle einen Befund der Stufe `HIGH`, öffne seine Beschreibung über das Feld `uri` und beurteile, ob er das Portal betrifft.

:::solution
Die Antwort hängt vom Befund ab. Im Test betraf ein hoher Befund das Programm `nsenter` aus `util-linux`. Ein Angreifer müsste schon auf dem Rechner angemeldet sein. Zusätzlich müsste jemand mit Rechten von root `nsenter` mit `--join-cgroup` gegen dessen Container aufrufen. Das Portal ruft `nsenter` nie auf und läuft ohne root. Das Risiko ist gering, das Paket bleibt aber auf der Liste, bis ein neues Basis-Image es behebt.
:::
::::
