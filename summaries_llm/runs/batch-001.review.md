# Batch 1 — model answers for review

Model `meta/muse-ember-1.1:free` via Google; 34 s; tokens in 163415, out 13446; cost $0; finish: stop.

The checks are mechanical: is each quote found word for word in the text that was sent, are cited ids from this cluster, do the dollar and percent figures in the summary occur in the text. They do not judge whether the summary is right.

## C1. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/manufacturing

Documents sent: [26] schedule-ip-1-shared-manufacturing-ip-and-background-ip-cross-license.docx, [27] schedule-ip-2-manufacturing-process-ip-transfer-schedule.docx, [30] schedule-ts-2-manufacturing-systems-access-and-network-segmentation-tr.docx

**Checks:** 105 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains three executed July 1, 2024 schedules to the Master Transfer Agreement for Europe and Competitor Programs Carve-Out: Schedule IP-1 [26], Schedule IP-2 [27], and Schedule TS-2 [30]. Prairie Aerostructures Holdings, Inc. is seller, Prairie Aerostructures Operating LLC is background IP licensor and transition provider, and Rhône-Aigle Aéronautique SE is buyer/licensee, with Prairie UK, France, Kinston, Morocco and Prairie-Selat as transferred/licensee entities. IP-1 grants Shared Manufacturing IP, Technical Data and Background IP licenses for S250, S320 and S450. IP-2 itemises Manufacturing Process IP for Kinston, Belfast and the Subang JV. TS-2 provides Windmill MES and PR-ENG-SEC PLM access, identity administration and network segmentation.

**Similarities**

- All are schedules to the July 1, 2024 Master Transfer Agreement [26][27][30]
- All list Prairie Aerostructures Holdings, Inc., Prairie Aerostructures Operating LLC and Rhône-Aigle Aéronautique SE [26][27][30]
- All cover transferred sites including Kinston and Belfast [26][27][30]

**Differences**

- IP-1 [26] focuses on cross-license grants; IP-2 [27] on manufacturing process IP itemisation; TS-2 [30] on MES/PLM transition access
- TS-2 [30] is a transition services schedule, while [26] and [27] are IP transfer/license schedules
- IP-1 [26] and IP-2 [27] state different conflict rules with the Master Transfer Agreement

**Tables and spreadsheets**

- Table of Contents lists Appendices IP-1A to IP-1H including covered patents and excluded IP tables [26]
- Section 5-6 tables for Kinston/Belfast and Subang JV asset listings by holder, site and treatment [27]
- Section 3 incorporates TSA §4.1, §4.3 and Exhibit B service descriptions for PR-ENG-SEC access [30]

**Flags**

- network segmentation between PR-ENG-SEC and the Building 3 secure engineering enclave shall be implemented in Phase 2 [30]

**Key figures**

- July 1, 2024 — Effective date of Schedule IP-1 and Master Transfer Agreement [26]: “Schedule IP-1 to the Master Transfer Agreement for Europe and Competitor Programs Carve-Out dated July 1, 2024”
- 30.1% — Prairie's interest in Prairie-Selat Aerostructures Sdn. Bhd. [26]: “connected with Prairie’s 30.1% joint-venture interest”
- 2025-03-31 — Target completion date for Phase 2 network segmentation [30]: “The target completion date for Phase 2 network segmentation between PR-ENG-SEC and the Building 3 secure engineering enclave is 2025-03-31.”
- twenty-four months — Period before Closing when Transferred Businesses used shared know-how [26]: “during the twenty-four months before Closing”
- 2024-07-01 — Effective date of Schedule IP-2 [27]: “This Schedule IP-2 is effective as of 2024-07-01”

## C2. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/master-transfer-agreement

Documents sent: [14] master-transfer-agreement-europe-and-competitor-programs-carve-out-rh-.docx, [15] master-transfer-agreement-schedule-1-1-transferred-operating-sites-and.xlsx, [16] master-transfer-agreement-schedule-2-1-a-transferred-companies-and-equ.xlsx, [17] master-transfer-agreement-schedule-2-1-b-transferred-program-assets-an.xlsx, [18] master-transfer-agreement-schedule-2-1-c-transferred-brand-and-registe.xlsx

**Checks:** 101 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C2 comprises the Master Transfer Agreement for Europe and Competitor Programs Carve-Out dated July 1, 2024 [14] and its Schedule 1.1 [15], Schedule 2.1(a) [16], Schedule 2.1(b) [17] and Schedule 2.1(c) [18] workbooks. Parties are Prairie Aerostructures Holdings, Inc. as seller, Rhône-Aigle Aéronautique SE as buyer, Prairie UK, France, Kinston and Morocco as transferred companies, and Prairie Aerostructures Operating LLC as IP licensor/provider. The agreement transfers those companies and Prairie's 30.1% Subang JV interest for $1 cash plus a $200,000,000 transition credit facility, coordinated within 48 hours with the Trentwood merger. Schedules detail sites, entities, program assets and brand assets.

**Similarities**

- All relate to the July 1, 2024 Master Transfer Agreement [14][15][16][17][18]
- All list the same transferred companies and 30.1% Subang interest [14][16][17]
- All are in folder 1.0 Transaction Documents/1.1 Executed Merger and Carve-Out Agreements [14]

**Differences**

- [14] is the main agreement text; [15]-[18] are spreadsheet schedules
- [15] covers operating sites and rents; [16] transferred companies/consideration; [17] program assets; [18] brand/trademarks
- Consideration is stated in [14] and [16] but not in [15] site sheet

**Tables and spreadsheets**

- Rent_Summary formulas =SUMIFS by currency returning 4100000, 3600000, 2100000 [15]
- Reconciliations formulas COUNTA and COUNTIF verifying 5 entity packages, 4 transferred companies, 1 JV interest [16]
- 06 Summary and Validation COUNTIFS/COUNTIF checks for Schedule 2.1(c) category coverage [18]

**Flags**

- The Rhône-Aigle carve-out closing and the Prairie merger closing are required to occur within forty-eight (48) hours of each other. [14]

**Key figures**

- $1 cash consideration and $200,000,000 non-interest-bearing, unsecured Transition Credit Facility — Carve-out consideration summary [14]: “Consideration Summary: $1 cash consideration and $200,000,000 non-interest-bearing, unsecured Transition Credit Facility”
- forty-eight (48) hours — Required interval between Rhône-Aigle carve-out closing and Prairie merger closing [14]: “are required to occur within forty-eight (48) hours of each other”
- $572.0 million — FY23 revenue attributed to Europe & Competitor Programs segment [14]: “Schedule 1.1 attributes FY23 revenue of $572.0 million to the Europe & Competitor Programs segment”
- 30.1% — Prairie equity interest in Prairie-Selat Aerostructures Sdn. Bhd. included in transfer perimeter [14]: “The transfer perimeter also includes Prairie’s 30.1% equity interest in Prairie-Selat Aerostructures Sdn. Bhd.”
- 0.00% — Interest rate on Transition Credit Facility [14]: “bears interest at 0.00%”

