# Batch 1 — model answers for review

Model `z-ai/glm-5.3:free` via Decart; 53 s; tokens in 82882, out 9769; cost $0; finish: stop.

The checks are mechanical: is each quote found word for word in the text that was sent, are cited ids from this cluster, do the dollar and percent figures anywhere in the answer occur in the text (amounts compared by value). They do not judge whether the summary is right.

## C1. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/manufacturing

Documents sent: [26] schedule-ip-1-shared-manufacturing-ip-and-background-ip-cross-license.docx, [27] schedule-ip-2-manufacturing-process-ip-transfer-schedule.docx, [30] schedule-ts-2-manufacturing-systems-access-and-network-segmentation-tr.docx

**Checks:** 124 words; 5 figures, 1 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Three executed schedules to the Master Transfer Agreement for Europe and Competitor Programs Carve-Out, effective July 1, 2024, among Prairie Aerostructures Holdings, Prairie Opco, Rhône-Aigle Aéronautique SE and transferred companies (UK, France, Kinston, Morocco) plus the Prairie-Selat JV. Document 26 is Schedule IP-1, licensing Shared Manufacturing IP, Technical Data and Background IP (perpetual, royalty-free) for the S250, S320 and S450 programs, with appendices listing patents, trade secrets, exclusions and a trademark transition matrix. Document 27 is Schedule IP-2 itemizing manufacturing-process IP for Kinston, Belfast and the Subang JV, including autoclave recipes and CAD/CAM assets. Document 30 is Schedule TS-2, covering MES/PLM access (Windmill MES, PR-ENG-SEC), identity administration and network segmentation between PR-ENG-SEC and the Building 3 Secure Engineering Enclave, with Phase 2 due 2025-03-31.

**Similarities**

- 26, 27 and 30 are all effective July 1, 2024 schedules to the Master Transfer Agreement for the Europe and Competitor Programs carve-out
- 26 and 27 both identify Prairie Aerostructures Operating LLC as IP licensor/owner and Prairie-Selat Aerostructures Sdn. Bhd. as the 30.1% JV interest
- 27 and 30 both cover controlled technical data, export-control handling and Kinston/Belfast site operations

**Differences**

- 26 is a full license grant of Background IP and Shared Manufacturing IP; 27 is an itemization of manufacturing-process IP by site; 30 is a transition-services schedule for systems access
- 27 adds Selat Aviation Industries Bhd. as referenced JV partner and Prairie Aerostructures Holdings' Wichita address, entities not in 26's party table
- 30 uniquely covers network segmentation with the Building 3 Secure Engineering Enclave (Cage 8H2X4) and Prairie Defense & Space Systems Inc., absent from 26 and 27

**Tables and spreadsheets**

- Table 1 Parties and Capacities lists eight parties including Seller Parent, Licensor, Buyer, four Transferred Companies and the JV licensee [26]
- Section 4.1 requires a Manufacturing-Process-IP table with defined columns, populated in Section 5 for Kinston/Belfast and Section 6 for Subang [27]
- Section 3 incorporates TSA §4.1 PLM-access requirements for S450, S250 and 990 program continuity and TSA Exhibit B service listings [30]

**Flags**

- target completion date for Phase 2 network segmentation between PR-ENG-SEC and the Building 3 secure engineering enclave is 2025-03-31 [30]
- 12.3 Kinston and Defense-Adjacent Data [26]

**Key figures**

- July 1, 2024 — Effective date of Schedules IP-1, IP-2 and TS-2 [26]: “Effective Date: July 1, 2024”
- 30.1% — Prairie's joint-venture interest in Prairie-Selat Aerostructures Sdn. Bhd. [26]: “Prairie’s 30.1% joint-venture interest”
- PC-0704 — FAA Production Certificate held by Prairie Opco [26]: “holder of FAA Production Certificate PC-0704”
- 2014-08-15 — Date of the Prairie-Selat JV shareholders agreement [27]: “Prairie-Selat JV shareholders agreement dated 2014-08-15”
- 2025-03-31 — Target completion date for Phase 2 network segmentation [30]: “is to be implemented in Phase 2 is 2025-03-31”

## C2. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/master-transfer-agreement

Documents sent: [14] master-transfer-agreement-europe-and-competitor-programs-carve-out-rh-.docx, [15] master-transfer-agreement-schedule-1-1-transferred-operating-sites-and.xlsx, [16] master-transfer-agreement-schedule-2-1-a-transferred-companies-and-equ.xlsx, [17] master-transfer-agreement-schedule-2-1-b-transferred-program-assets-an.xlsx, [18] master-transfer-agreement-schedule-2-1-c-transferred-brand-and-registe.xlsx

**Checks:** 121 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

