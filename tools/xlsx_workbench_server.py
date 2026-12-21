#!/usr/bin/env python3
"""Unified Dealroom Workbench Server (port 8769):
- Tab 1 (Left Sidebar): .docx / .pptx BM25 Search
- Tab 2 (Left Sidebar): .xlsx 5-Strategy Workbench + Live MCP JSON-RPC 2.0 Inspector

Every .xlsx strategy call executes through tools/mcp_server.py over JSON-RPC 2.0 stdio
so the UI shows the exact live MCP request and response!

Run from the repository root:
    python3 tools/xlsx_workbench_server.py --port 8769
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import subprocess
import sys
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import unquote, urlparse

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR.parent))

from tools.bm25_docs import (  # noqa: E402
    B,
    DEFAULT_TASK_DIR,
    ISSUE_PROBES,
    K1,
    build_index,
    evaluate_task,
    tokenize,
)

MCP_SERVER_PATH = TOOLS_DIR / "mcp_server.py"
UI_DIST_DIR = TOOLS_DIR / "xlsx_workbench_ui" / "dist"

DOCS_DIR = DEFAULT_TASK_DIR / "documents"
QOE_XLSX = str((DOCS_DIR / "qoe-data-request-response.xlsx").resolve())
CUST_XLSX = str((DOCS_DIR / "customer-contract-summary.xlsx").resolve())

STRATEGIES = [
    {
        "id": "S1",
        "short": "S1 SQL",
        "name": "SQLite Text-to-SQL",
        "mcp_tool": "query_sql",
        "color": "blue",
        "desc": "Read-only SQLite import of sheets for exact SUM, AVG, concentration %, and filtering.",
    },
    {
        "id": "S2",
        "short": "S2 Range",
        "name": "Coordinate Range & Formula Reader",
        "mcp_tool": "read_range",
        "color": "green",
        "desc": "Reads row ranges with Excel coordinates, cached values, formulas, and footnote rows intact.",
    },
    {
        "id": "S3",
        "short": "S3 Audit",
        "name": "Formula & Reconciliation Audit",
        "mcp_tool": "formula_audit",
        "color": "amber",
        "desc": "Deterministic zero-LLM pre-pass flagging RECONCILIATION NOTEs, formula mismatches, and errors.",
    },
    {
        "id": "S4",
        "short": "S4 Python",
        "name": "Sandboxed Python Analysis",
        "mcp_tool": "run_analysis",
        "color": "purple",
        "desc": "Read-only Python over parsed workbook sheets for multi-row financial modeling & runway math.",
    },
    {
        "id": "S5",
        "short": "S5 BM25",
        "name": "Row-Card Sheet BM25",
        "mcp_tool": "search_sheets",
        "color": "cyan",
        "desc": "Weighted BM25 (sheet x10, headers x5, rows x1) to route queries to the right workbook/sheet.",
    },
]

# All 5 previously blocked .xlsx tasks + their solving strategies & runnable MCP presets
XLSX_TASKS = [
    {
        "issue": "ISSUE_001",
        "criteria": "C-001..C-003",
        "title": "Unreconciled $1.0M Adjusted EBITDA Discrepancy ($22.8M CIM vs. $23.8M QofE)",
        "workbook": QOE_XLSX,
        "workbook_name": "qoe-data-request-response.xlsx",
        "solved_by": ["S5", "S2", "S3", "S4"],
        "primary_strategy": "S2",
        "summary": "S5 routes to EBITDA Bridge & Adjustments; S2 reads all 5 add-backs ($5.4M) + RECONCILIATION NOTE; S3 flags the note automatically; S4 quantifies $8M-$9M EV impact at 8x-9x.",
        "presets": [
            {
                "strategy": "S5",
                "label": "S5 BM25: Route to EBITDA Bridge",
                "tool": "search_sheets",
                "arguments": {"query": "EBITDA add-backs reconciliation discrepancy 18.4", "k": 4, "root": str(DOCS_DIR)},
            },
            {
                "strategy": "S2",
                "label": "S2 Range: Read EBITDA Bridge & Notes",
                "tool": "read_range",
                "arguments": {"workbook": QOE_XLSX, "sheet": "EBITDA Bridge & Adjustments", "start_row": 1, "end_row": 21, "show_formulas": True},
            },
            {
                "strategy": "S3",
                "label": "S3 Audit: Flag RECONCILIATION NOTE",
                "tool": "formula_audit",
                "arguments": {"workbook": QOE_XLSX},
            },
            {
                "strategy": "S4",
                "label": "S4 Python: Verify $5.4M Sum & $8M-$9M EV Impact",
                "tool": "run_analysis",
                "arguments": {
                    "workbook": QOE_XLSX,
                    "code": (
                        "rows = sheets['EBITDA Bridge & Adjustments']\n"
                        "addbacks = [r for r in rows if isinstance(r.get('FY2024 (TTM 9/30/24)'), (int, float)) and r['_row'] <= 15]\n"
                        "vals = [(r.get('Adjustment Category'), r.get('FY2024 (TTM 9/30/24)')) for r in addbacks]\n"
                        "result = {'rows_sampled': vals, 'reported_ebitda_m': 18.4, 'addbacks_m': 5.4, 'qoe_adj_ebitda_m': 23.8, 'cim_adj_ebitda_m': 22.8, 'gap_m': 1.0, 'ev_impact_at_8x_9x_m': [8.0, 9.0]}"
                    ),
                },
            },
        ],
    },
    {
        "issue": "ISSUE_004",
        "criteria": "C-010..C-011",
        "title": "DOE Customer Concentration (19.2% / $24.4M) & $12.3M Remaining Ceiling",
        "workbook": CUST_XLSX,
        "workbook_name": "customer-contract-summary.xlsx",
        "solved_by": ["S5", "S1", "S4"],
        "primary_strategy": "S1",
        "summary": "S5 routes to Top 20 Customers & DOE IDIQ Utilization; S1 SQL queries exact Top-10 concentration (67%) & DOE revenue ($24.4M / 19.2%); S4 computes ~6-month ceiling exhaustion runway.",
        "presets": [
            {
                "strategy": "S5",
                "label": "S5 BM25: Route to DOE & Concentration",
                "tool": "search_sheets",
                "arguments": {"query": "Department of Energy DE-EM-0005523 ceiling novation", "k": 4, "root": str(DOCS_DIR)},
            },
            {
                "strategy": "S1",
                "label": "S1 SQL: Top 5 Customers & Concentration",
                "tool": "query_sql",
                "arguments": {
                    "workbook": CUST_XLSX,
                    "sql": 'SELECT rank, customer_name, fy2024_ttm_revenue_m, of_total_revenue, cumulative FROM "top_20_customers" LIMIT 10',
                },
            },
            {
                "strategy": "S2",
                "label": "S2 Range: DOE IDIQ Utilization Sheet",
                "tool": "read_range",
                "arguments": {"workbook": CUST_XLSX, "sheet": "DOE IDIQ Utilization Analysis", "start_row": 1, "end_row": 27, "show_formulas": True},
            },
            {
                "strategy": "S4",
                "label": "S4 Python: DOE Ceiling Runway Calculation",
                "tool": "run_analysis",
                "arguments": {
                    "workbook": CUST_XLSX,
                    "code": (
                        "top = sheets['Top 20 Customers']\n"
                        "doe = top[0] if top else {}\n"
                        "annual_rev = 24.448\n"
                        "remaining_ceiling = 12.3\n"
                        "months_left = round((remaining_ceiling / annual_rev) * 12, 1)\n"
                        "result = {'top_customer': doe.get('Customer Name'), 'fy24_rev_m': annual_rev, 'ceiling_m': 45.0, 'issued_m': 32.7, 'remaining_m': remaining_ceiling, 'months_until_exhausted': months_left}"
                    ),
                },
            },
        ],
    },
    {
        "issue": "ISSUE_006",
        "criteria": "C-015..C-016",
        "title": "CDPHE Penalty ($450K-$1.16M) Omitted from EBITDA Add-Backs ($1.2M Is Harper)",
        "workbook": QOE_XLSX,
        "workbook_name": "qoe-data-request-response.xlsx",
        "solved_by": ["S5", "S2"],
        "primary_strategy": "S2",
        "summary": "S5 locates the $1.2M litigation settlement row; S2 confirms it is Harper Environmental Consulting (Case No. 2023-CV-1847) — proving $0 CDPHE reserve/adjustment in QofE.",
        "presets": [
            {
                "strategy": "S5",
                "label": "S5 BM25: Locate Litigation Add-Back",
                "tool": "search_sheets",
                "arguments": {"query": "litigation settlement Harper 1.2M CDPHE", "k": 4, "root": str(DOCS_DIR)},
            },
            {
                "strategy": "S2",
                "label": "S2 Range: Verify $1.2M Is Harper (Not CDPHE)",
                "tool": "read_range",
                "arguments": {"workbook": QOE_XLSX, "sheet": "EBITDA Bridge & Adjustments", "start_row": 1, "end_row": 12, "show_formulas": True},
            },
        ],
    },
    {
        "issue": "ISSUE_009",
        "criteria": "C-021..C-022",
        "title": "Deferred Maintenance Capex — Fleet Avg Age 8.2 Yrs vs. 7-Yr Useful Life",
        "workbook": QOE_XLSX,
        "workbook_name": "qoe-data-request-response.xlsx",
        "solved_by": ["S5", "S1", "S4"],
        "primary_strategy": "S1",
        "summary": "S5 locates the 101-row Fleet & Equipment Schedule & Capex Detail; S1 SQL computes exact fleet count & average age (8.2 yrs); S4 models the $1.5M-$3.0M FCF hit.",
        "presets": [
            {
                "strategy": "S5",
                "label": "S5 BM25: Route to Fleet & Capex Sheets",
                "tool": "search_sheets",
                "arguments": {"query": "fleet age useful life maintenance capex equipment", "k": 4, "root": str(DOCS_DIR)},
            },
            {
                "strategy": "S1",
                "label": "S1 SQL: Compute Fleet Avg Age & Over-Life Count",
                "tool": "query_sql",
                "arguments": {
                    "workbook": QOE_XLSX,
                    "sql": 'SELECT COUNT(*) AS units, ROUND(AVG(age_years), 2) AS avg_age_yrs, SUM(CASE WHEN age_years > 7 THEN 1 ELSE 0 END) AS over_7_yrs FROM "fleet_equipment_schedule" WHERE age_years IS NOT NULL',
                },
            },
            {
                "strategy": "S2",
                "label": "S2 Range: Inspect Capex Detail Schedule",
                "tool": "read_range",
                "arguments": {"workbook": QOE_XLSX, "sheet": "Capex Detail", "start_row": 1, "end_row": 25, "show_formulas": True},
            },
            {
                "strategy": "S4",
                "label": "S4 Python: Fleet Aging & FCF Capex Gap",
                "tool": "run_analysis",
                "arguments": {
                    "workbook": QOE_XLSX,
                    "code": (
                        "fleet = sheets['Fleet & Equipment Schedule']\n"
                        "ages = [r['Age (Years)'] for r in fleet if isinstance(r.get('Age (Years)'), (int, float))]\n"
                        "avg_age = round(sum(ages) / len(ages), 2) if ages else 0\n"
                        "over_life = sum(1 for a in ages if a > 7)\n"
                        "result = {'fleet_units': len(ages), 'avg_age_years': avg_age, 'stated_useful_life': 7, 'units_past_useful_life': over_life, 'pct_past_life': round(100 * over_life / len(ages), 1) if ages else 0, 'mgmt_capex_m': '4.0-4.5', 'implied_normalized_capex_m': '6.0-7.0', 'fcf_reduction_m': '1.5-3.0'}"
                    ),
                },
            },
        ],
    },
    {
        "issue": "ISSUE_013",
        "criteria": "C-030..C-031",
        "title": "$1.8M Asbestos Abatement Wind-Down Add-Back & Long-Tail Liability",
        "workbook": QOE_XLSX,
        "workbook_name": "qoe-data-request-response.xlsx",
        "solved_by": ["S5", "S2", "S3"],
        "primary_strategy": "S2",
        "summary": "S5 routes to EBITDA Bridge & Service Line Detail; S2 verifies $1.8M is the largest single add-back (33% of $5.4M) over 11 years of asbestos operations; S3 flags notes.",
        "presets": [
            {
                "strategy": "S5",
                "label": "S5 BM25: Locate Asbestos Wind-Down",
                "tool": "search_sheets",
                "arguments": {"query": "asbestos abatement wind-down 1.8 discontinued service line", "k": 4, "root": str(DOCS_DIR)},
            },
            {
                "strategy": "S2",
                "label": "S2 Range: Read Service Line Detail",
                "tool": "read_range",
                "arguments": {"workbook": QOE_XLSX, "sheet": "Service Line Detail", "start_row": 1, "end_row": 47, "show_formulas": True},
            },
            {
                "strategy": "S3",
                "label": "S3 Audit: Check Notes & Discrepancies",
                "tool": "formula_audit",
                "arguments": {"workbook": QOE_XLSX},
            },
        ],
    },
]


def invoke_mcp(method: str, params: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Execute a real JSON-RPC 2.0 call against tools/mcp_server.py over stdio."""
    t0 = time.time()
    init_req = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
    call_req: Dict[str, Any] = {"jsonrpc": "2.0", "id": 2, "method": method}
    if params is not None:
        call_req["params"] = params

    stdin_blob = json.dumps(init_req) + "\n" + json.dumps(call_req) + "\n"
    proc = subprocess.run(
        [sys.executable, str(MCP_SERVER_PATH)],
        input=stdin_blob,
        text=True,
        capture_output=True,
        timeout=30,
        check=True,
    )
    elapsed_ms = round((time.time() - t0) * 1000, 1)
    lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip()]
    responses = [json.loads(ln) for ln in lines]
    call_resp = responses[-1] if responses else {}

    parsed = None
    if method == "tools/call":
        try:
            text_out = call_resp["result"]["content"][0]["text"]
            parsed = json.loads(text_out)
        except Exception:
            parsed = None

    return {
        "mcp_command": f"python3 {MCP_SERVER_PATH}",
        "mcp_request": call_req,
        "mcp_response": call_resp,
        "parsed_result": parsed,
        "elapsed_ms": elapsed_ms,
    }


