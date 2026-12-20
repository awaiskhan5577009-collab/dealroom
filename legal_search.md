# Perplexity-Style Multi-Connector Legal Case Search & "Do / Don't" Playbook Plan

An architecture and implementation plan for indexing legal documents across multiple connectors without naively loading corpora into the LLM context window—designed specifically for **past-case lookup, negative-treatment detection, and grounded "What To Do / What Not To Do" synthesis**.

---

## 1. Core Design Principle

Naive long-context stuffing breaks down on legal corpora because:
1. Matters span thousands of PDFs, briefs, memos, emails, and court opinions across multiple systems.
2. **Ethical walls / ACLs** forbid exposing restricted client matters to unauthorized users.
3. **Legal outcomes sit far from fact patterns:** the governing holding, sanctions, or later reversal often lives pages away—or in a completely different citing opinion.
4. **Hallucinated citations are unacceptable:** every legal claim must trace deterministically to a verifiable `(doc_id, page, quote)` anchor.

The solution decouples **offline structured indexing** from **agentic on-demand retrieval**:

```text
Connectors (Google Drive, SharePoint, DMS, Email, CourtListener, Local PDFs)
   │
   ▼  Incremental sync (SHA-256 + etag + ACL metadata)
Canonical Ingestion & Immutable Store (crawl_dir pattern)
   │
   ├──► Layout-aware section chunks (Facts / Issue / Holding / Reasoning) + (page, bbox)
   ├──► Offline "Case Card" JSON extractor (holdings, what_to_do, what_not_to_do, status)
   └──► Citation Graph edges (cites | follows | distinguishes | criticizes | overrules)
   │
   ▼
Hybrid Index (Postgres: pgvector + BM25/FTS + JSONB Case Cards + Citation Graph + ACL filter)
   │
   ▼  Exposed via 4 narrow MCP / Function Tools
Agentic Retrieval Loop (Query Planner -> Hybrid Recall + RRF + 1-Hop Negative Treatment -> Rerank -> On-Demand Page Read)
   │
   ▼
Grounded Synthesis ("What To Do / What Not To Do") + Deterministic Citation Verifier
   │
   ▼
Split-Pane React UI (RHS cited Playbook  <──click citation──►  LHS PDF iframe zoomed & scrolled to exact page/box)
```

---

## 2. Layer 1 — Multi-Connector Sync & ACL-Aware Ingestion

### Connector Interface
Each connector implements a uniform incremental sync contract (never pulling raw files at query time):
* `list_changes(cursor) -> (changes[], next_cursor)`
* `fetch_document(external_id) -> (bytes, metadata, acl_principals)`

Target connectors:
* **Cloud / DMS:** Google Drive, SharePoint / OneDrive, iManage / NetDocuments.
* **Communications:** Gmail / Outlook / Slack matter channels (threaded, deduplicated).
* **Legal Research & Local:** CourtListener / PACER / Westlaw / Lexis exports, local `raw/` PDF directories.

### Deduplication, Provenance & Ethical Walls
* **Content addressing:** Compute `sha256` per file (exact whole-file dedup) + MinHash/shingling (near-duplicate drafts vs. filed versions) so draft memos are linked to their final filed version rather than silently colliding.
* **Mandatory ACL tagging:** Store `acl_allow: list[str]` (matter IDs, practice groups, user IDs) and `acl_deny: list[str]` (ethical-wall exclusions) on **every document, chunk, and case card**.
* **Structure-aware parsing:** Use deterministic PDF/DOCX extraction (PyMuPDF / Docling / compiled form specs) preserving:
  * Section hierarchy (`Facts`, `Procedural History`, `Issue`, `Holding`, `Analysis`, `Concurrence/Dissent`, `Disposition`).
  * Exact citation coordinates `(doc_id, page, bbox_px)` for click-to-highlight verification.

---

## 3. Layer 2 — Index-Time "Case Card" Extraction (The "Do / Don't" Engine)

Run a **one-time offline LLM extraction** per case opinion, settlement memo, or post-mortem to emit a compact canonical JSON card stored alongside the raw chunks:

```json
{
  "schema_version": 1,
  "doc_id": "sha256:9f84c1...",
  "case_id": "smith-v-acme-2024",
  "citation": "104 F.4th 512 (9th Cir. 2024)",
  "doc_type": "court_opinion | internal_memo | motion | post_mortem | order",
  "jurisdiction": "US-CA-9th",
  "court_level": "appellate",
  "decision_date": "2024-06-14",
  "practice_areas": ["employment", "trade_secrets"],
  "acl_allow": ["firm:all"],
  "acl_deny": [],
  "authority_status": "good_law | questioned | distinguished | overturned | superseded",
  "fact_triggers": [
    "departing executive",
    "customer solicitation",
    "non-solicit clause",
    "personal device sync"
  ],
  "holdings": [
    {
      "summary": "Customer lists compiled from public directories are not protectable trade secrets under CUTSA.",
      "page": 14,
      "quote": "Publicly ascertainable directories lack independent economic value..."
    }
  ],
  "what_to_do": [
    {
      "action": "Issue forensic preservation notice and image company devices within 24 hours of resignation.",
      "rationale": "Established spoliation inference that shifted fee award.",
      "page": 11,
      "quote": "Plaintiff's immediate preservation letter anchored the adverse inference..."
    }
  ],
  "what_not_to_do": [
    {
      "pitfall": "Do not assert overbroad trade-secret claims over publicly listed contacts without showing proprietary compilation effort.",
      "consequence": "Bad-faith fee shifting under Cal. Civ. Code § 3426.4.",
      "page": 18,
      "quote": "Pursuing objectively specious claims warrants attorney's fees..."
    }
  ],
  "cited_cases": [
    {
      "target_citation": "912 F.3d 1102",
      "target_case_id": "jones-v-beta-2019",
      "treatment": "distinguished | followed | criticized | overruled",
      "page": 16
    }
  ]
}
```

Every extracted `quote` and `page` is verified deterministically against the PDF text layer at index time before saving the Case Card.

---

## 4. Layer 3 — Storage & Hybrid Index Schema

A single **PostgreSQL** database (with `pgvector` + `pg_trgm` / full-text `tsvector` + JSONB) handles all four access patterns cleanly (or **SQLite FTS5 + LanceDB** for a zero-ops local prototype):

1. **`documents`**: `doc_id (PK)`, `connector_id`, `external_id`, `title`, `sha256`, `etag`, `acl_allow`, `acl_deny`, `source_uri`, `page_count`, `updated_at`.
2. **`chunks`**: `chunk_id (PK)`, `doc_id (FK)`, `page`, `section_type`, `bbox_json`, `text`, `tsv (tsvector / BM25)`, `embedding (vector)`, `acl_allow`, `acl_deny`.
3. **`case_cards`**: `case_id (PK)`, `doc_id (FK)`, `jurisdiction`, `court_level`, `decision_date`, `authority_status`, `card_json (JSONB)`, `card_embedding (vector)`.
4. **`citation_edges`**: `src_case_id`, `dst_case_id`, `treatment` (`follows | distinguishes | criticizes | overrules`), `page`, `snippet`.

---

## 5. Layer 4 — Multi-Stage Agentic Retrieval Funnel

Instead of loading whole documents, every user question passes through a **bounded 3-stage funnel** exposed as **MCP tools**:

### Stage A — Query Planner & Hard ACL Pre-Filter
* Extracts structured filters from the user's question: `jurisdiction`, `court_level`, `date_range`, `practice_area`, `doc_type`.
* Enforces `user_principals ∩ acl_allow ≠ ∅ AND user_principals ∩ acl_deny = ∅` **inside the database query** (never post-filtered by the LLM).
* Generates 2–4 focused sub-queries:
  1. *Governing rule & favorable precedent*
  2. *Adverse precedent, dismissals, sanctions, and pitfalls ("what NOT to do")*
  3. *Internal firm memos / playbooks on the same issue*

### Stage B — Hybrid Recall + RRF + 1-Hop Citation Graph Expansion
1. **Lexical BM25 / FTS search:** Exact match for statutes (`42 U.S.C. § 1983`), case names, docket numbers, and defined contract terms.
2. **Dense vector search:** Fact-pattern and conceptual similarity across both `chunks` and `case_cards`.
3. **Reciprocal Rank Fusion (RRF):** Combines lexical and semantic rankings:
   $$\text{RRF}(d) = \sum_{r \in \{\text{bm25}, \text{vec}, \text{card}\}} \frac{1}{k + \text{rank}_r(d)}, \quad k = 60$$
4. **1-Hop Citation Graph Check:** For the top candidate `case_id`s, query `citation_edges` for incoming `criticizes`, `distinguishes`, or `overrules` edges so superseded or risky precedent is surfaced automatically.