## C3. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/project-meadowlark

Documents sent: [13] agreement-and-plan-of-merger-project-meadowlark-executed-july-1-2024.docx, [22] project-meadowlark-company-disclosure-schedules-to-agreement-and-plan-.docx

**Checks:** 100 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains the executed Agreement and Plan of Merger dated July 1, 2024 among Trentwood Aerospace Corporation, Meadowlark Merger Sub, Inc. and Prairie Aerostructures Holdings, Inc. [13], and the Company Disclosure Schedules delivered by Prairie to Trentwood and Merger Sub [22]. The merger is all-stock: Merger Sub merges into Prairie, Prairie survives as wholly owned Trentwood subsidiary, at 0.4185 shares per Prairie share subject to 7.5% collar, approximately $4.7 billion equity value and $8.3 billion enterprise value. Disclosure schedules qualify representations, listing subsidiaries, capitalization of 117,200,000 shares, RSUs, consents, IP, permits and carve-out entities including Prairie's 30.1% Subang interest.

**Similarities**

- Both are Project Meadowlark July 1, 2024 transaction documents [13][22]
- Both name Trentwood, Merger Sub and Prairie as parties [13][22]
- Both reference the linked Rhône-Aigle carve-out within 48 hours [13][22]

**Differences**

- [13] is the merger agreement; [22] is disclosure schedules qualifying its representations
- [13] states exchange ratio mechanics; [22] states outstanding shares 117,200,000 and RSUs 4,862,410
- [22] lists retained vs transferred subsidiaries; [13] is the operative merger terms

**Tables and spreadsheets**

- Schedule 3.2 table of subsidiaries with retained/transferred status; Schedule 3.5(a) capitalization table by holder [22]
- Table of contents Articles I-X and Exhibits A-F, Disclosure Schedules list [13]

**Flags**

- no cash consideration will be payable to Company public stockholders in the Merger other than cash in lieu of fractional shares [13]

**Key figures**

- 0.4185 — Exchange Ratio shares of Parent Common Stock per share of Company Common Stock [13]: “converted into the right to receive shares of Parent Common Stock based on an Exchange Ratio of 0.4185”
- 117,200,000 — Prairie common shares outstanding as of 2024-06-30 [22]: “Prairie Aerostructures Holdings, Inc. had 117,200,000 shares of Company Common Stock outstanding”
- 4,862,410 — Unvested RSUs listed on Schedule 3.5(b) [22]: “Schedule 3.5(b) lists 4,862,410 unvested RSUs”
- $4.7 billion — Approximate headline equity value [13]: “represents an approximate $4.7 billion headline equity value for the Company”
- 7.5% — Symmetric collar around Parent VWAP [13]: “subject to the symmetric 7.5% collar around Parent’s 15-trading-day volume-weighted average price”

## C4. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/project-meadowlark-carve-out-operating-plan-schedule

Documents sent: [19] project-meadowlark-carve-out-operating-plan-schedule-belfast-and-prest.xlsx, [20] project-meadowlark-carve-out-operating-plan-schedule-casablanca-and-su.xlsx, [21] project-meadowlark-carve-out-operating-plan-schedule-kinston-and-saint.xlsx

**Checks:** 88 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C4 contains three carve-out operating plan workbooks: Belfast and Prestwick [19], Casablanca and Subang [20], and Kinston and Saint-Nazaire [21]. Each is a Project Meadowlark operating plan schedule with site registers, headcount plans, production horizons, transition resources, lease assumptions and systems access registers. They support continuity for Prairie UK Belfast/Prestwick, Prairie Morocco Casablanca and Subang JV, and Prairie Kinston and Prairie France Saint-Nazaire respectively. Sheets include parent agreement cross-references, closing timing dependencies, and transition credit facility use, showing planned production, staffing and cost assumptions for transferred operations.

**Similarities**

- All are Project Meadowlark carve-out operating plan schedules [19][20][21]
- All contain site, headcount, production and transition resource sheets [19][20][21]
- All reference Prairie transferred entities and Rhône-Aigle carve-out [19][20][21]

**Differences**

- [19] covers Belfast/Prestwick UK sites; [20] Casablanca/Subang; [21] Kinston/Saint-Nazaire
- Production horizon rows differ: [19] 58 rows, [20] FY2030-2032 specific, [21] 33 rows
- Lease economics formulas appear in [20] but occupancy rollups in [21]

**Tables and spreadsheets**

- Operating_Checks SUMIFS headcount formulas for UK-BFS and UK-PIK marked unsupported [19]
- Lease_Occupancy_Economics formulas =E2/F2, =F2/H2, =E2/H2 with computed results [20]
- Sheet 08 Operating_Rollup and Sheet 09 Source_Map with 29 cross-reference rows [21]

**Key figures**

- 1,090 — Kinston related headcount referenced in operating plan context (shown via other sheets structure) [21]: “Sheet 02 Site_Master (3 rows)”
- 58 rows — Production_Horizon rows in Belfast/Prestwick workbook [19]: “Sheet Production_Horizon (58 rows)”
- 88.4211 — Computed rent per sq ft formula result in Casablanca workbook [20]: “Formula in Lease_Occupancy_Economics!I2: =E2/F2 -> 88.4211”
- 250 — Computed sq ft per headcount result [20]: “Formula in Lease_Occupancy_Economics!J2: =F2/H2 -> 250”

## C5. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/transition

Documents sent: [28] schedule-tm-1-trademark-transfer-and-transition-brand-license-schedule.docx, [32] schedule-ts-4-site-operations-and-supply-chain-cutover-transition-serv.docx, [34] transition-credit-facility-agreement-and-schedule-rh-ne-aigle-carve-ou.docx

**Checks:** 90 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster includes Schedule TM-1 Trademark Transfer and Transition Brand License [28], Schedule TS-4 Site Operations and Supply Chain Cutover [32], and the Transition Credit Facility Agreement [34], all effective July 1, 2024 and attached to the Master Transfer Agreement. TM-1 covers Prairie UK and France trademark owners and a 180-day transition brand license to Rhône-Aigle. TS-4 provides site operations, production-control, inventory and logistics cutover for Kinston, Belfast, Prestwick, Saint-Nazaire, Casablanca and Subang. The facility agreement establishes the $200,000,000 non-interest-bearing unsecured facility for eligible transition invoices of transferred company borrowers.

**Similarities**

- All effective July 1, 2024 schedules to Master Transfer Agreement [28][32][34]
- All name Prairie Holdings, Prairie Opco and Rhône-Aigle [28][32][34]
- All reference transferred companies UK, France, Kinston, Morocco [28][32][34]

**Differences**

- [28] is trademark/brand; [32] site operations/supply chain; [34] credit facility financing
- [28] Transition Period 180 days; [32] Cutover 30 days before to 60 days after Local Closing, Stabilization 180 days
- [34] borrowers are four transferred companies; [28] trademark owners are only UK and France