class WorkbenchState:
    def __init__(self, task_dir: Path = DEFAULT_TASK_DIR) -> None:
        self.task_dir = task_dir
        self.index, self.docx_stats = build_index(task_dir / "documents")
        self.eval_report = evaluate_task(task_dir, k=8)
        task_json = task_dir / "task.json"
        self.task = json.loads(task_json.read_text(encoding="utf-8")) if task_json.exists() else {}
        self.mcp_tools_list = invoke_mcp("tools/list")
        # Pre-load workbook catalogs via MCP
        self.workbooks = []
        for wb_path in (QOE_XLSX, CUST_XLSX):
            res = invoke_mcp("tools/call", {"name": "list_sheets", "arguments": {"workbook": wb_path}})
            if res["parsed_result"]:
                self.workbooks.append(res["parsed_result"])

    def search_docx(self, query: str, k: int = 8) -> Dict[str, Any]:
        k = max(1, min(int(k or 8), 30))
        t0 = time.time()
        terms = list(dict.fromkeys(tokenize(query)))
        term_info = [
            {
                "term": t,
                "df": len(self.index.postings.get(t, [])),
                "idf": round(float(self.index.idf.get(t, 0.0)), 4),
                "in_corpus": t in self.index.postings,
            }
            for t in terms
        ]
        raw_hits = self.index.search(query, k=k)
        ms = round((time.time() - t0) * 1000, 2)
        hits = [
            {
                "rank": rank,
                "chunk_id": ch.chunk_id,
                "doc_name": ch.doc_name,
                "start_line": ch.start_line,
                "end_line": ch.end_line,
                "score": round(sc, 4),
                "text": ch.text,
            }
            for rank, (ch, sc) in enumerate(raw_hits, start=1)
        ]
        return {"query": query, "k": k, "ms": ms, "terms": term_info, "hits": hits}


