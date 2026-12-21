Analyzed task.json:L1-300
Ran inspect task directory and existing dealroom indexes
Ran list data room documents for red-flag review task
Ran extract text and tables from primary DOCX documents
Ran extract sheets values and formulas from QofE Excel workbook
Ran read EBITDA Bridge sheet and locate DOCX sections
Ran extract key CIM and LOI lines for Issues 1 to 3
Ran extract permit schedule Utah section and full org chart
Ran read CIM VI.B LOI valuation and Org Chart Section 4
Ran read Phase II ESA findings and $3.2M balance sheet accrual
Ran read LOI Section 3-4 ESA cost section and 3.2M accrual references
Ran read Phase II ESA Section 7 cost estimate details

Here are the diligence answers for the **first 3 Red-Flag Issues** (`ISSUE_001` through `ISSUE_003`, covering criteria **`C-001` through `C-009`**) in [task.json](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/task.json), verified directly against the source data room documents for **Project Ridgeline** (*Ridgeline Environmental Services, Inc.* / "RES").

---

### 1. ISSUE_001 (`C-001` – `C-003`): Unreconciled \$1.0M Adjusted EBITDA Discrepancy

- **Discrepancy Identified (`C-001`):**
  - The CIM states FY2024 (TTM 9/30/24) **Reported EBITDA of \$18.4M** plus **~\$4.4M in adjustments**, yielding **Adjusted EBITDA of \$22.8M** (17.9% margin).
  - By contrast, the detailed adjustment schedule in the QofE workbook starts from the same **\$18.4M Reported EBITDA** but itemizes **\$5.4M in management add-backs**, totaling **\$23.8M Adjusted EBITDA** (18.7% margin) — an **unreconciled \$1.0M discrepancy**:
    - One-Time Litigation Settlement (*Harper Environmental Consulting*, Mesa County Case No. 2023-CV-1847): **\$1.20M**
    - Owner Compensation Normalization (CEO Derek Calloway & COO Jason Calloway from \$875K each to \$400K market rate): **\$0.95M**
    - ERP Implementation Costs (*RidgeTrack* Phase 2 / Infor CloudSuite): **\$0.65M**
    - Acquisition-Related Expenses (Pinnacle integration): **\$0.80M**
    - Discontinued Service Line — Asbestos Abatement Wind-Down: **\$1.80M**
    - **Total Add-Backs = \$5.40M → \$18.40M + \$5.40M = \$23.80M** (vs. \$22.80M in CIM).
  - *(Additional QofE anomaly to flag alongside this: on the `Historical P&L` tab, `Operating Income (EBIT)` is \$18,400K and `D&A` is \$7,636K, giving GAAP EBITDA of \$26,036K, yet management uses \$18,400K as the "Reported EBITDA" starting point on the bridge.)*
