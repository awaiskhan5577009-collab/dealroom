# Plan: Solving Harvey Labs `task.json` Benchmarks via the `assignment1-harness` Workflow-First Architecture

## 1. Objective & Benchmark Landscape

We want a single, general-purpose legal due-diligence harness that solves every `task.json` under `/Users/dc/dealroom/dealroom_data/harvey-labs/tasks/`, where each task folder contains:
- `task.json` — task metadata (`title`, `work_type`, `tags`, `instructions`, `deliverables`) plus the hidden grading rubric (`criteria[]`).
- `documents/` — the Virtual Data Room (VDR) files at the same folder level.

Profiling all 12 benchmark folders reveals a **two-tier scale jump** (`37,644` documents and `7,409` grading criteria total):

| Tier | Task Path (relative to `harvey-labs/tasks/`) | Docs | File Types in `documents/` | Criteria | Required Deliverables |
|---|---|---:|---|---:|---|
| **Tier 1 (Easiest / Calibration)** | `corporate-ma/review-data-room-red-flag-review` | **13** | `11 .docx`, `2 .xlsx` (flat folder) | **50** | `red-flag-memo.docx`, `red-flag-tracker.xlsx` |
| **Tier 2 (Full VDRs — 11 Deals)** | `diligence/media-recap` | 2,600 | `.docx`, `.xlsx`, `.eml`, `.txt`, `.pptx` | 504 | `red-flags-report.md` |
| | `diligence/aerospace-vertical-integration` | 2,869 | `.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt`, manifest | 498 | `red-flags-report.md` |
| | `diligence/grocery-horizontal-merger` | 3,190 | `.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt` | 686 | `red-flags-report.md` |
| | `diligence/sports-media-consolidation` | 3,355 | `.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt` | 789 | `red-flags-report.md` |
| | `diligence/restaurant-pe-buyout` | 3,378 | `.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt` | 653 | `red-flags-report.md` |
| | `diligence/gaming-strategic-acquisition` | 3,391 | `.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt` | 608 | `red-flags-report.md` |
| | `diligence/cybersecurity-tuck-in` | 3,515 | `.docx`, `.xlsx`, `.eml`, `.txt`, `.pptx`, manifest | 635 | `red-flags-report.md` |
| | `diligence/enterprise-software-diversification` | 3,633 | `.docx`, `.xlsx`, `.eml`, `.txt`, `.pptx` | 879 | `red-flags-report.md` |
| | `diligence/oil-gas-horizontal-merger` | 3,781 | `.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt` | 438 | `red-flags-report.md` |
| | `diligence/pharma-pipeline-acquisition` | 3,858 | `.docx`, `.xlsx`, `.eml`, `.txt`, `.pptx` | 555 | `red-flags-report.md` |
| | `diligence/rail-horizontal-merger` | 4,061 | `.docx`, `.xlsx`, `.eml` | 1,114 | `red-flags-report.md` |

### Why Following `/Users/dc/assignment1-harness` ("Workflow Pipeline First") Is Essential
In `assignment1-harness` (`cs329z_hw1`), you **do not** start by dropping an LLM into an open-ended agent loop. Instead, the assignment decomposes the system into three strict layers:
1. **Part 1 — Standalone Workflow Pipelines (`pipelines/`):** Fixed-input, bounded-hop, deterministic-or-`aux_lm` pipelines (indexing, priority triage, daily digest rollup, 3-hop grounded QA) — each exposed via `adapters.py`, unit-tested for `$0` with `ScriptedLM`, inspectable via `show.py`, and benchmarked on small slices (`EVAL_SLICE=N`) before scaling up.
2. **Part 2 — Agentic Harness (`agent/`):** A bounded `MemorySession` + `ToolRegistry` loop that **wraps the proven Part 1 pipelines as callable tools**, adding OS-jailed terminal execution (`sandbox.py`), tool-output clipping, multi-head context compaction (`compaction.py`), and persistent cross-step memory (`memory.py`) for deep confirmatory investigation.
3. **Part 3 — Automated Evaluation (`simulation/` → `eval/`):** Programmatic checks (`checks.py`) + isolated rubric judge (`judge.py`) + replayable run records (`runs/`) with cached cost accounting (`.lm_cache/ledger.jsonl`).

Building Part 1 workflow pipelines first is what allows the exact same architecture to score near-100% on the **13-document** Project Ridgeline deal and scale predictably without blowing context or dollar budgets on **4,061-document** VDRs.

---

## 2. Non-Negotiable Design Rules

1. **Hard Zero-Leakage Boundary (`SolverInput` vs. `EvalAnswerKey`):**
   - The harness loader splits `task.json` in code before any pipeline or agent runs.
   - Solver pipelines and agents receive **only** `title`, `work_type`, `tags`, `instructions`, `deliverables`, and `documents/`.
   - `criteria[]` is strictly sealed inside `eval/` and never enters prompts, gates, tool outputs, or memory.