The executed Master Transfer Agreement for Europe and Competitor Programs Carve-Out dated July 1, 2024 [14], plus principal schedules in spreadsheet form. Prairie Aerostructures Holdings, Inc. is Seller; Rhône-Aigle Aéronautique SE is Buyer; transferred companies are Prairie UK, Prairie France, Prairie Kinston and Prairie Morocco, plus Prairie's 30.1% interest in Prairie-Selat Aerostructures Sdn. Bhd. Consideration is $1 cash plus a $200,000,000 non-interest-bearing, unsecured Transition Credit Facility maturing on the fifth anniversary of the Carve-Out Closing. The merger and carve-out closings must occur within 48 hours of each other. Supporting workbooks [15], [16], [17], [18] schedule transferred operating sites and lease rents, transferred companies and equity, program assets and manufacturing process IP, and transferred brand/registered trademark assets including a transition brand license.

**Similarities**

- 14, 15, 16, 17 and 18 all implement the same carve-out perimeter of four transferred companies plus the 30.1% Prairie-Selat JV interest
- 15, 16, 17 and 18 are schedules to the July 1, 2024 Master Transfer Agreement and cross-reference Schedule 2.1 designations
- 14, 16 and 17 each identify Prairie Aerostructures Holdings as seller and Rhône-Aigle Aéronautique SE as purchaser for all transferred interests

**Differences**

- 14 is the narrative agreement; 15-18 are itemizing spreadsheets covering sites/leases, entities/consideration, program assets, and trademarks respectively
- 15's Rent_Summary sheet computes annual rent totals (e.g., 4,100,000) by currency, while 16 computes entity counts (4 Transferred Companies, 1 joint venture interest)
- 18 uniquely covers registered trademarks and a transition brand license with a no-reciprocal-license-confirmation sheet, not addressed in 15-17

**Tables and spreadsheets**

- Rent_Summary sheet sums annual rents by currency across transferred sites (G2–G4 formulas resolving to 4,100,000; 3,600,000; 2,100,000) [15]
- Reconciliations sheet counts 5 transferred interests: 4 Transferred Companies and 1 joint venture interest [16]
- 06 Summary and Validation sheet checks category coverage (4 categories) and parties with registered brand ownership (2) [18]

**Flags**

- The parties acknowledge that Schedule 1.1 attributes FY23 revenue of $572.0 million to the Europe & Competitor Programs segment [14]

**Key figures**

- $1 cash consideration and $200,000,000 — Carve-out consideration: $1 cash plus transition credit facility [14]: “Consideration Summary: $1 cash consideration and $200,000,000 non-interest-bearing, unsecured Transition Credit Facility”
- forty-eight (48) hours — Required interval between carve-out and merger closings [14]: “are required to occur within forty-eight (48) hours of each other”
- $572.0 million — FY23 revenue attributed to the Europe & Competitor Programs segment [14]: “Schedule 1.1 attributes FY23 revenue of $572.0 million to the Europe & Competitor Programs segment”
- 30.1% — Prairie's equity interest in Prairie-Selat Aerostructures Sdn. Bhd. [14]: “Prairie’s 30.1% equity interest in Prairie-Selat Aerostructures Sdn. Bhd.”
- 4,100,000 — Annual rent total computed in Schedule 1.1 Rent_Summary [15]: “=SUMIFS(Schedule_1.1_Sites!N:N,Schedule_1.1_Sites!M:M,A2) -> 4100000 (4,100,000) [ok]”

## C3. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/project-meadowlark

Documents sent: [13] agreement-and-plan-of-merger-project-meadowlark-executed-july-1-2024.docx, [22] project-meadowlark-company-disclosure-schedules-to-agreement-and-plan-.docx

**Checks:** 127 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

The fully executed Agreement and Plan of Merger dated July 1, 2024 [13], by which Trentwood Aerospace Corporation, as Parent, acquires Prairie Aerostructures Holdings, Inc. (NYSE: PAER) through an all-stock merger of Meadowlark Merger Sub, Inc. into Prairie, with Prairie surviving as a wholly owned Trentwood subsidiary. Each Prairie share converts into 0.4185 Trentwood shares, subject to a symmetric 7.5% collar around Parent's 15-trading-day VWAP measured five trading days before Closing; only fractional-share cash is paid. Headline values are approximately $4.7 billion equity and $8.3 billion enterprise value including approximately $3.6 billion net debt. The agreement is linked to the Rhône-Aigle carve-out, with closings within 48 hours. Document 22 contains Prairie's Company Disclosure Schedules, including capitalization (117,200,000 shares; 4,862,410 unvested RSUs), subsidiaries, stock awards and litigation/IP/permit schedules.

**Similarities**