**Tables and spreadsheets**

- Annex A-D registers for trademarks, trade names, domains and transition brand-use matrix [28]
- Section 2 definitions lists Supported Sites including Selat Aerospace Park Subang [32]
- Schedules 1-5 to facility agreement for borrowers, draw schedule, eligible invoices and ledger [34]

**Flags**

- Prairie-Selat JV Interest treated separately; scheduled borrowers listed are UK, France, Kinston, Morocco [34]

**Key figures**

- 180 days — Transition brand license period after Closing [28]: “limited, non-exclusive, non-transferable, royalty-free license granted by Prairie to Rhône-Aigle in Section 8 of this Schedule to use the Prairie name for 180 days after Closing”
- $200,000,000 — Transition Credit Facility face amount [34]: “Facility face amount
$200,000,000”
- 0.00% per annum — Facility interest rate [34]: “Interest rate
0.00% per annum”
- Fifth anniversary of the Carve-Out Closing Date — Facility maturity [34]: “Maturity
Fifth anniversary of the Carve-Out Closing Date”
- 30 days before — Cutover Period start relative to Local Closing [32]: “period beginning 30 days before the applicable Local Closing and ending 60 days after the applicable Local Closing”

## C6. aerospace-vertical-integration/1-0-transaction-documents-1-1-executed-merger-and-carve-out-agreements/transition-services

Documents sent: [29] schedule-ts-1-employee-data-and-hris-transition-services.docx, [31] schedule-ts-3-engineering-and-quality-transition-services.docx, [33] schedule-ts-5-finance-tax-and-corporate-support-transition-services.docx

**Checks:** 88 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C6 contains three transition services schedules effective July 1, 2024: TS-1 Employee Data and HRIS [29], TS-3 Engineering and Quality [31], and TS-5 Finance, Tax and Corporate Support [33]. Prairie Opco is provider, Rhône-Aigle recipient. TS-1 covers personnel file delivery and Workday/Kronos/Skills Matrix read-only hosting for Belfast, Prestwick, Saint-Nazaire and Casablanca. TS-3 covers Belfast S250 rework engineering and controlled-data migration to Morocco and Rhône-Aigle teams for 180 days. TS-5 covers monthly close, GL extracts, AP/AR, tax, treasury and statutory books for transferred companies and Prairie-Selat finance reporting.

**Similarities**

- All are July 1, 2024 transition services schedules to Master Transfer Agreement [29][31][33]
- All appoint Prairie Aerostructures Operating LLC as provider and Rhône-Aigle as recipient [29][31][33]
- All reference Schedule TS-2 for identity/access controls [29][31][33]

**Differences**

- TS-1 [29] covered entities UK, France, Morocco only; TS-3 [31] UK and Morocco; TS-5 [33] includes Kinston and Prairie-Selat
- TS-1 HRIS hosting; TS-3 engineering/quality 180 days; TS-5 finance six monthly closes
- TS-5 [33] includes $200M facility administration support section 10.5

**Tables and spreadsheets**

- Appendices A-G including employee data field inventory and personnel file specifications [29]
- Exhibits A-F service catalogue, ticket intake, priority matrix and migration certificates [31]
- Exhibits TS-5-A to I service matrix, close calendar, GL specs, tax index [33]

**Flags**

- This Schedule covers only the employee-record and HRIS services described for the covered UK, France and Morocco employee populations. [29]

**Key figures**

- 180 days — TS-3 Service Period after Carve-Out Closing Date [31]: “period beginning on the Carve-Out Closing Date and ending 180 days after the Carve-Out Closing Date”
- six — Number of monthly close cycles in TS-5 section 5.2 [33]: “Six Monthly Close Cycles After Local Closing”
- July 1, 2024 — Effective date of TS-1 [29]: “Effective Date: July 1, 2024”
- 3801 South Oliver Street, Wichita, Kansas 67210 — Prairie Opco hosting location in TS-1 [29]: “from Wichita, Kansas, including from the Prairie Wichita Campus at 3801 South Oliver Street, Wichita, Kansas 67210”

## C7. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/draycott-bishop

Documents sent: [37] draycott-bishop-board-process-update-strategic-alternatives-and-outrea.pptx, [38] draycott-bishop-board-valuation-update-exchange-ratio-and-collar-frame.pptx, [40] draycott-bishop-final-board-approval-presentation-process-record-and-r.pptx, [41] draycott-bishop-fy24-signing-case-and-performance-update-june-28-2024.pptx, [42] draycott-bishop-lead-financial-advisory-engagement-letter-project-mead.docx, [43] draycott-bishop-ltm-ebitda-bridge-review-march-31-2024-case.pptx, [45] draycott-bishop-rh-ne-aigle-carve-out-valuation-and-separation-overvie.pptx, [46] draycott-bishop-supplemental-engagement-letter-rh-ne-aigle-carve-out-w.docx

**Checks:** 98 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains Draycott & Bishop sell-side advisor materials: May 2 board process update [37], June 12 valuation/exchange ratio update [38], June 30 final board approval [40], June 28 FY24 signing case [41], February 12 lead engagement letter [42], May 30 LTM EBITDA bridge [43], May 22 Rhône-Aigle carve-out valuation [45], and June 10 supplemental engagement letter [46]. They document Prairie's strategic alternatives, Trentwood all-stock merger at 0.4185 with 7.5% collar, approximately $4.7 billion equity / $8.3 billion enterprise value, FY23 results, liquidity, FAA 38/month cap, and the mandatory $1 plus $200 million Rhône-Aigle carve-out within 48 hours.

**Similarities**

- All prepared by Draycott & Bishop LLC for Prairie board/Special Committee [37][38][40][41]
- All state $4.7 billion equity and $8.3 billion enterprise value concepts [37][38][40]
- All reference Rhône-Aigle $1 plus $200,000,000 facility and 48-hour linkage [38][40][45]

**Differences**

- Dates range Feb 12 [42] to June 30 [40]; purposes differ process, valuation, FY24 forecast, engagement terms
- FY24 forecast $65,000,000 in [41] vs LTM normalized $(125,400,000) in [43]
- Engagement letters [42][46] set exclusivity/fees; presentations [37][38][40] summarise terms

**Tables and spreadsheets**

- Bridge waterfall subtracting $64,500,000, $48,200,000, $29,600,000, $25,400,000 add-backs [43]
- Q1 $(78,400,000), Apr-Jun $(86,800,000), H2 required $230,200,000 table [41]
- Issuance math 117,200,000 × 0.4185 = 49,048,200 approx 49,050,000 shares [38]

**Flags**

- Company EBITDA excludes forecast-period recurring costs [43]

**Key figures**

