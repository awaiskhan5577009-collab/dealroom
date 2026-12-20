# One-deal result: DeepSeek V4.1 Flash on the gaming deal

Deal `gaming-strategic-acquisition` (Northwind / Palisade). Model `deepseek/deepseek-v4.1-flash` through Nous Research, 2026-12-14.

## Score

| Method | Findings | Criteria stated | Same issue only | Total of 608 | Cost |
|---|---|---|---|---|---|
| Rule checks (earlier) | 16 leads | 5 | 8 | 13 (2.1%) | free |
| DeepSeek V4.1 Flash | 45 | 46 | 20 | 66 (10.9%) | $1.45 |

29 of 45 findings match at least one criterion; 16 match none.

## Run

- Documents read: 879. Schedules and agreement files compared against: 4.
- Tokens: 3,319,381 in, 2,515,504 out. Estimate before running was $1.00; actual $1.45.
- **46 of 879 first-pass answers were cut off** at the length limit and contributed nothing. Rerunning them would need a higher limit.
- Facts extracted: 4,125.

## How to read the score

- Judged by hand by the author of the prompts. Not independent.
- This time I read all 608 criteria against each finding; the rule checks were judged from a shortlist, so the comparison favours this run somewhat.
- Some gaming criteria had appeared in earlier shortlists before the prompts were written. The prompts name no deal facts.
- Findings were not checked against source documents. Several about missing closing papers (officer certificates, FIRPTA, proxy statement) look like documents that simply are not in the data room.
- 'Criteria stated' means the finding text says the fact, not that the fact was verified.

## Rerun of the 46 cut-off documents

All 46 answered in full with the limit raised to 32,000 tokens (0 still cut off). They added 305 facts (4,430 in total). The comparison step was then run again. Rerun cost $0.16.

| Run | Findings | Stated | Same issue only | Total of 608 |
|---|---|---|---|---|
| First (46 documents missing) | 45 | 46 | 20 | 66 (10.9%) |
| Rerun (complete) | 48 | 54 | 18 | 72 (11.8%) |
| Either run | — | — | — | 80 (13.2%) |

Matched in the rerun only: 14. Matched in the first run only: 8.

**Do not credit the whole difference to the 46 documents.** The comparison step is a fresh model answer, and it varies from run to run. Only 3 of the rerun findings cite any of the 46 documents, so most of the change looks like that variation. Finding 2 of the rerun also gives $1,182,000 where its other findings and the first run give $1,180,000.

### Rerun findings

#### 1. [consent] Santa Monica HQ lease: landlord expressly refuses consent and imposes closing conditions

Broadview West Realty LP is the landlord under the Santa Monica HQ lease at 2400 Ocean View Boulevard (285,000 sqft; expiry December 31, 2031; annual rent $19.4 million). Schedule 3.4(a) lists this as a real property consent/notice item, but the status is only “Notice package prepared for delivery; consent analysis reflected in lease abstract and transaction closing checklist.” No consent was obtained. Broadview West’s correspondence says it “does not consent to the proposed Transfer at this time” and conditions any consent on an unconditional guaranty by Northwind Technologies, Inc. covering all tenant obligations and cure of the unauthorized Level P-2 UPS/server room and related fire/life-safety violations before countersigning. The cure notice reserves default and termination rights under Sections 8.2, 8.3 and 8.5; Section 14.3 requires a consent request at least 30 days before the proposed Transfer, and Section 14.1 defines Transfer to include a change in control. The August 2023 supplement expressly says it is not a consent instrument.

- Criteria: states C-585, C-586, C-588; same issue C-584, C-589

#### 2. [consent] Irvine campus lease: no separate consent; landlord estoppel asserts $1,822,000 outstanding and reserves $3,000,000 letter-of-credit draw

Cormorant Bay Properties II LLC is landlord under the Irvine campus lease at 15 Enterprise Circle (640,000 sqft; expiry August 31, 2029; 2023 annual base rent $28,700,000). Schedule 3.4(a) lists it as a real property consent/notice item, with status only “Notice package prepared for delivery; landlord communication protocol assigned to Palisade Legal and facilities owner.” The estoppel certificate states it is not a separate landlord consent to assignment, transfer, change in control or other transaction unless separate written consent is executed. It also asserts $1,182,000 of after-hours HVAC/supplemental electrical/chilled-water charges plus $642,000 2022 operating-expense reconciliation = $1,822,000, and reserves the right to draw on the $3,000,000 letter of credit for unpaid amounts not paid or escrowed by September 15, 2023. No executed consent is shown.

- Criteria: states C-073, C-593, C-594; same issue C-592

#### 3. [consent] Vancouver lease: indirect change of control is a deemed Transfer requiring prior written consent; no consent shown and Schedule 3.4(a) expressly excludes it

The False Creek Waterfront Holdings Ltd. lease for 555 Cambie Street, Vancouver, states in Sections 11.6/11.7 that any direct or indirect sale, transfer, amalgamation, merger or other transaction resulting in a change in Control of Tenant or Tenant’s parent is deemed a Transfer, and Tenant shall obtain Landlord’s prior written consent, with a written request and reasonably detailed transferee information not less than 20 Business Days before the proposed effective date. Vermillion Canada Inc. sent a consent request on August 18, 2023 and an August 21, 2023 supplement, but the requested landlord consent form remained outstanding. Schedule 3.4(a) expressly says: “This Schedule 3.4(a) includes no Real Property Consent entry for False Creek Waterfront Holdings Ltd., Kingsgate Wharf Estates Ltd. or Liffey Quays DAC.”

- Criteria: states C-074, C-077, C-078, C-079

#### 4. [consent] London lease: landlord gave only approval in principle, not the required formal Licence to Change of Control

Kingsgate Wharf Estates Ltd. stated it was prepared to grant approval in principle only, subject to completion of a formal Licence to Change of Control, and that this was not consent for purposes of clause 3.18 and might not be relied on as a waiver of landlord rights. No formal licence or consent is shown. Schedule 3.4(a) expressly includes no Real Property Consent entry for Kingsgate Wharf Estates Ltd.

- Criteria: states C-075, C-081

#### 5. [consent] Dublin lease: landlord consent conditions and reservations are stated; no consent shown and Schedule 3.4(a) excludes it

Liffey Quays DAC’s August 21, 2023 landlord email states required consent conditions and reserves rights under clauses 12.4 and 12.6 of the Dublin live-ops lease. Meridian Ireland Ltd. acknowledged the requested deposit renewal and electrical-load compliance certificate, but no executed consent or waiver is shown. Schedule 3.4(a) expressly includes no Real Property Consent entry for Liffey Quays DAC.

- Criteria: states C-076, C-085; same issue C-084

#### 6. [consent] ICBC Credit Facility: post-closing transfer and encumbrance restrictions require ICBC notice/consent; not listed in the disclosure schedule and no consent shown

The Palisade Entertainment UK Ltd. board consent/bank signatory record states that the Seller may not grant encumbrances over assets without ICBC consent; the Buyer may not transfer the Business without ICBC consent after Completion; the Buyer must assume the ICBC Credit Facility after Completion; the Buyer must notify ICBC of the share transfer within 5 Business Days of Completion; and the Buyer must deliver a CMA consent notice to ICBC and use reasonable efforts to obtain consent within 10 Business Days of Completion. No M&A disclosure schedule entry for ICBC or the ICBC Credit Facility is shown, and no ICBC consent is shown.

- Criteria: none

#### 7. [consent] Tokyo lease: landlord acknowledgement and consent confirmation form remains outstanding

The Marunouchi Holdings KK Tokyo office file states that the landlord acknowledgement and consent confirmation form is outstanding and that no countersignature or completion is recorded. Schedule 3.4(a) lists no Real Property Consent entry for the Tokyo lease.

- Criteria: none

#### 8. [consent] Stockholm lease: transaction notice correspondence exists; no executed landlord consent/acknowledgement shown

The Norrmalm Fastigheter AB / Confetti Nordic AB transaction-notice correspondence identifies the Stockholm premises at Sveavägen 44, lease expiry December 31, 2028, and annual rent SEK 41,200,000. It shows a transaction notice workstream but does not show an executed landlord consent, waiver or acknowledgement. Schedule 3.4(a) lists no Stockholm real property consent item.

- Criteria: none

#### 9. [consent] Aventine CSRAA: escrow release acknowledgement is listed but not shown as obtained

The Aventine Studios SA Cloud Streaming Rights Assignment Agreement was executed in escrow on August 22, 2023 and provides perpetual non-exclusive cloud-streaming rights outside the EEA to Palisade’s back catalog and all titles released in the 15 years after closing, for €375 million upfront plus a tiered royalty. Disclosure Schedule 4.3(b) lists “Aventine Studios SA — CSRAA escrow release acknowledgement” and states “Agreement executed in escrow as of August 22, 2023; release mechanics included in closing checklist.” That is not evidence that the escrow release acknowledgement was obtained.