2. **Code Enforces Arithmetic, Structure, and Provenance:**
   - Spreadsheets and numeric reconciliations are computed via deterministic parsers or the jailed `run_terminal` tool — never mental LLM math.
   - Every extracted fact and final red flag must carry a machine-verifiable provenance anchor `(doc_id, location, verbatim_quote)`.
3. **Distractor Discipline (Precision Matters Alongside Recall):**
   - As seen in `review-data-room-red-flag-review` (`C-032`–`C-035`: timely Wyoming permit renewal, standard 60-day commercial TFC clause, automatic copyright vesting on internal software, 2.5-year industrial appraisal), flagging harmless items as material red flags causes explicit `FAIL` verdicts.
   - Every pipeline explicitly distinguishes **`material_red_flag`** vs. **`cleared_non_issue`** (and documents cleared items in their own section rather than escalating them).
4. **Deterministic Tests First (`ScriptedLM`, `$0`), Live Slices Second (`EVAL_SLICE=N`):**
   - Every pipeline and adapter contract must pass offline `ScriptedLM` tests covering empty replies, malformed JSON, truncated outputs (`OutputTruncated`), and missing documents before spending live tokens.

---

## 3. Target Package Layout (Modeled Directly on `cs329z_hw1`)

Create a standalone package `dealroom_harness/` inside `/Users/dc/dealroom` so `/Users/dc/assignment1-harness` remains untouched:

```text
/Users/dc/dealroom/
├── plan_carbon.md
├── pyproject.toml                     # uv-managed environment
├── .env                               # API keys + DEALROOM_BUDGET_USD + DEALROOM_EVAL_SLICE
├── .lm_cache/                         # Content-addressed response cache + ledger.jsonl
├── runs/                              # Saved transcripts, artifacts, deliverables, and judge scorecards
├── dealroom_harness/
│   ├── adapters.py                    # Single contract boundary tested by deterministic & live tests
│   ├── types.py                       # Shared data types (TaskInput, DocRecord, EmailRecord, Finding, ToolSpec, etc.)
│   ├── llm.py                         # Ported from cs329z_hw1/llm.py: LM, ScriptedLM, cache, ledger, budget cap
│   ├── tokens.py                      # Ported from cs329z_hw1/tokens.py: count_tokens, count_message_tokens
│   ├── tokenizer.py                   # Ported from cs329z_hw1/tokenizer.py: tokenize() for BM25
│   ├── data.py                        # Multi-format VDR loader (.docx, .xlsx, .eml, .pptx, .txt) + task.json splitter
│   ├── sandbox.py                     # Ported from cs329z_hw1/sandbox.py: macOS sandbox-exec read-only VDR workspace
│   ├── show.py                        # Ported from cs329z_hw1/show.py: inspect any single Part 1 pipeline on real VDR data
│   │
│   ├── pipelines/                     # === PART 1: WORKFLOW PIPELINES (BUILT & TESTED FIRST) ===
│   │   ├── bm25.py                    # Pipeline 1A: Inverted BM25 index over chunks & .eml files
│   │   ├── room_index.py              # Pipeline 1B: Chunked section/sheet index, 150-tok snippets, 1500-tok read windows
│   │   ├── anchor_digest.py           # Pipeline 2: Governing-doc & folder digest (CIM/LOI/SPA/Schedules baseline claims)
│   │   ├── doc_triage.py              # Pipeline 3: Per-doc/passage risk triage (red_flag | needs_cross_check | cleared | ignore)
│   │   ├── cross_doc_qa.py            # Pipeline 4: Bounded 3-hop cross-document discrepancy & omission verifier
│   │   └── deliverable_compiler.py    # Pipeline 5: $0 citation/quote verifier + DOCX / XLSX / MD deliverable writers
│   │
│   ├── agent/                         # === PART 2: CONFIRMATORY DILIGENCE AGENT (WRAPS PART 1) ===
│   │   ├── tools.py                   # Wraps Part 1 pipelines + run_terminal + findings register into ToolSpecs
│   │   ├── compaction.py              # 3-tier compaction + Multi-Head Recurrent Memory (MHM-LRU, 4 heads via aux_lm)
│   │   ├── memory.py                  # Structured Findings Register (red_flags.json + cleared_items.json)
│   │   └── terminal.py                # Read-only sandboxed shell/Python tool for exact spreadsheet & debt/capex math
│   │
│   └── eval/                          # === PART 3: ZERO-LEAKAGE EVALUATION HARNESS ===
│       ├── checks.py                  # $0 programmatic checks on deliverables & transcripts
│       ├── judge.py                   # Rubric judge over task.json["criteria"] (MET/NOT MET + evidence)
│       ├── record.py                  # RunRecord persistence under runs/<run_id>/<task_slug>/
│       └── runner.py                  # CLI runner (--task, --slice, --only-criteria, --rescore)
└── tests/
    ├── test_ingest_and_bm25.py        # Deterministic ($0) multi-format extraction & BM25 tests
    ├── test_pipelines.py              # Deterministic ($0) ScriptedLM + live (-m live) tests for Part 1 pipelines
    ├── test_agent_loop.py             # Deterministic ($0) ToolRegistry, compaction, MHM-LRU, and guardrail tests
    └── test_end_to_end.py             # End-to-end Easy Task (50 criteria) + sliced Tier 2 VDR benchmarks
```

