---
title: Werkzeuge und Abgabe-Repo
description: VS Code, AWS CLI, Session Manager Plugin, OpenTofu, Git und Python auf deinem Laptop, Git Bash unter Windows, das Profil coe, CloudShell mit dem Kursrepo, der Check start und dein Abgabe-Repo.
sidebar:
  order: 3
---

:::message[Simone Wyss]
«Im Pilot arbeiten wir von unseren Laptops aus, so wie später im Betrieb. Richte deinen Arbeitsplatz so ein, dass jeder Befehl aus den Anleitungen bei dir läuft. Halte ausserdem fest, was du baust, damit der Vorstand es nachvollziehen kann.»
:::

:::goals
Nach diesem Kapitel kannst du:

- Die Werkzeuge des Kurses auf deinem Laptop installieren
- Die Zugangsdaten einer Sitzung mit dem Hilfsskript in das Profil `coe` schreiben
- CloudShell mit dem Kursrepo einrichten und den Check `start` ausführen
- Dein Abgabe-Repo anlegen und eine Abgabe mit einem Tag hochladen
:::

## Werkzeuge auf dem Laptop

Du arbeitest an drei Orten. Auf deinem Laptop schreibst du Code und schickst Befehle an dein Konto. In der Konsole und in CloudShell arbeitest du im Browser direkt im Learner Lab. Deine Abgaben landen in deinem Abgabe-Repo. Die Abbildung zeigt, wie diese Orte zusammenhängen.

![Dein Arbeitsplatz mit drei Orten. Links ist der Laptop mit VS Code und den Werkzeugen des Kurses. Das Hilfsskript coe-creds.py schreibt die Schlüssel aus AWS Details als Profil coe, mit dem die AWS CLI und OpenTofu arbeiten. Rechts ist das Learner Lab mit deinem AWS-Konto in us-east-1 und CloudShell, in dem das Kursrepo und die Checks liegen. Den Bericht eines Checks lädst du auf den Laptop und gibst ihn mit Git in deinem Abgabe-Repo ab, das unten liegt. Achte darauf, dass die Schlüssel nur bis zum Ende der Sitzung gelten.](../../../assets/figures/de/p0c3-workplace.svg)

Dein Laptop läuft mit Windows, macOS oder Linux. Diese Werkzeuge brauchst du im Lauf des Praktikums.

| Werkzeug | Wofür |
|---|---|
| VS Code | Editor für Code, Konfigurationen und Antworten, mit eingebautem Terminal |
| Git | Kursrepo und Abgabe-Repo, unter Windows mit Git Bash |
| AWS CLI v2 | Befehle an dein AWS-Konto |
| Session Manager Plugin | Shell und Port-Weiterleitung zu Instanzen ab Teil 2 |
| OpenTofu 1.10 oder neuer | Infrastruktur als Code ab Teil 5 |
| Python 3 | Hilfsskripte des Kurses |

Unter Windows installierst du alle Werkzeuge mit winget in PowerShell.

```powershell
winget install --id Git.Git -e
winget install --id Microsoft.VisualStudioCode -e
winget install --id Amazon.AWSCLI -e
winget install --id Amazon.SessionManagerPlugin -e
winget install --id OpenTofu.Tofu -e
winget install --id Python.Python.3.14 -e
```

Unter macOS nimmst du Homebrew.

```bash
brew install git awscli opentofu python
brew install --cask visual-studio-code session-manager-plugin
```