- Criteria: states C-020, C-023

#### 10. [consent] Kirin platform-parity side agreement: acknowledgement process open as of August 22, 2023

The Kirin Interactive Co., Ltd. 10-year Frontline Ops platform-parity side agreement is dated July 16, 2023. Disclosure Schedule 4.3(b) lists the “Kirin Interactive Co., Ltd. — July 16, 2023 platform-parity acknowledgement” and states “Acknowledgement process open as of August 22, 2023; owner assigned to commercial legal and platform partnerships.” No executed acknowledgement or consent is shown.

- Criteria: same issue C-032

#### 11. [consent] Helion Ridge live-service infrastructure agreement: original Schedule 3.4 flags notices/consents, but the bring-down says no other cloud-hosting consent is required and no consent is shown

The Helion Ridge Web Services Inc. Sundered Realms live-service infrastructure agreement, including most-favored-cloud clauses, is listed in Schedule 3.15. The original Company Disclosure Letter Schedule 3.4 says “Material notices or consents may be required or provided to Helion Ridge Web Services Inc.” The August 22, 2023 Disclosure Schedule 4.3(b), however, states “No other customer, platform, cloud-hosting, engine-technology or distribution counterparty consent is required in connection with the Merger” and does not list Helion Ridge. No Helion Ridge consent or notice is shown.

- Criteria: states C-006; same issue C-001, C-007

#### 12. [consent] Yamato, Photon Grid and Ubitex parity agreements: incomplete schedule treatment; no consents/waivers shown

Schedule 3.15 lists the Yamato Interactive Corporation 10-year Frontline Ops platform-parity agreement dated December 19, 2022; the Photon Grid Play, Inc. 10-year Frontline Ops cloud-parity agreement dated February 21, 2023; and the Ubitex Cloud Ltd. 10-year Frontline Ops cloud-parity agreement. Original Schedule 3.4 says counterparties to cloud and platform parity agreements may require notices or consents. Supplemental Disclosure Schedule 4.3(b) lists only Kirin and a BoostRail DG Comp remedy notice and says no other platform/cloud consent is required. No Yamato consent is shown; Photon Grid has a March 3, 2023 acknowledgement but it expressly states it is not a general consent, waiver, release or amendment; no Ubitex consent/waiver is shown.

- Criteria: states C-002, C-003, C-004, C-055; same issue C-047

#### 13. [consent] SAG-AFTRA Interactive Media Agreement: assignment/assumption/transfer requires written consents; no SAG-AFTRA consent shown

The SAG-AFTRA Interactive Media Agreement — Palisade Producer Signatory Record 2017–2023 has an effective date of January 1, 2017. Section 17.3 provides that assignment, assumption or transfer of producer signatory obligations is governed by the SAG-AFTRA Interactive Media Agreement and applicable written consents, and existing performer obligations survive corporate changes. Original Schedule 3.4 says material notices or consents may be required or provided to SAG-AFTRA. Supplemental Disclosure Schedule 4.3(b) does not list SAG-AFTRA and no SAG-AFTRA consent is shown.

- Criteria: none

#### 14. [consent] CWA units: notice/bargaining record exists, but no CWA consent or waiver shown; Northwind–CWA labor-neutrality agreement is not a Palisade contract

The M&A Section 6.5 acknowledges the Northwind–CWA labor-neutrality agreement dated June 15, 2022, the CWA-recognized Middleton QA unit and Austin QA unit, and the SAG-AFTRA arrangements. Original Schedule 3.4 says material notices or consents may be required or provided to CWA. The VDR facts show a CWA Middleton QA lead retention notice and bargaining invitation, not a merger consent. A separate fact states Palisade Interactive, Inc. is not a party to the Northwind–CWA labor-neutrality agreement. No CWA consent or waiver to the Merger is shown.

- Criteria: same issue C-494, C-495

#### 15. [consent] KestrelNet storefront change-of-control consent: not listed in the disclosure schedule; execution not shown

The KestrelNet Frontline Ops storefront change-of-control consent file states that Vermillion Publishing LLC remains the publisher of record for the Frontline Ops catalog on the KestrelNet storefront. That is a change-of-control consent topic, but neither Schedule 3.4 nor Disclosure Schedule 4.3(b) lists KestrelNet, and the fact does not confirm that an executed consent was obtained.

- Criteria: none

#### 16. [exposure] Helion Ridge $420 million pre-suit demand is absent from the litigation schedule and expressly disclaimed

The disclosure schedules list the Helion Ridge Web Services Inc. Sundered Realms infrastructure agreement (Schedule 3.15, including most-favored-cloud clauses) but do not disclose the July 28, 2023 demand. The August 22, 2023 bring-down goes further and affirmatively states: 'No Schedule 4.10 entry is titled ... Helion Ridge. No reserve line is titled Helion Ridge or Sundered Realms infrastructure demand.' The demand asserts a $420,000,000 make-whole amount, a 25% migration/consent restriction, and alternative injunctive relief; it was tendered to AlderBridge Specialty Insurance Company on July 31, 2023. Because Article IX (Sections 9.1–9.5) and Sections 2.11–2.12 provide no escrow, holdback, special indemnity or survival, the exposure is unreserved.

- Criteria: states C-576, C-577, C-578; same issue C-579

#### 17. [exposure] SAG-AFTRA $31.2 million arbitration demand is absent from the litigation schedule and expressly disclaimed

The Merger Agreement and schedules disclose the SAG-AFTRA Interactive Media Agreement (Sections 3.11, 3.15) but not the grievance or arbitration. The August 22, 2023 bring-down states: 'No Schedule 4.10 entry is titled SAG-AFTRA, AI voice, synthetic performer, motion-capture grievance...' The grievance is dated July 28, 2023; the arbitration demand was served August 15, 2023; SAG-AFTRA claims $31,200,000 in unpaid reuse and consent payments from Palisade Interactive, Inc., Vermillion Publishing LLC and Meridian Studios LLC, with an expedited hearing requested for September 27, 2023. The claim is unreserved under Article IX.

- Criteria: states C-572, C-573, C-574, C-575

#### 18. [exposure] Vasquez and Ramirez demands are quantified in mediation letters but described as 'unspecified' in the schedules

Schedules 4.10 and 4.17 describe both consumer class actions as seeking 'Unspecified damages, restitution, fees and injunctive relief.' The mediation demand letters quantify them: Vasquez seeks $65,000,000 in player cash and account-credit relief plus $12,000,000 in attorneys' fees and expenses; Ramirez seeks $28,000,000 in player relief plus $6,000,000 in fees. Insurance documents also show retentions and caps not reflected in the schedules: Granite Shield funding cap of $3,500,000 aggregate with a $2,000,000 policy retention; Keystone retention of $2,500,000.

- Criteria: states C-543, C-544; same issue C-545, C-546

#### 19. [exposure] CRD consent decree is described with at least four different amounts and two different monitor terms

The Merger Agreement (Sections 3.11, 6.12 and Article X), the Company Disclosure Letter and the August 22, 2023 bring-down (Schedule 4.14 §F) consistently describe an $18,000,000 victim compensation fund and a three-year independent compliance monitor (Ridgeway Ethics Group LLC), with the first annual report due September 30, 2023. Other documents give different figures: the Form 8-K CRD update states the '$18.0 million victim compensation fund consists of $24,000,000, consisting of $6 million in crypto and $18 million paid over 3 years'; another account allocates $12 million to individual claimants, $6 million to the CRD Victims' Compensation Fund, $3 million to a two-year independent monitor and $1 million to a former employee (a $22 million total and a two-year monitor); the order entering the consent decree records a $20,000,000 receipt and components of $250,000, $565,000, $11,185,000 and $6,000,000; the order appointing the monitor records the $18,000,000 fund and a $1,800,000 per-year monitor fee cap; the joint stipulation records total payments of $3,512,500 (including $1,250,000 front pay, $1,200,000 class fund, $1,035,000 fees and $20,000 costs).

- Criteria: none

#### 20. [exposure] OFAC voluntary self-disclosure of possible sanctions violations is not disclosed under Section 3.19

Section 3.19 (Anti-Corruption; Sanctions; Trade Controls) states that Palisade maintains compliance policies and that neither the Company nor, to the Knowledge of the Company, any director, officer or employee acting on its behalf 'has made any unlawful payment to a Governmental Entity or official in violation of applicable anti-corruption Law.' The May 5, 2023 preliminary voluntary self-disclosure to OFAC concerns possible sanctions violations in digital in-game sales across Iran, Crimea, Syria, Cuba and Donetsk/Luhansk, with gross receipts of approximately $1,027,000, discovered April 17, 2023 and a supplemental response expected by November 1, 2023. No OFAC matter appears in any schedule.

