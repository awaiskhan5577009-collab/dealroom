#!/usr/bin/env python3
"""Zero-LLM, stdlib-only Data Room Manifest generator for M&A due-diligence agents.

Builds ONE cached manifest per deal (`manifests/<deal_slug>/manifest.json` by default,
never modifying `documents/`) and exposes two token-bounded agent views:

  1. get_room_manifest(documents_dir=..., max_tokens=2500, refresh=False)
     - Small rooms (<= 50 files, e.g., review-data-room-red-flag-review):
       Full per-file inventory (semantic doc_type, anchor tags, headings, table counts,
       every .xlsx sheet name + dimensions + headers + note/formula flags) plus cross-room
       entities, permits/contracts/dockets/policies, key dates, and dollar/% figures.
     - Large VDRs (> 50 files, e.g., 2,600-4,061 files in diligence/*):
       Full detail on pinned Anchor Documents (SPA/Merger Agreement, LOI, Disclosure
       Schedules, CIM, QofE, Org Chart, VDR Index) + one compact rollup row per VDR
       folder (file counts by type, sheet/.eml counts, top entities/IDs/amounts) +
       cross-room signals, staying strictly within `max_tokens`.

  2. get_folder_manifest(folder, documents_dir=..., max_tokens=1800)
     - On-demand drill-down returning per-file doc types, headings, .xlsx sheet schemas,
       .eml subjects/dates, and extracted entities/IDs/dates/amounts for one subfolder.

Security / Benchmark Integrity:
  - Reads ONLY inside `documents_dir`; never reads `task.json` or `criteria`.

CLI usage:
  python3 tools/room_manifest.py
  python3 tools/room_manifest.py --documents dealroom_data/harvey-labs/tasks/diligence/cybersecurity-tuck-in/documents
  python3 tools/room_manifest.py --documents .../documents --folder "7.0 Regulatory and Government Approvals"
"""

from __future__ import annotations

import argparse
import email
import email.policy
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from tools.bm25_docs import A, MC, P, W, _natural
from tools.xlsx_tools import NS, RNS, list_sheets, parse_workbook

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DOCS_DIR = (
    REPO_ROOT
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)
MANIFEST_CACHE_DIR = REPO_ROOT / "manifests"
SMALL_ROOM_THRESHOLD = 50

# ---------- Semantic Document Classification & Anchor Detection ----------

DOC_TYPE_RULES: List[Tuple[str, bool, re.Pattern[str]]] = [
    (
        "cim_or_presentation",
        True,
        re.compile(r"confidential[-_ ]information[-_ ]memorandum|\bcim\b|management[-_ ]presentation|teaser", re.I),
    ),
    (
        "loi_or_term_sheet",
        True,
        re.compile(r"\bloi\b|letter[-_ ]of[-_ ]intent|term[-_ ]sheet|indication[-_ ]of[-_ ]interest", re.I),
    ),
    (
        "merger_or_purchase_agreement",
        True,
        re.compile(
            r"merger[-_ ]agreement|agreement[-_ ]and[-_ ]plan[-_ ]of[-_ ]merger|"
            r"stock[-_ ]purchase[-_ ]agreement|asset[-_ ]purchase[-_ ]agreement|\bspa\b|\bapa\b",
            re.I,
        ),
    ),
    (
        "disclosure_schedules",
        True,
        re.compile(r"disclosure[-_ ]schedule|company[-_ ]disclosure", re.I),
    ),
    (
        "qoe_or_financial_model",
        True,
        re.compile(r"\bqoe\b|quality[-_ ]of[-_ ]earnings|ebitda[-_ ]bridge|financial[-_ ]statement|trial[-_ ]balance", re.I),
    ),
    (
        "org_chart_or_cap_table",
        True,
        re.compile(r"org[-_ ]chart|equity[-_ ]structure|cap[-_ ]table|capitalization|corporate[-_ ]structure", re.I),
    ),
    (
        "vdr_index_or_readme",
        True,
        re.compile(r"data[-_ ]room[-_ ]index|vdr[-_ ]index|^index\b|^readme\b|document[-_ ]index", re.I),
    ),
    (
        "credit_or_debt_agreement",
        False,
        re.compile(r"credit[-_ ]agreement|loan[-_ ]agreement|indenture|promissory[-_ ]note|debt[-_ ]schedule|payoff", re.I),
    ),
    (
        "customer_or_commercial_contract",
        False,
        re.compile(r"customer[-_ ]contract|master[-_ ]service|\bmsa\b|supply[-_ ]agreement|vendor|distribution|reseller", re.I),
    ),
    (
        "environmental_esa",
        False,
        re.compile(r"phase[-_ ]i{1,2}\b|\besa\b|environmental[-_ ]site[-_ ]assessment|remediation", re.I),
    ),
    (
        "permits_or_licenses",
        False,
        re.compile(r"permit|licen[cs]e|registration|authorization|fedramp|clearance", re.I),
    ),
    (
        "litigation_or_enforcement",
        False,
        re.compile(
            r"litigation|regulatory[-_ ]summary|complaint|docket|notice[-_ ]of[-_ ]violation|"
            r"\bnov\b|subpoena|settlement|dispute|arbitration|consent[-_ ]order",
            re.I,
        ),
    ),
    (
        "real_property_or_lease",
        False,
        re.compile(r"lease|real[-_ ]property|sublease|deed|appraisal|title[-_ ]report|estoppel", re.I),
    ),
    (
        "insurance_policy_or_summary",
        False,
        re.compile(r"insurance|policy[-_ ]schedule|loss[-_ ]run|coverage|endorsement", re.I),
    ),
    (
        "employee_benefits_or_erisa",
        False,
        re.compile(r"benefit|401\(?k\)?|erisa|pension|health[-_ ]plan|welfare[-_ ]plan", re.I),
    ),
    (
        "employment_or_labor",
        False,
        re.compile(
            r"employment[-_ ]agreement|offer[-_ ]letter|severance|retention|executive[-_ ]comp|"
            r"nlrb|union|collective[-_ ]bargaining|census|roster",
            re.I,
        ),
    ),
    (
        "ip_privacy_or_security",
        False,
        re.compile(r"patent|trademark|copyright|open[-_ ]source|\bip\b|privacy|cyber|soc[-_ ]?2|pentest|incident", re.I),
    ),
    (
        "tax",
        False,
        re.compile(r"\btax\b|form[-_ ]1120|382[-_ ]study|transfer[-_ ]pricing|sales[-_ ]tax", re.I),
    ),
    (
        "corporate_governance",
        False,
        re.compile(r"bylaws|charter|certificate[-_ ]of[-_ ]incorporation|board[-_ ]minutes|consent|resolution", re.I),
    ),
    (
        "funding_or_grant",
        False,
        re.compile(r"funding[-_ ]terms|grant|innovation[-_ ]authority|\biia\b|subsidy", re.I),
    ),
]


