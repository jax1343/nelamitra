# NelaMitra – Research and supporting links

Every source the team used while auditing and building NelaMitra (Tech4Bharat 2026, PS 1.2).
Accessed November 2026. News and private guides are secondary sources: before relying on any
figure or rule, confirm it against the official government text.

## 1. Problem size and the government's Pauti Khata drive

| # | Source | What it supports |
| --- | --- | --- |
| 1 | [Deccan Herald – "Kin denying women land share: Karnataka minister Krishna Byre Gowda"](https://www.deccanherald.com/india/karnataka/kin-denying-women-land-share-karnataka-minister-krishna-byre-gowda-3895511) | Owners of 49.06 lakh plots found dead after Aadhaar seeding; about 30% of pauti khata cases stalled because men deny daughters their share |
| 2 | [The Hans India – "Govt launches special campaign to transfer land records to heirs" (6 Feb 2025)](https://www.thehansindia.com/karnataka/govt-launches-special-campaign-to-transfer-land-records-to-heirs-942796) | Doorstep Pauti Khate campaign; about 2.2 crore parcels validated; 51.13 lakh landowners reported deceased |
| 3 | [Deccan Herald – "97k land records still in dead peoples' names in district" (27 Jul 2025)](https://www.deccanherald.com/india/karnataka/97k-land-records-still-in-dead-peoples-names-in-district-3651179) | Free Pauti Khata drive; legal heirs identified at Gram Panchayat level |
| 4 | [Kodagu Express – Land record correction drive (12 Nov 2025)](https://www.kodaguexpress.com/post/over-1-500-land-record-cases-disposed-of-in-kodagu-under-land-record-correction-drive) | Minister: "nearly 42 lakh" holdings remain in deceased names |
| 5 | [Deccan Herald – "48 lakh RTCs in the name of deceased persons"](https://www.deccanherald.com/india/karnataka/karnataka-has-29-lakh-lands-in-the-name-of-dead-people-3244098) | Earlier figure: 48 lakh RTCs in deceased persons' names |
| 6 | [Moggs – Karnataka eases inheritance process for non-resident heirs (2026)](https://moggs.in/news/karnataka-farmland-inheritance-rules-non-resident-heirs/) | August 2026 amendment: heirs living outside Karnataka can apply for Pauti Khata |

## 2. Mutation and family-tree procedure

| # | Source | What it supports |
| --- | --- | --- |
| 7 | [Anantam IAS – Bhoomi RTC guide (2026)](https://anantamias.com/bhoomi-rtc-karnataka/) | 15-day notice for unregistered mutations such as pauti khata; Form 12 at the village chavadi, Form 21 to interested persons |
| 8 | [Court Beat News – Karnataka automatic khata transfer (Feb 2026)](https://english.courtbeatnews.com/2026/02/karnataka-implements-automatic-property.html) | Automatic update after the notice period; 15-day notice, update on day 16 for inheritance |
| 9 | [TalkingLands – Mutation Record Karnataka 2026](https://www.talkinglands.com/blogs/mutation-record-mr-karnataka-online) | Since Feb 2026: 7-day notice for registered deeds, 15 days for inheritance; heirs must apply |
| 10 | [Earthfields – Master guide to land mutation in Karnataka](https://blog.earthfields.in/post/master-guide-to-land-mutation-in-karnataka-khata-badalavane) | Older 30-day notice under KLR Act s.129; contested cases go to the Tahsildar's revenue court |
| 11 | [Aakarshanam – Legal heir and family tree certificate in Karnataka (2026)](https://aakarshanam.in/blog/legal-heir-certificate-karnataka) | Tahsildar issues both certificates; documents for transferring property to heirs |
| 12 | [EzyLegal – Family tree (vamsha vriksha) certificate guide](https://www.ezylegal.in/blogs/family-tree-certificate-in-karnataka-vamsha-vriksha) | Nadakacheri application; affidavit on Rs.20 stamp paper; fee and processing time |
| 13 | [Moggs – Karnataka streamlines farmland inheritance on Bhoomi](https://moggs.in/news/karnataka-farmland-inheritance-bhoomi-portal/) | Mentions a 30-day notice – conflicts with sources 7–9 (see section 6) |

## 3. Existing solutions (competitor check)

| # | Source | What it supports |
| --- | --- | --- |
| 14 | [Landeed – Karnataka Inheritance Transfer Bundle](https://web.landeed.com/products/karnataka/inheritance-transfer-bundle) | Paid service already covers Karnataka inheritance (vamshavruksha, pauti khata) |
| 15 | [Landeed – Inheritance Settled (Karnataka)](https://web.landeed.com/products/karnataka/inheritance-settled) | Paid inheritance service for Karnataka families |
| 16 | [Landeed – West Bengal mutation service](https://web.landeed.com/products/west-bengal/mutation) | Landeed collects documents, submits mutation applications and tracks status |

## 4. Technology

| # | Source | What it supports |
| --- | --- | --- |
| 17 | [Claude API overview](https://docs.claude.com/en/api/overview) | Messages API used in `nelamitra/llm.py` |
| 18 | [Claude PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support) | Sending a PDF as a base64 `document` block (RTC reading) |
| 19 | [Sarvam speech-to-text overview](https://docs.sarvam.ai/api-reference-docs/speech-to-text/apis/overview) | Saaras v3 recommended; Saarika v2.5 to be deprecated |
| 20 | [Sarvam Saarika model page](https://docs.sarvam.ai/api-reference-docs/getting-started/models/saarika.md) | REST endpoint and 30-second limit for real-time audio |
| 21 | [Sarvam changelog](https://docs.sarvam.ai/changelog.md) | Document AI (OCR) and model updates, 2026 |
| 22 | [Smallest.ai – Sarvam speech-to-text pricing (third-party)](https://smallest.ai/blog/sarvam-ai-speech-to-text-pricing) | About Rs.30 per hour of audio – confirm on Sarvam's own pricing page |

## 5. Privacy law

| # | Source | What it supports |
| --- | --- | --- |
| 23 | [Mondaq / HSA Advocates – DPDP Rules 2025 analysis](https://www.mondaq.com/india/data-protection/1708434/operationalising-indias-data-protection-regime-analysing-the-newly-notified-dpdp-rules-2025) | DPDP Rules notified 13 Nov 2025; phased roll-out |
| 24 | [TaxGuru – DPDP implementation timeline](https://taxguru.in/?p=1064181) | Consent Manager rules from Nov 2026; main obligations from 13 May 2027 |

Statutes used for the rules engine (official text still to be added to `kb/`):
Hindu Succession Act, 1956 (sections 6, 8, 10, 15, 16 and the Schedule, as amended in 2005) and
Karnataka Land Revenue Act, 1964 (sections 128–129).

## 6. Conflicts and open questions

- **Number of holdings:** official statements range from about 42 lakh to 51 lakh (sources 1, 2, 4, 5).
  NelaMitra says "over 40 lakh" and cites the sources.
- **Notice period:** the current Bhoomi system uses 15 days for inheritance (sources 7–9); older guides
  and one 2026 article cite 30 days under KLR Act s.129 (sources 10, 13). To confirm at the taluk office.
- **Legal rules:** the heir engine encodes the team's reading of the Hindu Succession Act. It has not
  yet been reviewed by an advocate.