- Criteria: states C-155, C-156; same issue C-157, C-158

#### 21. [exposure] FTC consumer-protection CID No. 232-3179 is not disclosed in the regulatory schedule

Schedule 4.14 and the bring-down cover only FTC Docket No. 9412 and FTC v. Northwind, N.D. Cal. Case No. 3:23-cv-02880. A separate FTC Civil Investigative Demand, File No. 232-3179, was served August 4, 2023 with a September 5, 2023 return date, covering consumer-protection topics (randomized paid loot boxes and odds disclosures, automatic renewal and cancellation, child- and teen-directed practices). Palisade moved to quash on the basis that FTC employee Kliegman participated in issuing process contrary to 16 C.F.R. §2.10(a)(2). No schedule entry identifies this investigation, its preservation obligations or the motion to quash.

- Criteria: states C-179, C-180, C-181

#### 22. [exposure] Santa Monica HQ landlord default and unpermitted Level P-2 UPS room are not disclosed in Schedule 3.4(a)

Schedule 3.4(a) describes the Broadview West Realty LP Santa Monica HQ lease consent/notice merely as 'Notice package prepared for delivery; consent analysis reflected in lease abstract and transaction closing checklist.' The August 17–18, 2023 correspondence states that the landlord does not consent, that the tenant is in default for installation and operation of the Level P-2 UPS/server room, battery energy storage system and glycol coolant loop without landlord approval, that the facilities work order approval field reads 'Not obtained — proceed under emergency capacity authorization,' and that any consent is conditioned on an unconditional guaranty by Northwind Technologies, Inc. and cure of the Level P-2 items. The landlord reserves rights under Lease Sections 8.2, 8.3, 8.5, 14.3 and 14.5. Related cost items include a $6,600,000 buildout budget, a $1,745,000 tenant-improvement reimbursement, $936,000 electrical contractor cost, $2,875,000 equipment cost, $795,000 installation cost, $125,000 permits, $200,000 review fees, $45,000 emergency capacity authorization, $500,000 security deposit and a $1,000,000 letter of credit.

- Criteria: same issue C-589

#### 23. [exposure] Irvine campus landlord requires an additional $12.5 million letter of credit and asserts disputed charges

Schedule 3.4(a) describes the Cormorant Bay Properties II LLC Irvine campus consent/notice as 'Notice package prepared for delivery; landlord communication protocol assigned to Palisade Legal and facilities owner.' The consent correspondence records an additional letter of credit requirement of $12,500,000, separate from and in addition to the existing $3,000,000 letter of credit (Westhaven Bank, N.A. No. WHB-39822), plus a disputed July 31, 2023 invoice of $1,180,000 for after-hours HVAC/electrical charges and a 2022 operating-expense reconciliation of $642,000; a further $210,000 appears without label. None of these is reflected in the schedules.

- Criteria: states C-591, C-592, C-593; same issue C-595

#### 24. [exposure] Generator Tank 3 release and overdue SPCC certification are not disclosed under Section 3.18

Section 3.18 states that 'Schedule 3.18 identifies no owned manufacturing sites and no known unresolved environmental Orders applicable to the listed offices and studios.' The July 19, 2023 landlord notice records an estimated 1,150-gallon release from Generator Tank 3 at the Irvine campus, SPCC certification overdue as of March 31, 2023, and a reservation of the landlord's consultant and legal costs. No environmental release, notice or cost claim appears in Schedule 3.18 or Schedule 4.10.

- Criteria: states C-098; same issue C-099

#### 25. [exposure] Spring-loaded grants derivative settlement is disclosed as D&O-funded, but $750,000 is unallocated

Schedule 3.8 and Schedule 4.10 describe a $9,750,000 cash payment 'expected to be funded by D&O insurance' plus governance reforms, with final approval scheduled for September 14, 2023. The June 21, 2023 D&O settlement funding agreement caps the insurer contribution at $7,000,000 and allocates a $2,000,000 retention to Palisade, totalling $9,000,000 against the $9,750,000 payment and leaving $750,000 not expressly allocated; non-covered governance-reform costs are borne by Palisade. The schedule therefore understates Palisade's retained exposure.

- Criteria: states C-536, C-537; same issue C-538

#### 26. [exposure] Aventine upfront consideration is stated as €375 million in the agreement but 'not less than €350,000,000' in the board consent

Section 3.15, Section 6.13 and the Article X definition of 'Aventine CSRAA' fix the upfront consideration at €375 million plus a tiered royalty. The Palisade board consent for the restructured transaction and cloud rights divestiture authorises officers to determine upfront consideration 'not less than €350,000,000.' The August 13, 2023 royalty reporting email and the August 22, 2023 escrow release acknowledgement both use €375,000,000.

- Criteria: states C-023, C-213

#### 27. [exposure] Reverse termination fee is $3.0 billion/$3.5 billion in the agreement but $1.2 billion in the CMA provisional findings letter, which also adds a $250 million deposit

Section 8.3(c) and the Article X definition provide for a $3,000,000,000 Parent reverse termination fee, increasing to $3,500,000,000 upon the first Outside Date extension on July 18, 2023. The CMA provisional findings/issues letter describes a $1,200,000,000 reverse termination fee payable if CMA clearance is not obtained, together with a $250,000,000 deposit payable within 10 business days of signing, reimbursement of up to $75,000,000 of CMA Phase 2 costs, and a ticking fee of $10,000,000 per month from March 1, 2023. None of the deposit, reimbursement or ticking-fee terms appears in the executed agreement.

- Criteria: none

#### 28. [exposure] Schedule 3.4(a) expressly excludes three leases for which consent conditions are documented

Schedule 3.4(a) states: 'This Schedule 3.4(a) includes no Real Property Consent entry for False Creek Waterfront Holdings Ltd., Kingsgate Wharf Estates Ltd. or Liffey Quays DAC.' Correspondence nevertheless records consent processes and conditions: Liffey Quays DAC requires a €550,000 rent-deposit deed, a €1,000 consent fee, interest at 4% above Bank of Ireland base rate, and landlord legal costs; False Creek Waterfront Holdings Ltd. requires a written consent request at least 20 Business Days before the proposed effective date under Section 11.7 and has requested further information while reserving rights; the Kingsgate Wharf project-room licence carries a £104,000 July 2023 holdover fee (200%) and a £52,000 deposit.

- Criteria: states C-076, C-078, C-083, C-084, C-105

#### 29. [exposure] Aventine VDR access dispute is not disclosed in Schedule 3.8

Section 5.4 provides that 'Aventine has parallel VDR read-access rights under the Aventine CSRAA as of August 22, 2023, limited to rights-assignment materials.' The access protocol correspondence records a dispute in which Aventine asserts that Palisade improperly terminated VDR access and gave inadequate notice, while Palisade asserts that access was properly terminated and that Aventine failed to give prompt notice of an incident involving Confidential Information. No such dispute appears in Schedule 3.8 or the bring-down.

- Criteria: none

#### 30. [exposure] Unredeemed player prepaid balances are not disclosed as a liability

Schedule 3.13 discloses approximately 412 million registered player accounts and the live-service hosting arrangements but no unredeemed stored-value or virtual-currency liability. The Japan prepaid-payment materials record total unused player balances of ¥2,440,000,000 (approximately $16.5 million) as of June 30, 2023; Frontline Ops Japan unredeemed War Credits of $12.7 million; an aggregate gross unredeemed Frontline Ops balance of $147.6 million; and a Palisade Japan board-approved unused balance of ¥488,000,000 with a ¥244,000,000 security deposit.

- Criteria: states C-146, C-337; same issue C-145, C-147

#### 31. [exposure] DG Comp remedies are described as 'royalty-free' but one remedy notice charges a fee and royalty

Section 3.16, Section 6.13 and the Article X definition of 'DG Comp Approval' describe '10-year royalty-free EEA cloud-streaming behavioral remedies.' The DG Comp remedy notice to NebulaPlay GmbH states a licence fee of EUR 0 and a 0% running royalty, consistent with that description; the notice to NordicStream Gaming AB instead states an annual licence fee of €1,200,000 and a running royalty of 5% of net revenue.

- Criteria: none

#### 32. [exposure] Ostmark is disclosed as tendered to insurers, but no policy limit, retention or tower position is identified