- 13 and 22 are both dated July 1, 2024 and cover the same Project Meadowlark merger among Trentwood, Meadowlark Merger Sub and Prairie
- 13 and 22 both describe the linked Rhône-Aigle carve-out transferring the four European/competitor companies plus the 30.1% Subang interest
- 13 and 22 both reference the 0.4185 exchange ratio and all-stock consideration for Prairie public holders

**Differences**

- 13 is the definitive merger agreement with articles on merger mechanics, representations, covenants and termination fees; 22 is Prairie's disclosure schedules qualifying those representations
- 13 states transaction-level economics (0.4185 ratio, $4.7B/$8.3B values, 48-hour linkage); 22 provides entity-level detail such as subsidiary ownership, RSU counts and carve-out status per entity
- 22 discloses capitalization as of 2024-06-30 including 4,862,410 unvested RSUs, a figure not in 13

**Tables and spreadsheets**

- Table of Contents lists Articles I-X and exhibits including Working Capital Schedule, Exchange Agent Agreement and Integration Schedule [13]
- Schedule 3.5(a) capitalization table itemizes holders: Ridgeback Capital Partners V 7,266,400; institutional float 101,846,800; total 117,200,000 [22]
- Schedule Index tables map disclosure schedules to Agreement sections with page references [22]

**Flags**

- No Escrow; No Holdback; No Special Indemnity [13]
- Prairie holds a 30.1% interest; Selat Aviation Industries Bhd. holds a 69.9% interest [22]

**Key figures**

- 0.4185 — Exchange ratio of Trentwood shares per Prairie share [13]: “an Exchange Ratio of 0.4185 share of Parent Common Stock for each share of Company Common Stock”
- $4.7 billion — Approximate headline equity value for the Company [13]: “an approximate $4.7 billion headline equity value for the Company”
- 117,200,000 — Shares of Company Common Stock outstanding as of 2024-06-30 [22]: “Prairie Aerostructures Holdings, Inc. had 117,200,000 shares of Company Common Stock outstanding”
- 4,862,410 — Unvested RSUs outstanding as of 2024-06-30 [22]: “Schedule 3.5(b) lists 4,862,410 unvested RSUs”
- approximately 8.0% — Ridgeback affiliated funds' holding of Company Common Stock [13]: “holding approximately 8.0% of the outstanding shares of Company Common Stock”

## C4. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/project-meadowlark-carve-out-operating-plan-schedule

Documents sent: [19] project-meadowlark-carve-out-operating-plan-schedule-belfast-and-prest.xlsx, [20] project-meadowlark-carve-out-operating-plan-schedule-casablanca-and-su.xlsx, [21] project-meadowlark-carve-out-operating-plan-schedule-kinston-and-saint.xlsx

**Checks:** 118 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Three carve-out operating-plan workbooks prepared for the Rhône-Aigle carve-out under the Master Transfer Agreement. Document 19 covers the Belfast and Prestwick sites (Prairie Aerostructures UK Ltd.), with site registers, continuity assumptions, program support matrices, headcount plans, lease assumptions, a 58-row monthly production horizon, transition resources, systems access registers, customer-contract linkage and closing timing dependencies. Document 20 covers Casablanca and Subang, including workstreams for Casablanca harness/machining work and the Subang JV workstream, plus an FY2030-2032 production horizon and lease occupancy economics. Document 21 covers Kinston and Saint-Nazaire, with site master and metrics, production horizon, transition resources, lease/rent register, closing timing and an operating rollup comparing Kinston and Saint-Nazaire values. Each workbook traces its facts to agreement sections and schedules.

**Similarities**

- 19, 20 and 21 are all operating-plan schedules keyed to the Rhône-Aigle carve-out perimeter of transferred entities and sites
- All three include site registers with operator, address, lessor/landlord and square footage, plus production-horizon sheets by program
- 19 and 21 both include transition-resources sheets and closing-timing sheets tied to agreement references

**Differences**

- 19 covers UK sites (Belfast, Prestwick); 20 covers Casablanca and the Subang JV; 21 covers Kinston and Saint-Nazaire
- 19 has a Systems_Access_Register and Customer_Contract_Linkage; 21 instead has an Operating_Rollup and Lease_Rent_Register; 20 has an FY2030_2032 horizon and Ownership_and_Perimeter sheet
- 20's Lease_Occupancy_Economics computes derived ratios (e.g., 250 headcount basis) whereas 21's Site_Metrics computes square-feet-per-employee and rent-per-square-foot columns

**Tables and spreadsheets**

- Operating_Checks formulas D2-D4 sum headcount for UK-BFS and UK-PIK (table references reported as unsupported in the extract) [19]
- Lease_Occupancy_Economics computes rent-per-square-foot and headcount-based ratios in columns I-K [20]
- 08 Operating_Rollup compares Kinston vs Saint-Nazaire metrics with formula/basis column; 09 Source_Map traces 29 facts to source documents [21]