def classify_document(rel_path: str, ext: str) -> Tuple[str, bool]:
    name = Path(rel_path).name
    for doc_type, is_anchor, pat in DOC_TYPE_RULES:
        if pat.search(name):
            # Only pin genuine primary governing documents as anchors (not board consents/ancillaries/annexes)
            is_secondary = bool(
                re.search(
                    r"written[-_ ]consent|board[-_ ]minutes|board[-_ ]deck|annex|ancillar|waterfall|forecast|support[-_ ]schedule",
                    name,
                    re.I,
                )
            )
            return doc_type, (is_anchor and not is_secondary)
    # Fallback to full relative path for doc_type classification only (never anchor)
    for doc_type, _, pat in DOC_TYPE_RULES:
        if pat.search(rel_path):
            return doc_type, False
    if ext == ".eml":
        return "email_correspondence", False
    if ext == ".xlsx":
        return "spreadsheet_schedule", False
    if ext == ".pptx":
        return "presentation_deck", False
    if ext in ("", ".txt", ".md"):
        return "text_or_manifest", name.lower() in ("readme", "index", "manifest")
    return "general_document", False


# ---------- Deterministic Signal Regexes ($0) ----------

COMPANY_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&'’-]{1,30}(?:[ \t]+(?:&|of|for|and|[A-Z][A-Za-z0-9&'’-]{1,30})){0,5},?[ \t]+"
    r"(?:Inc\.|LLC|L\.L\.C\.|LP|L\.P\.|LLP|L\.L\.P\.|Ltd\.|Limited|Corp\.|Corporation|GmbH|PLC|P\.L\.C\.|S\.A\.|B\.V\.|AG))(?=\s|[,;:.)\]]|$)"
)

COMPANY_STOP_PREFIX = re.compile(
    r"^(?:The|This|That|Any|Each|Such|Between|By|From|To|For|With|Under|Tenant|Landlord|"
    r"Buyer|Seller|Borrower|Lender|Plaintiff|Defendant|Target|Company|Parent|Merger|Section|"
    r"Article|Schedule|Exhibit|Table|Figure|Page|Pursuant|Whereas|Agreement|Amendment|Lease|"
    r"Overview|Summary|Chief[ \t]+[A-Za-z]+[ \t]+Officer|Vice[ \t]+President|Credit[ \t]+Facilities|"
    r"SECURED[ \t]+CREDIT[ \t]+FACILITY)\s+",
    re.I,
)

AGENCY_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("U.S. Department of Energy (DOE)", re.compile(r"\b(?:U\.?S\.?\s+Department\s+of\s+Energy|Dept\.?\s+of\s+Energy)\b", re.I)),
    ("CDPHE (Colorado Dept. of Public Health & Environment)", re.compile(r"\b(?:CDPHE|Colorado\s+Department\s+of\s+Public\s+Health)\b")),
    ("Utah DEQ", re.compile(r"\b(?:Utah\s+DEQ|Utah\s+Department\s+of\s+Environmental\s+Quality|Utah\s+Division\s+of\s+Waste\s+Management)\b", re.I)),
    ("Wyoming DEQ", re.compile(r"\b(?:Wyoming\s+DEQ|Wyoming\s+Department\s+of\s+Environmental\s+Quality)\b", re.I)),
    ("NLRB (National Labor Relations Board)", re.compile(r"\b(?:NLRB|National\s+Labor\s+Relations\s+Board)\b")),
    ("U.S. EPA", re.compile(r"\b(?:U\.?S\.?\s+Environmental\s+Protection\s+Agency|\bEPA\b)")),
    ("IRS", re.compile(r"\b(?:Internal\s+Revenue\s+Service|\bIRS\b)")),
    ("Israel Innovation Authority (IIA)", re.compile(r"\bIsrael\s+Innovation\s+Authority\b", re.I)),
    ("CFIUS", re.compile(r"\bCFIUS\b")),
    ("FTC / DOJ Antitrust", re.compile(r"\b(?:Federal\s+Trade\s+Commission|\bHSR\s+Act\b|Antitrust\s+Division)\b")),
    ("European Commission / UK CMA", re.compile(r"\b(?:European\s+Commission|Competition\s+and\s+Markets\s+Authority|\bUK\s+CMA\b)")),
    ("FDA", re.compile(r"\b(?:Food\s+and\s+Drug\s+Administration|\bFDA\b)")),
    ("FAA / DoD", re.compile(r"\b(?:Federal\s+Aviation\s+Administration|Department\s+of\s+Defense|\bDCMA\b|\bDCSA\b)")),
    ("STB (Surface Transportation Board)", re.compile(r"\bSurface\s+Transportation\s+Board\b", re.I)),
]

# Matches structured legal/permit/contract/docket/policy IDs like:
# UTH-0441, DE-EM-0005523, CDPHE-HW-2024-0093, 2:24-cv-00187, 2023-CV-1847, FSI-PLL-2024-08873, COD-098-2761, WY-HW-2019-033
IDENTIFIER_RE = re.compile(
    r"\b(?:"
    r"\d{1,2}:\d{2}-cv-\d{4,6}(?:-[A-Z]{2,5})?"  # Federal docket: 2:24-cv-00187
    r"|\d{4}-CV-\d{3,6}"  # State docket: 2023-CV-1847
    r"|[A-Z]{2,6}(?:-[A-Z0-9]{2,8}){1,4}"  # Hyphenated permit/contract/policy/NOV IDs
    r")\b"
)

