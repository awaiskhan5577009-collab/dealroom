#!/usr/bin/env python3
"""Four structured .xlsx tools for M&A deal-room agents (Python stdlib only).

Tools:
  1. search_sheets(query, k=8, root=None)
  2. list_sheets(workbook)
  3. query_sql(workbook, sql)
  4. read_range(workbook, sheet, start_row=1, end_row=50, show_formulas=True)

CLI usage:
  python3 tools/xlsx_tools.py list_sheets '{"workbook": ".../qoe-data-request-response.xlsx"}'
"""

from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
CELL_RE = re.compile(r"\$?([A-Z]{1,3})\$?(\d+)$")
TYPE_HINT_RE = re.compile(
    r"\s*\((?:text|number|date|date/text|boolean|currency|percent|integer|ID|id)[^)]*\)\s*$",
    re.I,
)
SHEET_REF_RE = re.compile(r"(?:'([^']+)'|([A-Za-z_][\w.]*))!")
TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")

DEFAULT_ROOT = Path(__file__).resolve().parent.parent / "dealroom_data" / "harvey-labs" / "tasks"


def _col_num(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _col_name(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _parse_number(v: str) -> Any:
    f = float(v)
    return int(f) if f.is_integer() and abs(f) < 1e15 else f


def _sanitize_ident(name: str, fallback: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name.strip()).strip("_").lower()
    if not cleaned:
        cleaned = fallback
    if cleaned[0].isdigit():
        cleaned = f"t_{cleaned}"
    return cleaned


def _tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


class ParsedSheet:
    def __init__(self, name: str) -> None:
        self.name = name
        self.cells: Dict[Tuple[int, int], Any] = {}
        self.formulas: Dict[Tuple[int, int], str] = {}
        self.maxr = 0
        self.maxc = 0

    def get(self, r: int, c: int) -> Any:
        return self.cells.get((r, c))

    def detect_header_row(self) -> int:
        for r in range(1, min(self.maxr, 12) + 1):
            vals = [self.get(r, c) for c in range(1, self.maxc + 1) if self.get(r, c) is not None]
            if len(vals) < 2:
                continue
            text_vals = [v for v in vals if isinstance(v, str) and v.strip()]
            if len(text_vals) >= 2 and len(text_vals) >= 0.6 * len(vals):
                return r
        return 1

    def headers(self, hr: Optional[int] = None) -> Dict[int, str]:
        row = hr if hr is not None else self.detect_header_row()
        out: Dict[int, str] = {}
        for c in range(1, self.maxc + 1):
            val = self.get(row, c)
            if val is not None and str(val).strip():
                out[c] = TYPE_HINT_RE.sub("", str(val)).strip()
        return out

    def linked_sheets(self, all_names: List[str]) -> List[str]:
        by_low = {n.lower(): n for n in all_names}
        found: List[str] = []
        texts = list(self.formulas.values()) + [
            str(v) for v in self.cells.values() if isinstance(v, str) and "!" in v
        ]
        for txt in texts:
            for m in SHEET_REF_RE.finditer(txt):
                ref = (m.group(1) or m.group(2) or "").strip()
                target = by_low.get(ref.lower())
                if target and target != self.name and target not in found:
                    found.append(target)
        return found


def parse_workbook(path: str | Path) -> List[ParsedSheet]:
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Workbook not found: {p}")
    with zipfile.ZipFile(p) as z:
        names = set(z.namelist())
        shared: List[str] = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
                shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
        rels = {
            r.get("Id"): r.get("Target")
            for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        }
        sheets: List[ParsedSheet] = []
        for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
            rid = sh.get(RNS + "id")
            target = rels.get(rid or "", "")
            if not target:
                continue
            xml_path = target.lstrip("/") if target.startswith("/") else "xl/" + target
            if xml_path not in names:
                continue
            sheet = ParsedSheet(sh.get("name") or f"Sheet{len(sheets) + 1}")
            for c in ET.fromstring(z.read(xml_path)).iter(NS + "c"):
                m = CELL_RE.match(c.get("r") or "")
                if not m:
                    continue
                col, row = _col_num(m.group(1)), int(m.group(2))
                t = c.get("t")
                v = c.findtext(NS + "v")
                f = c.find(NS + "f")
                val: Any
                if t == "s" and v is not None:
                    val = shared[int(v)]
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(NS + "t"))
                elif t == "b":
                    val = v == "1"
                elif t in ("str", "e"):
                    val = v or ""
                elif v is None:
                    val = None
                else:
                    try:
                        val = _parse_number(v)
                    except ValueError:
                        val = v
                if f is not None and f.text:
                    sheet.formulas[(row, col)] = "=" + f.text
                if val is None or val == "":
                    if (row, col) in sheet.formulas:
                        sheet.maxr = max(sheet.maxr, row)
                        sheet.maxc = max(sheet.maxc, col)
                    continue
                sheet.cells[(row, col)] = val
                sheet.maxr = max(sheet.maxr, row)
                sheet.maxc = max(sheet.maxc, col)
            sheets.append(sheet)
    return sheets


# ---------- Tool 1: list_sheets ----------

def list_sheets(workbook: str) -> Dict[str, Any]:
    """Return sheet metadata: names, dimensions, header row, column headers, SQL table name, and formula links."""
    sheets = parse_workbook(workbook)
    all_names = [s.name for s in sheets]
    used_sql_names: set[str] = set()
    items = []
    for idx, s in enumerate(sheets, start=1):
        hr = s.detect_header_row()
        hdrs = s.headers(hr)
        base_sql = _sanitize_ident(s.name, f"sheet_{idx}")
        sql_name = base_sql
        suffix = 2
        while sql_name in used_sql_names:
            sql_name = f"{base_sql}_{suffix}"
            suffix += 1
        used_sql_names.add(sql_name)
        items.append(
            {
                "name": s.name,
                "sql_table": sql_name,
                "rows": s.maxr,
                "cols": s.maxc,
                "header_row": hr,
                "headers": [hdrs[c] for c in sorted(hdrs)],
                "formula_count": len(s.formulas),
                "linked_sheets": s.linked_sheets(all_names),
            }
        )
    return {"workbook": str(Path(workbook).expanduser().resolve()), "sheets": items}


# ---------- Tool 2: read_range ----------

def read_range(
    workbook: str,
    sheet: str,
    start_row: int = 1,
    end_row: int = 50,
    show_formulas: bool = True,
) -> Dict[str, Any]:
    """Read a row range of a sheet with cell coordinates, cached values, and optional raw formulas."""
    sheets = parse_workbook(workbook)
    target = next((s for s in sheets if s.name.lower() == sheet.lower()), None)
    if target is None:
        raise ValueError(f"Sheet {sheet!r} not found. Available: {[s.name for s in sheets]}")

    r1 = max(1, int(start_row))
    r2 = min(max(r1, int(end_row)), max(target.maxr, r1))
    if r2 - r1 > 200:
        r2 = r1 + 200  # guard context size

    rows_out = []
    for r in range(r1, r2 + 1):
        cells_out = {}
        for c in range(1, target.maxc + 1):
            val = target.get(r, c)
            formula = target.formulas.get((r, c))
            if val is None and formula is None:
                continue
            coord = f"{_col_name(c)}{r}"
            if show_formulas and formula:
                cells_out[coord] = {"value": val, "formula": formula}
            else:
                cells_out[coord] = val
        if cells_out:
            rows_out.append({"row": r, "cells": cells_out})

    return {
        "workbook": str(Path(workbook).expanduser().resolve()),
        "sheet": target.name,
        "total_rows": target.maxr,
        "total_cols": target.maxc,
        "range": [r1, r2],
        "rows": rows_out,
    }


# ---------- Tool 3: query_sql ----------

def query_sql(workbook: str, sql: str, max_rows: int = 200) -> Dict[str, Any]:
    """Load workbook sheets into an in-memory read-only SQLite DB and run a SELECT/WITH query."""
    cleaned_sql = sql.strip().lstrip(";")
    first_word = cleaned_sql.split(None, 1)[0].upper() if cleaned_sql else ""
    if first_word not in ("SELECT", "WITH", "PRAGMA", "EXPLAIN"):
        raise ValueError("Only read-only SELECT / WITH queries are permitted.")

    sheets = parse_workbook(workbook)
    conn = sqlite3.connect(":memory:")
    table_schemas: Dict[str, List[str]] = {}
    used_tables: set[str] = set()

    for idx, s in enumerate(sheets, start=1):
        base = _sanitize_ident(s.name, f"sheet_{idx}")
        tname = base
        n = 2
        while tname in used_tables:
            tname = f"{base}_{n}"
            n += 1
        used_tables.add(tname)

        hr = s.detect_header_row()
        hdrs = s.headers(hr)
        cols: List[Tuple[int, str]] = []
        used_cols: set[str] = set()
        for c in range(1, s.maxc + 1):
            raw_h = hdrs.get(c, f"col_{_col_name(c).lower()}")
            cname = _sanitize_ident(raw_h, f"col_{c}")
            cn = 2
            orig = cname
            while cname in used_cols:
                cname = f"{orig}_{cn}"
                cn += 1
            used_cols.add(cname)
            cols.append((c, cname))

        if not cols:
            continue
        col_defs = ", ".join(f'"{cname}"' for _, cname in cols)
        conn.execute(f'CREATE TABLE "{tname}" (_row INTEGER, {col_defs})')
        placeholders = ", ".join(["?"] * (len(cols) + 1))
        insert_sql = f'INSERT INTO "{tname}" VALUES ({placeholders})'
        batch = []
        for r in range(hr + 1, s.maxr + 1):
            vals = [s.get(r, c) for c, _ in cols]
            if not any(v is not None and v != "" for v in vals):
                continue
            norm = [int(v) if isinstance(v, bool) else v for v in vals]
            batch.append([r] + norm)
        if batch:
            conn.executemany(insert_sql, batch)
        table_schemas[tname] = ["_row"] + [cname for _, cname in cols]
        # Register a VIEW alias under the exact raw Excel sheet name so queries like
        # `SELECT * FROM [EBITDA Bridge & Adjustments]` work alongside snake_case names.
        raw_alias = s.name.replace('"', '""')
        if raw_alias and s.name != tname and s.name not in used_tables:
            try:
                conn.execute(f'CREATE VIEW "{raw_alias}" AS SELECT * FROM "{tname}"')
                used_tables.add(s.name)
            except sqlite3.OperationalError:
                pass

    conn.execute("PRAGMA query_only = ON")
    try:
        cur = conn.execute(cleaned_sql)
        col_names = [d[0] for d in (cur.description or [])]
        fetched = cur.fetchmany(max(1, min(int(max_rows), 1000)))
    except sqlite3.OperationalError as exc:
        conn.close()
        raise sqlite3.OperationalError(
            f"{exc}. Available tables & columns: {json.dumps(table_schemas, ensure_ascii=False)}"
        ) from exc
    conn.close()

    return {
        "workbook": str(Path(workbook).expanduser().resolve()),
        "tables": table_schemas,
        "columns": col_names,
        "row_count": len(fetched),
        "rows": [dict(zip(col_names, row)) for row in fetched],
    }


# ---------- Tool 4: search_sheets ----------

def search_sheets(
    query: str,
    k: int = 8,
    root: Optional[str] = None,
) -> Dict[str, Any]:
    """BM25 search across all .xlsx files under `root`, weighted by sheet name (x10), headers (x5), and rows (x1)."""
    q_terms = list(dict.fromkeys(_tokenize(query)))
    if not q_terms:
        return {"query": query, "terms": [], "hits": []}

    search_root = Path(root).expanduser().resolve() if root else DEFAULT_ROOT
    if search_root.is_file() and search_root.suffix.lower() == ".xlsx":
        xlsx_files = [search_root]
    elif search_root.is_dir():
        xlsx_files = sorted(
            p for p in search_root.rglob("*.xlsx") if not p.name.startswith(("~$", "."))
        )
    else:
        raise FileNotFoundError(f"Search root not found: {search_root}")

    # Build per-sheet weighted token counts
    docs: List[Dict[str, Any]] = []
    postings: Dict[str, List[Tuple[int, float]]] = defaultdict(list)
    doc_lens: List[float] = []

    for wf in xlsx_files:
        try:
            sheets = parse_workbook(wf)
        except Exception:
            continue
        for s in sheets:
            hr = s.detect_header_row()
            hdrs = s.headers(hr)
            tf: Dict[str, float] = defaultdict(float)

            for tok in _tokenize(s.name):
                tf[tok] += 10.0
            for h in hdrs.values():
                for tok in _tokenize(h):
                    tf[tok] += 5.0

            row_texts: List[Tuple[int, str]] = []
            for r in range(1, s.maxr + 1):
                parts = []
                for c in range(1, s.maxc + 1):
                    v = s.get(r, c)
                    if v is None or v == "":
                        continue
                    h = hdrs.get(c)
                    parts.append(f"{h}: {v}" if h and r != hr else str(v))
                if parts:
                    line = " | ".join(parts)
                    row_texts.append((r, line))
                    for tok in _tokenize(line):
                        tf[tok] += 1.0

            doc_id = len(docs)
            dl = sum(tf.values())
            doc_lens.append(dl)
            for term, weight in tf.items():
                postings[term].append((doc_id, weight))
            docs.append(
                {
                    "workbook": str(wf),
                    "workbook_name": wf.name,
                    "sheet": s.name,
                    "rows": s.maxr,
                    "cols": s.maxc,
                    "headers": [hdrs[c] for c in sorted(hdrs)],
                    "row_texts": row_texts,
                }
            )

    n_docs = len(docs)
    if n_docs == 0:
        return {"query": query, "terms": q_terms, "hits": []}

    avgdl = sum(doc_lens) / n_docs if n_docs else 1.0
    k1, b = 1.5, 0.75
    scores: Dict[int, float] = defaultdict(float)
    q_set = set(q_terms)

    for term in q_terms:
        plist = postings.get(term)
        if not plist:
            continue
        df = len(plist)
        idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
        for doc_id, w_tf in plist:
            denom = w_tf + k1 * (1.0 - b + b * (doc_lens[doc_id] / avgdl))
            scores[doc_id] += idf * (w_tf * (k1 + 1.0)) / denom

    ranked = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[: max(1, int(k))]
    hits = []
    for doc_id, score in ranked:
        d = docs[doc_id]
        # Pick top 5 matching rows inside this sheet
        scored_rows = []
        for r_num, line in d["row_texts"]:
            overlap = len(q_set & set(_tokenize(line)))
            if overlap > 0:
                scored_rows.append((overlap, r_num, line))
        scored_rows.sort(key=lambda x: (-x[0], x[1]))
        hits.append(
            {
                "workbook": d["workbook"],
                "workbook_name": d["workbook_name"],
                "sheet": d["sheet"],
                "score": round(score, 4),
                "rows": d["rows"],
                "cols": d["cols"],
                "headers": d["headers"],
                "matching_rows": [
                    {"row": r_num, "text": line[:300]} for _, r_num, line in scored_rows[:5]
                ],
            }
        )

    return {
        "query": query,
        "terms": q_terms,
        "searched_sheets": n_docs,
        "hits": hits,
    }


# ---------- Tool 5 (Strategy 3): formula_audit ----------

NOTE_RE = re.compile(r"\b(reconciliation\s+note|note:|discrepancy|unreconciled|warning|caveat|excluded|exception)\b", re.I)
SUM_RANGE_RE = re.compile(r"^=\s*SUM\(\s*([A-Z]{1,3})(\d+)\s*:\s*([A-Z]{1,3})(\d+)\s*\)$", re.I)


def formula_audit(workbook: str) -> Dict[str, Any]:
    """Deterministic zero-LLM formula & reconciliation pre-pass over every sheet.
    Checks SUM() formulas vs cached values, flags #REF!/#VALUE!/#DIV/0! errors,
    extracts footnote/reconciliation notes, and maps cross-sheet links."""
    sheets = parse_workbook(workbook)
    all_names = [s.name for s in sheets]
    sheet_audits = []
    total_formulas = 0
    total_mismatches = 0
    total_notes = 0

    for s in sheets:
        formulas_checked = 0
        mismatches = []
        excel_errors = []
        notes = []

        for (r, c), val in sorted(s.cells.items()):
            coord = f"{_col_name(c)}{r}"
            if isinstance(val, str):
                if val.strip() in ("#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#N/A", "#NUM!"):
                    excel_errors.append({"cell": coord, "error": val.strip()})
                if NOTE_RE.search(val):
                    notes.append({"row": r, "cell": coord, "text": val.strip()[:400]})

        for (r, c), formula in sorted(s.formulas.items()):
            total_formulas += 1
            coord = f"{_col_name(c)}{r}"
            cached = s.get(r, c)
            m = SUM_RANGE_RE.match(formula.strip())
            if m:
                formulas_checked += 1
                c1, r1, c2, r2 = _col_num(m.group(1)), int(m.group(2)), _col_num(m.group(3)), int(m.group(4))
                computed = 0.0
                for rr in range(min(r1, r2), max(r1, r2) + 1):
                    for cc in range(min(c1, c2), max(c1, c2) + 1):
                        v = s.get(rr, cc)
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            computed += float(v)
                if isinstance(cached, (int, float)) and abs(float(cached) - computed) > 0.01:
                    total_mismatches += 1
                    mismatches.append(
                        {
                            "cell": coord,
                            "formula": formula,
                            "cached": cached,
                            "computed": round(computed, 4),
                            "diff": round(float(cached) - computed, 4),
                        }
                    )

        total_notes += len(notes)
        sheet_audits.append(
            {
                "sheet": s.name,
                "rows": s.maxr,
                "cols": s.maxc,
                "formula_count": len(s.formulas),
                "sum_formulas_verified": formulas_checked,
                "mismatches": mismatches,
                "excel_errors": excel_errors,
                "notes_and_flags": notes,
                "linked_sheets": s.linked_sheets(all_names),
            }
        )

    return {
        "workbook": str(Path(workbook).expanduser().resolve()),
        "total_sheets": len(sheets),
        "total_formulas": total_formulas,
        "total_mismatches": total_mismatches,
        "total_notes_flagged": total_notes,
        "sheets": sheet_audits,
    }


# ---------- Tool 6 (Strategy 4): run_analysis (sandboxed read-only Python) ----------

_SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "isinstance": isinstance,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
}


