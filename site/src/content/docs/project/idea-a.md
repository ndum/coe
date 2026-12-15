---
title: Webshop für Lastspitzen (Idee A)
description: Der Webshop des Veloateliers Matte läuft in zwei Zonen und wächst an einem Frühlingssamstag mit. Neue Versionen ohne Unterbruch und der Ausfall einer Zone sind Erweiterungen.
sidebar:
  label: Idee A
  order: 3
---

:::message[Veloatelier Matte]
«Samstags um zehn geht es los. Unter der Woche kommt der Shop mit wenig aus, an einem Samstag im Frühling muss er auch über Mittag schnell bleiben. Neue Versionen sollen online gehen, ohne dass jemand eine Fehlermeldung sieht. Und fällt bei AWS ein Rechenzentrum aus, soll der Shop weiterlaufen.»
:::

Idee A bringt den Webshop des Veloateliers auf EC2. Die Server laufen in privaten Subnetzen zweier Zonen hinter einem Load Balancer, die Datenbank liegt in eigenen Subnetzen. Eine Auto Scaling Group passt die Zahl der Server dem Samstag an. Als Erweiterungen spielst du eine neue Version mit einer zweiten Gruppe ein oder stellst den Ausfall einer Zone nach, indem du ihr Subnetz sperrst.

Netz, Load Balancer, Auto Scaling und Datenbank hast du in Teil 5 schon als Code gebaut. Idee A geht weiter. Die Server bekommen keine öffentlichen Adressen mehr, jede Zone braucht deshalb ihren eigenen Weg ins Internet. Die Gruppe wächst nach Plan und nach Last.

## Ziel

Am Ende zeigst du dem Veloatelier drei Dinge. Der Shop läuft in zwei Zonen. Er hält einen Samstag im Zeitraffer aus und du kennst seine Antwortzeiten über Mittag. Und fällt ein Server aus, erfährst du es per Mail. Mit den Erweiterungen zeigst du dazu, dass eine neue Version unter Last online geht oder dass der Shop den Ausfall einer Zone übersteht.

## Anwendung

Der Kurs liefert den Webshop im Ordner `apps/shop`. Er läuft wie das Portal mit Flask und gunicorn. Produkte, Warenkörbe und Bestellungen hält er in PostgreSQL. Ohne Datenbank legt er sie in SQLite auf dem Server ab, was nur für einen einzigen Server reicht. Seine Einstellungen liest er aus Umgebungsvariablen.

| Variable | Wirkung |
|---|---|
| `SHOP_DB_HOST` | Adresse der Datenbank |
| `SHOP_DB_SECRET` | ARN des Geheimnisses mit Benutzer und Passwort, etwa das Geheimnis, das RDS verwaltet |
| `SHOP_RELEASE` | Version `1.0` oder `1.1`, die zweite zeigt eine Frühlingsaktion |
| `SHOP_LANG` | Sprache `de` oder `en` |
| `WORK_MS` | Rechenzeit pro Seite in Millisekunden, damit im Lasttest die CPU der Server den Engpass bildet |
| `SHOP_CACHE_URL`, `SHOP_BUCKET`, `SHOP_DB_READ_HOST` | für die Erweiterungen, unten beschrieben |

Das Skript `apps/shop/deploy/user-data.sh` installiert den Shop beim ersten Start eines Servers aus dem Kursrepo. Es schreibt die Einstellungen nach `/etc/shop.env` und richtet den CloudWatch-Agenten ein, der das Log des Shops in die Log-Gruppe aus `SHOP_LOG_GROUP` schickt. Die Einstellungen stehen oben im Skript. In deiner Startvorlage füllst du sie mit `templatefile` aus deinem Code, wie in Teil 5 beim Portal.

Jede Antwort des Shops trägt die Header `X-Shop-Instance`, `X-Shop-Zone` und `X-Shop-Version` und am Fuss jeder Seite stehen Version, Server und Zone. `/healthz` antwortet, solange der Prozess läuft. `/status` prüft dazu die Datenbank und meldet `ok` oder `degraded`.

