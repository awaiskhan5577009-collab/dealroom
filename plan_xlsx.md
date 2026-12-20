# Dealroom `.xlsx` Processing Plan — 5 Strategies & MCP Architecture

**Workspace:** `/Users/dc/dealroom`  
**Target Data Room:** `dealroom_data/harvey-labs/tasks/corporate-ma/review-data-room-red-flag-review/`  
**Spreadsheets:** `qoe-data-request-response.xlsx` (8 sheets) · `customer-contract-summary.xlsx` (4 sheets)

---

## Why Naive Text Chunking Fails on `.xlsx`

Splitting spreadsheets every $N$ tokens severs rows from column headers, breaks row/column alignment, drops cell formulas (`<f>`) and footnote rows (`RECONCILIATION NOTE`), and prevents reliable arithmetic (summing add-backs, computing customer concentration `%`, or averaging 100+ fleet asset ages).

Combining `.docx`/`.pptx` BM25 (9/14 issues) with the **5 `.xlsx` strategies below** brings `task.json` coverage to **14/14 (100%)**.

---

## The 5 `.xlsx` Strategies

| ID | Strategy | MCP Tool (`tools/mcp_server.py`) | Best For | Where It Breaks |
|---|---|---|---|---|
| **S1** | **Typed SQLite / DuckDB Import + Text-to-SQL** | `query_sql` | Clean relational sheets (`Top 20 Customers`, `Fleet & Equipment Schedule`, ledgers, rent rolls). Exact `SUM`, `AVG`, `GROUP BY`, top-N concentration, `JOIN`s (`PRAGMA query_only = ON`). | Multi-section financial models (`Historical P&L`, `EBITDA Bridge`) with stacked blocks, subtotals, and footnote rows. |
| **S2** | **Sheet Catalog + Coordinate Range & Formula Reader** | `list_sheets`, `read_range` | P&Ls, EBITDA bridges, QoE schedules, cap tables. Preserves exact Excel coordinates (`A1`, `E6`), both cached values (`<v>`) and raw formulas (`<f>`), and footnote rows. | Large 5,000-row ledgers where scanning ranges wastes context tokens (use S1 SQL instead). |
| **S3** | **Deterministic Formula & Reconciliation Audit (Zero-LLM Pre-Pass)** | `formula_audit` | Catching arithmetic mismatches (`SUM()` vs. cached value), Excel errors (`#REF!`, `#DIV/0!`), `RECONCILIATION NOTE` / caveat callouts, and cross-sheet formula links before the LLM runs. | Narrative interpretation or cross-document comparisons (e.g., comparing QofE against CIM prose). |
| **S4** | **Sandboxed Read-Only Python Analysis** | `run_analysis` | Semi-structured financial schedules needing ad-hoc multi-row math (e.g., fleet aging vs. 7-year useful life, DOE ceiling runway in months, EV impact at `8x–9x` EBITDA). | Overkill for simple lookups (prefer S1 SQL or S2 Range when straightforward). |
| **S5** | **Row-Card Sheet BM25 (Discovery & Routing Only)** | `search_sheets` | Routing across many workbooks/sheets (`sheet name ×10`, `headers ×5`, `"Header: Value"` rows `×1`) to locate *which* workbook and sheet mention `asbestos`, `Harper`, or `DE-EM-0005523`. | Never use BM25 alone for math or aggregations—always hand off to S1–S4. |

---

## Mapping Strategies to the 5 `.xlsx` Issues in `task.json`

| Issue | Criteria | Workbook | Solving Strategies | Key Finding Unlocked |
|---|---|---|---|---|
| **ISSUE_001** | `C-001`–`C-003` | `qoe-data-request-response.xlsx` | **`S5`** · **`S2`** · **`S3`** · **`S4`** | `$18.4M` Reported EBITDA + `$5.4M` add-backs = `$23.8M` vs. `$22.8M` CIM (`$1.0M` unreconciled gap; `RECONCILIATION NOTE` flagged by S3; `$8M–$9M` EV impact at `8x–9x`). |
| **ISSUE_004** | `C-010`–`C-011` | `customer-contract-summary.xlsx` | **`S5`** · **`S1`** · **`S2`** · **`S4`** | Top-10 concentration = `67%`; DOE (`DE-EM-0005523`) = `$24.4M` (`19.2%`), `$45M` ceiling with only `$12.3M` remaining (~`6.0 months` runway) + novation flag. |
| **ISSUE_006** | `C-015`–`C-016` | `qoe-data-request-response.xlsx` | **`S5`** · **`S2`** | Confirms the `$1.2M` litigation settlement add-back is *Harper Environmental Consulting* (`2023-CV-1847`), proving `$0` reserve/adjustment for the CDPHE enforcement action. |
| **ISSUE_009** | `C-021`–`C-022` | `qoe-data-request-response.xlsx` | **`S5`** · **`S1`** · **`S2`** · **`S4`** | `Fleet & Equipment Schedule` (100+ rows) shows average fleet age `8.2 yrs` vs. `7-yr` useful life → deferred maintenance capex (`$1.5M–$3.0M` FCF overstatement). |
| **ISSUE_013** | `C-030`–`C-031` | `qoe-data-request-response.xlsx` | **`S5`** · **`S2`** · **`S3`** | `$1.8M` asbestos abatement wind-down is the largest single add-back (`33%` of `$5.4M`) after 11 years (`2012–2023`) of operations → long-tail liability risk. |

---

## Implementation & Tooling

- **Core Python tools (stdlib only):** `tools/xlsx_tools.py`
- **Per-tool JSON Schemas:** `tools/schemas/{search_sheets,list_sheets,query_sql,read_range,formula_audit,run_analysis}.json`
- **Stdio MCP Server:** `tools/mcp_server.py` (JSON-RPC 2.0 `initialize`, `tools/list`, `tools/call`)
- **Interactive React Workbench (`.docx` BM25 + 5 `.xlsx` Strategies + Live MCP Inspector):**
  ```bash
  python3 /Users/dc/dealroom/tools/xlsx_workbench_server.py --port 8769
  ```
  Open **http://127.0.0.1:8769**.

### MCP Client Configuration

```json
{
  "mcpServers": {
    "dealroom-xlsx": {
      "command": "python3",
      "args": ["/Users/dc/dealroom/tools/mcp_server.py"]
    }
  }
}
```