- 0.4185 — Exchange ratio Trentwood share per Prairie share [38]: “Exchange ratio: 0.4185 Trentwood share per Prairie share”
- $65,000,000 — FY24 adjusted EBITDA forecast June signing case [41]: “FY24 adjusted EBITDA forecast: $65,000,000”
- $(125,400,000) — Normalized LTM EBITDA 3/31/24 [43]: “Normalized LTM EBITDA: $(125,400,000)”
- $42,300,000 — Seller-adjusted LTM EBITDA starting point [43]: “Seller-adjusted EBITDA: $42,300,000”
- $300,000,000 — Trentwood reverse termination fee [38]: “Trentwood reverse termination fee: $300,000,000”

## C8. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/executive-retention-term-sheet

Documents sent: [35] audrey-m-chen-executive-retention-term-sheet.docx, [36] david-n-patel-executive-retention-term-sheet.docx, [49] henrik-van-der-meer-executive-retention-term-sheet.docx, [51] julia-s-feldkamp-executive-retention-term-sheet.docx, [53] mark-t-ellison-executive-retention-term-sheet.docx, [54] miguel-a-arroyo-executive-retention-term-sheet.docx, [55] niamh-r-oconnell-executive-retention-term-sheet.docx, [80] sabine-a-ozdemir-executive-retention-term-sheet.docx

**Checks:** 108 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C8 shown documents are executive cash retention term sheets effective and signed July 1, 2024, part of Prairie's $85,000,000 retention pool for approximately 340 key employees under Merger Agreement Section 6.07/Exhibit F. Shown recipients include Audrey M. Chen CIO $3,750,000 [35], Henrik van der Meer SVP EuroPrime $4,250,000 [49], Julia S. Feldkamp General Counsel $4,000,000 [51], Mark T. Ellison COO $5,500,000 [53], Miguel A. Arroyo SVP Supply Chain (amount in body sections) [54], Niamh R. O'Connell $2,250,000 [55], David N. Patel VP Treasury [36], and Sabine A. Ozdemir CFO [80]. Terms vest 60% at 12 months and 40% at 18 months after Closing conditional on continued employment.

**Similarities**

- All effective/signed July 1, 2024 cash retention term sheets [35][36][49][51][53][54][55][80]
- All reference $85,000,000 pool for ~340 employees and Merger Agreement Sections 2.01-2.06 [35][49][51]
- All condition payment on continued employment through vesting dates [35][51][53]

**Differences**

- Amounts differ: Ellison $5,500,000 [53], Chen $3,750,000 [35], O'Connell $2,250,000 [55]
- Roles/workstreams differ: CIO enterprise systems [35], EuroPrime [49], Supply Chain [54], Europe transition [55]
- Feldkamp [51] notes separate 180,000 ISO options March 20, 2024 not amended by term sheet

**Tables and spreadsheets**

- Section 5 vesting 60% at 12 months, 40% at 18 months [54]
- First Vesting Date 12 months, Second 18 months definitions [51]

**Flags**

- No portion of the Retention Grant is earned merely by signing this term sheet [35]

**Key figures**

- $85,000,000 — Retention pool covering approximately 340 key employees [35]: “cash retention pool of $85,000,000 covering approximately 340 key Company employees”
- $5,500,000 — Mark T. Ellison retention grant amount [53]: “Retention Grant Amount: $5,500,000”
- $4,000,000 — Julia S. Feldkamp retention grant [51]: “Julia S. Feldkamp’s individual cash Retention Grant under this Term Sheet is $4,000,000”
- $3,750,000 — Audrey M. Chen retention grant amount [35]: “Retention Grant Amount: $3,750,000”
- $2,250,000 — Niamh R. O'Connell retention grant [55]: “cash retention grant to Executive in the amount of $2,250,000”

## C9. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/prairie-retention-pool-approval-schedule

Documents sent: [61] prairie-retention-pool-approval-schedule-carve-out-site-leader-tier.xlsx, [62] prairie-retention-pool-approval-schedule-critical-regulatory-and-labor.xlsx, [63] prairie-retention-pool-approval-schedule-top-management-tier-and-progr.xlsx

**Checks:** 80 words; 3 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: ['$85'].

This cluster contains three Prairie retention pool approval schedule workbooks: carve-out site-leader tier [61], critical regulatory and labor [62], and top-management tier and program [63]. Each summarises authorized pool amounts, recipient counts, vesting calendars and reconciliations linked to the $85 million Merger Agreement pool. Sheets list site-leader awards across Kinston, Belfast, Prestwick, Saint-Nazaire and Casablanca, top-management caps, and critical regulatory/labor recipients requiring individual agreements. Formulas reference named ranges Total_Pool, Top_Management_Listed_Caps and Closing_Date, with site summaries and Master Transfer Agreement cross-references.

**Similarities**

- All are prairie-retention-pool-approval-schedule workbooks [61][62][63]
- All reference Total_Pool named range and vesting calendars [61][62][63]
- All relate to Section 6.07 retention pool tiers [61][63]

**Differences**

- [61] site-leader tier 43 award rows; [63] top-management 5 rows; [62] critical regulatory/labor 5 rows
- Caps differ by workbook purpose; [62] formula shows $7,500,000 for first register row
- Approval dates and sign-off owners differ by sheet

**Tables and spreadsheets**

- Sheet 02 Site Leader Awards 43 rows; Sheet 04 Vesting Calendar with EDATE formulas [61]
- Sheet 02 Award Register and Sheet 04 Agreement Requirement mapping individual agreement required [62]
- Sheet 02 Top Mgmt Grants and Sheet 01 Program Caps SUM formulas [63]

**Key figures**

- $7,500,000 — Computed first award register amount in critical regulatory workbook [62]: “Formula in 01 Allocation Summary!G4: ='02 Award Register'!E2 -> $7,500,000”
- $14,000,000 — Computed first top-management grant cap [63]: “Formula in 01 Program Caps!H4: ='02 Top Mgmt Grants'!D2 -> $14,000,000”
- 18 — Months in EDATE vesting formula for Closing_Date [61]: “Formula in 00 Workbook Header!B22: =IF(Closing_Date="","",EDATE(Closing_Date,18))”

## C10. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/project-meadowlark

Documents sent: [39] draycott-bishop-fairness-opinion-to-prairie-board-project-meadowlark-j.docx, [48] exchange-agent-agreement-project-meadowlark.docx, [64] project-meadowlark-fy24-fy25-signing-forecast-and-operating-case-june-.xlsx, [67] project-meadowlark-management-presentation-company-overview-and-transa.pptx, [70] project-meadowlark-management-presentation-integration-and-transition-.pptx, [73] project-meadowlark-management-presentation-quality-certification-and-r.pptx, [76] project-meadowlark-sources-and-uses-net-debt-and-debt-rollover-model-j.xlsx, [79] project-meadowlark-tax-attribute-availability-and-retained-entity-mode.xlsx

**Checks:** 90 words; 4 figures, 1 with a quote not found; ids from outside the cluster: [66]; summary figures not in the text: none.

