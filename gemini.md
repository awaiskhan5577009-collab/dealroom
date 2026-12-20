# Project Ridgeline — M&A Due Diligence Red Flag Review (`gemini.md`)

**Target:** Ridgeline Environmental Services, Inc. ("RES") & Subsidiary Pinnacle Waste Solutions, LLC  
**Buyer:** Sycamore Capital Partners, LP  
**Task Source:** `/Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/task.json`  
**Data Room:** `/Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/`

---

## ISSUE_001 (`C-001` – `C-003`): Unreconciled \$1.0M Adjusted EBITDA Discrepancy

- **Red Flag Summary (`C-001`):**
  - The CIM states FY2024 (TTM 9/30/24) **Reported EBITDA of \$18.4M** plus **~\$4.4M in adjustments**, resulting in **Adjusted EBITDA of \$22.8M** (17.9% margin).
  - The detailed adjustment schedule in the QofE data request response starts from the same **\$18.4M Reported EBITDA** but itemizes **\$5.4M in add-backs**, totaling **\$23.8M Adjusted EBITDA** (18.7% margin) — an **unreconciled \$1.0M discrepancy**:
    1. One-Time Litigation Settlement (*Harper Environmental Consulting*, Mesa County Case No. 2023-CV-1847): **\$1.20M**
    2. Owner Compensation Normalization (CEO Derek Calloway & COO Jason Calloway from \$875K each to \$400K market rate): **\$0.95M**
    3. ERP Implementation Costs (*RidgeTrack* Phase 2 / Infor CloudSuite): **\$0.65M**
    4. Acquisition-Related Expenses (Pinnacle Waste Solutions integration): **\$0.80M**
    5. Discontinued Service Line — Asbestos Abatement Wind-Down: **\$1.80M**
    - **Total Add-Backs = \$5.40M → \$18.40M + \$5.40M = \$23.80M** (vs. \$22.80M in CIM).
  - *Additional Accounting Note:* On `Historical P&L`, FY2024 Operating Income (EBIT) is **\$18,400K** and D&A is **\$7,636K** (yielding GAAP EBITDA of \$26,036K), yet management presents \$18,400K as the "Reported EBITDA" bridge starting point.