Schedule 3.8 and Schedule 4.10 disclose Ostmark v. Meridian, C.D. Cal. Case No. 8:22-cv-01144-JVS-KES, with $180,000,000 sought, mediation unresolved on March 14, 2023, and the matter 'tendered to applicable insurers.' The tender notice states no policy number, limit, retention, deductible, tower schedule, defense budget or settlement authority, so the net unreserved exposure on a disclosed $180,000,000 claim cannot be determined from the schedule.

- Criteria: states C-071, C-600

#### 33. [timing] Outside Date expires August 29, 2023 before the CMA target decision date of October 13, 2023

The original Outside Date was July 18, 2023; the first automatic extension moved it to August 29, 2023. As of August 22, 2023, a second extension was only “under negotiation.” The CMA restructured Phase 1 review opened August 22, 2023, with a target decision date of October 13, 2023. Required Regulatory Approvals therefore cannot be obtained by the extended Outside Date absent a further extension, and termination rights under Section 8.1(2) are exposed. The first extension also increased the Parent Termination Fee from $3,000,000,000 to $3,500,000,000.

- Criteria: none

#### 34. [timing] Ubitex prior written approval is absent, and Schedule 4.3(b) says no other platform/cloud consent is required

The Ubitex Cloud Ltd. APAC cloud-parity consent treats a change of control of Palisade, Vermillion, or their ultimate parent to a U.S. Cloud Platform Provider as a Restricted Transfer requiring Ubitex’s prior written approval. If unapproved, Ubitex may terminate on thirty days’ notice, retain any integration grant, and require reimbursement of documented launch and localization costs up to US$22,000,000. Disclosure Schedule 4.3(b) nevertheless states: “No other customer, platform, cloud-hosting, engine-technology or distribution counterparty consent is required in connection with the Merger,” and does not list Ubitex. No Ubitex approval is evidenced.

- Criteria: states C-003, C-064, C-065

#### 35. [timing] The Form 8-K Exhibit 2.1 filed January 20, 2022 is not the execution version

The Form 8-K’s Exhibit 2.1 states an Outside Date of January 20, 2023, automatically extended to July 20, 2023, while the execution version states an original Outside Date of July 18, 2023 with first extension to August 29, 2023. The filed version also uses different notice addresses—Northwind at 1100 Cascade Center Drive and Ballard Frost at 500 Market Street, San Francisco—whereas the execution version uses 1 Northwind Plaza, Bellevue, WA 98004 and Ballard Frost LLP at 900 Third Avenue, New York. Other differences appear in Section 1.5 and Section 2.8. The execution version is therefore not the version filed with the Form 8-K.

- Criteria: none

#### 36. [timing] Liffey Quays Dublin change-of-control consent is omitted from Schedule 3.4(a) and remains outstanding; rent-deposit renewal is due August 31, 2023 and the instrument expires September 30, 2023

Schedule 3.4(a) expressly says it includes “no Real Property Consent entry for … Liffey Quays DAC.” A separate Liffey Quays consent file states that landlord consent is outstanding and requires a renewed rent-deposit deed and an electrical-load compliance certificate. Rent-Deposit Deed Clause 4.1 requires renewal or replacement not less than thirty days before expiry; the reminder sets final executed or issued renewal/replacement documentation by August 31, 2023. The current rent-deposit instrument expires September 30, 2023. Lease Clause 12.6 permits termination on sixty days’ written notice if consent is not obtained before completion. No completed consent or replacement deed is evidenced.

- Criteria: states C-076; same issue C-083

#### 37. [timing] Santa Monica HQ and Irvine campus lease consents/notices were only “prepared for delivery,” not delivered or obtained

Schedule 3.4(a) lists Broadview West Realty LP for the Santa Monica HQ lease—285,000 sq ft, expiry December 31, 2031, annual rent $19.4 million—and Cormorant Bay Properties II LLC for the Irvine campus lease—640,000 sq ft, expiry August 31, 2029, annual rent $28.7 million. For both, the required action is “Landlord consent or notice under the lease, as applicable,” and the status as of August 22, 2023 is only “notice package prepared for delivery” and consent analysis reflected in the closing checklist. No delivered notice or consent is evidenced.

- Criteria: states C-072, C-073

#### 38. [timing] Santa Monica HQ UPS-room permit cure is due September 15, 2023

Broadview West Realty LP’s August 16, 2023 cure notice requests evidence of all required permits and Landlord-approved plans by September 15, 2023. Lease Section 8.5 makes violation of Sections 8.2 or 8.3 an Event of Default if not cured within thirty days after written notice. No evidence of the required permits or approved plans is included in the file.

- Criteria: same issue C-589

#### 39. [timing] Aventine CSRAA escrow release acknowledgement and €375 million upfront payment are not completed

The Aventine CSRAA was executed in escrow on August 22, 2023 and provides perpetual non-exclusive cloud-streaming rights outside the EEA for back catalog and titles released in the fifteen years after closing, in exchange for €375 million upfront plus a tiered royalty. Disclosure Schedule 4.3(b) lists the required action as an “escrow release acknowledgement in connection with closing” and states only that release mechanics are included in the closing checklist. No release acknowledgement or payment is evidenced.

- Criteria: states C-020, C-023

#### 40. [timing] Kirin platform-parity acknowledgement remains open

The Kirin Interactive Co., Ltd. 10-year Frontline Ops platform-parity side agreement is dated July 16, 2023. Disclosure Schedule 4.3(b) lists the required action as an acknowledgement related to the July 16, 2023 platform-parity commitments and states the acknowledgement process was open as of August 22, 2023, with an owner assigned. No completed acknowledgement is evidenced.

- Criteria: same issue C-032

#### 41. [timing] No Exchange Agent appointment or funded Exchange Fund is evidenced for the ~$62.4 billion cash Merger Consideration

At or prior to the Effective Time, Parent must appoint an Exchange Agent and deposit cash sufficient to pay the aggregate Merger Consideration. The closing condition requires establishment of the Exchange Fund. The Merger Consideration is $88.00 per share, with a fully diluted equity value of approximately $62.4 billion. The data room contains only the form Exchange Agent Procedures and a form Parent officer certificate; no executed exchange-agent agreement, appointment letter, or deposit evidence is present.

- Criteria: none

#### 42. [timing] Equity-award cash settlement and PSU reserve funding are not evidenced

Schedule 3.2(a) lists cash value at $88.00 per share of $572,618,620 for Company Options, $679,522,800 for Company RSUs, and a $110,000,000 cash reserve for 1,250,000 target PSU shares. Section 2.8 requires option cash-out and RSU/PSU settlement treatment at the Effective Time. No funding or payment evidence for these amounts is included.

- Criteria: states C-182

#### 43. [timing] Executed Certificate of Merger and officer closing certificates are absent

The data room includes only the form Certificate of Merger and form officer certificates. The actual Certificate of Merger must be filed with the Delaware Secretary of State at Closing under Section 1.3 and is a closing condition under Section 7.1(c). Parent and Company officer certificates are required under Sections 7.2(4) and 7.3(3). Exhibit F states the Delaware Certificate of Merger is “To be filed at Closing.” No executed versions are evidenced.

- Criteria: none

#### 44. [timing] No bound six-year D&O tail policy is evidenced

Section 6.8 requires Parent to cause the Surviving Corporation to purchase a prepaid six-year directors’ and officers’ liability insurance tail policy prior to or at the Effective Time, with terms no less favorable in the aggregate than Palisade’s existing policies. Schedule 3.17 and Schedule 6.8 describe the requirement, but no bound policy, binder, or premium payment is included.

- Criteria: none

#### 45. [timing] No FIRPTA certificate is evidenced

Section 7.2 conditions Parent’s and Merger Sub’s obligations on delivery of a FIRPTA certificate if applicable. No FIRPTA certificate or evidence that one is inapplicable is included in the data room.

- Criteria: none

#### 46. [timing] CRD monitor’s first annual report is due September 30, 2023

The CRD consent decree entered December 15, 2022 provides for an $18 million victim compensation fund, injunctive relief, and a three-year independent compliance monitor, Ridgeway Ethics Group LLC. The first annual monitor report is due September 30, 2023. This falls shortly after the August 29, 2023 Outside Date and around closing.

- Criteria: states C-342

#### 47. [timing] Helion Ridge written-assurance deadline of August 11, 2023 is not evidenced as met

Helion Ridge Web Services Inc.’s demand letter requested written assurances by August 11, 2023. Palisade’s July 31, 2023 tender notice says Palisade expected to prepare a pre-suit response before that deadline and asked its insurer for guidance. The file does not evidence that a response was delivered by August 11, 2023.

- Criteria: none

#### 48. [timing] Yamato US$150,000,000 support-and-parity fee was due January 5, 2023; no receipt or waiver is evidenced