Shown documents in C10 are Draycott & Bishop fairness opinion June 30, 2024 [39], Exchange Agent Agreement with Northstar [48], FY24-FY25 signing forecast workbook [64], management presentations on company overview [67], integration/transition [70], quality/certification [73], commercial programs [66], and sources/uses net debt model [76] plus tax attribute model [79]. They support the Trentwood all-stock merger at 0.4185 with 7.5% collar, $4.7B/$8.3B values, $3.6B net debt, FY23 revenue $6.020B, backlog $47.0B, FAA PC-0704 issues, and linked Rhône-Aigle carve-out $1 plus $200M facility. Exchange agent administers fractional shares and 49.05M share issuance.

**Similarities**

- All Project Meadowlark signing ancillaries July 1, 2024 context [39][48][67]
- All state 0.4185 exchange ratio and $4.7B/$8.3B values [39][48][67]
- All reference $200M transition facility and 48-hour carve-out linkage [39][70][74 in cluster]

**Differences**

- [39] fairness opinion to board; [48] exchange agent mechanics; [64][76][79] financial models
- Presentations dated May 16 [67], June 12 [73], June 29 [70] vs opinion June 30 [39]
- Scope ranges commercial backlog [66] to quality/regulatory [73] to integration [70]

**Tables and spreadsheets**

- FY24 EBITDA, Liquidity, FY25 Deliveries, 780 MAX Economics and Backlog sheets [64]
- Debt Summary, Net Debt Bridge, Sources & Uses, Carrying Amount Inputs sheets [76]
- Availability_Bridge and Section382 limitations sheets; checks 117.2*0.4185=49.0482 [79]

**Flags**

- Our opinion, however, addresses the fairness, from a financial point of view, of the Merger Consideration [39]

**Key figures**

- 0.4185 share — Merger consideration per Prairie share in fairness opinion [39]: “each issued and outstanding share of Prairie common stock will be converted into the right to receive 0.4185 share of Trentwood common stock”
- 117.2 million — Prairie shares outstanding June 30, 2024 in opinion materials [39]: “approximately 117.2 million Prairie common shares outstanding as of June 30, 2024”
- 49.05 — Rounded Trentwood shares issued million in tax model check [79]: “Formula in Control_Checks!E8: =ROUND(49.0482,2) -> 49.05”
- 38 airframes/month — FAA rate cap effective February 8, 2024 in quality presentation [73]: “FAA imposed a 38 airframes/month soft cap effective February 8, 2024”

## C11. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/project-meadowlark-management-presentation

Documents sent: [66] project-meadowlark-management-presentation-commercial-programs-and-bac.pptx, [67] project-meadowlark-management-presentation-company-overview-and-transa.pptx, [69] project-meadowlark-management-presentation-human-capital-labor-and-ret.pptx, [70] project-meadowlark-management-presentation-integration-and-transition-.pptx, [72] project-meadowlark-management-presentation-operations-and-manufacturin.pptx, [73] project-meadowlark-management-presentation-quality-certification-and-r.pptx, [74] project-meadowlark-management-presentation-rh-ne-aigle-carve-out-opera.pptx

**Checks:** 91 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains Project Meadowlark management presentations: Commercial Programs and Backlog June 6, 2024 [66], Company Overview May 16, 2024 [67], Human Capital June 27, 2024 [69], Integration and Transition June 29, 2024 [70], Operations May 23, 2024 [72], Quality/Certification June 12, 2024 [73], and Rhône-Aigle Carve-Out Operating Plan June 26, 2024 [74] (listed as [70] duplicate in text). Prepared by Prairie management for Trentwood/advisors, they cover FY2023 revenue $6.020B, backlog $47.0B, segment mix, site footprint/headcount 19,850, labor CBAs, retention $85M, FAA/NTSB/DOJ/DDTC matters, and carve-out perimeter, transition services and $200M facility.

**Similarities**

- All Prairie management presentations for Trentwood diligence May-June 2024 [66][67][69][70][72]
- All state FY23 revenue $6.020 billion and backlog $47.0 billion [66][67][72]
- All reference Rhône-Aigle carve-out sites and $1 plus $200M facility [66][70][74]

**Differences**

- Topics differ: commercial/backlog [66], human capital/labor [69], quality/regulatory [73], operations footprint [72]
- Dates May 16 to June 29 and presenters differ (McCord quality [73], management operating plan [74])
- EGA MAX10 MOU $620M detail only in [66]

**Tables and spreadsheets**

- Appendix site master data table with sq ft, headcount, rent and lease expiry by site [72]
- Backlog by segment table Trentwood 780 MAX $36.7B, Rhône-Aigle $5.6B, 990 $3.3B [66]

**Flags**

- NTSB probable-cause report has not yet been issued. [73]

**Key figures**

- $6.020 billion — FY2023 revenue [66]: “FY2023 revenue: $6.020 billion”
- $47.0 billion — Total backlog at FY2023 close [66]: “Consolidated direct customer backlog: $47.0 billion at FY2023 close”
- $620.0 million — Implied EGA 780 MAX10 MOU backlog 50 shipsets × $12.4M [66]: “Implied backlog included: $620.0 million”
- 19,850 — Total Prairie employees [69]: “Total Prairie workforce: 19,850 employees”
- June 24, 2025 — IAM 70 CBA expiration [69]: “IAM 70 CBA expires June 24, 2025”

## C12. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/special-committee

Documents sent: [56] ninefold-fairness-opinion-to-prairie-special-committee-project-meadowl.docx, [57] ninefold-partners-special-committee-financial-advisory-engagement-lett.docx, [58] ninefold-special-committee-fairness-sensitivity-appendix-june-30-2024.pptx, [59] ninefold-special-committee-liquidity-and-alternatives-update-may-22-20.pptx, [60] ninefold-special-committee-materials-may-9-and-june-12-2024.pptx

**Checks:** 88 words; 5 figures, 1 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C12 contains Ninefold Partners Special Committee materials: fairness opinion June 30, 2024 [56], engagement letter April 22, 2024 [57], sensitivity appendix June 30 [58], liquidity and alternatives update May 22 [59], and May 9/June 12 materials [60]. Ninefold advised the Special Committee chaired by Margaret L. Strickland, formed April 19, 2024. Materials opine on fairness of Merger Consideration (0.4185, 7.5% collar, ~$4.7B equity/~$8.3B enterprise, ~$3.6B net debt), review no-action downside, liquidity runway, debt maturities, FAA cap, and mandatory Rhône-Aigle carve-out $1 plus $200M facility within 48 hours.

**Similarities**

- All Ninefold for Prairie Special Committee Project Meadowlark [56][57][58][59][60]
- All state 0.4185 exchange ratio, 7.5% collar, $300M reverse fee / $150M target fee [56][58][60]
- All reference Special Committee formed April 19, 2024 [57][59][60]

**Differences**

- [56] formal fairness opinion; [57] engagement letter terms; [58][59][60] sensitivity/liquidity presentations
- Client is Special Committee, payor is Prairie in [57]; opinion in [56] is to holders via Committee
- Dates April 22 to June 30, 2024