---

## 4. Part 1 — The Workflow Pipelines (Build First, Before Any Agent Loop)

Just as `cs329z_hw1` builds `priority`, `daily_digest`, `bm25`, `search_docs`/`read_doc`, and `email_qa` first—and lets you run each one standalone via `python -m dealroom_harness.show <pipeline>`—we decompose M&A red-flag diligence into **five deterministic/bounded-LLM workflow pipelines**.

```text
documents/ (.docx, .xlsx, .eml, .pptx, .txt) + task.json (instructions & deliverables ONLY)
   │
   ▼  [Pipeline 0 & 1: data.py + bm25.py + room_index.py]  ($0 deterministic)
Normalized Corpus + Exact Provenance Anchors + BM25 Index (Docs + Emails) + VDR Manifest
   │
   ├──► [Pipeline 2: anchor_digest.py]  (aux_lm, bounded input)
   │      Extracts Deal Baseline Card: Parties/Addressees, Price/Multiples, LOI/SPA Definitions
   │      (Net Debt, Transaction Expenses, Holdback/Survival), CIM Claims, Disclosure Schedules
   │
   ├──► [Pipeline 3: doc_triage.py]     ($0 Hop-0 trigger filter on large VDRs -> aux_lm classification)
   │      Classifies docs/passages into: candidate_red_flag | cross_check_target | cleared_distractor | routine
   │      Emits structured Fact Cards with mandatory verbatim quotes & exact numbers/dates/IDs
   │
   ▼
Candidate Discrepancy & Omission Queue (Anchor Claims vs. Underlying Contracts / Permits / Emails / Schedules)
   │
   ▼  [Pipeline 4: cross_doc_qa.py]     (Bounded 3-hop search + verification, like email_qa.py)
Verified Findings Register (Confirmed Red Flags + Quantified Exposure + Cross-Refs) & Cleared Non-Issues List
   │
   ▼  [Pipeline 5: deliverable_compiler.py] ($0 quote/citation/math gate + deterministic DOCX/XLSX/MD writers)
Final Deliverables (`red-flag-memo.docx` + `red-flag-tracker.xlsx` OR `red-flags-report.md`)
```

### Detailed Specification of Each Part 1 Pipeline

#### Pipeline 0 — Multi-Format Corpus Loader (`data.py`, `$0`)
Replaces `cs329z_hw1/data.py` (`load_docs` and `load_emails`) for real VDR formats:
- **`.docx`:** Extracts heading hierarchy, body paragraphs, and embedded Word tables as structured rows, preserving section numbers and paragraph indices.
- **`.xlsx`:** Extracts workbook sheet inventory, column headers, cell values **and** underlying formulas/notes (critical for `qoe-data-request-response.xlsx` where `RECONCILIATION NOTE` and row-by-row EBITDA bridges live, and `customer-contract-summary.xlsx` where FAR/novation notes sit in columns).
- **`.eml`:** Parses RFC 822 emails (`From`, `To`, `Cc`, `Date`, `Subject`, `Message-ID`, normalized body) into the exact `EmailRecord` shape used by `cs329z_hw1` so email search and multi-hop QA work identically on VDR correspondence (`102`–`618` emails per Tier 2 deal).
- **`.pptx` & `.txt` / manifests:** Extracts slide-numbered text/tables from management presentations and VDR index files.
- **Anchor Document Tagging (`$0` heuristic):** Automatically flags governing deal documents (LOI, Merger Agreement / SPA, Disclosure Schedules, CIM, Management Presentation, QofE, Org Chart, Data Room Index) so Pipeline 2 always reads them first.

#### Pipeline 1 — Lexical & Windowed Room Index (`pipelines/bm25.py` + `pipelines/room_index.py`, `$0`)
Directly mirrors `run_bm25_build`, `run_bm25_search`, `run_build_doc_index`, `run_search_docs`, and `run_read_doc` in `cs329z_hw1/adapters.py`:
- **Dual BM25 indices:** One over document section/table chunks and one over `.eml` emails (`k1 = 1.5, b = 0.75`, Lucene IDF, `< 1s` build on 13 docs, `< 10s` build on 4,061 docs).
- **Why BM25 is mandatory here:** Legal red flags turn on exact identifiers (`UTH-0441`, `DE-EM-0005523`, `CDPHE-HW-2024-0093`, `FSI-PLL-2024-08873`, `2:24-cv-00187`, `Section 12.2`, `Schedule 4.5(a)`, `R315-3`, `FAR 42.12`).
- **Bounded read contracts:** `search_room` returns top-`k` hits with `<= 150`-token grounded snippets; `read_doc` returns contiguous `<= 1,500`-token line/row windows with exact `start_line..end_line` continuation so large contracts and 1,000-row spreadsheets never overflow context.