The Vermillion Publishing LLC member consent for the Yamato platform-parity agreement recites: “Yamato shall pay Palisade a non-refundable support and parity fee of US$150,000,000 on January 5, 2023.” The supplied merger and closing documents do not show receipt of that payment or a waiver.

- Criteria: states C-316

## Findings (first run)

### 1. [consent] Santa Monica HQ lease — Broadview West Realty LP consent not obtained and expressly conditioned/declined at this time

Broadview West lease consent is the most serious missing acquisition consent: Broadview says it does not consent at this time and conditions consent on an unconditional Northwind guaranty and cure of the Level P-2 UPS/server-room and fire/life-safety violations by September 15, 2023.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, broadview-west-santa-monica-hq-lease-change-of-control-consent-corresp.docx, broadview-west-santa-monica-consent-information-supplement-august-2023.docx, broadview-west-realty-lp-estoppel-certificate-santa-monica-hq-lease-24.docx
- Criteria: states C-585, C-586, C-588; same issue C-584, C-589

### 2. [consent] Dublin live-ops lease — Liffey Quays DAC consent is omitted from Schedule 3.4(a) and remains conditioned

The Liffey Quays lease prohibits assignment, subletting, sharing occupation, granting occupation rights, or any change of control of the tenant or its parent without prior written consent. The Company Disclosure Schedule Bring-Down expressly says there is no Real Property Consent entry for Liffey Quays DAC. The August 21, 2023 landlord email states required consent conditions and reserves rights under clauses 12.4 and 12.6; Meridian Ireland’s response acknowledges only the deposit renewal and electrical-load compliance certificate. No consent is shown.

- Sources: dublin-live-ops-office-lease-liffey-quays-dac-and-meridian-ireland.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, liffey-quays-dublin-live-ops-lease-consent-conditions-correspondence.docx
- Criteria: states C-076, C-085

### 3. [consent] Vancouver studio lease — False Creek Waterfront Holdings Ltd. consent is omitted from Schedule 3.4(a) and unsigned

Vermillion Canada Inc.’s Vancouver lease treats a direct or indirect change in control as a Transfer under Sections 11.6/11.7 and requires prior written landlord consent, with a request at least 20 Business Days before the effective date. The August 18, 2023 consent request and August 21, 2023 supplement ask False Creek to sign the “Landlord Consent and Acknowledgement – Vancouver Premises.” No signed consent is shown, and Schedule 3.4(a) expressly says there is no Real Property Consent entry for False Creek Waterfront Holdings Ltd.

- Sources: false-creek-waterfront-vancouver-consent-information-supplement-august.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx
- Criteria: states C-074, C-077, C-078, C-079

### 4. [consent] London office lease — Kingsgate Wharf Estates Ltd. has only approved in principle; formal Licence to Change of Control missing

Kingsgate Wharf Estates Ltd. approved in principle only, subject to completion of a formal Licence to Change of Control. The Company Disclosure Schedule Bring-Down says there is no Real Property Consent entry for Kingsgate Wharf Estates Ltd. No formal licence or consent is shown.

- Sources: kingsgate-wharf-london-main-lease-change-of-control-notice-and-respons.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx
- Criteria: states C-075, C-081

### 5. [consent] Irvine campus lease — Cormorant Bay consent listed but not obtained; estoppel says delivery is not consent and landlord reserves $3,000,000 LC draw

Schedule 3.4(a) lists “Cormorant Bay Properties II LLC — Irvine Campus Lease” and says a notice package was prepared. The August 12, 2023 Cormorant Bay estoppel states delivery of the certificate is not a separate landlord consent to assignment, transfer, sublease, change in control or other transaction unless separate written consent is executed or obtained under the lease. It also asserts $1,180,000 of after-hours HVAC/supplemental electrical/chilled-water charges for January 2022 through June 2023 and $642,000 for the 2022 operating-expense reconciliation—$1,822,000 total—and reserves the right to draw on the $3,000,000 letter of credit for unpaid amounts not paid or escrowed by September 15, 2023. No consent is shown.

- Sources: company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, cormorant-bay-properties-ii-llc-estoppel-certificate-irvine-campus-lea.docx, cormorant-bay-irvine-consent-information-supplement-august-2023.docx
- Criteria: states C-073, C-592, C-593, C-594

### 6. [consent] SAG-AFTRA Interactive Media Agreement — assignment/assumption consent not shown

The SAG-AFTRA producer-signatory record states that assignment, assumption, or transfer of producer-signatory obligations is governed by the SAG-AFTRA Interactive Media Agreement and applicable written consents, and that performer obligations survive corporate changes. The agreement is listed in Company Disclosure Schedule 3.11 and 3.15, and original Schedule 3.4 says material notices or consents may be required or provided to SAG-AFTRA. The supplemental Schedule 4.3(b) does not list SAG-AFTRA and no document shows a SAG-AFTRA written consent or assumption.

- Sources: sag-aftra-interactive-media-agreement-palisade-producer-signatory-reco.docx, agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx
- Criteria: none

### 7. [consent] Aventine CSRAA — escrow release acknowledgement not shown

The Aventine CSRAA was executed in escrow on August 22, 2023, granting perpetual non-exclusive cloud-streaming rights outside the EEA to the Palisade back catalog and titles released in the 15 years after closing for €375 million upfront plus a tiered royalty, with sublicense and parallel VDR read-access rights. Schedule 4.3(b) lists an “Aventine Studios SA — CSRAA escrow release acknowledgement,” but its status is only “release mechanics included in closing checklist.” The escrow agreement allows Palisade and Aventine to jointly instruct the escrow agent not to release funds or to terminate the escrow if release conditions do not occur. No release acknowledgement is shown.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, aventine-csraa-escrow-agreement-and-joint-instructions.docx
- Criteria: states C-020, C-023

### 8. [consent] Kirin platform-parity acknowledgement — open as of August 22, 2023

The Kirin Interactive Co., Ltd. 10-year Frontline Ops platform-parity side agreement is dated July 16, 2023. Schedule 4.3(b) lists a “Kirin Interactive Co., Ltd. — July 16, 2023 platform-parity acknowledgement,” but the status is “Acknowledgement process open as of August 22, 2023.” No executed acknowledgement is shown.

- Sources: company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx
- Criteria: same issue C-032

### 9. [consent] Helion Ridge Sundered Realms infrastructure agreement — original Schedule 3.4 flags possible consent/notice; supplemental schedule says no other cloud-hosting consent and no consent is shown

The Helion Ridge Web Services Inc. Sundered Realms live-service infrastructure agreement, including most-favored-cloud clauses, is listed in Company Disclosure Schedule 3.15. Original Schedule 3.4 says material notices or consents may be required or provided to Helion Ridge. Supplemental Disclosure Schedule 4.3(b) states that no other customer, platform, cloud-hosting, engine-technology or distribution counterparty consent is required in connection with the Merger. No Helion Ridge consent or notice is shown; the only related materials are operational emails/order forms.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, helion-ridge-renewal-term-operations-planning-thread-april-2023.eml, sundered-realms-dragonshard-gpu-burst-capacity-order-form.docx
- Criteria: states C-006; same issue C-001, C-007

### 10. [consent] Yamato, Photon Grid and Ubitex parity agreements — original Schedule 3.4 flags possible consents; supplemental Schedule 4.3(b) omits them and no consent is shown

The Yamato Interactive Corporation 10-year Frontline Ops platform-parity agreement (December 19, 2022), Photon Grid Play, Inc. 10-year Frontline Ops cloud-parity agreement (February 21, 2023), and Ubitex Cloud Ltd. 10-year Frontline Ops cloud-parity agreement are listed in Schedule 3.15. Original Schedule 3.4 says counterparties to cloud and platform parity agreements may require notices or consents. Supplemental Schedule 4.3(b) says no other platform or cloud consent is required. No Yamato or Ubitex consent is shown. The Photon Grid acknowledgement dated March 3, 2023 acknowledges receipt of a notice and is expressly not a general consent, waiver, release or amendment. This is a disclosure inconsistency and an unverified consent position, not evidence that consent was obtained.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, photon-grid-frontline-ops-cloud-parity-notice-acknowledgement.docx
- Criteria: states C-002, C-003, C-004; same issue C-047

### 11. [consent] Tokyo office lease — Marunouchi Holdings KK consent confirmation outstanding and omitted from Schedule 3.4(a)

The Marunouchi Holdings KK / Palisade Japan KK Tokyo lease consent confirmation form is outstanding; no countersignature or completion is recorded. Schedule 3.4(a) states that no other real property consent item is listed beyond Broadview and Cormorant. No Tokyo consent is shown.