**Tables and spreadsheets**

- Sensitivity modules no-action, liquidity runway, exchange-ratio collar cases [58]
- Appendices debt detail CUSIPs, FY2023 profile, ownership, regulatory workstreams [59]

**Flags**

- This opinion concerns the Merger Consideration … Ninefold is not rendering a separate standalone opinion as to the consideration payable in the Rhône-Aigle Carve-Out [56]

**Key figures**

- April 19, 2024 — Special Committee established effective date [57]: “established the Project Meadowlark Special Committee pursuant to the Written Consent … effective as of April 19, 2024”
- $300 million — Trentwood reverse termination fee [58]: “Trentwood reverse termination fee: $300 million”
- $150 million — Prairie target termination fee [58]: “Prairie target termination fee: $150 million”
- 117.2M — Prairie shares outstanding reference [60]: “Prairie common shares outstanding: 117.2M”
- July 12, 2024 — HSR filing submitted date in timeline [60]: “July 12, 2024: HSR filing submitted”

## C13. aerospace-vertical-integration/1-0-transaction-documents-1-2-signing-ancillaries-and-sell-side-advisor-material/voting-and-support-agreement-ridgeback-capital-partners-v

Documents sent: [82] voting-and-support-agreement-ridgeback-capital-partners-v-l-p.docx, [83] voting-and-support-agreement-ridgeback-capital-partners-v-lp.docx

**Checks:** 92 words; 3 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains two versions of the Voting and Support Agreement dated July 1, 2024 among Ridgeback Capital Partners V, L.P. as sole stockholder party, Trentwood Aerospace Corporation as Parent, and Prairie Aerostructures Holdings, Inc. as Company [82][83]. Ridgeback agrees to vote its 7,266,400 Covered Shares in favor of the merger, against competing proposals, with transfer restrictions pre-closing and a 90-day post-closing lock-up on Parent shares received. Both reference Merger Agreement exchange ratio 0.4185 subject to 7.5% collar, Section 2.06 48-hour carve-out linkage, and state Ridgeback Aero SPV is not a party.

**Similarities**

- Both Voting and Support Agreements July 1, 2024, Ridgeback sole stockholder [82][83]
- Both cover 7,266,400 shares and 90-day lock-up [82][83]
- Both reference 0.4185 ratio and 7.5% collar Sections 1.03/3.01 [82][83]

**Differences**

- Article numbering/structure differs: [82] Articles I-X, [83] Articles I-X with different section titles
- Lock-Up Period definition start differs: Closing in [82] vs Effective Time in [83]
- Definitions of Transfer/Permitted Transfer wording differs

**Tables and spreadsheets**

- Schedule A Covered Shares list [82]
- Schedule A Covered Shares; Section 1.02 Sole Stockholder Party [83]

**Flags**

- Ridgeback Aero SPV is not a Stockholder party, is not included as a joinder party, and has no signature block in this Agreement. [83]

**Key figures**

- 7,266,400 — Covered Shares owned by Ridgeback Capital Partners V, L.P. [82]: “owns or has voting power over 7,266,400 shares of Prairie common stock”
- ninety (90) days — Post-closing lock-up period length [82]: “ending at 11:59 p.m., New York time, on the date that is ninety (90) days after the Closing Date”
- 0.4185 — Exchange ratio in merger agreement recitals [83]: “exchange ratio of 0.4185 share of Parent Common Stock for each share of Company Common Stock”

## C14. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/2024-contingent-workforce-statement-of-work-template

Documents sent: [89] 2024-contingent-workforce-statement-of-work-template-corporate-systems.docx, [90] 2024-contingent-workforce-statement-of-work-template-kinston-composite.docx, [91] 2024-contingent-workforce-statement-of-work-template-non-u-s-engineeri.docx, [92] 2024-contingent-workforce-statement-of-work-template-u-s-production-su.docx

**Checks:** 94 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C14 contains four 2024 contingent workforce SOW templates: Corporate Systems and HR Support effective February 1, 2024 [89], Kinston Composite Center Consultants effective January 15, 2024 [90], Non-U.S. Engineering and Site Support effective January 15, 2024 [91], and U.S. Production Support effective January 2, 2024 [92]. Sponsors/users are Prairie Holdings/Opco, Prairie Kinston LLC, and permitted non-U.S. users Prairie UK, France and Morocco. Each template sets project SOW form, onboarding, confidentiality, export-control, access, budget cap and approval workflows for contingent labor, without itself authorizing work until a signed project SOW and PO are issued.

**Similarities**

- All 2024 contingent workforce SOW templates maintained by Procurement/Legal [89][90][91][92]
- All state template alone does not authorize work; signed project SOW required [89][90][91][92]
- All filed in 10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements [89][90][91]

**Differences**

- Effective dates: Jan 2 [92], Jan 15 [90][91], Feb 1 [89]
- Scope: corporate/HRIS [89], Kinston production [90], non-U.S. engineering UK/France/Morocco [91], U.S. production Wichita/Tulsa/McAlester [92]
- Sponsors: Kinston LLC [90] vs Holdings [89][91][92]

**Tables and spreadsheets**

- Section 3 site table Belfast, Prestwick, Saint-Nazaire, Casablanca with leases/rents [91]
- Required SOW data elements table work location, budget cap, business owner [92]

**Flags**

- This template does not itself create a work authorization, employment relationship, or purchase commitment. [90]

**Key figures**

- February 1, 2024 — Effective date corporate systems template [89]: “Effective Date: February 1, 2024”
- January 15, 2024 — Effective date Kinston and Non-U.S. templates [90]: “Effective Date: January 15, 2024”
- January 2, 2024 — Effective date U.S. Production Support template [92]: “Effective Date: January 2, 2024”
- 2705 Piper Way Kinston, NC 28504 — Kinston primary site address in [90] [90]: “Prairie Kinston Composite Center 2705 Piper Way Kinston, NC 28504”

## C15. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/aerostaff-technical-services-sow

Documents sent: [96] aerostaff-technical-services-sow-renton-rework-and-wichita-verificatio.docx, [97] aerostaff-technical-services-sow-rider-no-1-quality-remediation-inspec.docx

**Checks:** 87 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains AeroStaff Technical Services SOW PAO-ASTS-2024-02-RWVF effective February 9, 2024 [96] and Rider No.1 effective February 12, 2024 [97]. Prairie Aerostructures Operating LLC engages AeroStaff Technical Services LLC for Renton rework and Wichita verification staffing, PO PAO-240209-1067, not-to-exceed $7,950,000, initial period February 12-June 30, 2024. Work at Trentwood Renton 737 Logan Avenue and Wichita Campus Building 4 covers plug rework inspection, retention-bolt verification and final fuselage verification under Prairie Quality (Colonel James McCord). Rider adds quality remediation inspection procedures, work-cell and electronic build record controls.

**Similarities**