def run_analysis(workbook: str, code: str) -> Dict[str, Any]:
    """Execute a short read-only Python analysis snippet against parsed workbook sheets.
    Exposes `sheets` (dict of sheet_name -> list of row dicts keyed by column header)
    and `raw_rows` (dict of sheet_name -> list of [cell, ...]). Set `result = ...`."""
    if any(bad in code for bad in ("__import__", "open(", "exec(", "eval(", "os.", "sys.", "subprocess")):
        raise ValueError("Disallowed construct in read-only analysis code.")

    parsed = parse_workbook(workbook)
    sheets_map: Dict[str, List[Dict[str, Any]]] = {}
    raw_rows: Dict[str, List[List[Any]]] = {}
    for s in parsed:
        hr = s.detect_header_row()
        hdrs = s.headers(hr)
        row_dicts = []
        raw_list = []
        for r in range(1, s.maxr + 1):
            row_vals = [s.get(r, c) for c in range(1, s.maxc + 1)]
            if any(v is not None and v != "" for v in row_vals):
                raw_list.append(row_vals)
            if r > hr:
                d = {hdrs.get(c, f"col_{c}"): s.get(r, c) for c in range(1, s.maxc + 1) if s.get(r, c) is not None}
                if d:
                    d["_row"] = r
                    row_dicts.append(d)
        sheets_map[s.name] = row_dicts
        raw_rows[s.name] = raw_list

    env: Dict[str, Any] = {
        "__builtins__": _SAFE_BUILTINS,
        "sheets": sheets_map,
        "raw_rows": raw_rows,
        "result": None,
    }
    exec(compile(code, "<xlsx_analysis>", "exec"), env, env)
    return {
        "workbook": str(Path(workbook).expanduser().resolve()),
        "available_sheets": list(sheets_map.keys()),
        "result": env.get("result"),
    }