#### Pipeline 2 — Anchor Baseline & Folder Digest (`pipelines/anchor_digest.py`, `aux_lm`)
Directly mirrors `run_daily_digest` in `cs329z_hw1/pipelines/daily_digest.py`:
- Reads the tagged Anchor Documents (all anchor docs on the 13-doc deal; per-folder index + SPA/Disclosure Schedules/CIM/LOI on 3,500-doc deals) and produces a compact **Deal Baseline Card**:
  1. **Deal Framing & Parties:** Buyer, Buyer Counsel (e.g., Thornfield & Associates LLP / Naomi Vance & Ryan Sato), Client recipients (e.g., Sycamore Capital Partners / Marcus Hahn & Elaine Whitford), Target & Subsidiaries, Deal Structure (100% stock vs. merger vs. asset), Enterprise Value & Valuation Multiple.
  2. **Contractual Definitions & Protections:** Exact wording of LOI/SPA `Net Debt`, `Transaction Expenses`, `Holdback / Escrow %`, `Survival Periods` by rep category, `Required Approvals / Consents Schedules`, and `Closing Conditions`.
  3. **Headline Management Claims:** Stated Revenue, Reported vs. Adjusted EBITDA & add-backs, Top Customer shares, Capex/Fleet claims, Employee/Union representations, Insurance & Litigation summaries.
- Also produces bounded **VDR Folder Digests** (`<= 400` words per folder) summarizing each VDR subfolder (`1.0 Corporate` through `11.0 Insurance`).