ID_STOPWORDS = {
    "NON-DISCLOSURE",
    "CHANGE-OF-CONTROL",
    "RIGHT-OF-WAY",
    "YEAR-OVER-YEAR",
    "PRO-FORMA",
    "END-OF-LIFE",
    "OUT-OF-POCKET",
    "THIRD-PARTY",
    "ONE-TIME",
    "LONG-TERM",
    "SHORT-TERM",
    "FULL-TIME",
    "PART-TIME",
    "SAFE-HARBOR",
    "PRE-CLOSING",
    "POST-CLOSING",
    "SUB-ZERO",
    "UTF-8",
    "ISO-27001",
    "SOC-2",
}

DATE_RE = re.compile(
    r"\b(?:"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?\s+\d{1,2},\s+\d{4}"
    r"|\b(?:Q[1-4]\s+20\d{2}|FY\s?20\d{2})\b"
    r"|\b20\d{2}-\d{2}-\d{2}\b"
    r")\b"
)

MONEY_RE = re.compile(
    r"\$\s?\d{1,3}(?:,\d{3})+(?:\.\d+)?"
    r"|\$\s?\d+(?:\.\d+)?\s?(?:million|billion|thousand|M|B|K)\b",
    re.I,
)

PERCENT_RE = re.compile(r"\b\d{1,3}(?:\.\d+)?%")

CAVEAT_RE = re.compile(
    r"\b(?:RECONCILIATION\s+NOTE|KEY\s+EXCLUSION|PENDING\s+TRANSFER|UNTRANSFERRED|"
    r"NOTICE\s+OF\s+VIOLATION|MANDATORY\s+PREPAYMENT|SAFE\s+HARBOR|NLRB|OMITTED|DISCREPANCY)\b",
    re.I,
)


def _parse_dollar_value(raw: str) -> float:
    s = raw.replace("$", "").replace(",", "").strip()
    mult = 1.0
    low = s.lower()
    for suffix, factor in (
        ("billion", 1e9),
        ("million", 1e6),
        ("thousand", 1e3),
        ("b", 1e9),
        ("m", 1e6),
        ("k", 1e3),
    ):
        if low.endswith(suffix):
            mult = factor
            s = s[: len(s) - len(suffix)].strip()
            break
    try:
        return float(s) * mult
    except ValueError:
        return 0.0


def _clean_company_name(raw: str) -> Optional[str]:
    s = re.sub(r"\s+", " ", raw).strip(" ,;:()[]{}")
    while True:
        nxt = COMPANY_STOP_PREFIX.sub("", s).strip()
        if nxt == s:
            break
        s = nxt
    words = s.split()
    if len(words) < 2 or len(words) > 8 or len(s) < 6:
        return None
    if any(bad in s.lower() for bad in ("agreement", "schedule", "section", "exhibit", "pursuant", "table")):
        return None
    return s