## Zielarchitektur

![Oben stehen die Kundinnen und Kunden mit ihren Browsern und der Lastgenerator load.py. Sie erreichen den Load Balancer coe-abc-shop. Sein Listener verteilt die Anfragen nach den Gewichten der Gruppen blue und green. Darunter liegen die Zonen us-east-1a und us-east-1b, jede mit drei Subnetzen. Im öffentlichen Subnetz steht das NAT-Gateway der Zone, darüber laden die Server Pakete und den Shop. Im Subnetz des Shops laufen die Server der Gruppe blue mit Version 1.0. Die Gruppe green hat bis zum nächsten Release keine Server, sie ist gestrichelt. Auf dem Subnetz des Shops in us-east-1a liegt im Ausfalltest eine Network ACL, die allen Verkehr sperrt. Im Subnetz der Datenbank von us-east-1a läuft die Datenbank coe-abc-shop, die Server beider Zonen schreiben in sie. In us-east-1b bleibt das Subnetz der Datenbank frei für den Standby der Erweiterung Multi-AZ. Rechts liegt, was für die ganze Region gilt. Das sind Auto Scaling mit dem Zeitplan für den Samstag und Target Tracking, CloudWatch mit drei Alarmen, Dashboard und Logs, Secrets Manager mit dem Passwort der Datenbank und der State im Bucket coe-abc-tfstate-<Konto>.](../../../assets/figures/de/project-a-architecture.svg)

Das Bild zeigt die Idee mit den Erweiterungen Blau/Grün und Ausfall einer Zone. Der Kern hat nur die Gruppe blue und keine Network ACL.

Jede Zone hat drei Subnetze. Im öffentlichen Subnetz stehen der Load Balancer und das NAT-Gateway der Zone. Im Subnetz des Shops laufen die Server, im Subnetz der Datenbank RDS. In welcher der beiden Zonen die Datenbank läuft, wählt RDS selbst, im Test war es us-east-1b. Jedes private Subnetz des Shops hat seine eigene Routentabelle mit dem NAT-Gateway seiner Zone. Fällt eine Zone aus, behalten die Server der anderen Zone so ihren Weg ins Internet. Die Datenbank braucht keinen.

Ein einziges NAT-Gateway kostet weniger. Fällt aber seine Zone aus, verlieren auch die Server der anderen Zone den Weg ins Internet und neue Server können sich nicht mehr installieren. Diese Variante ist deshalb nur mit einer Begründung in der README erlaubt. Ein regionales NAT-Gateway ist die dritte Möglichkeit. AWS verteilt es selbst auf die Zonen, in denen Server laufen. Bis es eine neue Zone bedient, vergehen laut AWS im Mittel 15 bis 20 Minuten und höchstens eine Stunde, so lange leitet es ihren Verkehr über eine andere Zone.

## Kern in zwei Terminen

Der Kern von Idee A beginnt mit den Modulen `network`, `data` und `app` aus Teil 5, aus deinem Code mit dem Tag `part5` oder aus `examples/tofu/modules`. Das Netz bekommt eine dritte Schicht von Subnetzen für die Datenbank und ein NAT-Gateway pro Zone mit eigener Routentabelle. Die Datenbank des Shops startet leer, der Shop legt seine Tabellen beim ersten Start selbst an. Die Startvorlage installiert den Shop statt des Portals, die Gruppe läuft in den privaten Subnetzen und bekommt geplante Aktionen für den Samstag. Dazu kommen eine Log-Gruppe für den CloudWatch-Agenten und der Alarm auf ungesunde Server mit seinem Topic aus Auftrag 5. Blau/Grün und der Ausfall einer Zone sind Erweiterungen.

Dein Projekt ist fertig, wenn es diese Abnahmekriterien erfüllt:

1. Der Shop läuft auf Servern ohne öffentliche Adresse in zwei Zonen hinter einem Load Balancer. Die Datenbank liegt in eigenen privaten Subnetzen. Alles entsteht aus deinem Code, jede Ressource trägt `part=project`.
2. Jede Zone hat einen eigenen Weg ins Internet, ein NAT-Gateway pro Zone oder ein regionales NAT-Gateway.
3. Eine geplante Aktion hebt das Minimum der Gruppe vor der Öffnung an, Target Tracking passt die Gruppe an die Last an. Die Gruppen erlauben zusammen höchstens neun Server.
4. Im Samstag im Zeitraffer mit `--peak 40 --think 0.5` und `WORK_MS=50` bleibt das p95 der Antwortzeit zwischen 12 und 14 Uhr unter 800 ms und höchstens 1 % der Anfragen scheitern.

Die Kriterien 1 bis 3 prüft der Check mit `--idea a`. Kriterium 4 ist dein Test, ein Lauf von `load.py` mit zwei Grenzen. Wie er abläuft, steht unter [Der Samstag im Zeitraffer](#der-samstag-im-zeitraffer). Seine Zusammenfassung belegt das Ergebnis in deiner README.

Den Alarm auf ungesunde Server löst du nach dem Samstag aus wie im Ausfalltest von Teil 4. Halte den Shop auf einem Server an. Der Server läuft weiter, beantwortet aber keine Anfragen mehr:

```bash
ID=$(aws autoscaling describe-auto-scaling-groups --auto-scaling-group-names <Name der Gruppe> \
  --query 'AutoScalingGroups[0].Instances[0].InstanceId' --output text)
aws ssm send-command --instance-ids $ID --document-name AWS-RunShellScript \
  --parameters 'commands=["systemctl stop shop"]' --query Command.Status --output text
```

Der Load Balancer nimmt den Server nach zwei fehlgeschlagenen Health Checks aus der Rotation. Die Gruppe ersetzt ihn, der Alarm meldet sich erst danach. Im Test vom 14. Dezember 2026 kam er nach gut dreieinhalb Minuten, als der neue Server schon fast gesund war. Er meldet sich auch, wenn die Gruppe einen neuen Server startet, denn ein Server gilt während seiner Installation gut eine Minute lang als krank. Für den Screencast stoppst du den Shop deshalb erst, wenn alle Alarme wieder OK zeigen.

Am Ende des ersten Termins baut `tofu apply` den Kern und der Check mit `--idea a` erfüllt seine Zeilen. Im zweiten Termin folgen der Samstag, der Alarm und der Screencast.

## Pflichtblöcke

| Block | Bei Idee A |
|---|---|
| 1 Alles in OpenTofu | Netz, Load Balancer, Gruppe, Datenbank, Alarm und Log-Gruppe entstehen aus deinem Code. Den Bucket für die Bilder der Erweiterung legst du mit der CLI an. |
| 2 Zugriff | Die Server haben keine öffentliche Adresse und nehmen nur Anfragen des Load Balancers an. Die Datenbank nimmt nur Verbindungen der Server an, ihr Passwort liegt in Secrets Manager. |
| 3 Datenspeicher mit Backup | Backups der Datenbank, im Test reichen sieben Tage. |
| 4 Alarm und Logs | Ein Alarm auf ungesunde Server meldet sich bei einem Topic. Der CloudWatch-Agent schickt das Log des Shops in eine Log-Gruppe mit Aufbewahrung. |
| 5 Test | Der Samstag im Zeitraffer, mit `load.py` gemessen. |
| 6 Kosten | Die Schätzung nennt einen Monat mit vier Samstagen im Frühling. Daneben stehen die gemessenen Kosten im Lab. |
| 7 Dokumentation und Screencast | Die README enthält die Messwerte des Samstags. Der Screencast zeigt das Ergebnis des Samstags und die Mail des Alarms. |

## Der Samstag im Zeitraffer

`load.py` im Ordner `apps/shop` spielt einen Samstag im Frühling in 20 Minuten durch. Ab 9 Uhr kommen erste Kundinnen und Kunden, um 10 Uhr öffnet der Shop und die Last springt auf die Hälfte der Spitze. Zwischen 12 und 14 Uhr ist am meisten los, bis 17 Uhr wird es wieder ruhiger. Jede simulierte Person hat ihr eigenes Cookie, schaut Produkte an, legt manche in den Warenkorb und bestellt ab und zu. Das Skript braucht nur die Standardbibliothek von Python und läuft deshalb auch in CloudShell. Für Kriterium 4 startest du es dort, in us-east-1. Vom Laptop aus misst es vor allem den Weg über den Atlantik, im Test vom 14. Dezember 2026 ein p95 von 908 ms, während der Load Balancer selbst 336 bis 367 ms mass:

```bash
python3 load.py http://<Adresse des Load Balancers> --peak 40 --think 0.5
```

`--peak` ist die Zahl der Personen in der Spitze, `--think` die Zeit in Sekunden, die eine Person zwischen zwei Seiten wartet. Alle zehn Sekunden zeigt das Skript die Uhrzeit des Samstags, die Zahl der Personen, die Anfragen pro Sekunde, den Anteil der Fehler, p50 und p95 der Antwortzeit und welche Server, Zonen und Versionen geantwortet haben. Am Ende fasst es den ganzen Samstag und die Spitze zusammen. Diese Zusammenfassung belegt in deiner README das Abnahmekriterium 4.

An einem echten Samstag hebt eine geplante Aktion mit `recurrence` in der Zeitzone `Europe/Zurich` das Minimum vor 10 Uhr an, eine zweite senkt es nach Ladenschluss. Für den Test brauchst du zwei weitere Aktionen mit `start_time`. Die erste hebt das Minimum einige Minuten nach deinem `tofu apply` an, die zweite senkt es 25 Minuten später wieder. Starte `load.py` eine Minute nach der ersten Aktion, dann ist der zusätzliche Server um 10 Uhr bereit. Setze in jeder Aktion `desired_capacity = -1`. Ohne diese Angabe schickt der Provider einen Wunsch von 0 und AWS lehnt die Aktion ab, weil der Wunsch unter dem neuen Minimum liegt.

Im Test vom 11. Dezember 2026 hob die Aktion das Minimum von zwei auf drei Server, der dritte Server war 1 Minute 41 Sekunden später gesund. In der Spitze mit 40 Personen und 53 Anfragen pro Sekunde lag die CPU der drei Server im Mittel bei 56 %. `load.py` mass für die Spitze ein p95 von 586 ms und über den ganzen Samstag mit knapp 45’000 Anfragen eine einzige fehlgeschlagene Anfrage. Target Tracking startet einen Server erst, wenn die CPU drei Minuten lang über dem Ziel liegt. Der vierte Server war deshalb erst sechs Sekunden vor dem Ende der Spitze bereit. Im Zeitraffer steht eine Minute für 24 Minuten des Samstags, die Spitze trägt deshalb die geplante Aktion. An einem echten Samstag fallen drei Minuten kaum ins Gewicht.

Auch die Datenbank lag in der Spitze bei 55 % CPU, fast so hoch wie die Server, denn der Shop öffnet für jede Abfrage eine eigene Verbindung. Mit deutlich mehr Personen wird sie zum Engpass, den weitere Server nicht beheben. Dagegen helfen die Erweiterungen Cache und Lesereplik.

## Neue Version ohne Unterbruch

Dieser Abschnitt gehört zur Erweiterung Blau/Grün. Ausserhalb des Labs ersetzt der Instance Refresh von Auto Scaling die Server einer Gruppe nach und nach durch Server mit der neuen Startvorlage. Das Learner Lab sperrt ihn, wie du in [Kapitel 4.2](../../scaling/auto-scaling/) gesehen hast. Du bringst eine neue Version deshalb mit Blau/Grün online. Zwei Gruppen, blue und green, haben je ihre eigene Startvorlage und ihre eigene Zielgruppe. Der Listener des Load Balancers verteilt die Anfragen nach Gewichten auf die beiden Zielgruppen. Eine Variable in deinem Code legt für jede Farbe die Version, die Zahl der Server und das Gewicht fest. Eine Gruppe ohne Server hat das Maximum 0 und weder Zeitplan noch Target Tracking.

Während des ganzen Releases läuft `load.py` mit gleichbleibender Last, etwa mit `--users 8 --think 0.5 --minutes 15`. Seine Zeilen zeigen die Anteile der Versionen und jeden Fehler.

1. Gib der freien Farbe die neue Version und zwei Server, aber das Gewicht 0. Wende den Code an und warte, bis beide Server in ihrer Zielgruppe gesund sind.
2. Prüfe die neue Version, bevor die Kundschaft sie sieht. Eine Regel des Listeners leitet Anfragen mit dem Header `X-Shop-Color: green` direkt an green weiter, so wie `curl -s -H "X-Shop-Color: green" http://<Adresse>/status`.
3. Setze das Gewicht der neuen Farbe auf 100 und das der alten auf 0. Neue Anfragen gehen sofort an die neue Version.
4. Teste den Weg zurück. Tausche die Gewichte, prüfe die alte Version und wechsle danach wieder vor.
5. Setze die alte Farbe auf null Server. Ihre Gruppe bleibt stehen und nimmt den nächsten Release auf.

Im Test vom 11. Dezember 2026 lief der Release mit acht Personen und rund zwölf Anfragen pro Sekunde. Die beiden Server von green waren 72 Sekunden nach dem ersten `tofu apply` gesund. Jeder Wechsel der Gewichte dauerte mit `tofu apply` 14 Sekunden und schon im nächsten Abschnitt von zehn Sekunden antwortete nur noch die neue Version. Der ganze Release mit dem Weg zurück dauerte sechs Minuten und `load.py` zählte keine einzige fehlgeschlagene Anfrage. Der erste Schritt setzte auch das Minimum von blue zurück, das die geplante Aktion des Samstags angehoben hatte. Ein `tofu apply` setzt jede Grösse der Gruppe wieder auf den Wert in deinem Code. Weil die Gruppe blue nach dem Samstag noch vier Server hatte, liefen während des Releases sechs Server. Mit höchstens vier Servern pro Gruppe bleiben es auch im ungünstigsten Fall acht, eine Instanz unter der Grenze des Labs.

## Ausfall einer Zone

Dieser Abschnitt gehört zur Erweiterung «Ausfall einer Zone». Eine Zone von AWS kannst du nicht abschalten und das Lab sperrt Zonal Shift und den Fault Injection Service. Du stellst den Ausfall deshalb mit einer Network ACL nach. Eine ACL ohne eigene Regeln sperrt allen Verkehr in ein Subnetz hinein und aus ihm hinaus. Liegt sie auf dem Subnetz des Shops einer Zone, laufen die Server dort weiter, erreichen aber weder den Load Balancer noch die Datenbank noch das Internet. Eine Variable in deinem Code legt die ACL auf das Subnetz und nimmt sie wieder weg. Danach gilt für das Subnetz wieder die Standard-ACL der VPC, die allen Verkehr erlaubt. Die Datenbank bleibt erreichbar, auch wenn sie in der gesperrten Zone läuft. Den Ausfall ihrer Zone deckt die Erweiterung Multi-AZ ab.

1. Starte `load.py` mit gleichbleibender Last.
2. Lege die ACL auf das Subnetz des Shops in us-east-1a und notiere die Zeit. Ab hier läuft die Uhr.
3. Beobachte in den Zeilen von `load.py`, wie lange Anfragen scheitern und ab wann nur noch Server in us-east-1b antworten. In der Gruppe und im Dashboard siehst du, was Auto Scaling mit den Servern in us-east-1a macht.
4. Folge deinem Runbook, bis der Shop wieder mit der vollen Zahl von Servern läuft.
5. Nimm die ACL weg, hole die Zone zurück und prüfe, dass wieder Server in beiden Zonen antworten.

Im Test vom 11. Dezember 2026 liefen acht Personen mit rund zwölf Anfragen pro Sekunde und green hatte in jeder Zone einen Server. Nach dem Sperren scheiterten gut 40 Sekunden lang Anfragen, bis der Load Balancer den Server in us-east-1a nach zwei fehlgeschlagenen Health Checks nicht mehr verwendete. Danach antwortete der Server in us-east-1b allein und ohne Fehler. Die Gruppe ersetzte den kranken Server, aber wieder in us-east-1a, weil sie ihre Server gleichmässig auf ihre Zonen verteilt. Der neue Server erreichte weder das NAT-Gateway noch den Load Balancer und blieb krank. Nach der Karenzzeit von fünf Minuten ersetzte ihn die Gruppe durch den nächsten in derselben Zone. Erst als das Runbook us-east-1a aus den Subnetzen der Gruppe nahm, startete sie einen Server in us-east-1b und 98 Sekunden später war er gesund. Als die Zone zurückkam, verteilte die Gruppe ihre Server sofort wieder auf beide Zonen. Sie beendete dabei einen Server in us-east-1b, bevor der neue in us-east-1a gesund war. Eine Minute lang trug ein einziger Server die Last, ebenfalls ohne Fehler.

## Erweiterungen

Für eine Note über 5,0 baust du eine dieser Erweiterungen. Etwa eine Stunde brauchen diese drei, sie passen in den zweiten Termin, wenn dein Kern früh steht:

- Ausfall einer Zone. Eine Network ACL sperrt das Subnetz des Shops in einer Zone, wie es [Ausfall einer Zone](#ausfall-einer-zone) beschreibt. Nach höchstens zwei Minuten antwortet der Shop wieder ohne Fehler. Das Runbook in deiner README führt durch den Ausfall und zurück.
- Multi-AZ für die Datenbank. RDS hält einen Standby in der anderen Zone und wechselt bei einem Ausfall selbst dorthin. Du löst den Wechsel unter Last mit `aws rds reboot-db-instance --force-failover` aus und misst, wie lange Anfragen scheitern.
- Bilder aus S3. Die Produktbilder liegen in einem Bucket, den du mit der CLI anlegst, `SHOP_BUCKET` schaltet den Shop um. Er leitet den Browser dann mit einer signierten Adresse direkt zu S3. Du rechnest die Kosten für einen Samstag und zeigst, dass die Server keine Bilder mehr ausliefern.

Einen dritten Termin brauchen diese drei:

- Blau/Grün. Eine neue Version geht unter Last online und der Weg zurück zur alten Version ist getestet, wie es [Neue Version ohne Unterbruch](#neue-version-ohne-unterbruch) beschreibt. Dabei scheitern höchstens 0,1 % der Anfragen.
- Warenkörbe im Cache. Ein Valkey in ElastiCache mit TLS hält die Warenkörbe statt der Datenbank, `SHOP_CACHE_URL` schaltet den Shop um. Du vergleichst die CPU der Datenbank und das p95 in der Spitze des Samstags mit und ohne Cache.
- Lesereplik. Eine Replik der Datenbank beantwortet die Abfragen, die nur lesen, `SHOP_DB_READ_HOST` schaltet den Shop um. Du vergleichst die CPU der Datenbank und das p95 in der Spitze des Samstags mit und ohne Replik.

Im Test vom 11. Dezember 2026 stellte RDS die laufende Datenbank in acht Minuten auf Multi-AZ um, ohne dass eine Anfrage scheiterte. Der Cache in ElastiCache war nach knapp sieben Minuten bereit. Mit Cache und Bildern aus S3 sank das p95 bei acht Personen von rund 430 auf 280 ms, weil eine Seite mit dem Warenkorb keine Verbindung zur Datenbank mehr öffnet. Unter der Last der Spitze lag die CPU der Datenbank mit Cache bei 43 % statt 55 %. Beim Failover scheiterten Anfragen während rund 15 Sekunden, nach 18 Sekunden antwortete der Shop wieder ohne Fehler. Er öffnet für jede Abfrage eine neue Verbindung und erreicht deshalb die neue Datenbank, sobald ihr Name auf sie zeigt. Am 12. Dezember kam zum Cache die Lesereplik dazu. Unter der Last der Spitze sank die CPU der Datenbank auf 5 bis 8 % und die Replik trug die lesenden Abfragen mit rund 40 % CPU. Die beiden Server blieben mit über 70 % CPU der Engpass, das p95 lag bei 490 ms.

## Hinweise zum Learner Lab

- Pro Region laufen im Lab höchstens neun Instanzen gleichzeitig, weitere beendet das Lab sofort. Ab 20 gleichzeitig laufenden Instanzen sperrt AWS Academy das Konto und löscht alle Ressourcen darin. Deine Gruppen erlauben deshalb zusammen höchstens neun Server, mit Blau/Grün auch während eines Releases. Der Check zählt dafür die Maxima der Gruppen zusammen.
- Das Lab sperrt den Instance Refresh von Auto Scaling, Zonal Shift von Application Recovery Controller und den Fault Injection Service. Deshalb gibt es Blau/Grün und die Network ACL.
- NAT-Gateways und der Load Balancer laufen auch nach dem Ende einer Sitzung weiter und kosten. Die Server stoppt das Lab zwar, die Gruppe hält gestoppte Server aber für krank und startet neue. Beende deshalb jede Sitzung mit `tofu destroy`.
- Der Bucket für die Bilder der Erweiterung entsteht mit der CLI, wie alle Buckets im Kurs. `tofu destroy` lässt ihn stehen.
- Der erste Aufbau dauerte im Test 8 Minuten 20 Sekunden, davon brauchte die Datenbank 7 Minuten 43 Sekunden. Ein neuer Server war nach 70 bis 100 Sekunden gesund.
- Multi-AZ, ElastiCache und eine Lesereplik funktionieren im Lab. Die Umstellung der laufenden Datenbank auf Multi-AZ dauerte im Test acht Minuten, ein Valkey auf cache.t4g.micro knapp sieben Minuten und die Lesereplik acht Minuten.
- Von einer Datenbank, deren Passwort RDS in Secrets Manager verwaltet, legte RDS im Test keine Lesereplik an. Für die Replik setzt dein Code das Passwort deshalb selbst. Er holt ein zufälliges Passwort aus der ephemeren Ressource `aws_secretsmanager_random_password` und übergibt es mit `password_wo` an die Datenbank und mit `secret_string_wo` an ein eigenes Secret. Gib der Replik `storage_encrypted = true`, sonst will OpenTofu sie bei jedem Plan ersetzen.
- Beim Wechsel zum eigenen Passwort löscht RDS sein Secret sofort und laufende Server können sich bis zum nächsten Release nicht mehr anmelden. Baue die Datenbank deshalb gleich mit dem eigenen Passwort oder stelle in einem Wartungsfenster um.
- Ändert Target Tracking oder eine geplante Aktion die Grösse einer Gruppe, während `tofu apply` nach einer Änderung des Minimums auf ihre Server wartet, bricht das Apply nach zehn Minuten ab, obwohl die Gruppe gesund ist. Im Test geschah das an einem Samstagmorgen, nachdem die geplante Aktion die Gruppe auf drei Server gehoben hatte. Setze deshalb an jeder Gruppe `wait_for_capacity_timeout = "0"` und prüfe die Zielgruppe selbst.

## Kosten pro Sitzung

Im Betrieb mit zwei Servern machen die beiden NAT-Gateways den grössten Posten aus. Jedes kostet pro Stunde, dazu kommt seine öffentliche Adresse. Auch der Load Balancer mit seinen beiden Adressen, die Datenbank mit ihrem Speicher und jeder Server kosten pro Stunde. Multi-AZ und eine Lesereplik betreiben je eine weitere Instanz der Datenbank, die ebenfalls pro Stunde kostet. Den Cache rechnest du in deiner Schätzung mit dem Pricing Calculator. Beende jede Sitzung mit `tofu destroy`, denn NAT-Gateways und Load Balancer kosten auch ohne eine einzige Anfrage.