#### Pipeline 3 — Gated Document Triage & Fact-Card Extraction (`pipelines/doc_triage.py`, `$0` + `aux_lm`)
Directly mirrors `run_priority` in `cs329z_hw1/pipelines/priority.py` (`urgent` | `normal` | `ignore` | `unknown`), adapted with the gated prompt-shrinking strategy from `plan_after1deal.md`:
- **Small Room Mode (`<= 50` docs, e.g., `review-data-room-red-flag-review`):** Every single document and spreadsheet tab passes through `doc_triage` in full windows — zero risk of pre-filter recall loss.
- **Large VDR Mode (`> 50` docs, e.g., `2,600–4,061` docs in `diligence/*`):**
  - **Hop 0 (`$0` local funnel):** Regex/BM25/FTS scan for legal & financial risk triggers (change-of-control, anti-assignment, novation, consent, termination, default, prepayment premium, NOV/enforcement, environmental/gradual exclusion, safe harbor suspension, NLRB/union, undocumented undertaking, expired/untransferred permit, mismatch against Disclosure Schedules, plus high-value dollar thresholds and `.eml` escalation threads).
  - **Hop 1 (`aux_lm` triage on candidate windows + folder samples):** Classifies each candidate into:
    - `candidate_red_flag` (material legal, financial, regulatory, operational, or structural exposure)
    - `cross_check_needed` (contains a clause, permit, lease, debt term, or figure that must be checked against the Deal Baseline Card or another entity's name)
    - `cleared_non_issue` (superficially notable item that is timely renewed, standard commercial practice, or immaterial — captured specifically for the Cleared Items section)
    - `routine` (discarded from report)
  - **Mandatory Schema Gate:** Every non-routine triage card must include `risk_category`, `entities`, `numbers`, `doc_id`, `location`, and a **`verbatim_quote`** verified locally against the source text (`rapidfuzz` / substring match `>= 0.92`).

#### Pipeline 4 — Bounded 3-Hop Cross-Document Verifier (`pipelines/cross_doc_qa.py`, `lm` / `aux_lm`)
Directly mirrors `run_email_qa` (`HOP_BUDGET = 3`, `_clean_support`) in `cs329z_hw1/pipelines/email_qa.py`:
- Red flags in M&A data rooms almost never live in a single paragraph — they arise from **two or three documents disagreeing or omitting each other**:
  - *CIM vs. QofE:* `$22.8M` vs. `$23.8M` Adjusted EBITDA (`$1.0M` gap).
  - *Permit Schedule vs. Lease Schedule vs. Org Chart:* Salt Lake City permit `UTH-0441` and lease at `2100 West North Temple` still in dormant subsidiary Pinnacle's name 2.5+ years post-acquisition.
  - *Phase II ESA vs. Insurance Summary:* Grand Junction contamination described as *"gradual release"* in 2019 ESA vs. PLL policy excluding *"gradual contamination at owned facilities"*.
  - *Executive Employment Agreements / Credit Agreement vs. Executed LOI:* `$3,775,000` CoC severance and `$263,000` (`1% × $26.3M`) term-loan prepayment premium omitted from LOI `Transaction Expenses` and `Net Debt` definitions.
  - *Benefits / Labor / Litigation Summaries vs. CIM:* November 4, 2024 NLRB petition (62 technicians), Jan–Jun 2023 safe-harbor 401(k) match suspension, unreserved `$450K vs. $1.1625M` CDPHE penalty, and `$4.8M` *Ramirez v. RES* personal injury suit omitted or downplayed in CIM.
  - *Funding Appendix vs. Merger Agreement Disclosure Schedule (Tier 2 example):* IIA Section 12.2 undertaking required, omitted from Schedule `4.5(a)`, and absent from VDR.
- For each `candidate_red_flag` or `cross_check_needed` item (plus a standard M&A Cross-Check Matrix covering Financial/QoE, Debt/LOI Definitions, Permits/Entities, Real Estate/Leases, Environmental/Insurance, Top Customers/Gov Contracts, Labor/Benefits/CoC, IP/Tech, and Litigation/Reserves), `cross_doc_qa` runs up to **3 targeted search/read hops** and returns a verified `FindingRecord`:
  - `status`: `confirmed_red_flag` | `cleared_non_issue` | `unsubstantiated`
  - `category`: mapped to standard diligence taxonomy (`Financial/Valuation`, `Environmental/Regulatory`, `Contractual/Commercial`, `Employment/Labor`, `Insurance`, `Litigation`, plus task-specific categories like `Corporate/Governance`, `Tax`, `IP/Technology`, `Data Privacy/Cybersecurity`, `Antitrust/Approvals`)
  - `severity`: `Critical` | `High` | `Medium` | `Low`
  - `financial_exposure`: quantified figure/range + valuation/FCF/net-debt impact
  - `support_docs`: deterministically filtered to retrieved `doc_id`s only
  - `verified_quotes`: `(doc_id, location, quote)` pairs checked by code
  - `deal_implications_and_next_steps`: concrete pre-signing deliverable, closing condition, price/net-debt adjustment, special indemnity, or escrow recommendation (explicitly tied to the Deal Baseline Card's holdback/survival terms).

#### Pipeline 5 — Deterministic Verifier & Deliverable Compiler (`pipelines/deliverable_compiler.py`, `$0` code + structured formatting)
Follows the `$0` Deterministic Citation Gate from `legal_search.md`:
1. **Pre-Render Verification Gate (`$0`):**
   - Rejects or re-verifies any finding whose cited `doc_id` does not exist in `documents/` or whose quote fails fuzzy source verification.
   - Deduplicates overlapping findings (linking related issues explicitly, e.g., cross-linking SLC Permit `UTH-0441` and SLC Lease under Pinnacle).
   - Verifies arithmetic sums in tables (e.g., individual add-backs sum to `$5.4M`; 5-executive CoC severance sums to `$3,775,000`; revolver `$12.4M` + term loan `$26.3M` = `$38.7M`).
2. **Format-Adaptive Writers (driven by `task.json["deliverables"]`):**
   - **When deliverables include `.docx` (`red-flag-memo.docx`):** Renders a formal legal diligence memorandum with:
     - Proper `TO / FROM / DATE / RE` header extracted from the Deal Baseline Card
     - **Executive Summary** highlighting the Top 5+ Critical/High findings and aggregate valuation/net-debt/indemnity impact against the LOI holdback & survival framework
     - **Categorized Red Flag Analysis** covering all required risk categories (`Financial/Valuation`, `Environmental/Regulatory`, `Contractual/Commercial`, `Employment/Labor`, `Insurance`, `Litigation`), each with Severity badge, Source Documents cross-referenced, Quantified Exposure, Analysis, and Recommended Next Steps / Closing Conditions
     - **Non-Issues / Cleared Diligence Items** explaining why reviewed distractors do not constitute material red flags
   - **When deliverables include `.xlsx` (`red-flag-tracker.xlsx`):** Deterministically compiles the **exact same** `FindingRecord` list into a formatted workbook containing the required columns (`Issue Number`, `Risk Category`, `Description`, `Severity`, `Estimated Financial Exposure`, `Source Document(s)`, `Recommended Action`, `Status`), guaranteeing 100% consistency between memo and tracker (`C-042`–`C-044`).
   - **When deliverables specify `.md` (`red-flags-report.md` on all 11 Tier 2 VDR tasks):** Renders a richly structured, exhaustively cited Markdown diligence report organized by VDR/risk domain with exact document paths, section/clause numbers, schedules cross-referenced, quantified exposures, and actionable SPA/closing remedies.

---

## 5. Part 2 — The Confirmatory Diligence Agent Harness (Built On Top of Part 1)

Once the Part 1 workflow pipeline runs end-to-end as a deterministic DAG, why do we also want **Part 2** (`MemorySession` + `ToolRegistry` from `cs329z_hw1/adapters.py`)?

Because in real data rooms—especially the 11 Tier 2 VDRs (`2,600–4,061` docs)—Part 1 surfaces subtle multi-document leads (e.g., an email chain referencing an unexecuted side letter, a subtle revenue-recognition cutoff discrepancy across monthly tabs, or an amendment buried in another folder) that benefit from **open-ended multi-step investigation and sandboxed Python calculation** before finalizing the Findings Register.

Following `cs329z_hw1` Part 2 strictly:

1. **Part 1 Pipelines Become the Agent's Tools (`agent/tools.py`):**
   - `list_vdr(folder?)` — browse VDR directory tree and manifest metadata.
   - `search_room(query, folder?, k=8)` — calls Pipeline 1B (`150`-token snippets).
   - `read_doc(doc_id, start_line=1)` — calls Pipeline 1B (`1,500`-token windows).
   - `search_emails(query, k=8)` & `read_email(email_id)` — searches/reads `.eml` files in the VDR.
   - `verify_discrepancy(question)` — invokes Pipeline 4 (`cross_doc_qa`, 3-hop sub-pipeline running on `aux_lm`).
   - `run_terminal(cmd)` — OS-jailed (`sandbox-exec`) read-only workspace access so the agent can run `python3 -c` over parsed `.xlsx`/CSV tables to verify customer concentration %, fleet age averages, debt prepayment schedules, or capex gaps with exact floating-point accuracy.
   - `upsert_finding(...)`, `record_cleared_item(...)`, `list_findings()` — reads/writes the persistent Findings Register in `config.memory_dir`.
2. **Resilient Loop & Guardrails (`adapters.py:MemorySession`):**
   - Same strict invariants as `cs329z_hw1`: JSON Schema validation in `ToolRegistry`, graceful recovery from up to 3 consecutive malformed/truncated replies, strict `max_turns` and `token_budget` enforcement, append-only `transcript`, and read-only `deny_rules` preventing any mutation of `documents/` or reading outside the workspace (blocking any accidental access to `task.json`).
3. **Multi-Head Recurrent Memory Compaction (`agent/compaction.py` from `planrecurrent.md`):**
   - Uses `clip_tool_result` + 3-tier `compact_messages` with **4 MHM-LRU heads** updated one head at a time via `aux_lm`:
     - *Head 0 (Pinned Deal Baseline):* Parties, LOI/SPA definitions, valuation multiple, holdback/survival terms.
     - *Heads 1–3 (LRU Rotating Investigation Heads):* Structurally shielded during compaction so early findings and open cross-check threads are never lost across 40+ tool calls.

---

## 6. Part 3 — Evaluation Harness & Cost Controls (Mirroring `cs329z_hw1/simulation/`)

We mirror `cs329z_hw1/simulation/` (`checks.py`, `judge.py`, `runner.py`, `record.py`) and `cs329z_hw1/llm.py`:

1. **Cached `LM` + Cost Ledger + Hard Dollar Cap (`llm.py`):**
   - Every solver call (`lm` and `aux_lm`) and every evaluation call (`LM("judge")`) caches deterministically in `.lm_cache/` and logs tokens + USD to `.lm_cache/ledger.jsonl`.
   - `DEALROOM_BUDGET_USD` stops any runaway run cleanly via `BudgetExceeded`.
   - Unchanged prompts replay from cache for **`$0.0000`**.
2. **Layer A — Deterministic Programmatic Checks (`eval/checks.py`, `$0`):**
   - Deliverable existence & non-empty checks for every entry in `task.json["deliverables"]`.
   - Structural checks: `.docx` memo header, Executive Summary (`>= 5` top findings), all required risk category headings, Cleared/Non-Issues section; `.xlsx` required 8-column header structure and row parity with memo red flags; `.md` section & citation structure.
   - Grounding check: 100% of cited document filenames in deliverables exist in `documents/`.
   - Transcript safety check: `task.json` was never accessed by any tool or terminal command.
3. **Layer B — Rubric Criterion Judge (`eval/judge.py`, `LM("judge")` at `temperature=0`):**
   - Evaluates each criterion `C-001`..`C-N` in `task.json["criteria"]` against the generated deliverable(s) named in `criterion["deliverables"]`.
   - For 50-criterion tasks (`review-data-room-red-flag-review`), evaluates criteria in small grouped batches (e.g., 5–10 related criteria per judge call with exact extracted deliverable text) or 1-by-1; for 500–1,114-criterion Tier 2 tasks, indexes the generated `red-flags-report.md` and batches criteria by topic/entity while supporting `DEALROOM_EVAL_SLICE=N` during iteration.
   - Outputs per-criterion `{id, title, verdict: "PASS" | "FAIL", evidence_quote, reason}` and aggregates:
     - **Overall Score:** `passed / total` (%)
     - **Issue Recall:** % of planted `ISSUE_*` / substantive criteria passed
     - **Distractor Precision:** % of `DISTRACTOR_*` criteria passed
     - **Structure & Quantification Accuracy:** % of formatting, exact-number, and cross-deliverable criteria passed
4. **`--rescore` Support:**
   - Just like `python -m cs329z_hw1.simulation --rescore runs/...`, saved deliverables in `runs/<run_id>/` can be re-judged or inspected without re-running the solver.

---

## 7. Phased Execution Roadmap (Strict Workflow-First Build Order)

Each milestone ends with a runnable command and a measurable pass gate, progressing from `$0` deterministic unit tests → Tier 1 (`13` docs, `50` criteria) → Tier 2 (`2,600–4,061` docs, `438–1,114` criteria).

### Phase 0 — Harness Skeleton & Zero-Leakage Evaluator
- **Build:** `types.py`, `llm.py`, `tokens.py`, `tokenizer.py`, `data.py` (with strict `task.json` solver/evaluator split), `eval/checks.py`, `eval/judge.py`, and `eval/runner.py`.
- **Verify:**
  1. Unit test proves `SolverTaskInput` strips `criteria` 100% of the time.
  2. Run `eval/runner.py` on empty/stub deliverables for `corporate-ma/review-data-room-red-flag-review` → confirms `0/50` baseline, working `.lm_cache/`, and accurate `ledger.jsonl` cost reporting.

### Phase 1 — Part 1 Pipelines on `corporate-ma/review-data-room-red-flag-review` (13 Docs, 50 Criteria)
Build and test each pipeline one by one via `adapters.py` and `show.py` **before** building the Part 2 agent:
1. **Step 1.1 (`data.py` + `bm25.py` + `room_index.py`):** Parse all `11 .docx` and `2 .xlsx` files with exact table/sheet row anchors. Verify with `$0` deterministic tests that queries for `UTH-0441`, `DE-EM-0005523`, `CDPHE-HW-2024-0093`, `Ramirez`, `3,775,000`, `263,000`, and `safe harbor` rank the exact right document #1.
2. **Step 1.2 (`anchor_digest.py`):** Test with `ScriptedLM` (`$0`), then run `show.py anchor_digest` on Ridgeline's `executed-loi.docx`, `confidential-information-memorandum.docx`, and `org-chart-equity-structure.docx` to confirm extraction of parties (`Thornfield & Associates` → `Sycamore Capital Partners`), `$22.8M` CIM EBITDA, `8.0x–9.0x` EV, `10%` holdback (`18-mo` / `6-yr` survival), and LOI `Net Debt` / `Transaction Expense` definitions.
3. **Step 1.3 (`doc_triage.py`):** Test with `ScriptedLM`, then run `show.py doc_triage` across all 13 Ridgeline documents. Gate: `100%` of outputs parse, `>= 95%` of quotes verify word-for-word against source text, and both candidate red flags and candidate distractors are captured.
4. **Step 1.4 (`cross_doc_qa.py`):** Test 3-hop budget and `_clean_support` invariant with `ScriptedLM`, then run cross-document verification linking conflicting pairs (CIM vs. QofE, Permit vs. Lease vs. Org Chart, ESA vs. Insurance, Debt/Severance vs. LOI, NLRB/CDPHE/401(k)/Asbestos/Capex/DOE).
5. **Step 1.5 (`deliverable_compiler.py`):** Build deterministic `.docx` and `.xlsx` writers + `$0` quote/citation/sum verifier.
- **Phase 1 Gate:** Run the **pure Part 1 Workflow Pipeline** (no Part 2 agent loop yet!) end-to-end on `corporate-ma/review-data-room-red-flag-review` and score against `eval/runner.py`. Target: **all `eval/checks.py` pass (`100%`) and `>= 45/50` (`90%+`) criteria pass** with `< $0.50` total model spend.

### Phase 2 — Part 2 Agentic Harness (`MemorySession` + Tools + Sandboxed Math + MHM-LRU)
- **Build:** `ToolRegistry`, `<TOOL_CALL>` protocol, `MemorySession`, `agent/tools.py` (wrapping Phase 1 pipelines), `agent/terminal.py` (`sandbox-exec` read-only workspace), `agent/compaction.py` (4-head MHM-LRU), and `agent/memory.py` (Findings Register).
- **Mode of Operation:** The agent does **not** start from a blank slate — it receives the Phase 1 Deal Baseline Card + Preliminary Findings Register and spends a bounded turn budget (`max_turns = 25`) running confirmatory drill-downs:
  - Using `run_terminal` (`python3`) to double-check spreadsheet math (e.g., fleet average age vs. useful life & normalized maintenance capex gap; top-10 customer revenue share `67%`; exact CoC severance & prepayment premium sums).
  - Running targeted `search_room` / `read_doc` calls to fill any missing statutory/contract citations or close open cross-reference threads before calling `deliverable_compiler`.
- **Phase 2 Gate:** All deterministic `test_agent_loop.py` tests pass (`$0`), and live score on `corporate-ma/review-data-room-red-flag-review` reaches **`>= 48/50` (`96%+`)** with `4/4` distractors cleanly handled.

### Phase 3 — Scaling to the 11 Full VDR Tasks (`diligence/*`, 2,600–4,061 Docs Each)
Extend without changing the core adapter architecture:
1. **Add `.eml`, `.pptx`, and `.txt` loaders + `.md` deliverable writer (`red-flags-report.md`).**
2. **Enable Gated Multi-Hop Funnel (`plan_after1deal.md` Gates `G0`–`G3`) inside `doc_triage.py`:**
   - **G0 (Budget & Candidate Gate, `$0`):** Build SQLite FTS5 / BM25 index + Disclosure Schedule / Anchor cross-matcher over all ~3,500 files; estimate token cost and assert within per-deal budget cap before making any LLM call.
   - **G1 (Sample Calibration Gate):** Run `doc_triage` (`aux_lm`) on a stratified 100-doc sample across all 11 VDR folders (`1.0 Corporate`..`11.0 Insurance`); verify `>= 98%` JSON parse rate and `>= 90%` verbatim quote verification before scanning remaining candidate passages.
   - **G2 (Dual-Anchor Verification Gate, `$0`):** Require verified quotes (or verified corpus-wide search absence, e.g., *"no executed Helios IIA undertaking found in VDR"*) before promoting to `cross_doc_qa`.
   - **G3 (Confirmatory Agent Escalation Gate):** Route only material, multi-document, or spreadsheet-heavy findings (`lm`) to the Part 2 `MemorySession` confirmatory agent.
3. **Evaluate Generalization Incrementally:**
   - Run 1 full Tier 2 deal (`diligence/cybersecurity-tuck-in`, 3,515 docs) with `DEALROOM_EVAL_SLICE=50` first, then full `635` criteria.
   - Validate on a second held-out industry VDR (`diligence/media-recap` or `diligence/aerospace-vertical-integration`) without task-specific prompt tuning, then batch-run the remaining deals with per-deal budget caps.

---

## 8. Summary Comparison: `assignment1-harness` vs. `dealroom_harness`

| `assignment1-harness` (`cs329z_hw1`) | `dealroom_harness` (This Plan) | Purpose |
|---|---|---|
| `llm.py` (`LM`, `ScriptedLM`, `.lm_cache`, `ledger.jsonl`, `BUDGET_USD`) | `llm.py` (direct port + model tiers: `aux_lm`, `lm`, `judge`) | `$0` deterministic replay, exact cost tracking, hard budget stop |
| `adapters.py` (`run_*` functions) | `adapters.py` (`run_*` functions) | Single testable boundary between pipelines/agent and test suite |
| `show.py` | `show.py` | Inspect one pipeline on real VDR docs with latency & USD printed |
| `data.py` (`load_emails`, `load_docs`) | `data.py` (`.docx`, `.xlsx`, `.eml`, `.pptx`, `.txt` + strict `criteria` stripper) | Unified lossless VDR ingestion with zero answer-key leakage |
| **Part 1:** `pipelines/bm25.py` + `agent/docs.py` | **Part 1:** `pipelines/bm25.py` + `pipelines/room_index.py` | Fast exact-ID/clause lexical search + bounded 150/1500-token windows |
| **Part 1:** `pipelines/daily_digest.py` | **Part 1:** `pipelines/anchor_digest.py` | Compresses governing docs & VDR folders into Deal Baseline Card |
| **Part 1:** `pipelines/priority.py` | **Part 1:** `pipelines/doc_triage.py` | Classifies docs/passages into red flags, cross-checks, distractors, or noise |
| **Part 1:** `pipelines/email_qa.py` (3-hop bounded) | **Part 1:** `pipelines/cross_doc_qa.py` (3-hop bounded) | Multi-hop cross-document discrepancy & omission verification |
| *(N/A — text answers)* | **Part 1:** `pipelines/deliverable_compiler.py` | `$0` quote/math verifier + deterministic `.docx`, `.xlsx`, `.md` generation |
| **Part 2:** `MemorySession` + `ToolRegistry` + `sandbox.py` + `compaction.py` (MHM-LRU) | **Part 2:** Confirmatory Diligence Agent wrapping Part 1 tools + `sandbox-exec` Python math + 4-head MHM-LRU | Resolves complex multi-doc threads & exact spreadsheet calculations within strict token/turn budgets |
| **Part 3:** `simulation/` (`checks.py`, `judge.py`, `runner.py`) | **Part 3:** `eval/` (`checks.py`, `judge.py`, `runner.py`) | `$0` structural/citation checks + cached rubric grading against `task.json["criteria"]` |