def _extract_signals(text: str) -> Dict[str, Any]:
    companies: Counter[str] = Counter()
    for m in COMPANY_RE.finditer(text):
        cleaned = _clean_company_name(m.group(1))
        if cleaned:
            companies[cleaned] += 1
    for label, pat in AGENCY_PATTERNS:
        hits = len(pat.findall(text))
        if hits:
            companies[label] += hits

    identifiers: Counter[str] = Counter()
    for m in IDENTIFIER_RE.finditer(text):
        tok = m.group(0)
        if tok.upper() in ID_STOPWORDS:
            continue
        # Require at least one digit so hyphenated English words don't pollute IDs
        if not any(ch.isdigit() for ch in tok):
            continue
        identifiers[tok] += 1

    dates: Counter[str] = Counter()
    for m in DATE_RE.finditer(text):
        dates[re.sub(r"\s+", " ", m.group(0)).strip()] += 1

    amounts: Dict[str, float] = {}
    for m in MONEY_RE.finditer(text):
        lbl = re.sub(r"\s+", " ", m.group(0)).strip()
        val = _parse_dollar_value(lbl)
        if val >= 10_000:  # Ignore trivial per-diem / unit rates < $10K
            if lbl not in amounts or val > amounts[lbl]:
                amounts[lbl] = val

    percents: Counter[str] = Counter()
    for m in PERCENT_RE.finditer(text):
        percents[m.group(0)] += 1

    caveats = sorted({m.group(0).upper() for m in CAVEAT_RE.finditer(text)})

    top_amounts = [
        lbl for lbl, _ in sorted(amounts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    ]
    return {
        "entities": [name for name, _ in companies.most_common(12)],
        "identifiers": [ident for ident, _ in identifiers.most_common(12)],
        "dates": [dt for dt, _ in dates.most_common(10)],
        "amounts": top_amounts,
        "percents": [pct for pct, _ in percents.most_common(8)],
        "caveats": caveats[:8],
    }


# ---------- Fast Per-Format Lightweight Extractors ----------


def _inspect_docx(path: Path, full_scan: bool = True) -> Dict[str, Any]:
    headings: List[str] = []
    para_count = 0
    table_count = 0
    text_chunks: List[str] = []
    char_budget = 250_000 if full_scan else 25_000
    chars = 0

    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    if body is not None:
        for child in body:
            if child.tag == W + "p":
                ppr = child.find(W + "pPr")
                style_val = ""
                if ppr is not None:
                    pstyle = ppr.find(W + "pStyle")
                    if pstyle is not None:
                        style_val = pstyle.attrib.get(W + "val", "")
                parts: List[str] = []
                for elem in child.iter():
                    if elem.tag == MC + "Fallback":
                        continue
                    if elem.tag == W + "t" and elem.text:
                        parts.append(elem.text)
                txt = re.sub(r"\s+", " ", "".join(parts)).strip()
                if not txt:
                    continue
                para_count += 1
                is_heading = (
                    "heading" in style_val.lower()
                    or "title" in style_val.lower()
                    or (
                        len(txt) <= 95
                        and (
                            re.match(r"^(?:SECTION|ARTICLE|[IVX]{1,5}\.|[0-9]+\.[0-9]*)\s+\S", txt)
                            is not None
                            or (txt.isupper() and len(txt.split()) >= 2)
                        )
                    )
                )
                if is_heading and len(headings) < 12 and txt not in headings:
                    headings.append(txt)
                if chars < char_budget:
                    text_chunks.append(txt)
                    chars += len(txt)
            elif child.tag == W + "tbl":
                table_count += 1
                if chars < char_budget:
                    for row in child.findall(W + "tr")[:40]:
                        cells = []
                        for tc in row.findall(W + "tc"):
                            ct = "".join(t.text or "" for t in tc.iter(W + "t")).strip()
                            if ct:
                                cells.append(re.sub(r"\s+", " ", ct))
                        if cells:
                            line = " | ".join(cells)
                            text_chunks.append(line)
                            chars += len(line)

    joined = "\n".join(text_chunks)
    return {
        "paragraphs": para_count,
        "tables": table_count,
        "headings": headings[:8],
        "signals": _extract_signals(joined),
    }


def _inspect_pptx(path: Path, full_scan: bool = True) -> Dict[str, Any]:
    slide_titles: List[str] = []
    text_chunks: List[str] = []
    with zipfile.ZipFile(path) as z:
        slides = sorted(
            [
                n
                for n in z.namelist()
                if n.startswith("ppt/slides/slide") and n.endswith(".xml")
            ],
            key=_natural,
        )
        scan_slides = slides if full_scan else slides[:15]
        for sname in scan_slides:
            root = ET.fromstring(z.read(sname))
            slide_lines: List[str] = []
            for sp in root.iter(P + "sp"):
                paras = [
                    "".join(t.text or "" for t in p.iter(A + "t")).strip()
                    for p in sp.iter(A + "p")
                ]
                txt = " ".join(x for x in paras if x)
                if txt:
                    slide_lines.append(txt)
            if slide_lines:
                if len(slide_titles) < 10:
                    slide_titles.append(slide_lines[0][:90])
                text_chunks.extend(slide_lines)
    return {
        "slides": len(slides),
        "headings": slide_titles[:8],
        "signals": _extract_signals("\n".join(text_chunks)),
    }


def _format_numeric_cell(header: str, label: str, val: Any) -> Optional[str]:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        return None
    ctx = f"{header} {label}".lower()
    # Format percentages if header mentions % / share / margin and value is between 0 and 1 or 0 and 100
    if "%" in ctx or "pct" in ctx or "share" in ctx or "margin" in ctx:
        if 0 < abs(val) <= 1.0:
            return f"{val * 100:.1f}%"
        if 1.0 < abs(val) <= 100.0:
            return f"{val:.1f}%"
    # Format dollar-scale numbers when header/label indicates currency or financial schedule
    is_money_ctx = any(
        w in ctx
        for w in (
            "$",
            "usd",
            "revenue",
            "ebitda",
            "income",
            "cost",
            "capex",
            "ceiling",
            "amount",
            "total",
            "adjustment",
            "add-back",
            "salary",
            "bonus",
            "debt",
            "value",
            "spend",
            "fee",
            "settlement",
        )
    )
    if not is_money_ctx:
        return None
    factor = 1.0
    if "$000" in ctx or "in thousands" in ctx or "($k)" in ctx or "($ in thousands)" in ctx:
        factor = 1_000.0
    elif "in millions" in ctx or "($m)" in ctx:
        factor = 1_000_000.0
    dollars = float(val) * factor
    if abs(dollars) < 50_000:
        return None
    if abs(dollars) >= 1_000_000:
        return f"${dollars / 1_000_000:.2f}M"
    return f"${dollars:,.0f}"


def _fast_sheet_names(path: Path) -> List[str]:
    with zipfile.ZipFile(path) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
    sheets_el = wb.find(NS + "sheets")
    if sheets_el is None:
        return []
    return [sh.attrib.get("name", "") for sh in sheets_el.findall(NS + "sheet")]


def _inspect_xlsx(path: Path, deep: bool = True) -> Dict[str, Any]:
    if not deep:
        snames = _fast_sheet_names(path)
        return {
            "sheet_count": len(snames),
            "sheet_names": snames,
            "sheets": [{"name": n} for n in snames],
            "signals": {
                "entities": [],
                "identifiers": [],
                "dates": [],
                "amounts": [],
                "percents": [],
                "caveats": [],
            },
        }

    meta = list_sheets(str(path))
    parsed = parse_workbook(str(path))
    text_samples: List[str] = []
    synth_amounts: Dict[str, float] = {}
    synth_percents: Counter[str] = Counter()
    notes_found: List[str] = []

    for s in parsed:
        hr = s.detect_header_row()
        hdrs = s.headers(hr)
        unit_banner = " ".join(
            str(s.get(r, c))
            for r in range(1, min(hr + 1, 6))
            for c in range(1, min(s.maxc + 1, 10))
            if s.get(r, c) is not None
        )
        text_samples.append(s.name)
        text_samples.append(unit_banner)

        # Scan up to first 80 rows + last 15 rows (where totals & RECONCILIATION NOTEs sit!)
        rows_to_scan = list(range(1, min(s.maxr + 1, 81)))
        if s.maxr > 80:
            rows_to_scan.extend(range(max(81, s.maxr - 14), s.maxr + 1))

        for r in rows_to_scan:
            row_strs: List[str] = []
            first_label = ""
            for c in range(1, min(s.maxc + 1, 25)):
                v = s.get(r, c)
                if v is None or v == "":
                    continue
                if isinstance(v, str):
                    sv = re.sub(r"\s+", " ", v).strip()
                    if not first_label and len(sv) > 1:
                        first_label = sv
                    row_strs.append(sv)
                    if CAVEAT_RE.search(sv) or sv.upper().startswith(("NOTE:", "RECONCILIATION NOTE")):
                        snippet = f"[{s.name} R{r}] {sv[:160]}"
                        if snippet not in notes_found and len(notes_found) < 8:
                            notes_found.append(snippet)
                elif isinstance(v, (int, float)):
                    # Emphasize headline / total / bridge rows so key figures rise to the top
                    is_key_row = any(
                        kw in first_label.lower()
                        for kw in (
                            "total",
                            "ebitda",
                            "revenue",
                            "operating income",
                            "net debt",
                            "capex",
                            "ceiling",
                            "remaining",
                            "doe",
                            "department of energy",
                            "consolidated mining",
                            "top 10",
                            "settlement",
                            "asbestos",
                            "compensation",
                            "erp",
                            "pinnacle",
                        )
                    )
                    if is_key_row or s.maxr <= 35:
                        hdr = f"{unit_banner} {hdrs.get(c, '')}"
                        formatted = _format_numeric_cell(hdr, first_label, v)
                        if formatted:
                            if formatted.endswith("%"):
                                synth_percents[formatted] += 1
                            else:
                                val_num = _parse_dollar_value(formatted)
                                tag = f"{formatted} ({s.name}: {first_label[:42]})" if is_key_row and first_label else formatted
                                synth_amounts[tag] = max(synth_amounts.get(tag, 0.0), val_num)
            if row_strs:
                text_samples.append(" | ".join(row_strs))

    sig = _extract_signals("\n".join(text_samples))
    # Merge spreadsheet-computed amounts & percentages with prose signals
    merged_amounts = list(sig["amounts"])
    for tag, _ in sorted(synth_amounts.items(), key=lambda kv: (-kv[1], kv[0])):
        if tag not in merged_amounts and len(merged_amounts) < 14:
            merged_amounts.append(tag)
    for pct, _ in synth_percents.most_common(6):
        if pct not in sig["percents"] and len(sig["percents"]) < 10:
            sig["percents"].append(pct)
    sig["amounts"] = merged_amounts[:12]

    compact_sheets = []
    for sh in meta.get("sheets", []):
        compact_sheets.append(
            {
                "name": sh["name"],
                "sql_table": sh.get("sql_table"),
                "rows": sh["rows"],
                "cols": sh["cols"],
                "headers": sh["headers"][:10],
                "formula_count": sh["formula_count"],
                "linked_sheets": sh.get("linked_sheets", []),
            }
        )

    return {
        "sheet_count": len(compact_sheets),
        "sheet_names": [sh["name"] for sh in compact_sheets],
        "sheets": compact_sheets,
        "notes": notes_found,
        "signals": sig,
    }


def _inspect_eml(path: Path, full_scan: bool = True) -> Dict[str, Any]:
    raw = path.read_bytes()
    msg = email.message_from_bytes(raw, policy=email.policy.compat32)
    subj = re.sub(r"\s+", " ", str(msg.get("Subject", "") or "")).strip()
    sender = re.sub(r"\s+", " ", str(msg.get("From", "") or "")).strip()
    to_hdr = re.sub(r"\s+", " ", str(msg.get("To", "") or "")).strip()
    date_hdr = re.sub(r"\s+", " ", str(msg.get("Date", "") or "")).strip()

    body_parts: List[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True) or b""
                body_parts.append(payload.decode("utf-8", errors="replace"))
    else:
        payload = msg.get_payload(decode=True) or b""
        body_parts.append(payload.decode("utf-8", errors="replace"))

    limit = 30_000 if full_scan else 6_000
    full_body = "\n".join(body_parts)
    if not subj and full_body.lstrip().startswith(("Received:", "From:", "Date:", "Subject:", "To:")):
        inner = email.message_from_string(full_body.lstrip(), policy=email.policy.compat32)
        subj = re.sub(r"\s+", " ", str(inner.get("Subject", "") or "")).strip()
        sender = re.sub(r"\s+", " ", str(inner.get("From", "") or "")).strip()
        to_hdr = re.sub(r"\s+", " ", str(inner.get("To", "") or "")).strip()
        date_hdr = re.sub(r"\s+", " ", str(inner.get("Date", "") or "")).strip()
        inner_payload = inner.get_payload()
        if isinstance(inner_payload, str):
            full_body = inner_payload

    body = full_body[:limit]
    sig = _extract_signals(f"Subject: {subj}\nFrom: {sender}\nTo: {to_hdr}\nDate: {date_hdr}\n{body}")
    return {
        "subject": subj[:120],
        "from": sender[:90],
        "date": date_hdr[:45],
        "signals": sig,
    }


def _inspect_text(path: Path, full_scan: bool = True) -> Dict[str, Any]:
    limit = 100_000 if full_scan else 20_000
    txt = path.read_text(encoding="utf-8", errors="replace")[:limit]
    lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
    headings = [ln[:90] for ln in lines[:6]]
    return {
        "lines": len(lines),
        "headings": headings,
        "signals": _extract_signals(txt),
    }


# ---------- Deal-Level Manifest Builder & Disk Cache ----------


def _resolve_docs_dir(documents_dir: Optional[str]) -> Path:
    if not documents_dir:
        return DEFAULT_DOCS_DIR.resolve()
    p = Path(documents_dir).expanduser().resolve()
    if p.is_dir() and (p / "documents").is_dir() and (p / "task.json").exists():
        # User passed the task folder; step into documents/ without touching task.json!
        return (p / "documents").resolve()
    if not p.is_dir():
        raise FileNotFoundError(f"Documents directory not found: {p}")
    return p


def _deal_slug_and_fingerprint(docs_dir: Path, files: List[Path]) -> Tuple[str, str]:
    # e.g. corporate-ma__review-data-room-red-flag-review or diligence__cybersecurity-tuck-in
    parts = docs_dir.parts
    if parts[-1] == "documents" and len(parts) >= 3:
        slug = f"{parts[-3]}__{parts[-2]}"
    else:
        slug = docs_dir.name
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "_", slug)

    h = hashlib.sha256()
    h.update(str(docs_dir).encode("utf-8"))
    h.update(str(len(files)).encode("utf-8"))
    for f in files[:200]:
        st = f.stat()
        h.update(f"{f.relative_to(docs_dir)}:{st.st_size}:{int(st.st_mtime)}".encode("utf-8"))
    return slug, h.hexdigest()[:16]


