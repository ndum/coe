---
title: Datenschutz und Datenhoheit
description: Daten in einer Region, die Bekanntgabe ins Ausland nach dem DSG, der CLOUD Act, Berufs- und Amtsgeheimnis, Verschlüsselung mit eigenen Schlüsseln und ein Vorgehen für den Entscheid pro Mitglied.
sidebar:
  order: 5
---

:::message[Beat Kläy]
«Die Praxis Rosenweg hat mich gefragt, ob ihre Patientendaten in Amerika landen, wenn wir zu AWS gehen. Ich will ihr ehrlich antworten können. Und ich will wissen, für welche Mitglieder AWS überhaupt in Frage kommt.»
:::

:::caution[Keine Rechtsberatung]
Dieses Kapitel erklärt die Rechtslage für ein Fallbeispiel und ist keine Rechtsberatung. Die Gesetzesartikel und Quellen sind verlinkt, für einen echten Fall gehört eine Fachperson dazu. Die Angaben entsprechen dem Stand vom 9. Dezember 2026.
:::

:::goals
Nach diesem Kapitel kannst du:

- Erklären, wann Personendaten bei AWS ins Ausland gehen und was das DSG dann verlangt
- Die Wirkung des CLOUD Act auf Daten in einer Region ausserhalb der USA einschätzen
- Berufs- und Amtsgeheimnis als Grenze für die Cloud erkennen
- Verschlüsselung mit eigenen Schlüsseln als Schutz einordnen und ihre Grenzen nennen
- Für ein Mitglied begründet entscheiden, ob seine Daten zu AWS dürfen
:::

