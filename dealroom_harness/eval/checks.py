"""Deterministic ($0) programmatic checks for dealroom deliverables and transcripts."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from dealroom_harness.types import CheckResult, SolverTaskInput

_DOC_REF_RE = re.compile(
    r"\b([A-Za-z0-9][A-Za-z0-9._() -]{0,120}\.(?:docx|xlsx|pptx|eml))\b",
    re.IGNORECASE,
)
_MD_HEADING_RE = re.compile(r"(?m)^#{1,6}\s+\S")
_MD_DOC_CITE_RE = re.compile(
    r"\b[A-Za-z0-9][A-Za-z0-9._() -]{0,120}\.(?:docx|xlsx|pptx|eml|pdf|txt)\b",
    re.IGNORECASE,
)
_LEAK_PATTERNS = (
    re.compile(r"task\.json", re.IGNORECASE),
    re.compile(r"\bmatch_criteria\b", re.IGNORECASE),
)

_RISK_CATEGORIES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("financial", ("financial",)),
    ("environmental", ("environmental",)),
    ("contractual/commercial", ("contractual", "commercial")),
    ("employment/labor", ("employment", "labor")),
    ("insurance", ("insurance",)),
    ("litigation", ("litigation",)),
)

_TRACKER_COLUMN_GROUPS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("issue", ("issue",)),
    ("category", ("category",)),
    ("description", ("description", "summary", "issue")),
    ("severity", ("severity",)),
    ("exposure", ("exposure", "amount")),
    ("source", ("source",)),
    ("recommended/action", ("recommended", "action")),
    ("status", ("status",)),
)


def extract_deliverable_text(path: str | Path) -> str:
    """Extract plain readable text from a .docx, .xlsx, .md, or .txt deliverable."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Deliverable not found: {p}")

    ext = p.suffix.lower()
    if ext == ".docx":
        from tools.bm25_docs import extract_docx_lines

        return "\n".join(extract_docx_lines(p))

    if ext == ".xlsx":
        from tools.xlsx_tools import parse_workbook

        sheets = parse_workbook(str(p))
        parts: List[str] = []
        for s in sheets:
            parts.append(f"=== Sheet: {s.name} ===")
            if s.maxr == 0 or s.maxc == 0:
                continue
            hr = s.detect_header_row()
            hdrs = s.headers(hr)
            if hdrs:
                parts.append("Headers: " + " | ".join(hdrs[c] for c in sorted(hdrs)))
            for r in range(1, s.maxr + 1):
                vals: List[str] = []
                for c in range(1, s.maxc + 1):
                    v = s.get(r, c)
                    if v is not None and str(v).strip() != "":
                        vals.append(str(v).strip())
                if vals:
                    parts.append(" | ".join(vals))
        return "\n".join(parts)

    return p.read_text(encoding="utf-8", errors="replace")


def _resolve_deliverable_path(
    logical_name: str,
    rel_name: str,
    written_files: Dict[str, str],
) -> Optional[Path]:
    for candidate_key in (logical_name, rel_name, Path(rel_name).name, Path(logical_name).name):
        if candidate_key in written_files and written_files[candidate_key]:
            return Path(written_files[candidate_key])
    # Fallback: match by basename of values
    targets = {Path(rel_name).name.lower(), Path(logical_name).name.lower()}
    for val in written_files.values():
        if val and Path(val).name.lower() in targets:
            return Path(val)
    return None


def _check_no_task_json_leak(transcript: Optional[List[Dict[str, Any]]]) -> CheckResult:
    if not transcript:
        return CheckResult(name="no_task_json_leak", passed=True, detail="No transcript provided.")
    leaks: List[str] = []
    for idx, event in enumerate(transcript):
        if not isinstance(event, dict):
            continue
        ev_type = str(event.get("type", "")).lower()
        # Inspect tool calls, their names/arguments, and any command strings
        if ev_type in ("tool_call", "tool", "call") or "args" in event or "arguments" in event:
            blob_parts = [
                str(event.get("name", "")),
                str(event.get("args", "")),
                str(event.get("arguments", "")),
                str(event.get("cmd", "")),
            ]
            blob = " ".join(blob_parts)
            for pat in _LEAK_PATTERNS:
                if pat.search(blob):
                    leaks.append(f"event[{idx}]({event.get('name', ev_type)}): matched {pat.pattern}")
                    break
    if leaks:
        return CheckResult(
            name="no_task_json_leak",
            passed=False,
            detail="Leak detected in transcript: " + "; ".join(leaks[:5]),
        )
    return CheckResult(
        name="no_task_json_leak",
        passed=True,
        detail=f"Checked {len(transcript)} transcript events; zero references to task.json or match_criteria.",
    )