def _inspect_one_file(f: Path, rel: str, deep_xlsx: bool, full_text_scan: bool) -> Dict[str, Any]:
    ext = f.suffix.lower()
    doc_type, is_anchor = classify_document(rel, ext)
    top_folder = Path(rel).parts[0] if len(Path(rel).parts) > 1 else "(root)"
    entry: Dict[str, Any] = {
        "rel_path": rel,
        "file_name": f.name,
        "folder": str(Path(rel).parent) if len(Path(rel).parts) > 1 else ".",
        "top_folder": top_folder,
        "ext": ext or "(none)",
        "size_bytes": f.stat().st_size,
        "doc_type": doc_type,
        "is_anchor": is_anchor,
    }
    try:
        if ext == ".docx":
            entry.update(_inspect_docx(f, full_scan=full_text_scan or is_anchor))
        elif ext == ".xlsx":
            entry.update(_inspect_xlsx(f, deep=deep_xlsx or is_anchor))
        elif ext == ".pptx":
            entry.update(_inspect_pptx(f, full_scan=full_text_scan or is_anchor))
        elif ext == ".eml":
            entry.update(_inspect_eml(f, full_scan=full_text_scan))
        else:
            entry.update(_inspect_text(f, full_scan=full_text_scan or is_anchor))
    except Exception as exc:
        entry["parse_error"] = f"{type(exc).__name__}: {exc}"
        entry["signals"] = {
            "entities": [],
            "identifiers": [],
            "dates": [],
            "amounts": [],
            "percents": [],
            "caveats": [],
        }
    return entry