def _get_room_manifest(**kwargs: Any) -> Dict[str, Any]:
    from tools.room_manifest import get_room_manifest

    return get_room_manifest(**kwargs)


def _get_folder_manifest(**kwargs: Any) -> Dict[str, Any]:
    from tools.room_manifest import get_folder_manifest

    return get_folder_manifest(**kwargs)


TOOL_MAP = {
    "search_sheets": search_sheets,
    "list_sheets": list_sheets,
    "query_sql": query_sql,
    "read_range": read_range,
    "formula_audit": formula_audit,
    "run_analysis": run_analysis,
    "get_room_manifest": _get_room_manifest,
    "get_folder_manifest": _get_folder_manifest,
}


def dispatch(name: str, arguments: Optional[Dict[str, Any]] = None) -> Any:
    if name not in TOOL_MAP:
        raise ValueError(f"Unknown tool: {name!r}. Available: {list(TOOL_MAP)}")
    fn = TOOL_MAP[name]
    return fn(**(arguments or {}))


def main(argv: Optional[List[str]] = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) < 1 or args[0] in ("-h", "--help"):
        print("Usage: python3 tools/xlsx_tools.py <tool_name> '<json_args>'")
        print("Tools:", ", ".join(TOOL_MAP))
        return 0
    tool_name = args[0]
    raw_args = json.loads(args[1]) if len(args) > 1 else {}
    res = dispatch(tool_name, raw_args)
    print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