- **Conflicting Sources Cross-Referenced (`C-002`):**
  - `confidential-information-memorandum.docx` (Executive Summary & Section VI.B — \$22.8M Adjusted EBITDA; ~\$4.4M add-backs)
  - `qoe-data-request-response.xlsx` (`Historical P&L` R49 & `EBITDA Bridge & Adjustments` R02–R21 — \$23.8M Adjusted EBITDA; \$5.4M add-backs; `RECONCILIATION NOTE` explicitly states management has not yet identified which adjustment category causes the \$1.0M gap)
  - `executed-loi.docx` (Section 3.1 — indicative EV of **\$182M–\$205M** reflects **8.0x–9.0x** applied to the CIM's **\$22.8M** Adjusted EBITDA)
- **Recommendation (`C-003`):**
  - Require complete line-by-line reconciliation from management and Bridgewater Forsyth Group (QofE advisor) **before relying on any valuation multiple or finalizing Enterprise Value**. At the LOI's 8.0x–9.0x multiple, a \$1.0M EBITDA error moves Enterprise Value by **\$8.0M–\$9.0M**.

---

## ISSUE_002 (`C-004` – `C-006`): Untransferred Utah Hazardous Waste Permit (`UTH-0441`) & Dormant Pinnacle Subsidiary

- **Untransferred Permit (`C-004`):**
  - The Salt Lake City hazardous waste transfer station (**2100 West North Temple, Salt Lake City, UT 84116**) operates under Utah DEQ Division of Waste Management Permit **`UTH-0441`**, originally issued in 2019 to **Pinnacle Waste Solutions, LLC**.
  - Although RES acquired 100% of Pinnacle's membership interests on **March 15, 2022** (\$14.5M) and completed transfer of Pinnacle's Ogden transfer station permit (`UTH-0587`) to RES in **June 2022**, the **`UTH-0441` transfer application remains incomplete/pending more than 2.5 years later**, while **RES personnel** have operated the Salt Lake City facility since March 2022.
- **Regulatory Violation Risk (`C-005`):**
  - Under **Utah Administrative Code R315-3**, hazardous waste permit modifications reflecting changes in ownership or operational control require **prior approval from the Utah Division of Waste Management before becoming effective**.
  - Operating a hazardous waste transfer station by RES personnel under another legal entity's untransferred permit constitutes a potential regulatory violation exposing RES to **Utah DEQ enforcement action, civil fines/penalties, permit revocation, or operational shutdown**.
- **Connection to Dormant Subsidiary (`C-006`):**
  - Per `org-chart-equity-structure.docx` (Sections 4.1–4.5), **Pinnacle Waste Solutions, LLC** transitioned all employees onto RES's payroll, ceased independent operations in **Q3 2022**, and yet remains an **undissolved, dormant wholly-owned Utah LLC subsidiary** (with Derek Calloway as sole Manager) because key operating assets — including **`UTH-0441`** and the Salt Lake City lease at 2100 West North Temple — remain in Pinnacle's name.
- **Sources Cross-Referenced:**
  - `environmental-permit-schedule.docx` (Sections 2.2, 2.3 & Transfer Status Note)
  - `org-chart-equity-structure.docx` (Section 4 — Subsidiary Detail)
  - `confidential-information-memorandum.docx` (lists `UTH-0441` under RES permits without disclosing the stalled transfer)
- **Recommendation:**
  - Obtain Utah DEQ correspondence explaining the 2.5+ year delay, require **formal completion of the `UTH-0441` transfer to RES (or written Utah DEQ comfort/approval)** as a **Closing condition**, and add a **special regulatory indemnity** for pre-closing operating-without-transfer penalties.

---

## ISSUE_003 (`C-007` – `C-009`): Stale 2019 Phase II ESA & Potential Understatement of Grand Junction Remediation Costs

- **Stale Phase II ESA (`C-007`):**
  - The Phase II ESA for RES's company-owned headquarters and primary operations site (**8750 Industrial Parkway, Grand Junction, CO 81505**, Elkhorn Project No. `EEC-2019-0347`) was issued **June 14, 2019** (fieldwork April 22 – May 10, 2019) — **over 5.5 years old** — with **no updated Phase II ESA or subsequent subsurface investigation**.
  - Elkhorn expressly warned (Sections 7(e), 8.2(4), 8.3) that findings are valid only as of April–May 2019 and must be updated prior to any property transaction, financing, or ownership transfer.
- **Potential Material Understatement of Costs & Accrual Adequacy (`C-008`):**
  - The June 2019 remediation cost estimate is **\$1.8M–\$2.6M** (exact itemized range **\$1,830,000–\$2,670,000 in 2019 dollars**: Area 1 UST petroleum hydrocarbons \$660K–\$980K; Area 2 PCE/TCE chlorinated solvents via ISCO/SVE \$1,080K–\$1,560K; 5% contingency \$90K–\$130K).
  - Likely **materially understated** in late 2024 due to:
    1. **5.5+ years of labor, construction, equipment, and disposal cost inflation**;
    2. **Potential contaminant migration / DNAPL sinking** in soil and alluvial groundwater over 5.5 years without remediation;
    3. **Evolving CDPHE/EPA regulatory cleanup standards**; and
    4. **Material scope exclusions** in the 2019 estimate — excludes **eastern warehouse vapor intrusion assessment/mitigation** (flagged by Elkhorn as *"warranting prompt attention"*), off-site groundwater plume remediation, third-party claims, and natural resource damages.
  - RES's **\$3.2M balance sheet environmental remediation accrual** (as of September 30, 2024) covers **all 11 Company facilities**, not just Grand Junction (only **\$2.2M** is allocated to Grand Junction per `litigation-regulatory-summary.docx`).
- **Sources Cross-Referenced:**
  - `phase-ii-esa-executive-summary.docx` (dated June 14, 2019; Sections 4–8.3)
  - `environmental-permit-schedule.docx` (\$3.2M total environmental accrual across all facilities)
  - `litigation-regulatory-summary.docx` (\$2.2M allocated to Grand Junction out of \$3.2M total)
- **Recommendation (`C-009`):**
  - Require a **current, buyer-commissioned Phase II ESA** (including updated soil/groundwater delineation, off-site plume checks, indoor vapor intrusion testing for the eastern warehouse, and 2024-dollar cost estimates) as a **pre-signing deliverable or condition precedent to Closing**.

---

## ISSUE_004 (`C-010` – `C-011`): U.S. Department of Energy (DOE) Customer Concentration & Anti-Assignment / Novation Risk

- **Customer Concentration & Exhausting Contract Ceiling (`C-010`):**
  - The **U.S. Department of Energy** (IDIQ Contract No. **`DE-EM-0005523`**, period September 1, 2021 – August 31, 2026, 5-year base with **no option periods identified**) is RES's #1 customer, generating **\$24.4M** (exact: \$24,448K) in FY2024 TTM revenue — **19.2% of total Company revenue** (\$127.3M).
  - Of the **\$45.0M IDIQ contract ceiling**, cumulative task orders issued to date total **\$32.7M**, leaving only **\$12.3M in remaining ceiling**.
  - At the current ~\$24.4M annual run rate, **the remaining \$12.3M ceiling could be exhausted within ~6 months** (well before the August 31, 2026 expiration), signaling a sharp **revenue cliff / declining revenue stream** from RES's largest customer unless a ceiling increase or follow-on IDIQ is won in competitive procurement.
- **Anti-Assignment Act & Federal Novation Risk (`C-011`):**
  - `customer-contract-summary.xlsx` (Row 2) states that Contract No. `DE-EM-0005523` is **non-assignable without prior written consent of the Contracting Officer** pursuant to the **Anti-Assignment Act (`41 U.S.C. § 6305`)** and **FAR 42.12** (and `qoe-data-request-response.xlsx` `Revenue by Customer` R03 also notes FAR 52.232-23 consent requirements).
  - While the proposed transaction is structured as a **100% stock acquisition** (`executed-loi.docx` Section 2.1) — which under federal procurement law does not always technically constitute a prohibited "assignment" of a government contract because the contracting legal entity remains unchanged — the contract summary explicitly flags that **`DE-EM-0005523` contains a novation / change-of-control clause requiring notification and Contracting Officer approval for any change in entity ownership exceeding 50%**, and the Government retains unilateral **termination for convenience rights under FAR 52.249-2**.
- **Sources Cross-Referenced:**
  - `customer-contract-summary.xlsx` (`Top 20 Customers` Row 2)
  - `qoe-data-request-response.xlsx` (`Revenue by Customer` Rows 2–3)
  - `confidential-information-memorandum.docx` (Section VI.D — \$24.4M / 19.2% of TTM revenue)
  - `executed-loi.docx` (Section 2.1 — 100% stock purchase structure)
- **Recommendation:**
  - Review the full executed text of DOE Contract `DE-EM-0005523` immediately to confirm exact **FAR 42.12 novation / >50% ownership-change notice and Contracting Officer consent obligations**, require **pre-closing DOE Contracting Officer outreach/consent** (or confirm in writing no novation is required), and stress-test financial projections / valuation for the impending **\$12.3M ceiling exhaustion** (e.g., earnout or valuation adjustment tied to DOE follow-on contract award).

---

## ISSUE_005 (`C-012` – `C-014`): Uninsured Pollution Liability Gap for Grand Junction Contamination

- **Coverage Gap Identified (`C-012`):**
  - RES's **Pollution Legal Liability (PLL) policy** (Policy No. **`FSI-PLL-2024-08873`**, Frontier Specialty Insurance Group, \$10M per occurrence / \$15M aggregate, claims-made, Jan 1, 2015 retroactive date) covers owned/operated facilities **only for sudden and accidental pollution conditions discovered and reported within 72 hours of commencement**.
  - The policy contains an explicit **`KEY EXCLUSION — Gradual Contamination at Owned Facilities`**, excluding any pollution condition at an owned or operated facility constituting a **gradual release, migration, or discharge** (including historical subsurface soil or groundwater contamination developing over >72 hours), **specifically naming the Grand Junction headquarters at 8750 Industrial Parkway**.
  - Additionally, the **CGL policy** (`FSI-CGL-2024-08871`) has a standard pollution exclusion, and the **Umbrella policy** (`FSI-UMB-2024-08874`) **does not sit excess over the PLL policy**.
  - Because the Phase II ESA explicitly characterizes Grand Junction's soil and groundwater contamination (both Area 1 UST petroleum hydrocarbons and Area 2 PCE/TCE chlorinated solvents) as resulting from **"gradual releases over extended periods of time — spanning multiple decades — rather than sudden or accidental discharges"**, RES's **most significant known environmental liability is completely uninsured** (and also predates the policy's January 1, 2015 retroactive date).
- **Cross-Reference of Conflicting / Linked Documents (`C-013`):**
  - `insurance-program-summary.docx` (Section 2 CGL pollution exclusion; Section 4 PLL Policy `FSI-PLL-2024-08873` — explicit gradual contamination exclusion for owned facilities including 8750 Industrial Parkway; Section 5 Umbrella non-excess note)
  - `phase-ii-esa-executive-summary.docx` (Section 4.3, Section 5.2, and Section 8.1(4) — explicitly characterizes Area 1 petroleum and Area 2 chlorinated solvent soil/groundwater contamination as *"gradual, long-term releases from historical operations rather than acute, sudden, or accidental discharge events"*)
- **Deal Structure & Indemnification Implications (`C-014`):**
  - Because insurance provides **\$0 recovery** for Grand Junction remediation (and the existing \$2.2M Grand Junction reserve within the \$3.2M total accrual is based on a stale 2019 estimate excluding vapor intrusion and off-site migration), Buyer cannot rely on existing insurance or standard general indemnity baskets/caps.
  - **Recommended Transaction Protections:**
    1. **Line-Item Special Environmental Indemnity** in the SPA specifically covering Grand Junction soil, groundwater, vapor intrusion, off-site migration, and regulatory remediation costs — **carved out from the general deductible/basket and indemnity cap**, with an extended survival period (e.g., 7–10 years or through receipt of a CDPHE No Further Action / VCUP completion letter);
    2. **Dedicated Environmental Indemnity Escrow** sized to the upper bound of an updated 2024 Phase II ESA remediation estimate (including vapor intrusion & off-site contingencies);
    3. **Direct Purchase Price Reduction** for the quantified baseline remediation cost above existing accruals; and/or
    4. **Transaction-Specific Pollution Legal Liability (PLL) / Environmental Impairment Liability Policy** (or endorsement/tail specifically underwritten for known historical conditions with an agreed self-insured retention above the escrowed remediation budget — noting that the existing PLL policy's standard 36-month tail at 150% premium would *not* cure the gradual/pre-2015 exclusion).

---

## ISSUE_006 (`C-015` – `C-016`): CDPHE RCRA Enforcement Action — Penalty Exposure Disparity (\$450K vs. \$1.16M) & Absence of Reserves

- **Disputed Penalty Exposure Quantified (`C-015`):**
  - On **July 18, 2024**, the Colorado Department of Public Health & Environment (**CDPHE**, Hazardous Materials and Waste Management Division) issued a Notice of Violation in **Docket No. `CDPHE-HW-2024-0093`** regarding RES's Grand Junction facility (RCRA Part B Permit `COD-098-2761`).
  - Allegation: During Q2 2024, RES stored approximately **14,000 gallons of listed F001/F002 spent solvents** (40 C.F.R. § 261.31) in an unpermitted temporary staging area beyond the 90-day generator accumulation limit (40 C.F.R. § 262.17). RES submitted a written response on September 5, 2024; a settlement conference is expected in Q1 2025.
  - **Material Disparity in Violation Duration & Maximum Statutory Penalty (at \$37,500/day under RCRA § 3008(g)):**
    - **Company Position:** **12 days** of violation → maximum statutory penalty of **\$450,000** (`12 × $37,500/day`), with management estimating settlement at **\$200,000–\$450,000** (citing self-reporting in June 2024, containerization/no release, and clean prior record).
    - **CDPHE Position:** **31 days** of violation → maximum statutory penalty of **\$1,162,500** (`31 × $37,500/day`).
    - **Unaccounted Exposure Gap:** **\$712,500** between the Company's upper bound (\$450K) and CDPHE's asserted maximum (\$1,162,500).
- **Unreserved on Balance Sheet & Omitted from EBITDA Adjustments (`C-016`):**
  - Despite management assessing the probability of a penalty as **"Probable"** (`litigation-regulatory-summary.docx` Section III.A), **\$0 accrual/reserve** has been recorded on the September 30, 2024 balance sheet for CDPHE penalties (the \$3.2M environmental accrual covers facility remediation only, *not* regulatory enforcement penalties).
  - The CDPHE enforcement exposure is **likewise absent from the EBITDA adjustment schedule** in `qoe-data-request-response.xlsx`. Importantly, the **\$1.2M "One-Time Litigation Settlement" add-back** on the `EBITDA Bridge & Adjustments` tab relates to an **entirely separate civil lawsuit** (*Harper Environmental Consulting* breach-of-contract claim, Mesa County Case No. `2023-CV-1847`, settled July 2024) — **not** the pending CDPHE regulatory action.
- **Sources Cross-Referenced:**
  - `litigation-regulatory-summary.docx` (Section III.A — Docket No. `CDPHE-HW-2024-0093`, 12 days / \$450,000 vs. 31 days / \$1,162,500, "Probable" penalty, \$0 balance sheet accrual; Section VII summary noting total unreserved contingent exposure rises by \$712,500 under CDPHE's 31-day view)
  - `qoe-data-request-response.xlsx` (`EBITDA Bridge & Adjustments` Row 6 — confirms the \$1.2M add-back is for *Harper Environmental Consulting*, Case No. `2023-CV-1847`, with no CDPHE adjustment or reserve)
  - `confidential-information-memorandum.docx` (downplays the Q2 2024 self-reported storage exceedance without disclosing the \$1.16M CDPHE penalty position)
- **Recommendation:**
  - Treat any unpaid CDPHE settlement/penalty as a **Closing Net Debt / Purchase Price deduction** (or fund a **\$1,162,500 specific regulatory indemnity escrow** released upon final executed CDPHE Consent Order and payment), include a **specific indemnity carved out from basket/cap** for Docket No. `CDPHE-HW-2024-0093`, and confirm via environmental counsel that the violation will not impair renewal of Grand Junction's RCRA Part B Permit (`COD-098-2761`, expiring December 31, 2026).
