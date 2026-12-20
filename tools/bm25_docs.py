#!/usr/bin/env python3
"""Okapi BM25 search over .docx and .pptx files (explicitly excluding .xlsx).

Follows cs329z_hw1/pipelines/bm25.py (K1=1.5, B=0.75, Lucene IDF, distinct query terms).
Extracts text using pure-stdlib OOXML XML parsing (same approach as review-app/pipeline/common.py).

CLI usage:
  python3 tools/bm25_docs.py --query "UTH-0441 Pinnacle Waste Solutions" --k 5
  python3 tools/bm25_docs.py --eval-task
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

K1 = 1.5
B = 0.75

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")
DEFAULT_TASK_DIR = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
)


def tokenize(text: str) -> List[str]:
    """Lowercase alphanumeric tokenizer preserving IDs like UTH-0441 and DE-EM-0005523,
    plus splitting hyphenated/dotted tokens so both exact IDs and sub-tokens match."""
    raw = TOKEN_RE.findall(text.lower())
    out: List[str] = []
    for tok in raw:
        out.append(tok)
        if any(sep in tok for sep in ("-", ".", "_")):
            parts = [p for p in re.split(r"[-._]+", tok) if p]
            if len(parts) > 1:
                out.extend(parts)
    return out


def _natural(name: str) -> List[Any]:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def _docx_para_text(p: ET.Element) -> str:
    """Extract text from a <w:p> in XML order, skipping <mc:Fallback> duplicates."""
    parts: List[str] = []

    def walk(node: ET.Element) -> None:
        if node.tag == MC + "Fallback":
            return
        if node.tag == W + "t":
            parts.append(node.text or "")
            return
        if node.tag in (W + "tab", W + "br", W + "cr"):
            parts.append(" ")
            return
        for child in node:
            walk(child)

    walk(p)
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def extract_docx_lines(path: Path) -> List[str]:
    """Walk word/document.xml <w:body> child-by-child to preserve exact reading order
    across headings, paragraphs, and table rows (without duplicating mc:Fallback)."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    if body is None:
        return []

    lines: List[str] = []

    def walk_block(el: ET.Element) -> None:
        if el.tag == MC + "Fallback":
            return
        if el.tag == W + "p":
            txt = _docx_para_text(el)
            if txt:
                lines.append(txt)
        elif el.tag == W + "tbl":
            for tr in el.findall(W + "tr"):
                cells = []
                for tc in tr.findall(W + "tc"):
                    cell_parts = [_docx_para_text(p) for p in tc.findall(W + "p")]
                    cell_txt = " ".join(c for c in cell_parts if c)
                    if cell_txt:
                        cells.append(cell_txt)
                if cells:
                    lines.append(" | ".join(cells))
        elif el.tag == W + "sdt":
            sdt_content = el.find(W + "sdtContent")
            if sdt_content is not None:
                for ch in sdt_content:
                    walk_block(ch)

    for child in body:
        walk_block(child)
    return lines


def _pptx_shape_pos(el: ET.Element) -> Tuple[int, int]:
    """Return (y, x) EMU offset of a PowerPoint shape for top-to-bottom, left-to-right reading order."""
    for xfrm_tag in (P + "xfrm", A + "xfrm"):
        xfrm = el.find(".//" + xfrm_tag)
        if xfrm is not None:
            off = xfrm.find(A + "off")
            if off is not None:
                try:
                    return (int(off.get("y", "0")), int(off.get("x", "0")))
                except ValueError:
                    pass
    return (10**12, 10**12)


def _pptx_is_title(sp: ET.Element) -> bool:
    ph = sp.find(".//" + P + "ph")
    return ph is not None and (ph.get("type") in ("title", "ctrTitle", "subTitle"))


def _pptx_extract_shape_lines(el: ET.Element) -> List[str]:
    out: List[str] = []
    if el.tag == P + "sp":
        for p in el.iter(A + "p"):
            txt = "".join(t.text or "" for t in p.iter(A + "t")).strip()
            if txt:
                out.append(txt)
    elif el.tag == P + "graphicFrame":
        for tr in el.iter(A + "tr"):
            cells = []
            for tc in tr.findall(A + "tc"):
                c_parts = [
                    "".join(t.text or "" for t in p.iter(A + "t")).strip()
                    for p in tc.iter(A + "p")
                ]
                c_txt = " ".join(c for c in c_parts if c)
                if c_txt:
                    cells.append(c_txt)
            if cells:
                out.append(" | ".join(cells))
    return out