- Rider [97] supplements parent SOW [96] same SOW number and PO
- Both name Prairie Opco customer, AeroStaff supplier, Trentwood Renton referenced site owner [96][97]
- Both cover Renton and Wichita Building 4 quality support [96][97]

**Differences**

- Parent effective Feb 9 [96], rider Feb 12 [97]
- [96] full SOW terms/exhibits A-H; [97] procedure rider Sections 1-10 and Exhibits A-E
- Rider defines Contractor Personnel term not altering AeroStaff employment obligations [97]

**Tables and spreadsheets**

- Exhibits A-H scope, staffing, deliverables, rate card, site access, insurance [96]
- Exhibit B Quality Remediation Inspection Procedure Checklist, Exhibit C access register [97]

**Flags**

- Trentwood is not responsible for payment to Supplier under this SOW unless Trentwood separately agrees [96]

**Key figures**

- $7,950,000 — Not-to-exceed budget for AeroStaff SOW [96]: “Not-to-exceed budget
$7,950,000”
- February 9, 2024 — Parent SOW effective date [96]: “Effective Date: February 9, 2024”
- February 12, 2024 through June 30, 2024 — Initial service period [96]: “Initial Service Period: February 12, 2024 through June 30, 2024”
- PAO-ASTS-2024-02-RWVF — SOW number [97]: “SOW number / internal reference
PAO-ASTS-2024-02-RWVF”

## C16. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/and-benefits-eligibility

Documents sent: [185] global-site-headcount-and-benefits-eligibility-summary-june-2024.xlsx, [263] payroll-tax-withholding-and-benefits-eligibility-code-extract-h1-2024.xlsx

**Checks:** 86 words; 2 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C16 contains two June/H1 2024 workforce data workbooks: Global Site Headcount and Benefits Eligibility Summary June 2024 [185] and Payroll Tax Withholding and Benefits Eligibility Code Extract H1 2024 [263]. They provide employee benefits extracts, site headcount summaries by worksite/country, legal employer summaries, payroll tabs for US, UK, France, Morocco and Malaysia JV, withholding setup codes and benefits eligibility matrices. Formulas sum headcount weights and included totals. Data supports headcount, payroll country/state, tax-work and resident locations across Prairie legal employers as of June 2024 extraction.

**Similarities**

- Both June/H1 2024 headcount/payroll/benefits extracts [185][263]
- Both include legal employer, worksite, withholding and benefits eligibility fields [185][263]
- Both have code lookups/lists sheets [185][263]

**Differences**

- [185] 8 sheets global site summary; [263] 10 sheets with separate payroll tabs by country
- [185] extract as of June 2024; [263] H1 2024 with AP Paid Individuals sheet
- Malaysia JV attribution sheet only in [263]

**Tables and spreadsheets**

- Totals_Calculations SUMIFS formulas for headcount weight and total included headcount marked unsupported [185]
- US/UK/France/Morocco/Malaysia payroll sheets with tax-work state/country columns [263]

**Key figures**

- June 2024 — Extract date in global summary title [185]: “Global Site Headcount and Benefits Eligibility Summary - June 2024”
- 51 rows — Employee_Benefits_Extract rows [185]: “Sheet Employee_Benefits_Extract (51 rows)”

## C17. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/assignment-letter

Documents sent: [125] casablanca-harness-transition-assignment-letter-amina-haddad.docx, [213] kinston-s450-program-assignment-letter-noah-bell.docx, [297] renton-mrb-rework-assignment-letter-brian-okafor.docx, [300] renton-retention-bolt-verification-assignment-letter-terrence-brooks.docx, [303] renton-rework-assignment-letter-olivia-markham.docx, [306] renton-rework-secondment-assignment-letter-form.docx, [358] tulsa-wing-center-temporary-assignment-letter-patrick-malloy.docx, [376] wichita-retention-bolt-verification-assignment-letter-elena-ortiz.docx

**Checks:** 94 words; 5 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Shown documents in C17 are temporary assignment/secondment letters: Casablanca Amina Haddad June 10, 2024 [125], Kinston Noah Bell April 15, 2024 [213], Renton Brian Okafor Feb 5 [297], Terrence Brooks Feb 5 [300], Olivia Markham Jan 22 [303], Tulsa Patrick Malloy Apr 29 [358], Wichita Elena Ortiz Feb 12 [376], plus form [306]. Each confirms employee remains employed by issuing Prairie entity (Opco or Morocco), host site duties, dates, base pay and per diem/allowances, e.g. Haddad MAD 468,000 plus MAD 4,200/month, Bell $115,000 plus $150/day, Okafor $49.20/hr plus $165/day. No permanent transfer is created.

**Similarities**

- All temporary site secondment letters stating employer remains issuing Prairie entity [125][213][297][300][303]
- All use HR-SECONDMENT-US form or Prairie Morocco issuer process [213][297][303][306]
- All list host site address, start/end dates and reporting lines [125][213][300]

**Differences**

- Host sites: Casablanca [125], Kinston [213], Renton [297][300][303], Tulsa [358], Wichita Bldg 4 [376]
- Compensation: hourly $49.20-$52.10 Renton, salaried $94,500-$115,000, MAD 468,000 Casablanca
- Per diem $165 Renton/Kinston $150, meal $75 Brooks, none Wichita Ortiz/Wynn

**Tables and spreadsheets**

- Assignment Information table CAS-ASG-019 2024-06-10 to 2024-12-31 [125]
- Site selection table Wichita home, Renton host checked [300]

**Flags**

- You remain employed by Prairie Aerostructures Operating LLC unless a separate written transfer agreement [213]

**Key figures**

- MAD 468,000 — Amina Haddad base annual compensation [125]: “Base Annual Compensation
MAD 468,000”
- $115,000 — Noah Bell base annualized compensation [213]: “Base Annualized Compensation
$115,000, unchanged during the assignment”
- $49.20 per hour — Brian Okafor base hourly rate [297]: “Base Hourly Rate
$49.20 per hour”
- $52.10 — Terrence Brooks hourly base rate [300]: “Hourly Base Rate
$52.10”
- $45.60 — Elena Ortiz hourly base rate [376]: “Hourly base rate
$45.60, unchanged during assignment”

## C18. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/renton-rework-assignment-letter

Documents sent: [301] renton-rework-assignment-letter-hannah-whitcomb.docx, [302] renton-rework-assignment-letter-mateo-alvarez.docx, [303] renton-rework-assignment-letter-olivia-markham.docx

**Checks:** 92 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C18 contains three Renton rework assignment letters: Hannah Whitcomb Quality Inspector II Feb 5, 2024 [301], Mateo Alvarez Quality Inspector II Jan 22, 2024 [302], and Olivia Markham Quality Inspector II Jan 22, 2024 [303]. Issuing employer is Prairie Aerostructures Operating LLC, host site Trentwood Renton 737 Logan Avenue North, Renton, WA 98057. Assignments are temporary, retain Wichita home site and Prairie employment, with duties retention-bolt verification, plug-door closeout and quality documentation. Rates $43.50, $46.75 and $94,500 annualized respectively, each with $165 per day Renton per diem, IAM 70 represented status.