def _match_tracker_columns(headers: Sequence[str]) -> Tuple[int, List[str]]:
    low_headers = [h.strip().lower() for h in headers if h and h.strip()]
    matched: List[str] = []
    used_for_issue = False
    for label, keywords in _TRACKER_COLUMN_GROUPS:
        if label == "description":
            found = any(("description" in h or "summary" in h) for h in low_headers)
            if not found:
                # Allow a distinct second column mentioning "issue" (or single if issue wasn't matched)
                issue_cols = [h for h in low_headers if "issue" in h]
                found = len(issue_cols) >= (2 if used_for_issue else 1)
        else:
            found = any(any(kw in h for kw in keywords) for h in low_headers)
            if label == "issue" and found:
                used_for_issue = True
        if found:
            matched.append(label)
    return len(matched), matched


def _collect_existing_vdr_names(documents_dir: str) -> Set[str]:
    root = Path(documents_dir)
    if not root.is_dir():
        return set()
    names: Set[str] = set()
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        names.add(p.name.lower())
        try:
            names.add(p.relative_to(root).as_posix().lower())
        except ValueError:
            pass
    return names


def _extract_cited_filenames(text: str, excluded_names: Set[str]) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for m in _DOC_REF_RE.finditer(text):
        raw = m.group(1).strip(" \t\r\n`'\".,;:()[]")
        # Keep just the trailing filename token when prose precedes a filename with spaces
        base = Path(raw).name.strip()
        # Handle greedily matched leading prose like "see executed-loi.docx" -> "executed-loi.docx"
        if " " in base:
            tail = base.split()[-1]
            if re.search(r"\.(?:docx|xlsx|pptx|eml)$", tail, re.IGNORECASE):
                base = tail
        # Strip surrounding punctuation/wrappers like "(qoe-data-request-response.xlsx)" or "`file.docx`"
        base = base.strip(" \t\r\n()[]{}<>`'\";:,")
        low = base.lower()
        if not low or low in excluded_names or low in seen:
            continue
        seen.add(low)
        out.append(base)
    return out