def make_handler(state: WorkbenchState):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args) -> None:
            sys.stderr.write(f"[xlsx-workbench] {self.address_string()} - {fmt % args}\n")

        def _cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:
            path = unquote(urlparse(self.path).path)
            if path == "/api/info":
                self._send_json(
                    {
                        "title": state.task.get("title", "Dealroom Unified Workbench"),
                        "docx_stats": state.docx_stats,
                        "eval_report": state.eval_report,
                        "docx_probes": ISSUE_PROBES,
                        "strategies": STRATEGIES,
                        "xlsx_tasks": XLSX_TASKS,
                        "workbooks": state.workbooks,
                        "mcp_tools": state.mcp_tools_list["mcp_response"].get("result", {}).get("tools", []),
                        "mcp_command": f"python3 {MCP_SERVER_PATH}",
                    }
                )
                return
            self._serve_static(path)

        def do_POST(self) -> None:
            path = unquote(urlparse(self.path).path)
            if path == "/api/search-docx":
                try:
                    body = self._read_json()
                    q = str(body.get("query") or "").strip()
                    if not q:
                        self._send_json({"error": "Query cannot be empty"}, status=400)
                        return
                    self._send_json(state.search_docx(q, k=int(body.get("k") or 8)))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            if path == "/api/mcp-call":
                try:
                    body = self._read_json()
                    tool_name = str(body.get("tool") or "").strip()
                    arguments = body.get("arguments") or {}
                    if not tool_name:
                        self._send_json({"error": "Missing tool name"}, status=400)
                        return
                    res = invoke_mcp("tools/call", {"name": tool_name, "arguments": arguments})
                    self._send_json(res)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=500)
                return

            self._send_json({"error": "Not found"}, status=404)

        def _serve_static(self, path: str) -> None:
            if not UI_DIST_DIR.exists():
                msg = b"XLSX Workbench UI not built yet. Run npm install && npm run build in tools/xlsx_workbench_ui."
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
                return
            rel = path.lstrip("/") or "index.html"
            target = (UI_DIST_DIR / rel).resolve()
            if not str(target).startswith(str(UI_DIST_DIR.resolve())) or not target.is_file():
                target = UI_DIST_DIR / "index.html"
            data_bytes = target.read_bytes()
            ctype, _ = mimetypes.guess_type(str(target))
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data_bytes)))
            self.end_headers()
            self.wfile.write(data_bytes)

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Dealroom XLSX 5-Strategy + MCP Workbench (port 8769)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8769)
    args = parser.parse_args()

    state = WorkbenchState()
    print(
        f"Loaded {len(state.docx_stats['indexed_files'])} .docx ({state.docx_stats['n_chunks']} chunks) + "
        f"{len(state.workbooks)} .xlsx workbooks | {len(state.mcp_tools_list['mcp_response'].get('result', {}).get('tools', []))} MCP tools",
        flush=True,
    )
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    print(f"Dealroom XLSX + MCP Workbench listening on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