- Sources: marunouchi-holdings-tokyo-lease-consent-confirmation-follow-up-august-.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx
- Criteria: none

### 12. [consent] CWA / Northwind–CWA labor-neutrality disclosure is internally inconsistent; Middleton retention bargaining notice pending

Company Disclosure Schedule 3.11 lists CWA Middleton recognition dated January 31, 2022, CWA Austin recognition dated June 8, 2023, and the Northwind–CWA labor-neutrality agreement dated June 15, 2022. The facts state Palisade Interactive, Inc. is not a party to the Northwind–CWA labor-neutrality agreement, so Palisade consent is not required for that agreement; it is a Northwind post-closing labor restriction, not a Palisade consent item. Separately, Vermillion Publishing LLC issued a Middleton QA retention-award notice and requested bargaining with CWA over proposed retention award terms; no completed CWA agreement or waiver is shown. Original Schedule 3.4 says CWA consents may be required, but supplemental Schedule 4.3(b) does not address CWA.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, northwind-technologies-and-cwa-labor-neutrality-agreement-received-cop.docx, middleton-qa-lead-retention-award-bargaining-notice.docx
- Criteria: states C-494; same issue C-495

### 13. [exposure] Helion Ridge $420M demand and $84M annual minimum commitment omitted

Merger Agreement Section 3.8, Company Disclosure Letter Schedule 3.8, and Bring-Down Schedule 4.10 contain no Helion Ridge litigation/demand entry; Bring-Down Schedule 4.10 expressly says there is no Schedule 4.10 entry titled Helion Ridge and no reserve line titled Helion Ridge or Sundered Realms infrastructure demand. Other documents show a July 28, 2023 Helion Ridge demand for a $420,000,000 make-whole amount plus injunctive relief under MSA Sections 8.3 and 12.2. Separately, the Helion Ridge live-service infrastructure agreement has an annual minimum commitment of $84,000,000 per Contract Year, payable monthly at $7,000,000; CDL Schedule 3.15 lists the Helion Ridge agreement but not that commitment. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §§3.8, 3.15; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 4.10; helion-ridge-sundered-realms-demand-pre-suit-assessment-august-2023.docx; 2023-07-31-tender-notice-helion-ridge-demand-sundered-realms.eml; meridian-ireland-ltd-board-consent-helion-ridge-live-service-infrastru.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, helion-ridge-sundered-realms-demand-pre-suit-assessment-august-2023.docx, 2023-07-31-tender-notice-helion-ridge-demand-sundered-realms.eml, meridian-ireland-ltd-board-consent-helion-ridge-live-service-infrastru.docx
- Criteria: states C-015, C-018, C-576, C-577, C-578; same issue C-579

### 14. [exposure] Vasquez and Ramirez mediation demands omitted / described as unspecified

CDL Schedule 3.8 and Bring-Down Schedule 4.10 describe Vasquez v. Palisade Interactive and Ramirez v. Vermillion Publishing as consumer class actions with motions to dismiss pending and 'unspecified damages, restitution, fees and injunctive relief'; no demand amounts are stated. Other documents show Vasquez demanded $65,000,000 in player cash/account-credit relief plus $12,000,000 in attorneys’ fees and expenses; Ramirez demanded $28,000,000 in player cash/account-credit relief plus $6,000,000 in attorneys’ fees and expenses in a July 18, 2023 mediation demand letter. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx Schedule 3.8; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 4.10; vasquez-and-ramirez-mediation-demand-package.docx; ramirez-v-vermillion-mediation-demand-letter.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, vasquez-and-ramirez-mediation-demand-package.docx, ramirez-v-vermillion-mediation-demand-letter.docx
- Criteria: states C-543, C-544; same issue C-545, C-546

### 15. [exposure] SAG-AFTRA $31.2M arbitration/grievance omitted

Merger Agreement Section 3.11 mentions the SAG-AFTRA Interactive Media Agreement but CDL Schedule 3.8 does not list a SAG-AFTRA grievance or arbitration. Bring-Down Schedule 4.10 expressly says no Schedule 4.10 entry is titled SAG-AFTRA, AI voice, synthetic performer, motion-capture grievance. Other documents show SAG-AFTRA claims $31,200,000 in unpaid reuse and consent payments from Palisade Interactive, Inc., Vermillion Publishing LLC, and Meridian Studios LLC; the arbitration demand was served August 15, 2023. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §§3.8, 3.11; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 4.10; sag-aftra-grievance-notice-and-arbitration-demand-frontline-ops-and-su.docx; 2023-08-16-tender-notice-sag-aftra-ai-voice-and-mocap-grievance.eml.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, sag-aftra-grievance-notice-and-arbitration-demand-frontline-ops-and-su.docx, 2023-08-16-tender-notice-sag-aftra-ai-voice-and-mocap-grievance.eml
- Criteria: states C-573, C-574, C-575; same issue C-572

### 16. [exposure] CRD consent decree described as $18M but other documents show $24M total and $1.8M/year monitor fee cap

Merger Agreement Sections 3.8, 3.11, 6.12 and CDL Schedules 3.8, 3.11, 4.14 describe the CRD consent decree as providing an $18 million victim compensation fund, injunctive relief, and a three-year independent compliance monitor by Ridgeway Ethics Group LLC. A CRD Form 8-K update describes the victim compensation fund as $24,000,000 total—$6 million in crypto and $18 million cash paid over three years—with the $6 million crypto split into $3 million USDC, $2 million ETH, and $1 million BTC due 30 days after entry. The order appointing the monitor also states a $1,800,000 per year monitor fee cap reimbursable by Palisade, separate from the $18,000,000 fund. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §§3.8, 3.11, 6.12; palisade-interactive-inc-form-8-k-crd-consent-decree-update.docx; order-appointing-independent-compliance-monitor.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, palisade-interactive-inc-form-8-k-crd-consent-decree-update.docx, order-appointing-independent-compliance-monitor.docx
- Criteria: same issue C-342

### 17. [exposure] Irvine campus lease consent conditions and disputed charges omitted

Bring-Down Schedule 3.4(a) lists the Irvine campus lease with Cormorant Bay Properties II LLC but says only that a notice package was prepared and a landlord communication protocol assigned; it does not disclose consent conditions or disputed charges. Other documents show the consent requires an additional $12,500,000 letter of credit, separate from and in addition to the existing $3,000,000 LOC, and that Cormorant Bay asserts a July 31, 2023 invoice of $1,180,000 for after-hours HVAC/electrical charges and a 2022 operating-expense reconciliation of $642,000; $210,000 appears unlabeled. Cormorant Bay also states Northwind is a Restricted Platform Operator and consent is discretionary under Lease Section 16.4. Source documents: company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 3.4(a); cormorant-bay-irvine-campus-consent-and-charge-correspondence.docx; cormorant-bay-irvine-campus-lease-change-of-control-consent-correspond.docx.

- Sources: company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, cormorant-bay-irvine-campus-consent-and-charge-correspondence.docx, cormorant-bay-irvine-campus-lease-change-of-control-consent-correspond.docx
- Criteria: states C-590, C-591; same issue C-595

### 18. [exposure] Company PSUs 1,250,000 shares / $110M omitted from original capitalization and not covered by Section 2.8

Merger Agreement Section 3.2 and CDL Schedule 3.2 state only that Options and RSUs represent 20.2 million shares on a gross basis; Section 2.8 addresses Company Options, Company RSUs, and ESPP but not Company PSUs. Bring-Down Schedule 3.2(a) adds 1,250,000 Company PSUs at target and a $110,000,000 cash reserve calculated as 1,250,000 target shares × $88.00, with PSUs paid at target. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §§2.8, 3.2; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 3.2(a).

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx
- Criteria: states C-182; same issue C-183, C-184

### 19. [exposure] Spring-loaded derivative settlement funding gap and retention omitted

CDL Schedule 3.8 and Bring-Down Schedule 4.10 describe the spring-loaded grants derivative settlement as a $9.75 million payment plus governance reforms, expected to be funded by D&O insurance. A D&O settlement funding email states the insurers’ contribution is capped at $7,000,000 and Palisade bears a $2,000,000 retention, totaling $9,000,000 against the $9,750,000 payment and leaving $750,000 not expressly allocated. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx Schedule 3.8; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 4.10; 2023-06-21-d-o-settlement-funding-agreement-spring-loaded-grants-deriv.eml.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, 2023-06-21-d-o-settlement-funding-agreement-spring-loaded-grants-deriv.eml
- Criteria: states C-536, C-537; same issue C-538

### 20. [exposure] OFAC voluntary self-disclosure and ~$1.027M gross receipts omitted