**Key figures**

- 88.4211 — Computed value in Casablanca/Subang lease occupancy economics (rent per sq ft style ratio) [20]: “=E2/F2 -> 88.4211 [computed]”
- 250 — Computed headcount basis in lease occupancy economics [20]: “=F2/H2 -> 250 [computed]”
- 22105.3 — Computed square feet per headcount unit in lease occupancy economics [20]: “=E2/H2 -> 22105.3 [computed]”
- UK-BFS — Site ID for Belfast used in headcount check formulas [19]: “=SUMIFS(Headcount_Plan[Operating-Plan Headcount],Headcount_Plan[Site ID],"UK-BFS")”
- 49.05 — Placeholder example of a computed rollup check value style in the Kinston/Saint-Nazaire workbook control checks [21]: “08 Operating_Rollup (15 rows). Columns: Metric, Kinston Value, Saint-Nazaire Value, Combined / Rollup, Currency / Unit, Formula / Basis”

## C5. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/transition

Documents sent: [28] schedule-tm-1-trademark-transfer-and-transition-brand-license-schedule.docx, [32] schedule-ts-4-site-operations-and-supply-chain-cutover-transition-serv.docx, [34] transition-credit-facility-agreement-and-schedule-rh-ne-aigle-carve-ou.docx

**Checks:** 144 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Three executed documents supporting the Rhône-Aigle carve-out transition. Document 28 is Schedule TM-1, the trademark transfer and transition brand license schedule to the Master Transfer Agreement (July 1, 2024), covering registered marks owned by Prairie Aerostructures UK Ltd. and Prairie Aérostructures France SAS, trade names, domains, recordal mechanics and a limited, non-exclusive, royalty-free license for Rhône-Aigle to use the Prairie name for 180 days after Closing for signage, packaging and documentation transition. Document 32 is Schedule TS-4, site operations and supply-chain cutover transition services provided by Prairie Opco for Kinston, Belfast, Prestwick, Saint-Nazaire, Casablanca and the Subang JV, with a Cutover Period from 30 days before to 60 days after each Local Closing and a Stabilization Period to 180 days after. Document 34 is the Transition Credit Facility Agreement: $200,000,000 face amount, 0.00% interest, unsecured, maturing on the fifth anniversary of the Carve-Out Closing.

**Similarities**

- 28, 32 and 34 are all effective July 1, 2024 and attached to the Master Transfer Agreement for the Europe and Competitor Programs carve-out
- 28, 32 and 34 each identify Prairie Aerostructures Holdings as seller and Rhône-Aigle Aéronautique SE as buyer/recipient
- 32 and 34 both enumerate the transferred companies (UK, France, Kinston, Morocco) and the Subang JV interest within their scope

**Differences**

- 28 governs brand/trademark matters; 32 governs operational cutover services; 34 governs financing of transition invoices
- 32's service periods run 30 days before to 180 days after Local Closing; 34's facility runs to the fifth anniversary of the Carve-Out Closing; 28's brand license runs 180 days after Closing
- 34 lists Prairie Aerostructures Holdings as Lender with a right to designate a lending affiliate, a role not found in 28 or 32

**Tables and spreadsheets**

- Table of Contents lists Annexes A-G including Registered Trademark Register, Transition Brand-Use Matrix and EUIPO/UKIPO Recordal Data [28]
- Facility Term summary table lists amount, rate, security, maturity, amortization and purpose; Schedules 1-5 and Exhibits A-D govern draws [34]
- Section 2 definitions enumerate Supported Transferred Companies and Supported Sites including Selat Aerospace Park in Subang [32]

**Flags**

- No Security Enforcement [34]

**Key figures**

- 180 days — Duration of the transition brand license after Closing [28]: “to use the Prairie name for 180 days after Closing”
- $200,000,000 — Face amount of the Transition Credit Facility [34]: “Facility face amount $200,000,000”
- 0.00% — Interest rate on the facility [34]: “Interest rate 0.00% per annum”
- Fifth anniversary — Facility maturity date [34]: “Maturity Fifth anniversary of the Carve-Out Closing Date”
- $1 cash plus a $200 million — Carve-out consideration recited in Schedule TS-4 [32]: “a carve-out consideration structure of $1 cash plus a $200 million non-interest-bearing transition credit facility”

## C6. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/transition-services

Documents sent: [29] schedule-ts-1-employee-data-and-hris-transition-services.docx, [31] schedule-ts-3-engineering-and-quality-transition-services.docx, [33] schedule-ts-5-finance-tax-and-corporate-support-transition-services.docx