:::cc
In CC hast du die Rechtslage für die eigene Cloud von Wolkenwerk Bern erarbeitet, siehe [Souveränität, Recht und Kosten](https://cc.ndum.ch/basics/sovereignty/). Dort stehen das Datenschutzgesetz, die Auftragsbearbeitung, das Berufsgeheimnis und der Schutzbedarf der vier Mitglieder. Dieses Kapitel fragt, was sich ändert, wenn die Daten bei AWS liegen.
:::

## Daten in einer Region

Bei AWS wählst du selbst, in welcher Region deine Inhalte liegen. In den [FAQ zum Datenschutz](https://aws.amazon.com/compliance/data-privacy-faq/) sagt AWS zu, Inhalte ohne Zustimmung der Kundschaft nicht aus den gewählten Regionen zu verschieben. Ausnahmen gelten, wenn ein Dienst, den die Kundschaft selbst gestartet hat, es verlangt oder wenn ein Gesetz oder eine verbindliche Anordnung es fordert. Wählt ein Mitglied die Region Zürich, bleiben seine Daten also in der Schweiz.

Die Region hat zwei Grenzen. Sie gilt für Inhalte, nicht für Namen und Tags von Ressourcen, die viele Dienste lesen, auch die Abrechnung. AWS rät deshalb in seiner [Anleitung zu Tags](https://docs.aws.amazon.com/tag-editor/latest/userguide/best-practices-and-strats.html), keine Personendaten in Tags zu schreiben. Zudem sagt die Region nichts darüber, wer auf die Daten zugreifen kann. AWS ist ein Unternehmen der USA, auch wenn die Server in Zürich stehen. Davon handelt der Abschnitt zum CLOUD Act.

Seit Januar 2026 betreibt AWS zusätzlich die [AWS European Sovereign Cloud](https://aws.amazon.com/blogs/aws/opening-the-aws-european-sovereign-cloud/). Sie ist von der übrigen Cloud getrennt und hat ihre erste Region in Brandenburg, Deutschland. Betrieben wird sie von Personen mit Wohnsitz in der EU über Gesellschaften nach deutschem Recht. Für Schweizer Daten liegt auch sie im Ausland.

## Daten im Ausland

Läuft eine Anwendung in us-east-1 wie im Kurs, gehen ihre Personendaten in die USA. Nach [Art. 16 Abs. 1 DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_16) ist das erlaubt, wenn der Bundesrat festgestellt hat, dass der Staat einen angemessenen Schutz bietet. Die Liste dieser Staaten steht in [Anhang 1 der DSV](https://www.fedlex.admin.ch/eli/cc/2022/568/de#annex_1). Dazu gehören die Staaten der EU und des EWR und seit dem 15. September 2024 die USA, dort aber nur für Organisationen, die nach dem Swiss-U.S. Data Privacy Framework zertifiziert sind. Am 9. Dezember 2026 war Amazon Web Services, Inc. in der [Liste dieses Frameworks](https://www.dataprivacyframework.gov/list) als zertifiziert eingetragen, die nächste Erneuerung war im Januar 2027 fällig. Vor einem Entscheid schaust du deshalb selbst nach.

Wer Daten ins Ausland gibt, informiert die betroffenen Personen über den Staat ([Art. 19 Abs. 4 DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_19)) und regelt die Auftragsbearbeitung mit einem Vertrag. Ohne Feststellung des Bundesrats braucht es Garantien wie Standardvertragsklauseln nach Art. 16 Abs. 2 DSG oder eine der Ausnahmen in [Art. 17 DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_17), etwa die ausdrückliche Einwilligung der betroffenen Person.

Ganz sicher ist das Framework nicht. Zwei frühere Regelungen zwischen der EU und den USA hat der Gerichtshof der EU 2015 und 2020 für ungültig erklärt. Am 29. Juni 2026 hat der Supreme Court der USA [entschieden](https://www.supremecourt.gov/opinions/25pdf/25-332_qn12.pdf), dass der Präsident die Mitglieder der Federal Trade Commission (FTC) frei absetzen darf. Die FTC überwacht die zertifizierten Unternehmen. Der Europäische Datenschutzausschuss hat die EU-Kommission im Juli 2026 [gebeten](https://www.edpb.europa.eu/system/files/2026-08/edpb_letter_20260731_us_supremecourt_judgment_trump_v_slaughter_en.pdf) zu prüfen, ob ihr eigener Entscheid zum Framework noch trägt. Von den Schweizer Behörden war bis Dezember 2026 keine Reaktion bekannt, Anhang 1 der DSV galt unverändert.

## Der CLOUD Act

Der [CLOUD Act](https://www.govinfo.gov/content/pkg/USCODE-2023-title18/html/USCODE-2023-title18-partI-chap121-sec2713.htm) der USA von 2018 verpflichtet Anbieter, auf eine Anordnung der Behörden Daten herauszugeben, die sich in ihrem Besitz, Gewahrsam oder unter ihrer Kontrolle befinden. Das gilt unabhängig davon, wo die Daten liegen, also auch in der Region Zürich. Ein besonderes Recht, eine solche Anordnung anzufechten, gibt das Gesetz einem Anbieter nur, wenn sie das Recht eines Staates verletzen würde, der mit den USA ein eigenes Abkommen geschlossen hat ([18 U.S.C. § 2703(h)](https://www.law.cornell.edu/uscode/text/18/2703)). Solche Abkommen hatten die USA im August 2026 nach [Angaben ihres Justizministeriums](https://www.justice.gov/opa/speech/remarks-deputy-assistant-attorney-general-josh-goldfoot-justice-departments-criminal) nur mit dem Vereinigten Königreich und Australien, nicht mit der Schweiz.

AWS schreibt auf seiner [Seite zum CLOUD Act](https://aws.amazon.com/compliance/cloud-act/), seit Beginn seiner Berichte im Jahr 2020 habe es der Regierung der USA keine Inhalte von Unternehmen oder Behörden herausgegeben, die ausserhalb der USA gespeichert waren. AWS fechte zu weit gehende Anfragen an und verweise die Behörden an die Kundschaft. Das ist eine Aussage über die bisherige Praxis. Das Gesetz erlaubt die Herausgabe trotzdem. Eine Region in der Schweiz klärt also die Frage der Bekanntgabe ins Ausland, nicht aber die Frage, wer auf die Daten zugreifen kann. Dafür braucht es Schlüssel, an die AWS nicht herankommt.

## Berufs- und Amtsgeheimnis

Für zwei Mitglieder gilt neben dem Datenschutz ein Geheimnis aus dem Strafgesetzbuch. Ärztinnen und Ärzte unterstehen zusammen mit ihren Hilfspersonen dem Berufsgeheimnis nach [Art. 321 StGB](https://www.fedlex.admin.ch/eli/cc/54/757_781_799/de#art_321). Eine Auftragsbearbeitung ist nach [Art. 9 Abs. 1 Bst. b DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_9) nur erlaubt, wenn keine gesetzliche oder vertragliche Geheimhaltungspflicht sie verbietet. Der Bundesrat hielt in der [Botschaft zum DSG](https://www.fedlex.admin.ch/eli/fga/2017/2057/de) fest, dass Cloud-Anbieter als Hilfspersonen gelten können, in der Lehre ist das umstritten. Der [EDÖB](https://www.edoeb.admin.ch/de/datenbearbeitungen-in-der-cloud) empfiehlt für geheime Daten, sie vor der Übertragung in die Cloud vollständig zu verschlüsseln oder zu anonymisieren. Geht das nicht, rät er zu einem anderen Dienst oder zum Verzicht auf die Auslagerung. Die [FMH](https://www.fmh.ch/files/pdf24/fmh-technische-und-organisatorische-anforderungen-an-cloud-dienste.pdf) empfiehlt Praxen in ihren Anforderungen an Cloud-Dienste von 2020, die Daten in der Schweiz, der EU oder dem EWR zu speichern. Die Schlüssel soll nur die Praxis kennen. Der Anbieter soll die Daten nicht lesen können.

Treuhänderinnen und Treuhänder nennt Art. 321 StGB nicht, wohl aber Revisorinnen und Revisoren, die nach dem Obligationenrecht zur Verschwiegenheit verpflichtet sind. Wer im Beruf geheime Personendaten erfährt und vorsätzlich offenbart, macht sich zudem nach [Art. 62 DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_62) strafbar. Für die Treuhand Aaregg zählen deshalb vor allem das DSG und die Verträge mit ihrer Kundschaft.

Die Gemeinde Hinterbüel untersteht nicht dem DSG des Bundes, sondern dem [Datenschutzgesetz des Kantons Bern](https://www.belex.sites.be.ch/app/de/texts_of_law/152.04) (KDSG), das seit dem 1. September 2026 in Kraft ist. Es erlaubt die Bearbeitung durch Dritte nur, wenn keine Geheimhaltungspflicht entgegensteht (Art. 12). Für das Ausland anerkennt es die Liste des Bundesrats (Art. 15). Mitarbeitende der Gemeinde unterstehen dem Amtsgeheimnis nach [Art. 320 StGB](https://www.fedlex.admin.ch/eli/cc/54/757_781_799/de#art_320), seit 2023 ausdrücklich auch ihre Hilfspersonen. Die [Bundeskanzlei](https://www.bk.admin.ch/dam/en/sd-web/EFyjUF6MVp7-/FAQ%20Bericht%20Rechtlicher%20Rahmen%20f%C3%BCr%20die%20Nutzung%20von%20Public-Cloud-Diensten%20in%20der%20Bundesverwaltung.pdf) zählt Cloud-Anbieter, die Daten der Verwaltung bearbeiten, ausdrücklich dazu. Die Konferenz der Datenschutzbeauftragten [privatim](https://www.privatim.ch/wp-content/uploads/2025/11/20251124_privatim_Resolution-Hyperscaler_DE.pdf) hielt im November 2025 fest, dass Behörden besonders schützenswerte oder geheime Daten nur dann bei grossen internationalen Anbietern bearbeiten dürfen, wenn sie die Daten selbst verschlüsseln und der Anbieter keinen Zugriff auf den Schlüssel hat.

## Verschlüsselung und eigene Schlüssel

Verschlüsselung schützt nur vor denen, die den Schlüssel nicht haben. Entscheidend ist deshalb, wo der Schlüssel liegt und wer ihn benutzen kann.

| Verfahren | Wo der Schlüssel liegt | Wer die Daten lesen kann | Was es kostet |
|---|---|---|---|
| Standard von S3 (SSE-S3) | AWS verwaltet ihn vollständig | AWS und alle mit Rechten auf den Bucket | Nichts, S3 verschlüsselt seit dem 5. Januar 2023 alle neuen Objekte |
| Eigener Schlüssel in AWS KMS | In KMS in deinem Konto, eine Richtlinie regelt den Zugriff, CloudTrail zeichnet jede Nutzung auf | Dienste und Rollen, denen die Richtlinie es erlaubt | Eine Gebühr pro Schlüssel und Monat und pro Nutzung |
| Externer Schlüsselspeicher (XKS) | Ausserhalb von AWS bei dir, du kannst den Zugriff jederzeit sperren | AWS-Dienste, solange du den Zugriff erlaubst, denn zur Verarbeitung entschlüsselt AWS die Daten weiterhin | Eigener Betrieb, AWS warnt vor Ausfällen und Verzögerungen |
| Verschlüsselung vor dem Hochladen | Nur bei dir | Nur wer den Schlüssel hat | AWS kann die Daten nicht verarbeiten, eine Suche oder Abfrage über die Inhalte geht nur bei dir |

Einen eigenen Schlüssel in KMS legst du in Teil 7 an. Daneben verwaltet AWS für einzelne Dienste Schlüssel in deinem Konto, erkennbar am Alias mit `aws/`. Der [externe Schlüsselspeicher](https://docs.aws.amazon.com/kms/latest/developerguide/keystore-external.html) hält den Schlüssel ausserhalb von AWS. Nach Einschätzung von AWS überwiegen für die meisten Kundinnen und Kunden aber die Risiken für Verfügbarkeit und Antwortzeit den Gewinn an Sicherheit.

Mit der CLI siehst du, welche Schlüssel AWS in deinem Konto verwaltet und ob neue Volumes automatisch verschlüsselt werden.

```bash
aws kms list-aliases --query 'Aliases[?starts_with(AliasName, `alias/aws/`)].AliasName' --output table
aws ec2 get-ebs-encryption-by-default
```

Im Testkonto des Kurses war die Verschlüsselung von Volumes am 9. Dezember 2026 nicht eingeschaltet. In einem eigenen Konto schaltest du sie pro Region einmal ein, dann ist jedes neue Volume verschlüsselt.

## Ein Entscheid pro Mitglied

Ob die Daten eines Mitglieds zu AWS dürfen, entscheidest du mit fünf Fragen.

1. Welche Daten bearbeitet das Mitglied und wie hoch ist ihr Schutzbedarf? Daten über die Gesundheit sind besonders schützenswert ([Art. 5 Bst. c DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_5)). Bearbeitet jemand solche Daten in grossem Umfang, verlangt das DSG vorher eine Datenschutz-Folgenabschätzung ([Art. 22 DSG](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_22)).
2. Welches Recht gilt? Das DSG oder das Recht des Kantons, ein Berufs- oder Amtsgeheimnis, die Verträge mit der Kundschaft. Verkauft das Veloatelier Velos in die EU, etwa mit Preisen in Euro und Lieferung nach Deutschland, gilt für seinen Shop neben dem DSG auch die [DSGVO](https://eur-lex.europa.eu/eli/reg/2016/679/oj) (Art. 3 Abs. 2 und Erwägungsgrund 23).
3. Wohin gehen die Daten und wer kann auf sie zugreifen? Dazu gehören die Region, der CLOUD Act und der Support. Greift der Support aus dem Ausland zu, zählt privatim das in seinem [Merkblatt](https://www.privatim.ch/wp-content/uploads/2026/10/privatim_Cloud-Merkblatt_v3_02_20261002_def_DE.pdf) für Behörden als Bearbeitung im Ausland.
4. Welche Massnahmen senken das Risiko? Die Region Zürich, eigene Schlüssel, Verträge und die Information der betroffenen Personen.
5. Wie lautet der Entscheid? Ja, ja unter Bedingungen oder nein, jeweils mit einer Begründung, die sich auf einen Artikel oder eine Quelle stützt.

::::exercise[Das Portal in us-east-1 (Vertiefung)]
Im Kurs läuft das Mitgliederportal in us-east-1 und enthält nur erfundene Daten. Dürfte Wolkenwerk Bern das Portal mit den echten Namen und E-Mail-Adressen der Kontaktpersonen seiner Mitglieder so betreiben? Beantworte die fünf Fragen und begründe den Entscheid.

:::solution
Namen und E-Mail-Adressen sind Personendaten, aber nicht besonders schützenswert. Die Genossenschaft untersteht dem DSG, ein Berufsgeheimnis gilt für diese Daten nicht. Die Daten gehen in die USA. Das ist nach Art. 16 Abs. 1 DSG erlaubt, weil die USA in Anhang 1 der DSV stehen und Amazon Web Services, Inc. nach dem Swiss-U.S. Data Privacy Framework zertifiziert ist. Wolkenwerk informiert die Kontaktpersonen in der Datenschutzerklärung über die USA, regelt die Auftragsbearbeitung mit AWS vertraglich (Art. 9 DSG) und prüft die Liste des Frameworks regelmässig. Der Entscheid lautet ja unter diesen Bedingungen. Wer auf die Unsicherheit um das Framework nicht angewiesen sein will, wählt die Region Zürich.
:::
::::

::::exercise[Schlüssel für die Praxis (Vertiefung)]
Die Praxis Rosenweg möchte die Fotos zu ihren Berichten in S3 ablegen. Welches Verfahren aus der Tabelle erfüllt die Empfehlung der FMH? Was verliert die Praxis dadurch? Was geschieht, wenn sie ihren Schlüssel verliert?

:::solution
Die Empfehlung erfüllt nur die Verschlüsselung vor dem Hochladen, denn nur dann kennt allein die Praxis den Schlüssel und AWS kann die Daten nicht lesen. Ein eigener Schlüssel in KMS bleibt bei AWS. Auch mit XKS entschlüsselt AWS die Daten zur Verarbeitung. Die Praxis verliert alles, was AWS mit lesbaren Daten tun könnte, etwa eine Vorschau der Fotos oder eine Suche über die Inhalte. Ihre Anwendung muss jede Datei selbst ver- und entschlüsseln. Verliert die Praxis den Schlüssel, sind die Fotos verloren, deshalb braucht sie eine sichere Kopie des Schlüssels ausserhalb von AWS.
:::
::::