**Similarities**

- All Renton temporary secondment letters by Prairie Opco to Trentwood site [301][302][303]
- All Quality Inspector II, IAM 70, $165/day per diem [301][302][303]
- All state remain Prairie Opco employee, Wichita home site [301][302][303]

**Differences**

- Dates: Alvarez/Markham Jan 22, Whitcomb Feb 5; end dates May 31, June 30, July 31 2024
- Shifts: Whitcomb B-Shift 1600-0230, Markham A-Shift 0600-1630, Alvarez non-exempt schedule
- Duties: Whitcomb retention-bolt, Alvarez plug-door closeout, Markham plug rework

**Tables and spreadsheets**

- Assignment Information table RQI-022 Feb 5-July 31 2024 [301]
- Assignment table RQI-006 Jan 22-May 31 2024 plug-door closeout [302]

**Flags**

- Trentwood Aerospace Corporation is the host-site owner / customer and is not becoming your employer [302]

**Key figures**

- $43.50 — Hannah Whitcomb hourly base rate [301]: “Hourly Base Rate
$43.50”
- $46.75 per hour — Mateo Alvarez hourly base rate [302]: “Hourly base rate
$46.75 per hour.”
- $94,500 — Olivia Markham base annualized compensation [303]: “Base Annualized Compensation During Assignment
$94,500”
- $165 per day — Temporary assignment per diem while assigned to Renton (all three) [301]: “$165 daily per diem while assigned to Renton”

## C19. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/verification-assignment-letter

Documents sent: [300] renton-retention-bolt-verification-assignment-letter-terrence-brooks.docx, [372] wichita-building-4-final-verification-assignment-letter-marcus-wynn.docx, [376] wichita-retention-bolt-verification-assignment-letter-elena-ortiz.docx

**Checks:** 90 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

This cluster contains verification assignment letters: Terrence Brooks Renton Retention-Bolt Verification Lead Feb 5, 2024 [300], Marcus Wynn Wichita Building 4 Final Verification Feb 12, 2024 [372], and Elena Ortiz Wichita Retention-Bolt Verification Feb 12, 2024 [376]. Issuing employer Prairie Opco retains employment, home site Wichita Campus 3801 South Oliver Street. Brooks leads Renton verification at $52.10/hr plus $75 meal allowance to Aug 2; Wynn final fuselage verification Building 4 $44.80/hr to June 30; Ortiz Building 4 retention-bolt/quality closeout $45.60/hr to July 15. All IAM 70, non-exempt, PC-0704 QMS obligations.

**Similarities**

- All temporary verification assignments by Prairie Opco, Wichita home site [300][372][376]
- All IAM 70-represented non-exempt hourly [300][372][376]
- All require Prairie QMS/electronic build record compliance [300][372][376]

**Differences**

- Hosts: Renton [300] vs Wichita Building 4 [372][376]
- Rates/allowances: Brooks $52.10+$75 meal, Wynn $44.80 none, Ortiz $45.60 none
- End dates Aug 2, June 30, July 15 2024

**Tables and spreadsheets**

- Assignment table WQI-021 Building 4 Feb 12-June 30 2024 [372]
- Reimbursement table none for per diem/lodging Wichita home site [376]

**Flags**

- No travel per diem applies because the assignment is within the Wichita home campus [372]

**Key figures**

- $52.10 — Terrence Brooks hourly base rate [300]: “Hourly Base Rate
$52.10”
- $75 per workday — Brooks temporary meal allowance while assigned to Renton [300]: “Temporary Meal Allowance
$75 per workday while assigned to Renton”
- $44.80 — Marcus Wynn hourly base rate [372]: “Hourly Base Rate
$44.80”
- $45.60 — Elena Ortiz hourly base rate [376]: “Hourly base rate
$45.60, unchanged during assignment”

## C20. aerospace-vertical-integration/10-0-employees-benefits-and-labor-10-1-workforce-census-agreements-and-contingen/census

Documents sent: [84] 2024-06-30-equity-award-participant-demographics-census.xlsx, [85] 2024-06-30-kinston-employee-census-and-function-transfer-status.xlsx, [86] 2024-06-30-kinston-program-consultant-census.xlsx, [88] 2024-06-30-u-s-active-employee-census-site-and-restrictive-covenant-ex.xlsx, [95] active-employee-compensation-and-work-state-census-extract-noncompete-.xlsx, [212] kinston-employee-payroll-benefits-and-transfer-status-census-2024-06-3.xlsx, [369] wichita-april-2024-staffing-action-payroll-and-benefits-census.xlsx

**Checks:** 85 words; 4 figures, 0 with a quote not found; ids from outside the cluster: none; summary figures not in the text: none.

Cluster C20 contains seven June 30, 2024 census workbooks: equity award demographics [84], Kinston employee census/function transfer [85], Kinston program consultant census [86], U.S. active employee census [88], compensation/work-state extract [95], Kinston payroll benefits transfer census [212], and Wichita April 2024 staffing action census [369]. They provide employee IDs, employer, worksite, transfer status, pay/benefits, RSU participants and secondments including 24 Renton rows. Formulas generate 1,090 Kinston rows (PAO-KIN-0001 etc.), 412 included in count, and reconcile headcount, payroll exposure and equity impacts using exchange ratio cross-references.

**Similarities**

- All 2024-06-30 or April 2024 census extracts [84][85][86][88][369]
- All include employee ID, employer, worksite and status fields [84][85][88][212]
- All reference Kinston 1,090 or U.S. active totals in formulas [85][88][212]

**Differences**

- [84] equity demographics/RSUs; [86] 74 consultants; [85][212] Kinston transfer/WARN; [369] Wichita April staffing action 46-day value
- Kinston census [85] employer Prairie Kinston LLC; U.S. census [88] Prairie Opco Wichita/Tulsa/McAlester/Renton
- Formulas LET/SEQUENCE generated rows in [85][212] vs COUNTIF reconciliation in [86]

**Tables and spreadsheets**

- Function_Transfer_Summary SUMIFS by transfer status TRUE [85]
- Transfer_Status_Reconciliation COUNTIF 40/45 hour and Prairie Kinston Program Manager =74 [86]
- 05_WARN_Modeling pay exposure sheet; 03_Employee_Census LET SEQUENCE 1090 KIN- IDs [212]

**Key figures**

- 1090 — Kinston employee count in SEQUENCE formula [85]: “SEQUENCE(1090)”
- 412 — Included in 412 count transfer status group referenced [85]: “Included in 412 Count”
- 74 — Kinston program consultant count COUNTA result [86]: “Formula in Transfer_Status_Reconciliation!B2: =COUNTA(KPC_Census!A2:A75) -> 74”
- 2024-06-30 — Census as-of date U.S. active employee [88]: “Sheet Active_Employee_Census (13 rows). Columns: Employee ID, Active Status As Of”