**Checks:** 139 words; 5 figures, 1 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Three transition-services schedules to the Master Transfer Agreement, all effective July 1, 2024, with Prairie Aerostructures Operating LLC as provider and Rhône-Aigle Aéronautique SE as recipient. Schedule TS-1 [29] covers employee data and HRIS transition for the UK, France and Morocco workforces (Belfast, Prestwick, Saint-Nazaire, Casablanca), including personnel-file delivery, read-only hosting of Workday, Kronos and the Engineering Skills Matrix from Wichita, data-field inventories, security standards and migration/exit procedures. Schedule TS-3 [31] covers engineering and quality transition services, including Belfast S250 rework engineering support and controlled-data package migration to Prairie Morocco and Rhône-Aigle integration teams, for a Service Period ending 180 days after the Carve-Out Closing. Schedule TS-5 [33] covers finance, tax and corporate support: six monthly close cycles after Local Closing, general ledger extracts, AP/AR records, tax workpapers, treasury administration including $200M facility administration support, and statutory books migration.

**Similarities**

- 29, 31 and 33 are all July 1, 2024 transition-services schedules naming Prairie Opco as provider and Rhône-Aigle as recipient
- All three defer system-access, identity administration and network segmentation matters to Schedule TS-2
- 29 and 31 both specify 180-day-style service periods tied to the Carve-Out Closing and cover Belfast operations

**Differences**

- 29 covers only UK, France and Morocco employee populations; 31 adds Prairie Kinston-related PLM scope indirectly and focuses on Belfast rework and Casablanca; 33 covers all four transferred companies plus the Subang JV interest
- 31's Service Period is expressly 180 days after the Carve-Out Closing; 33's monthly close support runs six cycles after Local Closing; 29's hosting runs up to 24 months
- 33 uniquely covers treasury administration including $200M Transition Credit Facility administration support and statutory books migration, absent from 29 and 31

**Tables and spreadsheets**

- Appendices A-G structure the schedule: covered sites/populations, data-field inventory, file delivery specs, hosting descriptions, access procedures, exit certificate and data protection addendum [29]
- Exhibit A Service Catalogue and Service Levels with Exhibits B-F covering ticket intake, escalation, controlled-data inventory, fees and migration batch acceptance [31]
- Exhibits TS-5-A through TS-5-I include service matrix, close calendar, GL extract specs, AP/AR reports, tax workpaper index, records checklist and invoicing/facility administration [33]

**Flags**

- Confidential treatment requested [29]

**Key figures**

- 180 days — Service Period for Schedule TS-3 after the Carve-Out Closing Date [31]: “ending 180 days after the Carve-Out Closing Date”
- six — Number of monthly close cycles supported after Local Closing under TS-5 [33]: “5.2 Six Monthly Close Cycles After Local Closing”
- 24 months — HR systems hosting period referenced in TS-1's service architecture [29]: “5.8 Service Period”
- 2024-07-01 — Effective date of Schedule TS-5 [33]: “Effective 2024-07-01”
- PC-0704 — FAA Production Certificate held by Prairie Opco, referenced in TS-3 [31]: “It is the holder of FAA Production Certificate PC-0704”

## C7. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/draycott-bishop

Documents sent: [37] draycott-bishop-board-process-update-strategic-alternatives-and-outrea.pptx, [38] draycott-bishop-board-valuation-update-exchange-ratio-and-collar-frame.pptx, [40] draycott-bishop-final-board-approval-presentation-process-record-and-r.pptx, [41] draycott-bishop-fy24-signing-case-and-performance-update-june-28-2024.pptx, [42] draycott-bishop-lead-financial-advisory-engagement-letter-project-mead.docx, [43] draycott-bishop-ltm-ebitda-bridge-review-march-31-2024-case.pptx, [45] draycott-bishop-rh-ne-aigle-carve-out-valuation-and-separation-overvie.pptx, [46] draycott-bishop-supplemental-engagement-letter-rh-ne-aigle-carve-out-w.docx