Merger Agreement Section 3.19 contains sanctions/trade-control representations but the disclosure schedules and Bring-Down Schedule 4.14 do not disclose an OFAC voluntary self-disclosure. A coverage notice states Palisade made a May 5, 2023 preliminary voluntary self-disclosure regarding possible sanctions violations in digital in-game sales, with gross receipts of approximately $1,027,000, discovery on April 17, 2023, and a supplemental response expected on or before November 1, 2023. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §3.19; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 4.14; 2023-05-08-coverage-notice-ofac-voluntary-self-disclosure.eml.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, 2023-05-08-coverage-notice-ofac-voluntary-self-disclosure.eml
- Criteria: states C-155; same issue C-157, C-158

### 21. [exposure] DG Comp remedy described as royalty-free, but one remedy notice states €1.2M annual fee plus 5% royalty

Merger Agreement Section 3.16, the DG Comp Approval definition, and CDL Schedule 3.16 describe the May 15, 2023 DG Comp approval in Case No. M.10646 as including 10-year royalty-free EEA cloud-streaming behavioral remedies. The NordicStream remedy notice instead states an annual license fee of €1.2 million and a running royalty of 5% of net revenue under the remedy license. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §3.16 and DG Comp Approval definition; dg-comp-cloud-streaming-remedy-notice-nordicstream-gaming-ab.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, dg-comp-cloud-streaming-remedy-notice-nordicstream-gaming-ab.docx
- Criteria: none

### 22. [exposure] CMA provisional findings letter recites different termination-fee, deposit, cost-reimbursement and ticking-fee terms

Merger Agreement Section 8.3(c) and the Parent Termination Fee definition state a $3,000,000,000 reverse termination fee at signing, increasing to $3,500,000,000 upon the first extension on July 18, 2023, with no deposit or ticking fee. The CMA provisional findings/issues letter for the original transaction instead states Northwind would pay Palisade a $250,000,000 deposit within 10 business days after signing, a $1,200,000,000 reverse termination fee if CMA clearance is not obtained, up to $75,000,000 reimbursement of CMA Phase 2 costs, and a $10,000,000 per month ticking fee beginning March 1, 2023. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §8.3(c) and Parent Termination Fee definition; cma-provisional-findings-issues-letter-original-transaction.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, cma-provisional-findings-issues-letter-original-transaction.docx
- Criteria: none

### 23. [exposure] Santa Monica HQ landlord refusal, default assertion, and unpermitted Level P-2 UPS room omitted

Bring-Down Schedule 3.4(a) lists the Santa Monica HQ lease with Broadview West Realty LP and says only that a notice package was prepared and consent analysis reflected in the lease abstract/closing checklist. Broadview’s August 17, 2023 response states it does not consent to the proposed transfer at this time, conditions consent on an unconditional guaranty by Northwind Technologies, Inc. and cure of the Level P-2 items before countersigning, and reserves default and termination rights under Lease Sections 8.2, 8.3, 8.5, 14.3 and 14.5. Broadview also states it has not located written approval for the Level P-2 UPS/server room, battery energy storage system, glycol coolant loop, or related server-room systems. Source documents: company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 3.4(a); broadview-west-realty-santa-monica-hq-cure-and-consent-correspondence.docx.

- Sources: company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, broadview-west-realty-santa-monica-hq-cure-and-consent-correspondence.docx
- Criteria: states C-585, C-072; same issue C-589

### 24. [exposure] Aventine CSRAA upfront consideration stated as minimum €350M in board consent vs €375M in merger documents

Merger Agreement Section 3.15, Article X, CDL Schedule 3.15, and Post-Signing PS-3 describe the Aventine CSRAA as providing €375,000,000 upfront consideration plus a tiered royalty. The Palisade board consent for the restructured transaction and cloud-rights divestiture repeatedly authorizes upfront consideration 'not less than €350,000,000.' Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx §3.15 and Aventine CSRAA definition; palisade-board-consent-restructured-transaction-and-cloud-rights-dives.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, palisade-board-consent-restructured-transaction-and-cloud-rights-dives.docx
- Criteria: states C-023, C-213

### 25. [exposure] Appraisal D&O cost-sharing retention and caps omitted

CDL Schedule 3.8 and Bring-Down Schedule 4.13 discuss In re Palisade Appraisal and state that no separate escrow, holdback or special indemnity is provided; they do not disclose D&O cost-sharing terms. A D&O cost-sharing agreement states Palisade is responsible for the $1,250,000 applicable retention, insurers will advance or reimburse covered defense costs up to a $4,000,000 aggregate cap, and mediation expenses are shared up to $250,000 in aggregate. Source documents: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx Schedule 3.8; company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx Schedule 4.13; d-o-cost-sharing-agreement-in-re-palisade-appraisal.docx.

- Sources: agreement-and-plan-of-merger-by-and-among-northwind-technologies-inc-a.docx, company-disclosure-schedule-bring-down-and-supplemental-update-to-agre.docx, d-o-cost-sharing-agreement-in-re-palisade-appraisal.docx
- Criteria: none

### 26. [timing] CMA Approval cannot be obtained before the Outside Date; no executed second extension.

The CMA restructured Phase 1 review opened August 22, 2023 under Case Reference ME/7100/23 with a target decision date of October 13, 2023. The Outside Date was extended only to August 29, 2023 by the July 18, 2023 notice, and the Post-Signing Status Supplement says a second extension was only “under negotiation” as of August 22, 2023. CMA Approval is a Required Regulatory Approval and a Section 7.1(b) closing condition, so the condition cannot be satisfied before the Outside Date; absent a further extension, Section 8.1 permits termination. No executed second extension/notice appears in the provided materials.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §§1.2, 7.1(b), 8.1, Art. X (“CMA Approval,” “Outside Date”), Post-Signing Status Supplement to Agreement and Disclosure Schedules (Aug. 22, 2023), §§PS-1, PS-2, Company Disclosure Schedule Bring-Down and Supplemental Update (Aug. 22, 2023), Sch. 3.16, Exhibit F — Regulatory Approvals Schedule, Notice of Automatic Extension of Outside Date dated July 18, 2023
- Criteria: none

### 27. [timing] Parent Termination Fee increased to $3.5 billion on the first extension; regulatory-block payment exposure.

The first automatic extension on July 18, 2023 increased the Parent Termination Fee from $3,000,000,000 to $3,500,000,000. If the Agreement is later terminated for a regulatory-block failure, Section 8.3(c) makes the $3.5 billion fee payable. No payment is yet due unless and until that termination occurs, but the increased exposure is fixed.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §8.3(c), Art. X (“Parent Termination Fee”), Post-Signing Status Supplement (Aug. 22, 2023), §PS-1, Notice of Automatic Extension of Outside Date dated July 18, 2023
- Criteria: none

### 28. [timing] Ubitex prior written approval for a Restricted Transfer is absent; up to $22,000,000 reimbursement/termination exposure.

The Ubitex APAC cloud-parity agreement treats a Change of Control of Palisade, Vermillion or their ultimate parent to a U.S. Cloud Platform Provider as a Restricted Transfer requiring Ubitex’s prior written approval; without approval Ubitex may terminate on 30 days’ notice and require reimbursement of documented launch and localization costs up to US$22,000,000. The Company Disclosure Schedule Bring-Down’s Disclosure Schedule 4.3(b) nevertheless states that no other platform/cloud counterparty consent is required, and no Ubitex approval appears.

- Sources: Company Disclosure Schedule Bring-Down (Aug. 22, 2023), Disclosure Schedule 4.3(b), Vermillion Publishing LLC Member Consent — Ubitex APAC Cloud Parity Agreement, Agreement and Plan of Merger dated January 20, 2022, Sch. 3.15
- Criteria: states C-064, C-065

### 29. [timing] Yamato change-of-control termination right/notice is not addressed.

The Yamato platform-parity agreement gives Yamato a 90-day termination-for-convenience right during the 12 months following a Change in Control of Vermillion or Palisade to a Competing Platform Operator. Northwind operates the Nova console/NovaCloud platform businesses. No Yamato notice, waiver or consent appears, and Disclosure Schedule 4.3(b) does not list Yamato as a required counterparty consent/notice item.

- Sources: Vermillion Publishing LLC Member Consent — Yamato Platform Parity Agreement, §18.2, Agreement and Plan of Merger dated January 20, 2022, Sch. 3.15, Company Disclosure Schedule Bring-Down (Aug. 22, 2023), Disclosure Schedule 4.3(b)
- Criteria: states C-039

### 30. [timing] Yamato $150,000,000 support and parity fee was due January 5, 2023; no evidence of payment/receipt.

The Yamato platform-parity agreement required Yamato to pay Palisade a non-refundable support and parity fee of US$150,000,000 on January 5, 2023. The provided materials do not evidence payment or receipt.