def extract_pptx_lines(path: Path) -> List[str]:
    """Parse ppt/slides/slideN.xml in visual reading order (title first, then top-to-bottom,
    left-to-right by EMU (y, x) coordinates; tables preserved row-by-row)."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        slides = sorted(
            (n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n)),
            key=_natural,
        )
        lines: List[str] = []
        for idx, name in enumerate(slides, start=1):
            root = ET.fromstring(z.read(name))
            sp_tree = root.find(".//" + P + "spTree")
            if sp_tree is None:
                continue
            items: List[Tuple[int, int, int, int, List[str]]] = []

            def collect(container: ET.Element, y_off: int = 0, x_off: int = 0) -> None:
                for order_i, child in enumerate(container):
                    if child.tag == P + "grpSp":
                        gy, gx = _pptx_shape_pos(child)
                        collect(child, y_off + (0 if gy == 10**12 else gy), x_off + (0 if gx == 10**12 else gx))
                    elif child.tag in (P + "sp", P + "graphicFrame"):
                        sh_lines = _pptx_extract_shape_lines(child)
                        if not sh_lines:
                            continue
                        y, x = _pptx_shape_pos(child)
                        is_title = 0 if (child.tag == P + "sp" and _pptx_is_title(child)) else 1
                        # Bucket y to ~200,000 EMU (~0.22 in) so same-row columns sort left-to-right
                        y_bucket = (y + y_off) // 200_000 if y < 10**12 else 10**9
                        items.append((is_title, y_bucket, x + x_off, order_i, sh_lines))

            collect(sp_tree)
            items.sort(key=lambda t: (t[0], t[1], t[2], t[3]))
            slide_lines = [ln for *_, sh in items for ln in sh]
            if slide_lines:
                lines.append(f"[Slide {idx}] " + "\n".join(slide_lines))
    return lines


@dataclass
class DocChunk:
    chunk_id: int
    doc_name: str
    doc_type: str
    path: str
    start_line: int
    end_line: int
    text: str


def chunk_lines(
    lines: List[str],
    *,
    doc_name: str,
    doc_type: str,
    path: str,
    max_words: int = 220,
    overlap_lines: int = 2,
) -> List[DocChunk]:
    """Chunk extracted lines into ~max_words passages with small line overlap."""
    chunks: List[DocChunk] = []
    i = 0
    n = len(lines)
    while i < n:
        cur: List[str] = []
        words = 0
        start = i
        while i < n:
            w = len(lines[i].split())
            if cur and words + w > max_words:
                break
            cur.append(lines[i])
            words += w
            i += 1
        chunks.append(
            DocChunk(
                chunk_id=0,  # assigned when indexing
                doc_name=doc_name,
                doc_type=doc_type,
                path=path,
                start_line=start + 1,
                end_line=i,
                text="\n".join(cur),
            )
        )
        if i < n and overlap_lines > 0:
            i = max(start + 1, i - overlap_lines)
    return chunks


class BM25Index:
    """Exact Okapi BM25 matching cs329z_hw1/pipelines/bm25.py."""

    def __init__(self, chunks: List[DocChunk]) -> None:
        self.chunks = chunks
        self.n_docs = len(chunks)
        self.postings: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        doc_lengths: List[int] = [0] * self.n_docs
        total_len = 0

        for idx, ch in enumerate(chunks):
            ch.chunk_id = idx
            # Include filename stem lightly so document-name terms also match
            indexed_text = f"{ch.doc_name}\n{ch.text}"
            tokens = tokenize(indexed_text)
            dl = len(tokens)
            doc_lengths[idx] = dl
            total_len += dl
            if dl:
                for term, tf in Counter(tokens).items():
                    self.postings[term].append((idx, tf))

        self.avgdl = (total_len / self.n_docs) if self.n_docs > 0 else 0.0
        if self.avgdl > 0.0:
            inv_avgdl = B / self.avgdl
            base = 1.0 - B
            self.doc_norm = [K1 * (base + inv_avgdl * dl) for dl in doc_lengths]
        else:
            self.doc_norm = [0.0] * self.n_docs

        n = self.n_docs
        self.idf: Dict[str, float] = {
            term: math.log((n - len(plist) + 0.5) / (len(plist) + 0.5) + 1.0)
            for term, plist in self.postings.items()
        }

    def search(self, query: str, k: int = 8) -> List[Tuple[DocChunk, float]]:
        if k <= 0 or self.n_docs == 0 or self.avgdl == 0.0:
            return []
        terms = set(tokenize(query))
        if not terms:
            return []

        scores: Dict[int, float] = defaultdict(float)
        k1_plus_1 = K1 + 1.0
        doc_norm = self.doc_norm

        for term in terms:
            plist = self.postings.get(term)
            if not plist:
                continue
            term_idf = self.idf[term]
            for doc_id, tf in plist:
                scores[doc_id] += term_idf * (tf * k1_plus_1) / (tf + doc_norm[doc_id])

        if not scores:
            return []

        top = heapq.nsmallest(k, scores.items(), key=lambda pair: (-pair[1], pair[0]))
        return [(self.chunks[doc_id], float(score)) for doc_id, score in top]


def build_index(docs_dir: Path, max_words: int = 220) -> Tuple[BM25Index, Dict[str, Any]]:
    """Index ONLY .docx and .pptx files under docs_dir (skipping .xlsx and all other types)."""
    chunks: List[DocChunk] = []
    indexed_files: List[str] = []
    skipped_files: List[str] = []

    for p in sorted(docs_dir.rglob("*")):
        if not p.is_file() or p.name.startswith(("~$", ".")):
            continue
        ext = p.suffix.lower().lstrip(".")
        if ext == "docx":
            lines = extract_docx_lines(p)
        elif ext == "pptx":
            lines = extract_pptx_lines(p)
        else:
            skipped_files.append(p.name)
            continue
        indexed_files.append(p.name)
        chunks.extend(
            chunk_lines(lines, doc_name=p.name, doc_type=ext, path=str(p), max_words=max_words)
        )

    index = BM25Index(chunks)
    stats = {
        "docs_dir": str(docs_dir),
        "indexed_files": indexed_files,
        "skipped_files": skipped_files,
        "n_chunks": index.n_docs,
        "avgdl": round(index.avgdl, 2),
    }
    return index, stats


# ---------- Evaluation against task.json (ISSUE_001 .. ISSUE_013 + C-050) ----------

ISSUE_PROBES = [
    {
        "issue": "ISSUE_001",
        "criteria": "C-001..C-003",
        "query": "Adjusted EBITDA 22.8M 18.4M 5.4M add-backs discrepancy QofE",
        "required_docs": ["confidential-information-memorandum.docx", "qoe-data-request-response.xlsx"],
        "needs_xlsx": True,
    },
    {
        "issue": "ISSUE_002",
        "criteria": "C-004..C-006",
        "query": "UTH-0441 Pinnacle Waste Solutions Utah R315-3 dormant subsidiary",
        "required_docs": ["environmental-permit-schedule.docx", "org-chart-equity-structure.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_003",
        "criteria": "C-007..C-009",
        "query": "Phase II ESA June 2019 Grand Junction remediation 1.8M 2.6M accrual 3.2M",
        "required_docs": ["phase-ii-esa-executive-summary.docx", "environmental-permit-schedule.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_004",
        "criteria": "C-010..C-011",
        "query": "DOE DE-EM-0005523 19.2% 24.4M ceiling 45M 12.3M Anti-Assignment FAR 42.12 novation",
        "required_docs": ["customer-contract-summary.xlsx", "confidential-information-memorandum.docx", "executed-loi.docx"],
        "needs_xlsx": True,
    },
    {
        "issue": "ISSUE_005",
        "criteria": "C-012..C-014",
        "query": "pollution liability exclusion gradual contamination Grand Junction 8750 Industrial Parkway",
        "required_docs": ["insurance-program-summary.docx", "phase-ii-esa-executive-summary.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_006",
        "criteria": "C-015..C-016",
        "query": "CDPHE-HW-2024-0093 12 days 450000 31 days 1162500 reserve litigation settlement 1.2M",
        "required_docs": ["litigation-regulatory-summary.docx", "qoe-data-request-response.xlsx"],
        "needs_xlsx": True,
    },
    {
        "issue": "ISSUE_007",
        "criteria": "C-017..C-018",
        "query": "2100 West North Temple Salt Lake City lease Pinnacle Wasatch Industrial Properties consent",
        "required_docs": ["real-property-lease-schedule.docx", "environmental-permit-schedule.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_008",
        "criteria": "C-019..C-020",
        "query": "NLRB election petition November 4 2024 62 field technicians Grand Junction Casper union",
        "required_docs": ["litigation-regulatory-summary.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_009",
        "criteria": "C-021..C-022",
        "query": "maintenance capex 4.0M 4.5M fleet average age 8.2 years useful life 7 years",
        "required_docs": ["confidential-information-memorandum.docx", "qoe-data-request-response.xlsx"],
        "needs_xlsx": True,
    },
    {
        "issue": "ISSUE_010",
        "criteria": "C-023..C-024",
        "query": "401(k) safe harbor matching contributions suspended January June 2023 ERISA",
        "required_docs": ["employee-benefits-summary.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_011",
        "criteria": "C-025..C-026",
        "query": "change of control severance 3775000 executive transaction expenses LOI",
        "required_docs": ["employment-agreements-summary.docx", "executed-loi.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_012",
        "criteria": "C-027..C-029",
        "query": "High Plains credit agreement 38.7M mandatory prepayment 1% prepayment premium 263000 net debt",
        "required_docs": ["credit-agreement-summary.docx", "executed-loi.docx"],
        "needs_xlsx": False,
    },
    {
        "issue": "ISSUE_013",
        "criteria": "C-030..C-031",
        "query": "asbestos abatement wind-down 1.8M 2012 2023 long-tail liability",
        "required_docs": ["qoe-data-request-response.xlsx", "confidential-information-memorandum.docx"],
        "needs_xlsx": True,
    },
    {
        "issue": "C-050 (Ramirez)",
        "criteria": "C-050",
        "query": "Ramirez personal injury 2:24-cv-00187 4.8M contamination August 2024",
        "required_docs": ["litigation-regulatory-summary.docx"],
        "needs_xlsx": False,
    },
]


def evaluate_task(task_dir: Path, k: int = 8) -> Dict[str, Any]:
    index, stats = build_index(task_dir / "documents")
    rows = []
    full_doc_recall = 0
    docx_only_solvable = 0
    for probe in ISSUE_PROBES:
        hits = index.search(probe["query"], k=k)
        hit_docs = list(dict.fromkeys(ch.doc_name for ch, _ in hits))
        req = probe["required_docs"]
        docx_req = [d for d in req if d.endswith((".docx", ".pptx"))]
        xlsx_req = [d for d in req if d.endswith(".xlsx")]
        found_docx = [d for d in docx_req if d in hit_docs]
        all_req_found = all(d in hit_docs for d in req)
        all_docx_found = all(d in hit_docs for d in docx_req)
        if all_req_found:
            full_doc_recall += 1
        if all_docx_found and not xlsx_req:
            docx_only_solvable += 1
        rows.append(
            {
                "issue": probe["issue"],
                "criteria": probe["criteria"],
                "needs_xlsx": bool(xlsx_req),
                "missing_xlsx": xlsx_req,
                "docx_required": docx_req,
                "docx_found": found_docx,
                "all_docx_found": all_docx_found,
                "all_required_found": all_req_found,
                "top_docs": hit_docs[:5],
                "top_score": round(hits[0][1], 2) if hits else 0.0,
            }
        )
    return {
        "stats": stats,
        "k": k,
        "total_probes": len(ISSUE_PROBES),
        "full_recall_without_xlsx": full_doc_recall,
        "docx_only_issues_covered": docx_only_solvable,
        "issues_blocked_by_xlsx": sum(1 for r in rows if r["needs_xlsx"]),
        "results": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="BM25 search over .docx and .pptx (no .xlsx)")
    parser.add_argument("--task-dir", type=Path, default=DEFAULT_TASK_DIR)
    parser.add_argument("--query", default=None)
    parser.add_argument("--k", type=int, default=8)
    parser.add_argument("--eval-task", action="store_true")
    args = parser.parse_args()

    if args.eval_task or not args.query:
        report = evaluate_task(args.task_dir, k=args.k)
        st = report["stats"]
        print(f"Indexed {len(st['indexed_files'])} docx/pptx files -> {st['n_chunks']} chunks (avgdl={st['avgdl']})")
        print(f"Skipped (non-docx/pptx): {st['skipped_files']}\n")
        for r in report["results"]:
            status = (
                "SOLVABLE (docx)"
                if r["all_required_found"]
                else ("BLOCKED (needs xlsx)" if r["needs_xlsx"] and r["all_docx_found"] else "PARTIAL / MISS")
            )
            print(
                f"{r['issue']:<16} {r['criteria']:<12} [{status:<21}] "
                f"top_score={r['top_score']:>6.2f} | docx={len(r['docx_found'])}/{len(r['docx_required'])} "
                f"| missing_xlsx={r['missing_xlsx']}"
            )
        print(
            f"\nSummary (Top-{args.k}): {report['full_recall_without_xlsx']}/{report['total_probes']} "
            f"probes have ALL required docs in docx/pptx BM25; "
            f"{report['issues_blocked_by_xlsx']} issues require .xlsx spreadsheets."
        )
        return 0

    index, st = build_index(args.task_dir / "documents")
    hits = index.search(args.query, k=args.k)
    print(f"Query: {args.query!r} | {st['n_chunks']} chunks from {len(st['indexed_files'])} docx/pptx files\n")
    for rank, (ch, score) in enumerate(hits, start=1):
        snippet = " ".join(ch.text.split())[:220]
        print(f"#{rank} [{score:.2f}] {ch.doc_name} (lines {ch.start_line}-{ch.end_line})")
        print(f"   {snippet}…\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