def build_or_load_deal_manifest(
    documents_dir: Optional[str] = None,
    refresh: bool = False,
) -> Dict[str, Any]:
    """Build or load the unified per-deal manifest.json (1 file per deal)."""
    t0 = time.time()
    docs_dir = _resolve_docs_dir(documents_dir)
    all_files = sorted(
        [
            p
            for p in docs_dir.rglob("*")
            if p.is_file()
            and not p.name.startswith(".")
            and p.name != "task.json"
        ],
        key=lambda p: _natural(str(p.relative_to(docs_dir))),
    )

    slug, fingerprint = _deal_slug_and_fingerprint(docs_dir, all_files)
    cache_path = MANIFEST_CACHE_DIR / slug / "manifest.json"

    if not refresh and cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("fingerprint") == fingerprint:
                cached["from_cache"] = True
                return cached
        except Exception:
            pass

    is_small = len(all_files) <= SMALL_ROOM_THRESHOLD

    files_out: List[Dict[str, Any]] = []
    ext_counts: Counter[str] = Counter()
    doc_type_counts: Counter[str] = Counter()

    entity_doc_freq: Counter[str] = Counter()
    id_doc_freq: Counter[str] = Counter()
    date_doc_freq: Counter[str] = Counter()
    amount_best: Dict[str, Tuple[float, int, str]] = {}  # label -> (dollars, doc_freq, sample_doc)
    percent_doc_freq: Counter[str] = Counter()

    folder_buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for idx, f in enumerate(all_files):
        rel = str(f.relative_to(docs_dir))
        # Small rooms get 100% deep xlsx + full prose scan; large VDRs deep-scan anchors and
        # lightweight-scan the 3,500 body files (get_folder_manifest upgrades any folder to deep xlsx on demand).
        rec = _inspect_one_file(f, rel, deep_xlsx=is_small, full_text_scan=is_small)
        rec["doc_id"] = idx
        files_out.append(rec)

        ext_counts[rec["ext"]] += 1
        doc_type_counts[rec["doc_type"]] += 1
        folder_buckets[rec["top_folder"]].append(rec)

        sig = rec.get("signals") or {}
        for ent in set(sig.get("entities") or []):
            entity_doc_freq[ent] += 1
        for ident in set(sig.get("identifiers") or []):
            id_doc_freq[ident] += 1
        for dt in set(sig.get("dates") or []):
            date_doc_freq[dt] += 1
        for pct in set(sig.get("percents") or []):
            percent_doc_freq[pct] += 1
        for amt in set(sig.get("amounts") or []):
            base = amt.split(" (")[0]
            val = _parse_dollar_value(base)
            prev = amount_best.get(amt)
            if prev is None:
                amount_best[amt] = (val, 1, rel)
            else:
                amount_best[amt] = (max(prev[0], val), prev[1] + 1, prev[2])

    # Build per-top-folder rollups for 2-tier large VDR navigation
    folders_summary: List[Dict[str, Any]] = []
    for folder_name in sorted(folder_buckets.keys(), key=_natural):
        recs = folder_buckets[folder_name]
        f_exts = Counter(r["ext"] for r in recs)
        f_types = Counter(r["doc_type"] for r in recs)
        f_ents: Counter[str] = Counter()
        f_ids: Counter[str] = Counter()
        f_amts: Dict[str, float] = {}
        sheet_total = 0
        subfolders = sorted({r["folder"] for r in recs if r["folder"] not in (".", folder_name)})
        for r in recs:
            sheet_total += int(r.get("sheet_count") or 0)
            sig = r.get("signals") or {}
            for e in set(sig.get("entities") or []):
                f_ents[e] += 1
            for i in set(sig.get("identifiers") or []):
                f_ids[i] += 1
            for a in set(sig.get("amounts") or []):
                f_amts[a] = max(f_amts.get(a, 0.0), _parse_dollar_value(a.split(" (")[0]))

        folders_summary.append(
            {
                "folder": folder_name,
                "file_count": len(recs),
                "subfolder_count": len(subfolders),
                "subfolders_preview": subfolders[:8],
                "by_ext": dict(f_exts),
                "top_doc_types": [k for k, _ in f_types.most_common(4)],
                "xlsx_sheet_count": sheet_total,
                "top_entities": [k for k, _ in f_ents.most_common(5)],
                "top_identifiers": [k for k, _ in f_ids.most_common(5)],
                "top_amounts": [
                    k for k, _ in sorted(f_amts.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
                ],
            }
        )

    ranked_amounts = [
        {"amount": k, "doc_count": v[1], "example_doc": v[2]}
        for k, v in sorted(amount_best.items(), key=lambda kv: (-kv[1][1] > -2, -kv[1][0], kv[0]))
    ]
    # Sort amounts nicely: blend cross-doc frequency and dollar magnitude
    ranked_amounts = [
        {"amount": k, "doc_count": v[1], "example_doc": v[2]}
        for k, v in sorted(
            amount_best.items(),
            key=lambda kv: (-(1 if kv[1][1] >= 2 else 0), -kv[1][0], kv[0]),
        )[:25]
    ]

    manifest: Dict[str, Any] = {
        "schema": "dealroom-manifest/1",
        "deal_slug": slug,
        "documents_dir": str(docs_dir),
        "fingerprint": fingerprint,
        "generated_in_sec": round(time.time() - t0, 2),
        "from_cache": False,
        "mode": "single_tier_complete" if is_small else "two_tier_hierarchical",
        "file_count": len(files_out),
        "by_extension": dict(ext_counts),
        "by_doc_type": dict(doc_type_counts),
        "anchor_doc_ids": [r["doc_id"] for r in files_out if r["is_anchor"]],
        "global_signals": {
            "top_entities": [
                {"name": k, "doc_count": c} for k, c in entity_doc_freq.most_common(20)
            ],
            "top_identifiers": [
                {"id": k, "doc_count": c} for k, c in id_doc_freq.most_common(20)
            ],
            "key_dates": [
                {"date": k, "doc_count": c} for k, c in date_doc_freq.most_common(15)
            ],
            "headline_amounts": ranked_amounts[:20],
            "key_percentages": [
                {"percent": k, "doc_count": c} for k, c in percent_doc_freq.most_common(12)
            ],
        },
        "folders": folders_summary,
        "files": files_out,
    }

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = cache_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp_path.replace(cache_path)
    manifest["cache_path"] = str(cache_path)
    return manifest


# ---------- Compact Token-Bounded Renderers for Turn-0 Agent Context ----------


def _trim_to_token_budget(markdown: str, max_tokens: int) -> Tuple[str, int]:
    max_chars = max_tokens * 4
    if len(markdown) <= max_chars:
        return markdown, (len(markdown) + 3) // 4
    clipped = markdown[: max_chars - 120].rsplit("\n", 1)[0]
    clipped += "\n... [truncated to fit max_tokens budget; call get_folder_manifest(folder) for detail]"
    return clipped, (len(clipped) + 3) // 4


def _render_file_bullet(r: Dict[str, Any], verbose: bool = True) -> str:
    anchor_badge = " [ANCHOR]" if r.get("is_anchor") else ""
    lines = [
        f"- [{r['doc_id']}] `{r['rel_path']}` ({r['doc_type']}{anchor_badge})"
    ]
    if r["ext"] == ".xlsx":
        sheets = r.get("sheets") or []
        if sheets and "rows" in sheets[0]:
            sh_desc = "; ".join(
                f"{s['name']} ({s['rows']}x{s['cols']}"
                + (f", hdrs: {', '.join(s['headers'][:5])}" if verbose and s.get("headers") else "")
                + (f", f={s['formula_count']}" if s.get("formula_count") else "")
                + ")"
                for s in sheets[:10]
            )
        else:
            sh_desc = ", ".join(r.get("sheet_names") or [])
        lines.append(f"  Sheets ({r.get('sheet_count', 0)}): {sh_desc}")
        if verbose and r.get("notes"):
            lines.append(f"  Notes/Flags: {' | '.join(r['notes'][:3])}")
    elif r["ext"] == ".eml":
        lines.append(
            f"  Email: Date={r.get('date', '')} | From={r.get('from', '')} | Subject={r.get('subject', '')}"
        )
    else:
        meta_bits = []
        if r.get("paragraphs"):
            meta_bits.append(f"{r['paragraphs']} paras")
        if r.get("tables"):
            meta_bits.append(f"{r['tables']} tables")
        if r.get("slides"):
            meta_bits.append(f"{r['slides']} slides")
        if r.get("headings"):
            meta_bits.append("Headings: " + " / ".join(r["headings"][:5]))
        if meta_bits:
            lines.append("  " + " | ".join(meta_bits))

    if verbose:
        sig = r.get("signals") or {}
        highlights = []
        if sig.get("identifiers"):
            highlights.append("IDs: " + ", ".join(sig["identifiers"][:5]))
        if sig.get("amounts"):
            highlights.append("$: " + ", ".join(sig["amounts"][:5]))
        if sig.get("dates"):
            highlights.append("Dates: " + ", ".join(sig["dates"][:4]))
        if sig.get("caveats"):
            highlights.append("Alerts: " + ", ".join(sig["caveats"][:4]))
        if highlights:
            lines.append("  " + " | ".join(highlights))
    return "\n".join(lines)


def get_room_manifest(
    documents_dir: Optional[str] = None,
    max_tokens: int = 2500,
    refresh: bool = False,
) -> Dict[str, Any]:
    """Return a compact Turn-0 Data Room Manifest designed to fit cleanly in prompt context."""
    m = build_or_load_deal_manifest(documents_dir=documents_dir, refresh=refresh)
    is_small = m["mode"] == "single_tier_complete"
    gs = m["global_signals"]

    md: List[str] = [
        f"# Data Room Manifest: `{m['deal_slug']}`",
        f"- Path: `{m['documents_dir']}`",
        f"- Files: **{m['file_count']}** ({', '.join(f'{k}: {v}' for k, v in sorted(m['by_extension'].items()))}) | Mode: `{m['mode']}`",
    ]

    # Section 1: Anchor Documents (always shown first!)
    anchors = [m["files"][i] for i in m["anchor_doc_ids"]]
    if anchors:
        cap = 20 if is_small else 12
        shown = anchors[:cap]
        extra_note = f" — showing top {len(shown)} of {len(anchors)}" if len(anchors) > cap else ""
        md.append(f"\n## 1. Anchor / Governing Documents ({len(anchors)}{extra_note})")
        for r in shown:
            md.append(_render_file_bullet(r, verbose=is_small))

    # Section 2: Complete file inventory (small room) OR VDR Folder Map (large VDR)
    if is_small:
        non_anchors = [r for r in m["files"] if not r["is_anchor"]]
        md.append(f"\n## 2. Supporting Schedules, Contracts & Summaries ({len(non_anchors)})")
        for r in non_anchors:
            md.append(_render_file_bullet(r, verbose=True))
    else:
        md.append(
            f"\n## 2. VDR Folder Rollup ({len(m['folders'])} top-level folders — call `get_folder_manifest(folder)` to drill down)"
        )
        for fld in m["folders"]:
            exts_s = ", ".join(f"{k}:{v}" for k, v in sorted(fld["by_ext"].items()))
            extra = []
            if fld["xlsx_sheet_count"]:
                extra.append(f"{fld['xlsx_sheet_count']} sheets")
            if fld["subfolder_count"]:
                extra.append(f"{fld['subfolder_count']} subfolders")
            if fld["top_entities"]:
                extra.append("Entities: " + ", ".join(fld["top_entities"][:3]))
            if fld["top_identifiers"]:
                extra.append("IDs: " + ", ".join(fld["top_identifiers"][:3]))
            if fld["top_amounts"]:
                extra.append("$: " + ", ".join(fld["top_amounts"][:3]))
            md.append(
                f"- **`{fld['folder']}`** ({fld['file_count']} files: {exts_s})"
                + (f" — {' | '.join(extra)}" if extra else "")
            )

    # Section 3: Cross-Room Entities, IDs, Dates & Amounts
    md.append("\n## 3. Cross-Room Key Signals ($0 Deterministic Scan)")
    if gs["top_entities"]:
        md.append(
            "- **Key Entities & Regulators:** "
            + ", ".join(f"{x['name']} ({x['doc_count']} docs)" for x in gs["top_entities"][:14])
        )
    if gs["top_identifiers"]:
        md.append(
            "- **Permits / Contracts / Dockets / Policies:** "
            + ", ".join(f"`{x['id']}` ({x['doc_count']})" for x in gs["top_identifiers"][:14])
        )
    if gs["headline_amounts"]:
        md.append(
            "- **Headline Dollar Figures:** "
            + ", ".join(x["amount"] for x in gs["headline_amounts"][:14])
        )
    if gs["key_percentages"]:
        md.append(
            "- **Key Percentages:** "
            + ", ".join(x["percent"] for x in gs["key_percentages"][:10])
        )
    if gs["key_dates"]:
        md.append(
            "- **Key Dates & Periods:** "
            + ", ".join(f"{x['date']} ({x['doc_count']})" for x in gs["key_dates"][:12])
        )

    compact_md, est_tokens = _trim_to_token_budget("\n".join(md), max_tokens=max_tokens)

    # Return both structured compact data and prompt-ready markdown
    return {
        "deal_slug": m["deal_slug"],
        "documents_dir": m["documents_dir"],
        "cache_path": m.get("cache_path"),
        "from_cache": m.get("from_cache", False),
        "generated_in_sec": m["generated_in_sec"],
        "mode": m["mode"],
        "file_count": m["file_count"],
        "by_extension": m["by_extension"],
        "anchor_files": [
            {
                "doc_id": r["doc_id"],
                "rel_path": r["rel_path"],
                "doc_type": r["doc_type"],
                "sheet_names": r.get("sheet_names"),
                "headings": r.get("headings"),
            }
            for r in anchors[:25]
        ],
        "folders": m["folders"] if not is_small else None,
        "global_signals": {
            "top_entities": gs["top_entities"][:15],
            "top_identifiers": gs["top_identifiers"][:15],
            "headline_amounts": gs["headline_amounts"][:15],
            "key_percentages": gs["key_percentages"][:10],
            "key_dates": gs["key_dates"][:12],
        },
        "estimated_tokens": est_tokens,
        "compact_markdown": compact_md,
    }


def get_folder_manifest(
    folder: str,
    documents_dir: Optional[str] = None,
    max_tokens: int = 1800,
    deep_xlsx: bool = True,
) -> Dict[str, Any]:
    """Drill down into one VDR folder (or prefix) with per-file & per-sheet detail."""
    m = build_or_load_deal_manifest(documents_dir=documents_dir, refresh=False)
    docs_dir = Path(m["documents_dir"])
    norm = folder.strip().strip("/")

    matched = [
        r
        for r in m["files"]
        if norm in ("", ".", "(root)")
        or r["top_folder"].lower() == norm.lower()
        or r["folder"].lower() == norm.lower()
        or r["rel_path"].lower().startswith(norm.lower() + "/")
    ]
    if not matched:
        # Fuzzy substring fallback on folder name
        matched = [
            r
            for r in m["files"]
            if norm.lower() in r["folder"].lower() or norm.lower() in r["top_folder"].lower()
        ]
    if not matched:
        available = [f["folder"] for f in m["folders"]]
        raise ValueError(f"No files matched folder {folder!r}. Available top folders: {available}")

    # Upgrade up to 25 .xlsx files in this folder to deep sheet header inspection on demand
    enriched: List[Dict[str, Any]] = []
    xlsx_upgraded = 0
    for r in matched:
        if deep_xlsx and r["ext"] == ".xlsx" and xlsx_upgraded < 25:
            sheets = r.get("sheets") or []
            if not sheets or "rows" not in sheets[0]:
                rcopy = dict(r)
                try:
                    rcopy.update(_inspect_xlsx(docs_dir / r["rel_path"], deep=True))
                    xlsx_upgraded += 1
                except Exception:
                    pass
                enriched.append(rcopy)
                continue
        enriched.append(r)

    subfolders = Counter(r["folder"] for r in enriched)
    md: List[str] = [
        f"# Folder Manifest: `{folder}` ({len(enriched)} files in `{m['deal_slug']}`)",
        "- Subfolders: " + ", ".join(f"`{k}` ({v})" for k, v in sorted(subfolders.items())[:15]),
        "\n## Files & Schemas",
    ]
    for r in enriched[:80]:
        md.append(_render_file_bullet(r, verbose=len(enriched) <= 35))
    if len(enriched) > 80:
        md.append(f"... ({len(enriched) - 80} more files; pass a narrower subfolder path from Subfolders above)")

    compact_md, est_tokens = _trim_to_token_budget("\n".join(md), max_tokens=max_tokens)
    return {
        "deal_slug": m["deal_slug"],
        "requested_folder": folder,
        "matched_file_count": len(enriched),
        "subfolders": dict(subfolders),
        "estimated_tokens": est_tokens,
        "compact_markdown": compact_md,
    }


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Generate a compact Data Room Manifest.")
    ap.add_argument(
        "--documents",
        default=None,
        help="Path to a deal's documents/ folder (defaults to review-data-room-red-flag-review/documents).",
    )
    ap.add_argument(
        "--folder",
        default=None,
        help="Optional VDR subfolder to drill down into via get_folder_manifest.",
    )
    ap.add_argument("--max-tokens", type=int, default=2500)
    ap.add_argument("--refresh", action="store_true", help="Rebuild cached manifest.json.")
    ap.add_argument("--json", action="store_true", help="Print full JSON tool payload instead of markdown.")
    args = ap.parse_args(argv)

    if args.folder:
        res = get_folder_manifest(
            folder=args.folder,
            documents_dir=args.documents,
            max_tokens=args.max_tokens,
        )
    else:
        res = get_room_manifest(
            documents_dir=args.documents,
            max_tokens=args.max_tokens,
            refresh=args.refresh,
        )

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(res["compact_markdown"])
        print(
            f"\n---\n[cache={res.get('cache_path', 'n/a')} | from_cache={res.get('from_cache')} | "
            f"estimated_tokens={res['estimated_tokens']}]"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