Unter Linux folgst du den Anleitungen für die [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), das [Session Manager Plugin](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-install-plugin.html) und [OpenTofu](https://opentofu.org/docs/intro/install/), Git und Python bringt deine Distribution mit. Öffne nach der Installation ein neues Terminal, damit es die neuen Programme findet. Diese Befehle zeigen, ob alles da ist.

```bash
git --version
aws --version
session-manager-plugin
tofu version
```

## Git Bash unter Windows

Die Befehle auf den Seiten sind Bash. Unter macOS und Linux laufen sie im normalen Terminal. Unter Windows nimmst du Git Bash, das mit Git installiert wird. In VS Code legst du es in der Befehlspalette mit «Select Default Profile» als Standard für das Terminal fest.

Git Bash wandelt Argumente, die mit `/` beginnen, in Windows-Pfade um. Aus dem Namen eines Parameters wie `/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64` würde so ein Pfad auf deiner Festplatte. Die Variable `MSYS_NO_PATHCONV=1` schaltet diese Umwandlung ab. Dafür verstehen Windows-Programme wie Git, Python oder die AWS CLI danach keine Pfade wie `~/coe` mehr. Die Seiten wechseln deshalb mit `cd` in einen Ordner und geben Dateien relativ an. Variablen mit einem Pfad bekommen einen Windows-Pfad, den `cygpath -m` erzeugt.

Diese Zeilen schreibst du einmal in die Datei `~/.bashrc` von Git Bash. Sie setzen auch das Profil `coe` für die AWS CLI und den Cache von OpenTofu. Die letzte Zeile sorgt dafür, dass `python3` wie in CloudShell Python startet, denn unter Windows heisst der Befehl sonst `py`.

```bash
cat >> ~/.bashrc <<'EOF'
export MSYS_NO_PATHCONV=1
export AWS_PROFILE=coe
export TF_PLUGIN_CACHE_DIR="$(cygpath -m "$HOME")/.terraform.d/plugin-cache"
alias python3='py -3'
EOF
mkdir -p ~/.terraform.d/plugin-cache
source ~/.bashrc
```

Unter macOS und Linux reichen zwei Variablen. Unter macOS schreibst du sie in `~/.zshrc`, unter Linux in `~/.bashrc`.

```bash
cat >> ~/.zshrc <<'EOF'
export AWS_PROFILE=coe
export TF_PLUGIN_CACHE_DIR="$HOME/.terraform.d/plugin-cache"
EOF
mkdir -p ~/.terraform.d/plugin-cache
source ~/.zshrc
```

OpenTofu lädt für jedes Projekt den Provider für AWS herunter, der entpackt rund 800 MB belegt. Mit dem Cache in `TF_PLUGIN_CACHE_DIR` lädt es ihn nur einmal herunter, jedes Projekt verweist dann auf dieselbe Kopie.

## Das Profil coe

Die AWS CLI braucht Zugangsdaten. Im Learner Lab gelten sie nur für die laufende Sitzung, nach vier Stunden oder mit «End Lab» verfallen sie. Das Hilfsskript `coe-creds.py` aus dem Kursrepo schreibt sie in das Profil `coe`, das die Befehle der Seiten verwenden. Zuerst holst du das Kursrepo auf deinen Laptop.

```bash
cd ~
git clone https://github.com/ndum/coe.git
```

Im Lab öffnest du «AWS Details» und klickst bei «AWS CLI» auf «Show». Kopiere den ganzen Block, der mit `[default]` beginnt. Das Skript liest ihn aus der Zwischenablage.

```bash
cd ~/coe
python3 tools/coe-creds.py
```

Das Skript schreibt das Profil `coe` mit der Region us-east-1 in die Dateien unter `~/.aws` und zeigt am Schluss, mit welcher Rolle die CLI arbeitet. Andere Profile darin bleiben erhalten. Jede Sitzung hat neue Schlüssel, nach jedem Start des Labs wiederholst du deshalb diesen Schritt. Ob die CLI arbeitet, zeigt dir dieser Befehl.

```bash
aws sts get-caller-identity
```

Die Ausgabe nennt deine Kontonummer und unter `Arn` die Rolle `voclabs`. Meldet die CLI «ExpiredToken», ist die Sitzung abgelaufen und du holst neue Schlüssel. Die Schlüssel geben Zugriff auf dein Konto. Sie gehören weder in ein Repo noch in einen Screenshot oder in die Anfrage an einen KI-Assistenten.

## CloudShell

CloudShell ist ein Terminal im Browser, das du in der Konsole über sein Symbol in der oberen Leiste öffnest. Dort gelten die Rechte deiner Sitzung, ein Profil brauchst du nicht. Dein Home-Ordner bietet 1 GB Platz und bleibt zwischen den Sitzungen erhalten. In CloudShell laufen die Checks des Kurses. Beim ersten Start in einer Region begrüsst dich CloudShell mit einem Fenster, das du mit «Close» schliesst.

Für die Checks brauchst du deinen persönlichen Code. Ihn nennt dir deine Lehrperson, meist ist es dein Kürzel. Er besteht aus zwei bis zwölf Kleinbuchstaben und Ziffern und beginnt mit einem Buchstaben. In den Beispielen der Seiten heisst er «abc». Trägst du deinen Code oben im Feld «Dein Kürzel» ein, steht er in allen Befehlen und du kannst sie direkt kopieren. Dein Browser merkt sich den Code. Ohne Eintrag ersetzt du «abc» selbst. Diese Zeilen holen das Kursrepo, speichern deinen Code in `~/.bashrc` und starten den Check `start`.

```bash
git clone https://github.com/ndum/coe.git ~/coe
echo 'export COE_CODE=abc' >> ~/.bashrc
source ~/.bashrc
python3 ~/coe/checks/coe_check.py start
```

Der Check prüft Python, CloudShell, die Rolle, die Region und deinen Code. Jede Zeile mit `[x]` ist erfüllt, unter einer Zeile mit `[ ]` steht, was fehlt. Den Bericht speichert der Check in `~/coe-reports/`. Herunterladen kannst du ihn mit «Actions» › «Download file». Möchtest du die Berichte auf Englisch, ergänzt du `export COE_LANG=en` in `~/.bashrc`.

## Das Abgabe-Repo

Für deine Abgaben legst du ein privates Repo an, auf dem GitLab deiner Schule oder auf GitHub. Nenne es `coe-` mit deinem Code, also zum Beispiel `coe-abc`. Lege es gleich mit einer README an. Auf GitLab gibst du deiner Lehrperson die Rolle Reporter, die nur lesen darf. Auf GitHub lädst du sie als Collaborator ein, denn ein privates Repo eines persönlichen Kontos kennt dort nur Schreibzugriff. Den Benutzernamen dafür nennt dir deine Lehrperson.

Git schreibt in jeden Commit deinen Namen und deine E-Mail-Adresse. Lege beide auf deinem Laptop einmal fest. Die dritte Zeile sorgt dafür, dass `git pull` deine eigenen Commits auf den neuen Stand setzt, wenn das Repo neue Commits aus dem Browser hat.

```bash
git config --global user.name "Max Muster"
git config --global user.email "max.muster@example.ch"
git config --global pull.rebase true
```

Dann klonst du das Repo in deinen Home-Ordner. Die Adresse zeigt dein Repo unter «Code». Wie du dich dabei anmeldest, beschreiben die Anleitungen von [GitHub](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository) und [GitLab](https://docs.gitlab.com/topics/git/clone/).

```bash
cd ~
git clone https://github.com/mmuster/coe-abc.git
```

Für jeden Auftrag legst du im Repo einen Ordner an, von `part0/` bis `part7/`. Darin liegen der Bericht des Checks und deine Antworten in `answers.md`. Abgegeben ist ein Auftrag mit einem Git-Tag, das den Teil nennt, etwa `part0`. Verbesserst du einen Auftrag, setzt du ein weiteres Tag wie `part0-2`. Es zählt das neueste. Das Projekt kommt später in den Ordner `project/` im selben Repo, wie [Das Projekt](../../project/overview/#abgabe) beschreibt.

:::cc
In CC hast du ein Abgabe-Repo `cc-` mit deinem Code angelegt, siehe [Das Abgabe-Repo](https://cc.ndum.ch/start/tools/). Für CoE kommt ein zweites Repo `coe-` mit deinem Code dazu. Das Vorgehen ist dasselbe, nur arbeitest du hier auf deinem Laptop und nicht auf einem Server.
:::

::::exercise[Arbeitsplatz]
Richte deinen Laptop und CloudShell ein, bis der Check `start` alle Zeilen erfüllt. Lege dein Abgabe-Repo an und klone es auf deinen Laptop. Vergleiche dann die Ausgabe von `aws sts get-caller-identity` auf dem Laptop und in CloudShell. Mit welcher Rolle arbeitest du an beiden Orten? Woher kommen jeweils die Zugangsdaten?

:::solution
Beide Ausgaben nennen dasselbe Konto und die Rolle `voclabs`. Auf dem Laptop kommen die Zugangsdaten aus «AWS Details» und liegen im Profil `coe`, sie gelten bis zum Ende der Sitzung. CloudShell bekommt sie von deiner Anmeldung in der Konsole, du musst dort nichts einrichten. Ist eine Zeile des Checks `start` nicht erfüllt, fehlt meist `COE_CODE` in `~/.bashrc` oder der Check läuft nicht in CloudShell.
:::
::::