**Checks:** 140 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Eight Draycott & Bishop LLC sell-side advisor deliverables to the Prairie board and Special Committee during Project Meadowlark. Engagement letters dated February 12, 2024 [42] and June 10, 2024 [46] appoint the firm exclusive lead financial advisor, with the supplemental letter covering the Rhône-Aigle carve-out workstream ($1 cash plus $200,000,000 non-interest-bearing transition credit facility). Board updates of May 2 [37], May 22 [45] and June 12 [38] track strategic alternatives, carve-out perimeter and exchange-ratio/collar mechanics (0.4185 ratio, ±7.5% collar around Trentwood's 15-day VWAP, ~49,050,000 new Trentwood shares). A May 30 LTM EBITDA bridge review [43] normalizes seller-adjusted EBITDA of $42,300,000 by $167,700,000 of add-backs to $(125,400,000). The June 28 signing-case deck [41] sets the FY24 adjusted EBITDA forecast at $65,000,000 against H1 actual/flash of $(165,200,000), and the June 30 final approval presentation [40] records the process chronology and fairness-opinion deliveries.

**Similarities**

- 37, 38, 40, 41, 43, 45 all present the same transaction economics: 0.4185 exchange ratio, ±7.5% collar, ~$4.7B equity and ~$8.3B enterprise value
- 37, 40, 41, 45 all state the carve-out consideration of $1 cash plus a $200,000,000 non-interest-bearing transition credit facility
- 42 and 46 are both engagement letters confirming Draycott Bishop as Prairie's exclusive lead financial advisor

**Differences**

- Dates span February 12, 2024 [42] through June 30, 2024 [40], moving from engagement to final board approval
- 43 is the only EBITDA bridge document, normalizing to $(125,400,000) LTM EBITDA; 41 presents the $65,000,000 FY24 signing case
- 38 uniquely details share-issuance math (117,200,000 × 0.4185 = 49,048,200) and collar boundaries (92.5/107.5 indexed)

**Tables and spreadsheets**

- EBITDA bridge waterfall: $42.3M seller-adjusted less $64.5M rate-cap, $48.2M Renton labor, $29.6M premium freight, $25.4M Belfast rework = $(125.4)M normalized [43]
- Share-issuance math slide: 117,200,000 × 0.4185 = 49,048,200, rounded to ~49,050,000 Trentwood shares [38]
- Quarterly EBITDA cadence table: Q1 $(78.4)M, April $(31.2)M, May $(28.5)M, June flash $(27.1)M, Q3 $54.6M, Q4 $175.6M [41]

**Flags**

- FAA Certificate Action letter dated March 15, 2024 places PC-0704 under review [37]
- Prairie UK Belfast is in the Rhône-Aigle carve-out scope [43]
- Retirement Plan A underfunding: $300 million [38]

**Key figures**

- 0.4185 — Exchange ratio of Trentwood shares per Prairie share [38]: “Exchange ratio: 0.4185 Trentwood share per Prairie share”
- $(125,400,000) — Normalized LTM 3/31/24 EBITDA after add-backs [43]: “Normalized LTM EBITDA: $(125,400,000)”
- $65,000,000 — FY24 adjusted EBITDA signing-case forecast [41]: “FY24 adjusted EBITDA forecast: $65,000,000”
- $85 million — Cash retention pool across approximately 340 key employees [40]: “Retention pool: $85 million across approximately 340 key employees”
- $5.6 billion — Rhône-Aigle program backlog [45]: “Rhône-Aigle program backlog: approximately $5.6B”

## C8. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/executive-retention-term-sheet

Documents sent: [35] audrey-m-chen-executive-retention-term-sheet.docx, [36] david-n-patel-executive-retention-term-sheet.docx, [49] henrik-van-der-meer-executive-retention-term-sheet.docx, [51] julia-s-feldkamp-executive-retention-term-sheet.docx, [53] mark-t-ellison-executive-retention-term-sheet.docx, [54] miguel-a-arroyo-executive-retention-term-sheet.docx, [55] niamh-r-oconnell-executive-retention-term-sheet.docx, [80] sabine-a-ozdemir-executive-retention-term-sheet.docx

**Checks:** 127 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Eight executed executive retention term sheets, all effective and signed July 1, 2024, between Prairie Aerostructures Holdings, Inc. and named executives in connection with Project Meadowlark. Recipients and grants: Audrey M. Chen, CIO, $3,750,000 [35]; David N. Patel, VP Treasury & Capital Markets [36]; Henrik van der Meer, SVP EuroPrime Programs, $4,250,000 [49]; Julia S. Feldkamp, General Counsel, $4,000,000 [51]; Mark T. Ellison, COO, $5,500,000 for Wichita/Tulsa/McAlester operations continuity [53]; Miguel A. Arroyo, SVP Supply Chain & Procurement [54]; Niamh R. O'Connell, VP Europe & Competitor Programs Transition, $2,250,000 [55]; and Sabine A. Ozdemir, CFO [80]. Each ties to the Merger Agreement's Section 6.07 retention pool ($85,000,000 covering ~340 key employees), with vesting typically 12 and 18 months after Closing and continued-employment conditions, forfeiture and tax-withholding terms.

**Similarities**

- 35, 36, 49, 51, 53, 54, 55 and 80 are all effective and signed July 1, 2024 cash retention term sheets with Prairie Aerostructures Holdings
- All reference the Agreement and Plan of Merger dated July 1, 2024 and the $85,000,000 retention pool for approximately 340 key employees under Section 6.07/Exhibit F
- 49, 51, 53, 55 and others describe two-tranche vesting at 12 and 18 months after Closing and cash-only, non-equity awards

**Differences**

- Grant amounts differ: $5,500,000 (Ellison, 53), $4,250,000 (van der Meer, 49), $4,000,000 (Feldkamp, 51), $3,750,000 (Chen, 35), $2,250,000 (O'Connell, 55)
- Workstreams differ: 53 covers operations continuity for Wichita, Tulsa and McAlester; 54 covers supplier continuity and take-or-pay negotiations; 55 covers Europe and competitor-program transfer readiness for the Rhône-Aigle carve-out
- 51 uniquely discloses a separate March 20, 2024 officer retention option grant of 180,000 ISOs at $9.80 exercise price for Feldkamp

**Tables and spreadsheets**

- Attachment A Retention Award Payment Schedule and Attachment B Retention Workstream Summary structure the CIO award [35]
- Section 5 splits vesting 60% at 12 months and 40% at 18 months after Closing, with Schedules A-B payment/workstream summaries [54]
- Schedule A Retention Grant and Vesting Schedule and Schedule B Operations Continuity Workstream Summary cover Wichita, Tulsa and McAlester sites [53]

**Flags**

- No Single-Trigger Vesting on Signing or Effective Time Alone [80]
- 180,000 options for Julia S. Feldkamp, with a grant date of March 20, 2024 [51]

**Key figures**

- $3,750,000 — Audrey M. Chen retention grant [35]: “Retention Grant Amount: $3,750,000”
- $4,250,000 — Henrik van der Meer retention grant [49]: “Retention Grant: $4,250,000”
- $4,000,000 — Julia S. Feldkamp cash retention grant [51]: “cash retention grant in the aggregate amount of $4,000,000”
- $5,500,000 — Mark T. Ellison retention grant for operations continuity [53]: “Retention Grant Amount: $5,500,000”
- $2,250,000 — Niamh R. O'Connell retention grant [55]: “cash retention grant to Executive in the amount of $2,250,000”

## C9. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/prairie-retention-pool-approval-schedule

Documents sent: [61] prairie-retention-pool-approval-schedule-carve-out-site-leader-tier.xlsx, [62] prairie-retention-pool-approval-schedule-critical-regulatory-and-labor.xlsx, [63] prairie-retention-pool-approval-schedule-top-management-tier-and-progr.xlsx

**Checks:** 124 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Three Prairie retention-pool approval workbooks for Project Meadowlark, maintained with the signing ancillary records. Document 61 is the carve-out site-leader tier schedule, with a program summary, a 43-row site leader awards register (employee ID, recipient, title, employer, work site, tier, function/workstream, cash award), site summaries with subtotals keyed to Master Transfer Agreement site references, a vesting calendar with Closing-date-driven formulas (e.g., EDATE(Closing_Date,18)), and MTA cross-references and reconciliation/sign-off sheets. Document 62 is the critical regulatory-and-labor allocation workbook with an award register, workstream mapping, agreement-requirement sheet and sign-off controls. Document 63 is the top-management tier and program caps workbook, listing maximum authorized grants per recipient with vesting terms and a reconciliation showing, for example, a $14,000,000 computed grant value and named-range links to the total pool.

**Similarities**

- 61, 62 and 63 are all Prairie retention-pool approval schedules for Project Meadowlark with program summary, award register, vesting calendar and reconciliation/sign-off sheets
- All three reference the total pool via the named range Total_Pool in their summary or caps sheets
- All three tie awards to approval dates and cross-reference the retention program structure rather than functioning as employee communications

**Differences**

- 61 governs the carve-out site-leader tier with 43 award rows by work site; 63 governs the top-management tier with five grant rows; 62 governs critical regulatory and labor awards with a five-row register
- 61's vesting formulas key off a Closing_Date named range with EDATE functions; 62 and 63 link amounts directly to register cells
- 63 shows a computed $14,000,000 maximum authorized grant value, while 62's computed single-award value is $7,500,000

**Tables and spreadsheets**

- Sheet 03 Site Summary computes listed cash award subtotals by work site with subtotal formulas; Sheet 05 MTA Cross References maps 12 rows to Master Transfer Agreement areas [61]
- Sheet 01 Allocation Summary formulas: G3 =SUM('02 Award Register'!E2:E4) computed 0; G4 resolves to $7,500,000 [62]
- Sheet 01 Program Caps formula H3 =SUM('02 Top Mgmt Grants'!D2:D4) computed 0; H4 resolves to $14,000,000 [63]

**Flags**

- SUM('02 Award Register'!E2:E4) -> 0 [computed] [62]

**Key figures**

- $7,500,000 — Computed single award value in the regulatory/labor award register [62]: “='02 Award Register'!E2 -> $7,500,000 [computed]”
- $14,000,000 — Computed maximum authorized grant in the top-management tier [63]: “='02 Top Mgmt Grants'!D2 -> $14,000,000 [computed]”
- 18 — Months after Closing used in the site-leader vesting date formula [61]: “=IF(Closing_Date="","",EDATE(Closing_Date,18)) -> name Closing_Date [unsupported]”
- 43 rows — Size of the site leader awards register in the carve-out site-leader tier workbook [61]: “Sheet 02 Site Leader Awards (43 rows)”

## C10. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/project-meadowlark

Documents sent: [39] draycott-bishop-fairness-opinion-to-prairie-board-project-meadowlark-j.docx, [48] exchange-agent-agreement-project-meadowlark.docx, [64] project-meadowlark-fy24-fy25-signing-forecast-and-operating-case-june-.xlsx, [67] project-meadowlark-management-presentation-company-overview-and-transa.pptx, [70] project-meadowlark-management-presentation-integration-and-transition-.pptx, [73] project-meadowlark-management-presentation-quality-certification-and-r.pptx, [76] project-meadowlark-sources-and-uses-net-debt-and-debt-rollover-model-j.xlsx, [79] project-meadowlark-tax-attribute-availability-and-retained-entity-mode.xlsx

**Checks:** 131 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; dollar or percent figures not in the text: none.

Eight signing-ancillary and advisor materials for Project Meadowlark. Document 39 is Draycott & Bishop's June 30, 2024 fairness opinion to the Prairie Board on the 0.4185 all-stock merger with ±7.5% collar. Document 48 is the Exchange Agent Agreement with Northstar Transfer & Trust Company. Document 64 is the FY24/FY25 signing forecast workbook. Documents 67 and 70 are management presentations: company overview/transaction (May 16, 2024) and integration/transition-services planning (June 29, 2024). Document 73 is the June 12, 2024 quality, certification and regulatory presentation by Colonel (Ret.) James H. McCord covering PC-0704, NTSB DCA24MA054, DOJ and DDTC workstreams. Document 76 is the sources-and-uses, net-debt and debt-rollover model; document 79 is the tax-attribute availability and retained-entity model. Together they document transaction economics (~$4.7B equity, ~$8.3B enterprise value, ~$3.6B net debt) and sign-to-close operational readiness.

**Similarities**

- 39, 48, 67 and 70 all state the 0.4185 exchange ratio with the symmetric 7.5% collar and 48-hour merger/carve-out closing linkage
- 67, 70 and 73 all describe the carve-out perimeter and transition-service periods (180-day engineering/quality, 270-day MES access, 24-month HRIS hosting)
- 76 and 79 are financial models tracing inputs to the Merger Agreement and Master Transfer Agreement provisions

**Differences**

- 39 is a fairness opinion; 48 is an exchange-agent contract; 67, 70 and 73 are presentations; 64, 76 and 79 are Excel models
- 73 uniquely details regulatory matters: PC-0704, FAA 38/month cap effective February 8, 2024, NTSB DCA24MA054, 17 open DDTC items, and CFIUS filing for Prairie Kinston
- 67 dates from May 16, 2024; 70 from June 29, 2024; 73 from June 12, 2024; 39 and 48 from June 30 and July 1, 2024 respectively

**Tables and spreadsheets**

- Debt Summary sheet lists instruments with trustee/agent, coupon, maturity and principal; Net Debt Bridge and Sources & Uses sheets compute transaction amounts [76]
- Control_Checks formulas: 117.2*0.4185 = 49.0482, rounded to 49.05; Availability_Bridge maps tax attributes to the retained Prairie surviving group [79]
- FY24 EBITDA, Liquidity, FY25 Deliveries and Backlog sheets carry forecast amounts with formula/link columns and a Checks sheet for validation [64]

**Flags**

- Prairie has 17 open DDTC voluntary disclosure items as of June 30, 2024 [73]
- Hypersonic subcontract HYP-2024-C-0033 requires CMMC Level 3 remediation [73]
- Our opinion, however, addresses the fairness, from a financial point of view, of the Merger Consideration to be received by holders of Prairie common stock pursuant to the proposed merger, and not the separate fairness of any consideration payable in the Rhône-Aigle carve-out [39]

**Key figures**

- 0.4185 — Exchange ratio of Trentwood shares per Prairie share [39]: “will be converted into the right to receive 0.4185 share of Trentwood common stock”
- $47.0 billion — Prairie backlog as reviewed in the fairness opinion [39]: “backlog of $47.0 billion and advance-payment liability of $1.42 billion”
- 38 airframes per month — FAA 780 MAX rate cap referenced in the quality presentation [73]: “Trentwood Renton 780 MAX final assembly is subject to a 38-airframes-per-month rate cap”
- $4.125 billion — Prairie gross debt in the sources-and-uses model debt summary [76]: “Sheet Debt Summary (9 rows)”
- 49.05 — Rounded computed Trentwood share issuance in the tax model control checks [79]: “=ROUND(49.0482,2) -> 49.05 [ok]”