- Sources: Vermillion Publishing LLC Member Consent — Yamato Platform Parity Agreement, §5.2, Agreement and Plan of Merger dated January 20, 2022, Sch. 3.15, Post-Signing Status Supplement (Aug. 22, 2023), §PS-3
- Criteria: states C-316

### 31. [timing] Liffey Quays change-of-control landlord consent remains outstanding, with unmet conditions.

The August 21, 2023 Liffey Quays consent conditions require a renewed rent deposit deed and an electrical-load compliance certificate before consent; the file status remains that consent is outstanding and no date is stated for delivery or consent. The Company Disclosure Schedule Bring-Down Schedule 3.4(a) lists only Santa Monica and Irvine real-property consent/notice items and contains no Liffey Quays entry.

- Sources: Liffey Quays Dublin Office Lease Change of Control Consent Conditions (Aug. 21, 2023), Company Disclosure Schedule Bring-Down (Aug. 22, 2023), Sch. 3.4(a), Agreement and Plan of Merger dated January 20, 2022, Sch. 3.14
- Criteria: same issue C-083, C-084

### 32. [timing] Liffey Quays rent deposit renewal/replacement due August 31, 2023.

The August 1, 2023 reminder requires the renewed, extended or replacement rent deposit instrument to be finally executed or issued and delivered by August 31, 2023—30 days before the current instrument’s September 30, 2023 expiry. No delivery or replacement instrument appears.

- Sources: Liffey Quays DAC Rent Deposit Renewal Reminder (Aug. 1, 2023), Liffey Quays Dublin Office Lease Change of Control Consent Conditions (Aug. 21, 2023), Agreement and Plan of Merger dated January 20, 2022, Sch. 3.14
- Criteria: same issue C-084

### 33. [timing] Santa Monica HQ permit/plan cure evidence due September 15, 2023.

Broadview West Realty LP’s August 16, 2023 cure notice requests evidence of all required permits and landlord-approved plans by September 15, 2023; Lease Section 8.5 makes a violation an Event of Default if not cured within 30 days after written notice. No cure evidence appears.

- Sources: Santa Monica HQ Level P-2 UPS Room Permit and Facilities Compliance File, Agreement and Plan of Merger dated January 20, 2022, Sch. 3.14
- Criteria: same issue C-589

### 34. [timing] No executed Certificate of Merger appears.

Section 1.3 requires the Certificate of Merger to be executed and filed with the Delaware Secretary of State at Closing; Section 7.1(c) makes acceptance for filing a closing condition; Exhibit A is a form with a blank date and signature line. No executed certificate appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §§1.3, 7.1(c), Exhibit A, Palisade Interactive, Inc. Form 8-K dated January 20, 2022, Item 1.01
- Criteria: none

### 35. [timing] No Exchange Agent appointment or Exchange Fund evidence appears.

Section 2.5 requires Parent to appoint an Exchange Agent before the Effective Time and to deposit the Exchange Fund at or prior to the Effective Time; Section 7.3(4) makes establishment of the Exchange Fund a condition to the Company’s obligation. No exchange agent agreement, appointment letter, or funding evidence appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §§2.5, 7.3(4), Exhibit D
- Criteria: none

### 36. [timing] No six-year prepaid D&O tail policy evidence appears.

Section 6.8 requires Parent to cause the Surviving Corporation to purchase a prepaid six-year directors’ and officers’ liability tail policy prior to or at the Effective Time, covering acts or omissions at or before the Effective Time. No policy, binder, or purchase evidence appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §6.8, Company Disclosure Schedule, Sch. 6.8, Company Disclosure Schedule, Sch. 3.17, Palisade Interactive, Inc. Form 8-K dated January 20, 2022, Item 1.01
- Criteria: none

### 37. [timing] Executed Company and Parent officer certificates are absent.

Sections 7.2(4) and 7.3(3) require officer certificates at Closing; Exhibit E contains blank forms. No executed Company officer certificate or Parent officer certificate appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §§7.2(4), 7.3(3), Exhibit E
- Criteria: none

### 38. [timing] First annual CRD consent-decree monitor report due September 30, 2023; no report appears.

The CRD consent decree requires the first annual monitor report by September 30, 2023, with Ridgeway Ethics Group LLC as independent compliance monitor. Section 6.12 and Post-Signing Status Supplement PS-4 repeat the date. No monitor report or filing evidence appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §6.12, Company Disclosure Schedule, Sch. 3.8, 3.11, Post-Signing Status Supplement (Aug. 22, 2023), §PS-4, Order Setting Consent Decree Implementation Conference
- Criteria: none

### 39. [timing] Spring-loaded grants derivative settlement final approval hearing September 14, 2023; no final order appears.

The settlement dated June 22, 2023 provides for a $9.75 million payment expected to be funded by D&O insurance plus governance reforms, with final approval hearing scheduled September 14, 2023. No final approval order or hearing result appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §3.8, Post-Signing Status Supplement (Aug. 22, 2023), §PS-5, Company Disclosure Schedule Bring-Down (Aug. 22, 2023), Sch. 4.10, D&O Settlement Funding Agreement for Spring-Loaded Grants Derivative Action
- Criteria: states C-596, C-597

### 40. [timing] Aventine CSRAA escrow release acknowledgement is absent.

Disclosure Schedule 4.3(b) lists the Aventine escrow release acknowledgement as a required closing/implementation action. The Aventine CSRAA was executed in escrow on August 22, 2023 for €375 million upfront plus tiered royalty, but no escrow release acknowledgement appears; the status is only “closing checklist.”

- Sources: Company Disclosure Schedule Bring-Down (Aug. 22, 2023), Disclosure Schedule 4.3(b), Agreement and Plan of Merger dated January 20, 2022, §6.13, Post-Signing Status Supplement (Aug. 22, 2023), §PS-3, Aventine Studios SA Cloud Streaming Rights Assignment Agreement (executed in escrow Aug. 22, 2023)
- Criteria: states C-020, C-023

### 41. [timing] Kirin platform-parity acknowledgement remains open.

Disclosure Schedule 4.3(b) lists the Kirin July 16, 2023 platform-parity acknowledgement as an open item as of August 22, 2023. No acknowledgement appears.

- Sources: Company Disclosure Schedule Bring-Down (Aug. 22, 2023), Disclosure Schedule 4.3(b), Post-Signing Status Supplement (Aug. 22, 2023), §PS-3, Kirin Interactive Co., Ltd. 10-year Frontline Ops platform-parity side agreement dated July 16, 2023
- Criteria: same issue C-032

### 42. [timing] No Rule 16b-3 approval resolution appears.

Section 6.10 requires the Company Board, prior to the Effective Time, to approve for Rule 16b-3 purposes the disposition of Company common stock and equity awards by officers and directors in connection with the Merger. The January 20, 2022 Palisade Board Written Consent does not contain a Rule 16b-3 resolution, and no other approval appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §6.10, Palisade Board Written Consent — Merger Agreement Approval — January 20 2022
- Criteria: none

### 43. [timing] No definitive proxy statement or stockholder meeting materials appear.

Section 5.3 required the Company to prepare and file a proxy statement and convene a stockholder meeting; Section 6.3 covers SEC filings. The Post-Signing Status Supplement records that the special meeting occurred April 28, 2022 with 98% approval, but no definitive proxy statement or meeting materials appear in the provided materials.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §§5.3, 6.3, Palisade Interactive, Inc. Form 8-K dated January 20, 2022, Item 1.01, Post-Signing Status Supplement (Aug. 22, 2023), §PS-1
- Criteria: none

### 44. [timing] FIRPTA certificate absent if applicable.

Section 7.2(5) makes delivery of a FIRPTA certificate a condition to Parent’s and Merger Sub’s obligations “if applicable.” No FIRPTA certificate appears.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §7.2(5)
- Criteria: none

### 45. [timing] Director resignation letters absent at Parent’s request.

Section 6.7 requires the Company, at Parent’s request, to deliver resignation letters from directors of the Company and its subsidiaries effective at the Effective Time. No resignation letters or Parent request appear.

- Sources: Agreement and Plan of Merger dated January 20, 2022, §6.7
- Criteria: none

## Files

- Findings: `review-app/data/llm_runs/gaming-strategic-acquisition/findings.json`
- Exact prompts: `review-app/data/llm_runs/gaming-strategic-acquisition/prompts_stage1.jsonl` and `prompts_stage2.jsonl`
- Saved answers (rerun costs nothing): `review-app/data/llm_runs/gaming-strategic-acquisition/responses/`
- Scorecard source: `review-app/scoring/llm_gaming.py`