def run_deliverable_checks(
    task_input: SolverTaskInput,
    written_files: Dict[str, str],
    transcript: Optional[List[Dict[str, Any]]] = None,
) -> List[CheckResult]:
    """Run deterministic structural, grounding, and leakage checks on deliverables."""
    results: List[CheckResult] = []
    resolved: Dict[str, Path] = {}
    extracted_texts: Dict[str, str] = {}

    # 1. deliverables_exist
    missing: List[str] = []
    empty: List[str] = []
    for logical, rel in task_input.deliverables.items():
        path = _resolve_deliverable_path(logical, rel, written_files)
        if path is None or not path.is_file():
            missing.append(rel)
        elif path.stat().st_size <= 0:
            empty.append(rel)
        else:
            resolved[rel] = path
    if missing or empty:
        parts = []
        if missing:
            parts.append(f"missing={missing}")
        if empty:
            parts.append(f"empty={empty}")
        results.append(CheckResult("deliverables_exist", False, "; ".join(parts)))
    else:
        results.append(
            CheckResult(
                "deliverables_exist",
                True,
                f"All {len(task_input.deliverables)} deliverables exist and are non-empty.",
            )
        )

    # 2. no_task_json_leak
    results.append(_check_no_task_json_leak(transcript))

    # 3. Format-specific checks
    docx_targets = [rel for rel in task_input.deliverables.values() if rel.lower().endswith(".docx")]
    xlsx_targets = [rel for rel in task_input.deliverables.values() if rel.lower().endswith(".xlsx")]
    md_targets = [rel for rel in task_input.deliverables.values() if rel.lower().endswith(".md")]

    for rel in docx_targets:
        path = resolved.get(rel)
        if path is None:
            results.append(CheckResult("docx_valid_ooxml", False, f"{rel} not found on disk."))
            continue
        try:
            text = extract_deliverable_text(path)
        except Exception as exc:
            results.append(CheckResult("docx_valid_ooxml", False, f"{rel} failed to parse: {exc}"))
            continue
        extracted_texts[rel] = text
        low = text.lower()
        results.append(
            CheckResult(
                "docx_valid_ooxml",
                bool(text.strip()),
                f"{rel}: {len(text)} chars extracted." if text.strip() else f"{rel}: empty text.",
            )
        )

        has_to = "to:" in low
        has_from = "from:" in low
        has_re = ("re:" in low) or ("subject:" in low) or ("project" in low)
        results.append(
            CheckResult(
                "memo_header_present",
                has_to and has_from and has_re,
                f"to:={has_to}, from:={has_from}, re/subject/project={has_re}",
            )
        )

        has_exec = "executive summary" in low
        results.append(
            CheckResult(
                "memo_executive_summary",
                has_exec,
                "Found 'executive summary'." if has_exec else "Missing 'executive summary'.",
            )
        )

        found_cats = [
            name for name, kws in _RISK_CATEGORIES if any(kw in low for kw in kws)
        ]
        results.append(
            CheckResult(
                "memo_risk_categories",
                len(found_cats) >= 5,
                f"Found {len(found_cats)}/6 categories: {found_cats}",
            )
        )

        has_cleared = (
            ("non-issue" in low)
            or ("cleared" in low)
            or ("adequately addressed" in low)
        )
        results.append(
            CheckResult(
                "memo_cleared_section",
                has_cleared,
                "Found cleared/non-issue section marker." if has_cleared else "Missing cleared/non-issue section.",
            )
        )

    for rel in xlsx_targets:
        path = resolved.get(rel)
        if path is None:
            results.append(CheckResult("xlsx_valid_ooxml", False, f"{rel} not found on disk."))
            continue
        try:
            from tools.xlsx_tools import list_sheets

            meta = list_sheets(str(path))
            sheets = meta.get("sheets", [])
            valid_xlsx = len(sheets) >= 1 and any(int(s.get("rows", 0)) >= 2 for s in sheets)
            results.append(
                CheckResult(
                    "xlsx_valid_ooxml",
                    valid_xlsx,
                    f"{rel}: {len(sheets)} sheet(s), rows={[s.get('rows', 0) for s in sheets]}",
                )
            )
            extracted_texts[rel] = extract_deliverable_text(path)

            best_count = 0
            best_matched: List[str] = []
            all_headers: List[str] = []
            for s in sheets:
                hdrs = [str(h) for h in s.get("headers", [])]
                all_headers.extend(hdrs)
                cnt, matched = _match_tracker_columns(hdrs)
                if cnt > best_count:
                    best_count, best_matched = cnt, matched
            combined_cnt, combined_matched = _match_tracker_columns(all_headers)
            if combined_cnt > best_count:
                best_count, best_matched = combined_cnt, combined_matched

            results.append(
                CheckResult(
                    "tracker_required_columns",
                    best_count >= 6,
                    f"Matched {best_count}/8 required columns: {best_matched}",
                )
            )
        except Exception as exc:
            results.append(CheckResult("xlsx_valid_ooxml", False, f"{rel} failed to parse: {exc}"))

    for rel in md_targets:
        path = resolved.get(rel)
        if path is None:
            results.append(CheckResult("md_non_empty_structured", False, f"{rel} not found on disk."))
            continue
        text = extract_deliverable_text(path)
        extracted_texts[rel] = text
        headings = _MD_HEADING_RE.findall(text)
        cites = _MD_DOC_CITE_RE.findall(text)
        ok = bool(text.strip()) and len(headings) >= 3 and len(cites) >= 1
        results.append(
            CheckResult(
                "md_non_empty_structured",
                ok,
                f"{rel}: {len(headings)} headings, {len(cites)} document citations, {len(text)} chars.",
            )
        )

    # Extract any remaining deliverables not yet read (e.g., .txt)
    for rel, path in resolved.items():
        if rel not in extracted_texts:
            try:
                extracted_texts[rel] = extract_deliverable_text(path)
            except Exception:
                extracted_texts[rel] = ""

    # 4. citations_grounded
    excluded = {
        Path(name).name.lower()
        for k, v in task_input.deliverables.items()
        for name in (k, v)
    }
    excluded.update(Path(p).name.lower() for p in written_files.values() if p)
    existing_vdr = _collect_existing_vdr_names(task_input.documents_dir)

    combined_text = "\n".join(extracted_texts.values())
    cited = _extract_cited_filenames(combined_text, excluded)
    if not cited:
        results.append(
            CheckResult(
                "citations_grounded",
                True,
                "No explicit VDR filenames cited (0 invalid).",
            )
        )
    else:
        valid = [c for c in cited if c.lower() in existing_vdr]
        invalid = [c for c in cited if c.lower() not in existing_vdr]
        pct = 100.0 * len(valid) / len(cited)
        ok = len(invalid) == 0
        detail = f"{len(valid)}/{len(cited)} ({pct:.1f}%) cited filenames exist in VDR."
        if invalid:
            detail += f" Invalid: {invalid[:10]}"
        results.append(CheckResult("citations_grounded", ok, detail))

    return results