### Stage C — Cross-Encoder Rerank + On-Demand MCP Drill-Down
* Cross-encoder reranks top ~100 fused candidates → top 10–15 passages (~3k–6k tokens).
* The synthesizing LLM receives the reranked passages + top Case Cards + **4 narrow MCP tools** to drill down only if a holding or footnote is truncated:
  * `search_legal_index(query, jurisdiction?, doc_type?, limit?)`
  * `get_case_card(case_id)`
  * `read_page_range(doc_id, start_page, end_page)`
  * `check_negative_treatment(case_id)`

---

## 6. Layer 5 — Grounded "Do / Don't" Synthesis & Deterministic Citation Gate

### Structured Output Contract
Every synthesized answer is structured into four scannable sections, with **mandatory inline `[doc_id, p. N]` citations** on every bullet:
1. **Governing Law & Authority Hierarchy** (binding precedent in target jurisdiction first, persuasive authority clearly separated).
2. **What To Do (Winning Patterns)** — grounded in favorable holdings and firm playbooks.
3. **What NOT To Do (Pitfalls & Adverse Precedent)** — grounded in dismissals, fee-shifting/sanctions, waived arguments, and internal post-mortems.
4. **Authority Status & Open Risks** — flags any cited case with `questioned`, `distinguished`, or `overturned` treatment edges, or jurisdictional gaps.

### Post-Generation Deterministic Citation Verifier (`$0`, runs before rendering)
1. Parse every `[doc_id, p. N]` citation and quoted phrase from the model's output.
2. Verify `doc_id` was in the user's ACL-permitted retrieved set and `1 <= N <= page_count`.
3. Verify every verbatim quote appears on `(doc_id, p. N)` (exact or normalized fuzzy match ≥ `0.92`).
4. Verify no cited case has an unmentioned `overrules` edge in `citation_edges`.
5. Any unverified citation is stripped or flagged (`[UNVERIFIED — CHECK SOURCE]`) before display.

---

## 7. Split-Pane Review UI (Extending Your Existing Inspector Pattern)

Reuse the split-pane React + `<iframe>` architecture from `boflading_llinter_compiler/ui`:
* **Top Bar:** Matter/Jurisdiction filter, connector coverage badge (e.g., `Drive · DMS · CourtListener`), and Citation Verification pill (`12/12 citations verified`).
* **RHS (Playbook & Evidence Panel):**
  * Structured **What To Do / What Not To Do** tabs + **Authority Graph** warning badges.
  * Every `[case, p. 14]` pill is clickable (with Prev/Next Citation stepping).
* **LHS (`<iframe>` Source Viewer):**
  * Clicking any citation on the RHS loads the exact source PDF in the scrollable, zoomable `<iframe>`, highlights the exact cited `(page, bbox)` paragraph, and smoothly scrolls it into view for instant lawyer verification.

---

## 8. Evaluation Harness (Before Production Rollout)

Measure quality across a curated benchmark of 30–50 realistic legal lookup questions:
1. **ACL Isolation Test (100% hard gate):** Zero cross-matter leakage across simulated ethical-wall users.
2. **Recall@10 (Hybrid vs. Vector-only):** Verify BM25 + Vector + RRF catches exact statute/case-name lookups.
3. **Negative-Treatment Recall:** Inject overturned/distinguished cases into the test corpus and assert the system warns against them 100% of the time.
4. **Citation Precision & Grounding Rate:** % of `[doc_id, p. N]` citations and quotes passing deterministic verification (target: `100%`).
5. **Context Efficiency:** Median prompt tokens per query (< `12k` tokens even over 10,000+ indexed PDFs).

---

## 9. Phased Implementation Roadmap

1. **Phase 1 — Local Multi-Folder Prototype (1–2 days):**
   * Reuse `crawl_dir` SHA-256 ingestion + PyMuPDF page/bbox extraction over 2–3 local connector folders (e.g., `opinions/`, `memos/`, `post_mortems/`).
   * Index into **SQLite FTS5 + vector embeddings + `case_cards` + `citation_edges`** with ACL tags.
   * Build the 4 MCP tools + deterministic citation verifier.
2. **Phase 2 — Live Connectors & Postgres Migration (3–5 days):**
   * Add incremental Google Drive / SharePoint / CourtListener sync workers with `etag` + ACL sync.
   * Migrate store to Postgres (`pgvector` + `tsvector` + JSONB) and add a cross-encoder reranker.
3. **Phase 3 — Split-Pane Citation UI & Eval Harness (2–3 days):**
   * Wire the React split-pane UI (RHS *Do/Don't* Playbook ↔ LHS zoomable PDF `<iframe>` with exact paragraph highlighting).
   * Run automated ACL-isolation, negative-treatment, and citation-grounding evals in CI.
