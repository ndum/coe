---
title: Data protection and data sovereignty
description: Data in a region, disclosure abroad under the FADP, the CLOUD Act, professional and official secrecy, encryption with your own keys and a procedure for the decision per member.
sidebar:
  order: 5
---

:::message[Beat Kläy]
"The Rosenweg practice asked me whether its patient data would end up in America if we move to AWS. I want to give it an honest answer. And I want to know for which members AWS is an option at all."
:::

:::caution[Not legal advice]
This chapter explains the legal situation for a case study and is not legal advice. The articles and sources are linked, and a real case needs a professional. The information reflects the state of December 9, 2026.
:::

:::goals
After this chapter you can:

- Explain when personal data at AWS goes abroad and what the FADP then requires
- Assess the effect of the CLOUD Act on data in a region outside the USA
- Recognize professional and official secrecy as a limit for the cloud
- Place encryption with your own keys as a safeguard and name its limits
- Decide with reasons whether the data of a member may go to AWS
:::

:::cc
In CC you worked out the legal situation for the own cloud of Wolkenwerk Bern, see [Sovereignty, law and cost](https://cc.ndum.ch/en/basics/sovereignty/). That chapter covers the Data Protection Act, processing on behalf, professional secrecy and the protection needs of the four members. This chapter asks what changes when the data is stored at AWS.
:::

## Data in a region

At AWS you choose the region where your content is stored. In its [data privacy FAQ](https://aws.amazon.com/compliance/data-privacy-faq/), AWS commits to not moving content out of the chosen regions without the customer's agreement. The exceptions are a service the customer started itself that requires the move, and a law or a binding order that demands it. If a member chooses the Zurich region, its data therefore stays in Switzerland.

The region has two limits. It applies to content, not to the names and tags of resources, which many services read, billing among them. That is why AWS advises in its [tagging guide](https://docs.aws.amazon.com/tag-editor/latest/userguide/best-practices-and-strats.html) not to put personal data into tags. Nor does the region say anything about who can access the data. AWS is a US company, even when its servers stand in Zurich. The section on the CLOUD Act deals with this.

Since January 2026, AWS has also run the [AWS European Sovereign Cloud](https://aws.amazon.com/blogs/aws/opening-the-aws-european-sovereign-cloud/). It is separate from the rest of the cloud, its first region is in Brandenburg, Germany, and it is operated by residents of the EU through companies under German law. For Swiss data, it is abroad as well.

## Data abroad

When an application runs in us-east-1 as in the course, its personal data goes to the USA. Under [Art. 16 para. 1 FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_16), this is allowed if the Federal Council has found that the country provides adequate protection. The list of these countries is in [Annex 1 of the DPO](https://www.fedlex.admin.ch/eli/cc/2022/568/de#annex_1). It includes the states of the EU and the EEA and, since September 15, 2024, the USA, there only for organizations certified under the Swiss-U.S. Data Privacy Framework. On December 9, 2026, Amazon Web Services, Inc. was listed as certified in the [framework's list](https://www.dataprivacyframework.gov/list), with the next recertification due in January 2027. Check the list yourself before you decide.

Whoever discloses data abroad informs the people concerned about the country ([Art. 19 para. 4 FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_19)) and puts the processing on behalf into a contract. Without a finding of the Federal Council, it takes safeguards such as standard contractual clauses under Art. 16 para. 2 FADP or one of the exceptions in [Art. 17 FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_17), such as the express consent of the person concerned.

The framework is not on safe ground. The Court of Justice of the EU struck down two earlier arrangements between the EU and the USA, in 2015 and 2020. On June 29, 2026, the US Supreme Court [ruled](https://www.supremecourt.gov/opinions/25pdf/25-332_qn12.pdf) that the President may remove the members of the Federal Trade Commission (FTC) at will. The FTC oversees the certified companies. In July 2026 the European Data Protection Board [asked](https://www.edpb.europa.eu/system/files/2026-08/edpb_letter_20260731_us_supremecourt_judgment_trump_v_slaughter_en.pdf) the European Commission to examine whether its own decision on the framework still holds. No reaction from the Swiss authorities was known by December 2026, and Annex 1 of the DPO was unchanged.

## The CLOUD Act

The US [CLOUD Act](https://www.govinfo.gov/content/pkg/USCODE-2023-title18/html/USCODE-2023-title18-partI-chap121-sec2713.htm) of 2018 obliges providers to disclose data in their possession, custody or control upon an order by the authorities. This applies wherever the data is stored, so in the Zurich region as well. The law gives a provider a specific right to challenge such an order only if it would violate the law of a country that has concluded its own agreement with the USA ([18 U.S.C. § 2703(h)](https://www.law.cornell.edu/uscode/text/18/2703)). In August 2026, according to the [US Department of Justice](https://www.justice.gov/opa/speech/remarks-deputy-assistant-attorney-general-josh-goldfoot-justice-departments-criminal), only the United Kingdom and Australia had such agreements, Switzerland did not.

On its [CLOUD Act page](https://aws.amazon.com/compliance/cloud-act/), AWS states that since it began reporting in 2020, it has not disclosed to the US government any content of enterprises or public bodies that was stored outside the USA. AWS says it challenges overbroad requests and redirects the authorities to the customer. That is a statement about past practice, and the law still allows disclosure. A region in Switzerland therefore settles the question of disclosure abroad, but not the question of who can access the data. That takes keys AWS cannot get at.

## Professional and official secrecy

For two members, a secrecy duty from the Swiss Criminal Code applies on top of data protection. Physicians and their auxiliaries are bound by professional secrecy under [Art. 321 SCC](https://www.fedlex.admin.ch/eli/cc/54/757_781_799/de#art_321). Under [Art. 9 para. 1 let. b FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_9), processing on behalf is only allowed if no legal or contractual duty of confidentiality forbids it. In its [dispatch on the FADP](https://www.fedlex.admin.ch/eli/fga/2017/2057/de), the Federal Council stated that cloud providers can count as auxiliaries, which legal scholars dispute. For secret data, the [FDPIC](https://www.edoeb.admin.ch/de/datenbearbeitungen-in-der-cloud) recommends encrypting or anonymizing the data completely before it goes to the cloud. If that is not possible, it advises choosing another service or not outsourcing at all. In its 2020 requirements for cloud services, the Swiss medical association [FMH](https://www.fmh.ch/files/pdf24/fmh-technische-und-organisatorische-anforderungen-an-cloud-dienste.pdf) recommends that practices store their data in Switzerland, the EU or the EEA. Only the practice should know the keys, and the provider should have no way to read the data.

Art. 321 SCC does not list fiduciaries, but it does list auditors bound to confidentiality under the Code of Obligations. Anyone who learns secret personal data in their profession and discloses it intentionally is also liable under [Art. 62 FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_62). For Treuhand Aaregg, the FADP and the contracts with its clients therefore matter most.

The municipality of Hinterbüel is not subject to the federal FADP but to the [data protection act of the canton of Bern](https://www.belex.sites.be.ch/app/de/texts_of_law/152.04) (KDSG), in force since September 1, 2026. It allows processing by third parties only if no duty of secrecy stands in the way (Art. 12), and for disclosure abroad it accepts the list of the Federal Council (Art. 15). Municipal staff are bound by official secrecy under [Art. 320 SCC](https://www.fedlex.admin.ch/eli/cc/54/757_781_799/de#art_320), and since 2023 their auxiliaries are explicitly included. The [Federal Chancellery](https://www.bk.admin.ch/dam/en/sd-web/EFyjUF6MVp7-/FAQ%20Bericht%20Rechtlicher%20Rahmen%20f%C3%BCr%20die%20Nutzung%20von%20Public-Cloud-Diensten%20in%20der%20Bundesverwaltung.pdf) counts cloud providers that process data of the administration among these auxiliaries. In November 2025, [privatim](https://www.privatim.ch/wp-content/uploads/2025/11/20251124_privatim_Resolution-Hyperscaler_DE.pdf), the conference of Swiss data protection commissioners, stated that public bodies may process sensitive or secret data with large international providers only if they encrypt the data themselves and the provider has no access to the key.

## Encryption and own keys

Encryption only protects against those who do not have the key. What matters is where the key is kept and who can use it.

| Method | Where the key is kept | Who can read the data | What it costs |
|---|---|---|---|
| S3 default (SSE-S3) | AWS manages it entirely | AWS and everyone with permissions on the bucket | Nothing, S3 has encrypted all new objects since January 5, 2023 |
| Own key in AWS KMS | In KMS in your account, a policy controls access, CloudTrail records every use | Services and roles that the policy allows | A fee per key and month and per use |
| External key store (XKS) | Outside AWS with you, and you can block access at any time | AWS services as long as you allow access, because AWS still decrypts the data for processing | Running it yourself, and AWS warns of outages and delays |
| Encryption before upload | Only with you | Only whoever has the key | AWS cannot process the data, so searching or querying the content only works on your side |

You create an own key in KMS in part 7. Besides that, AWS manages keys in your account for individual services, recognizable by an alias with `aws/`. The [external key store](https://docs.aws.amazon.com/kms/latest/developerguide/keystore-external.html) keeps the key outside AWS. In AWS's assessment, however, the risks to availability and latency outweigh the gain in security for most customers.

The CLI shows which keys AWS manages in your account and whether new volumes are encrypted automatically.

```bash
aws kms list-aliases --query 'Aliases[?starts_with(AliasName, `alias/aws/`)].AliasName' --output table
aws ec2 get-ebs-encryption-by-default
```

In the course's test account, encryption of volumes by default was turned off on December 9, 2026. In an account of your own, you turn it on once per region, and from then on every new volume is encrypted.

## A decision per member

You decide whether the data of a member may go to AWS with five questions.

1. Which data does the member process and how high is its protection need? Health data is sensitive personal data ([Art. 5 let. c FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_5)). Whoever processes such data on a large scale needs a data protection impact assessment first ([Art. 22 FADP](https://www.fedlex.admin.ch/eli/cc/2022/491/de#art_22)).
2. Which law applies? The FADP or the law of the canton, professional or official secrecy, the contracts with the clients. If the bicycle shop sells bikes into the EU, for example with prices in euros and delivery to Germany, the [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj) applies to its shop alongside the FADP (Art. 3(2) and recital 23).
3. Where does the data go and who can access it? This covers the region, the CLOUD Act and support. In its [fact sheet](https://www.privatim.ch/wp-content/uploads/2026/10/privatim_Cloud-Merkblatt_v3_02_20261002_def_DE.pdf) for public bodies, privatim counts support access from abroad as processing abroad.
4. Which measures lower the risk? The Zurich region, own keys, contracts and informing the people concerned.
5. What is the decision? Yes, yes under conditions or no, each with a reason that rests on an article or a source.

::::exercise[The portal in us-east-1 (deep dive)]
In the course, the member portal runs in us-east-1 and holds only made-up data. Could Wolkenwerk Bern run the portal this way with the real names and email addresses of its members' contact persons? Answer the five questions and give reasons for your decision.

:::solution
Names and email addresses are personal data, but not sensitive. The cooperative is subject to the FADP, and no professional secrecy applies to this data. The data goes to the USA. Under Art. 16 para. 1 FADP that is allowed, because the USA is in Annex 1 of the DPO and Amazon Web Services, Inc. is certified under the Swiss-U.S. Data Privacy Framework. Wolkenwerk informs the contact persons about the USA in its privacy notice, puts the processing on behalf with AWS into a contract (Art. 9 FADP) and checks the framework's list regularly. The decision is yes under these conditions. Anyone who does not want to depend on the uncertain future of the framework picks the Zurich region.
:::
::::

::::exercise[Keys for the practice (deep dive)]
The Rosenweg practice wants to store the photos for its reports in S3. Which method from the table meets the recommendation of the FMH? What does the practice give up, and what happens if it loses its key?

:::solution
Only encryption before upload meets the recommendation, because only then does the practice alone know the key and AWS cannot read the data. An own key in KMS stays with AWS, and even with XKS AWS decrypts the data for processing. The practice gives up everything AWS could do with readable data, such as previews of the photos or a search across the content. Its application has to encrypt and decrypt every file itself. If the practice loses the key, the photos are lost, so it needs a safe copy of the key outside AWS.
:::
::::