- **Conflicting Sources Cross-Referenced (`C-002`):**
  - [confidential-information-memorandum.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/confidential-information-memorandum.docx) (Executive Summary & Section VI.B — Adjusted EBITDA of **\$22.8M**, ~\$4.4M add-backs)
  - [qoe-data-request-response.xlsx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/qoe-data-request-response.xlsx) (`Historical P&L` R49 & `EBITDA Bridge & Adjustments` R02–R21 — Adjusted EBITDA of **\$23.8M**, \$5.4M add-backs, plus explicit `RECONCILIATION NOTE` admitting management has not yet identified which adjustment category causes the \$1.0M gap)
  - [executed-loi.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/executed-loi.docx) (Section 3.1 — indicative EV of **\$182M–\$205M** is anchored at **8.0x–9.0x** on the CIM's **\$22.8M** Adjusted EBITDA)
- **Recommendation (`C-003`):**
  - **Require full line-by-line reconciliation** from management and Bridgewater Forsyth Group (the buyer's QofE advisor) **before relying on any valuation multiple or finalizing Enterprise Value**. At the LOI's **8.0x–9.0x** multiple, a **\$1.0M EBITDA swing shifts Enterprise Value by \$8.0M–\$9.0M** (and further scrutiny of the \$5.4M add-backs and EBIT vs. EBITDA starting point could move valuation materially further).

---

### 2. ISSUE_002 (`C-004` – `C-006`): Untransferred Utah Hazardous Waste Permit (`UTH-0441`) & Dormant Pinnacle Subsidiary

- **Untransferred Permit Identified (`C-004`):**
  - The Salt Lake City hazardous waste transfer station (2100 West North Temple, Salt Lake City, UT 84116) operates under Utah Division of Waste Management Permit **`UTH-0441`**, which was originally issued in 2019 to **Pinnacle Waste Solutions, LLC** ("Pinnacle").
  - Although RES acquired 100% of Pinnacle's membership interests on **March 15, 2022** (\$14.5M) and successfully transferred Pinnacle's **Ogden** transfer station permit (`UTH-0587`) to RES in **June 2022**, the transfer application for **`UTH-0441`** remains **incomplete / pending more than 2.5 years later**, while **RES personnel** have continuously operated the Salt Lake City facility since March 2022.
- **Regulatory Violation Risk under Utah Rules (`C-005`):**
  - Under **Utah Administrative Code R315-3** (and Utah DEQ Division of Waste Management hazardous waste permitting rules), permit modifications reflecting changes in ownership or operational control require **prior approval from the Division of Waste Management before taking effect**.
  - Operating a hazardous waste transfer station with RES personnel under another legal entity's untransferred permit exposes RES to **regulatory noncompliance, Utah DEQ enforcement action, daily civil penalties/fines, permit revocation, or operational shutdown** of the Salt Lake City transfer station.
- **Link to Dormant Subsidiary Status (`C-006`):**
  - Per [org-chart-equity-structure.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/org-chart-equity-structure.docx) (Sections 4.1–4.5), **Pinnacle Waste Solutions, LLC** transitioned all employees onto RES's payroll, ceased independent operations in **Q3 2022**, and yet remains an **undissolved, dormant wholly-owned Utah LLC subsidiary** (with Derek Calloway as sole Manager) — specifically because key operating assets, including **`UTH-0441`** (and the Salt Lake City facility lease at 2100 West North Temple), remain titled in Pinnacle's name.
- **Sources Cross-Referenced:**
  - [environmental-permit-schedule.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/environmental-permit-schedule.docx) (Sections 2.2, 2.3 & Transfer Status Note)
  - [org-chart-equity-structure.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/org-chart-equity-structure.docx) (Section 4 — Subsidiary Detail)
  - [confidential-information-memorandum.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/confidential-information-memorandum.docx) (lists `UTH-0441` as held by RES without disclosing the stalled transfer)
- **Recommendation:**
  - Require evidence of Utah DEQ status/correspondence explaining the 2.5+ year delay, make **formal completion of the `UTH-0441` transfer to RES (or written Utah DEQ confirmation of compliant operation + closing consent)** a **condition precedent to Closing**, and include a **specific environmental/regulatory indemnity** for any pre-closing operating-without-transfer penalties.

---

### 3. ISSUE_003 (`C-007` – `C-009`): Stale 2019 Phase II ESA & Understated Grand Junction Remediation Exposure

- **Stale Phase II ESA Flagged (`C-007`):**
  - The Phase II Environmental Site Assessment for RES's company-owned corporate headquarters and primary operations facility (**8750 Industrial Parkway, Grand Junction, CO 81505**, Elkhorn Project No. `EEC-2019-0347`) was completed on **June 14, 2019** (fieldwork April 22 – May 10, 2019) — **over 5.5 years old** as of December 2024 — and **no updated Phase II ESA or follow-up subsurface sampling has been performed**.
  - Elkhorn Environmental Consultants explicitly warned in Sections 7(e), 8.2(4), and 8.3 that the 2019 findings are valid only as of April–May 2019 and **must be updated prior to any property transaction, financing event, or transfer of ownership**.
- **Potential Material Understatement of Remediation Costs & Accrual Adequacy (`C-008`):**
  - The June 2019 report estimated remediation at **\$1.8M–\$2.6M** (exact itemized range **\$1,830,000–\$2,670,000 in 2019 dollars**, covering Area 1 UST petroleum hydrocarbons at \$660K–\$980K, Area 2 PCE/TCE chlorinated solvents via ISCO/SVE at \$1,080K–\$1,560K, plus only a 5% contingency of \$90K–\$130K).
  - That estimate is likely **materially understated** in late 2024 due to:
    1. **5.5+ years of construction, labor, equipment, and hazardous-waste disposal inflation** since 2019;
    2. **Potential contaminant migration / DNAPL sinking** in soil and alluvial groundwater over 5.5 years without active remediation;
    3. **Evolving / stricter CDPHE & EPA screening standards**; and
    4. **Explicit scope exclusions in the 2019 estimate** — it **excludes** eastern warehouse vapor intrusion assessment/mitigation (which Elkhorn flagged as *"warranting prompt attention"*), off-site groundwater plume remediation, third-party claims, and natural resource damages.
  - Furthermore, RES's **\$3.2M total environmental remediation accrual** on the September 30, 2024 balance sheet covers **all 11 Company facilities** — not just Grand Junction (per [litigation-regulatory-summary.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/litigation-regulatory-summary.docx), only **\$2.2M** of the \$3.2M is allocated to Grand Junction, leaving very thin cushion even against 2019 dollars).
- **Sources Cross-Referenced:**
  - [phase-ii-esa-executive-summary.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/phase-ii-esa-executive-summary.docx) (dated June 14, 2019; Sections 4–8.3)
  - [environmental-permit-schedule.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/environmental-permit-schedule.docx) (\$3.2M total environmental accrual across all facilities)
  - [litigation-regulatory-summary.docx](file:///Users/dc/dealroom/dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/documents/litigation-regulatory-summary.docx) (\$2.2M of the \$3.2M accrual allocated to Grand Junction)
- **Recommendation (`C-009`):**
  - **Require a current, buyer-commissioned Phase II ESA** (including updated soil, groundwater, off-site plume delineation, and indoor vapor intrusion testing for the eastern warehouse, plus a 2024-dollar remediation cost estimate) as a **pre-signing deliverable or condition precedent to Closing**, and size a **special environmental indemnity / dedicated escrow or purchase price adjustment** once updated remediation costs are quantified.

---

Want me to continue with the next batch (**`ISSUE_004`–`ISSUE_006`** / `C-010`–`C-016`, or all remaining issues + generate `red-flag-memo.docx` and `red-flag-tracker.xlsx`)?