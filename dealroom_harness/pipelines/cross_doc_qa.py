"""Pipeline 4: Bounded 3-hop cross-document discrepancy and omission verifier."""

from __future__ import annotations

import json
import re
from typing import Any, Callable, Dict, List, Optional, Set

from dealroom_harness.data import verify_quote_in_text
from dealroom_harness.llm import OutputTruncated, split_thinking
from dealroom_harness.types import (
    DealBaselineCard,
    DocRecord,
    DocWindow,
    FindingRecord,
    LMCallable,
    Message,
    SearchResult,
    TriageCard,
)

VALID_STATUSES = {"confirmed_red_flag", "cleared_non_issue", "unsubstantiated"}
VALID_SEVERITIES = {"Critical", "High", "Medium", "Low"}

_QA_SYSTEM_PROMPT = """You are a senior M&A due diligence attorney performing cross-document verification.

At each turn respond with ONLY ONE valid JSON object — choose one action:
1. Search the data room:
   {"action": "search", "query": "specific terms, IDs, or clauses"}
2. Read a document window (1-indexed start_line):
   {"action": "read", "doc_id": "exact/rel/path.docx", "start_line": 1}
3. Conclude your verification:
   {
     "action": "conclude",
     "title": "Concise finding title",
     "status": "confirmed_red_flag" | "cleared_non_issue" | "unsubstantiated",
     "category": "Financial/Valuation" | "Environmental/Regulatory" | "Contractual/Commercial" | "Employment/Labor" | "Insurance" | "Litigation" | "Corporate/Governance" | "IP/Technology" | "Tax" | "Other",
     "severity": "Critical" | "High" | "Medium" | "Low",
     "summary": "Evidence-grounded synthesis cross-referencing conflicting or confirming documents",
     "financial_exposure": "Quantified dollar/range and valuation/net-debt impact",
     "exposure_usd": null,
     "support_docs": ["only doc_ids you actually retrieved"],
     "quotes": [{"doc_id": "exact/doc_id", "location": "Section/Row", "quote": "exact verbatim quote"}],
     "recommended_action": "Concrete pre-signing deliverable, closing condition, escrow, indemnity, or price adjustment",
     "open_questions": "Any unresolved item requiring management/counsel confirmation"
   }

Rules:
- Cite ONLY doc_ids you actually retrieved via search or read in this session.
- Copy verbatim quotes exactly from retrieved text.
- Mark harmless distractors (timely renewals, standard commercial TFC clauses, automatic copyright vesting, normal appraisals) as "cleared_non_issue" rather than red flags."""

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def _extract_json_obj(raw: str) -> Optional[Dict[str, Any]]:
    if not raw or not raw.strip():
        return None
    _, visible = split_thinking(raw)
    text = visible.strip() if visible.strip() else raw.strip()
    candidates = [text]
    for m in _FENCE_RE.finditer(text):
        candidates.insert(0, m.group(1).strip())
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start : end + 1])

    for cand in candidates:
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict):
                return obj
        except (ValueError, TypeError):
            continue
    return None


def _clean_support(
    raw_docs: Any,
    seen_doc_ids: Set[str],
    docs_by_id: Dict[str, DocRecord],
) -> List[str]:
    """Deterministically restrict support_docs to doc_ids that exist AND were seen in retrieval."""
    if not isinstance(raw_docs, list):
        return []
    allowed = {d for d in seen_doc_ids if d in docs_by_id}
    by_basename: Dict[str, List[str]] = {}
    for did in allowed:
        base = did.rsplit("/", 1)[-1].lower()
        by_basename.setdefault(base, []).append(did)

    cleaned: List[str] = []
    seen_out: Set[str] = set()
    for item in raw_docs:
        if not isinstance(item, str):
            continue
        cand = item.strip()
        resolved: Optional[str] = None
        if cand in allowed:
            resolved = cand
        else:
            matches = by_basename.get(cand.rsplit("/", 1)[-1].lower(), [])
            if len(matches) == 1:
                resolved = matches[0]
        if resolved and resolved not in seen_out:
            seen_out.add(resolved)
            cleaned.append(resolved)
    return cleaned


def _verify_quotes(
    raw_quotes: Any,
    seen_doc_ids: Set[str],
    docs_by_id: Dict[str, DocRecord],
) -> List[Dict[str, str]]:
    if not isinstance(raw_quotes, list):
        return []
    allowed = {d for d in seen_doc_ids if d in docs_by_id}
    verified: List[Dict[str, str]] = []
    for item in raw_quotes:
        if not isinstance(item, dict):
            continue
        doc_id = str(item.get("doc_id") or "").strip()
        quote = str(item.get("quote") or "").strip()
        location = str(item.get("location") or "").strip()
        if not doc_id or not quote or doc_id not in allowed:
            continue
        if verify_quote_in_text(quote, docs_by_id[doc_id].text):
            verified.append({"doc_id": doc_id, "location": location, "quote": quote})
    return verified


def _parse_exposure_usd(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        s = val.replace("$", "").replace(",", "").strip()
        if not s:
            return None
        try:
            return float(s)
        except ValueError:
            return None
    return None


def _normalize_severity(raw: Any) -> str:
    s = str(raw or "Medium").strip().capitalize()
    return s if s in VALID_SEVERITIES else "Medium"


def _normalize_status(raw: Any) -> str:
    s = str(raw or "unsubstantiated").strip().lower()
    return s if s in VALID_STATUSES else "unsubstantiated"


def build_verification_questions(
    baseline: DealBaselineCard,
    triage_cards: List[TriageCard],
    manifest: Dict[str, Any],
) -> List[str]:
    """Generate deduplicated cross-document verification questions from triage + baseline + manifest."""
    questions: List[str] = []
    seen_norm: Set[str] = set()

    def _add(q: str) -> None:
        cleaned = re.sub(r"\s+", " ", q).strip()
        key = cleaned.lower()
        if cleaned and key not in seen_norm:
            seen_norm.add(key)
            questions.append(cleaned)

    for card in triage_cards:
        if card.classification not in ("candidate_red_flag", "cross_check_needed"):
            continue
        detail_bits: List[str] = []
        if card.title:
            detail_bits.append(card.title)
        if card.numbers:
            detail_bits.append("values: " + ", ".join(card.numbers[:4]))
        if card.entities:
            detail_bits.append("entities: " + ", ".join(card.entities[:3]))
        detail = "; ".join(detail_bits) or card.reason or card.risk_category
        _add(
            f"Verify '{detail}' flagged in {card.doc_id} ({card.risk_category}) against "
            f"governing deal documents, schedules, and related records to confirm whether it is a "
            f"material red flag or cleared non-issue."
        )

    for claim in baseline.headline_claims[:8]:
        _add(
            f"Cross-check headline management claim '{claim}' against underlying supporting "
            f"schedules, contracts, and summaries for discrepancies or omissions."
        )

    if not questions:
        gs = (manifest or {}).get("global_signals") or {}
        for ident in (gs.get("top_identifiers") or [])[:5]:
            raw_id = ident.get("id") if isinstance(ident, dict) else str(ident)
            if raw_id:
                _add(
                    f"Cross-check identifier {raw_id} across all data room documents for "
                    f"transfer, consent, expiration, or compliance issues."
                )

    return questions


def _format_search_results(hits: List[SearchResult]) -> str:
    if not hits:
        return "Search returned 0 results."
    lines: List[str] = []
    for i, h in enumerate(hits, start=1):
        lines.append(
            f"[{i}] doc_id={h['doc_id']} | start_line={h['start_line']} | "
            f"score={h['score']:.2f}\n{h['snippet']}"
        )
    return "\n\n".join(lines)


def _format_doc_window(win: DocWindow) -> str:
    return (
        f"Document {win['doc_id']} (lines {win['start_line']}-{win['end_line']} "
        f"of {win['total_lines']}):\n{win['text']}"
    )


def _build_finding_from_obj(
    obj: Dict[str, Any],
    *,
    issue_id: str,
    question: str,
    seen_doc_ids: Set[str],
    docs_by_id: Dict[str, DocRecord],
) -> FindingRecord:
    support = _clean_support(obj.get("support_docs"), seen_doc_ids, docs_by_id)
    verified_quotes = _verify_quotes(obj.get("quotes"), seen_doc_ids, docs_by_id)
    return FindingRecord(
        issue_id=issue_id,
        title=str(obj.get("title") or question[:100]).strip(),
        status=_normalize_status(obj.get("status")),
        category=str(obj.get("category") or "Other").strip(),
        severity=_normalize_severity(obj.get("severity")),
        summary=str(obj.get("summary") or "").strip(),
        financial_exposure=str(obj.get("financial_exposure") or "").strip(),
        exposure_usd=_parse_exposure_usd(obj.get("exposure_usd")),
        support_docs=support,
        verified_quotes=verified_quotes,
        recommended_action=str(obj.get("recommended_action") or "").strip(),
        open_questions=str(obj.get("open_questions") or "").strip(),
    )


def verify_cross_doc(
    question: str,
    search_fn: Callable[[str, int], List[SearchResult]],
    read_fn: Callable[[str, int], DocWindow],
    docs_by_id: Dict[str, DocRecord],
    lm: LMCallable,
    hop_budget: int = 3,
    issue_id: str = "RF-00",
) -> FindingRecord:
    """Run bounded multi-hop cross-document verification (default `hop_budget=3`).

    Enforces:
      - At most `hop_budget` search/read tool steps
      - `support_docs` deterministically filtered to retrieved `doc_id`s in `docs_by_id`
      - Quotes verified via `verify_quote_in_text`
      - Never raises on malformed, empty, or truncated LM responses
    """
    budget = max(1, int(hop_budget))
    seen_doc_ids: Set[str] = set()
    hops_used = 0

    messages: List[Message] = [
        {"role": "system", "content": _QA_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Verification question: {question}\n"
                f"You have a maximum of {budget} search/read hop(s) before concluding."
            ),
        },
    ]

    last_raw = ""
    while hops_used < budget:
        try:
            raw = lm(messages)
        except OutputTruncated as exc:
            obj = _extract_json_obj(exc.text or "")
            if obj and str(obj.get("action") or "").lower() == "conclude":
                return _build_finding_from_obj(
                    obj,
                    issue_id=issue_id,
                    question=question,
                    seen_doc_ids=seen_doc_ids,
                    docs_by_id=docs_by_id,
                )
            return FindingRecord(
                issue_id=issue_id,
                title=question[:100],
                status="unsubstantiated",
                category="Other",
                severity="Low",
                summary=f"Verification output truncated before conclusion. {(exc.text or '')[:400]}".strip(),
                support_docs=sorted(d for d in seen_doc_ids if d in docs_by_id),
            )
        except Exception as exc:
            return FindingRecord(
                issue_id=issue_id,
                title=question[:100],
                status="unsubstantiated",
                category="Other",
                severity="Low",
                summary=f"Verification failed safely: {type(exc).__name__}: {exc}",
                support_docs=sorted(d for d in seen_doc_ids if d in docs_by_id),
            )

        last_raw = raw or ""
        obj = _extract_json_obj(last_raw)
        if obj is None:
            return FindingRecord(
                issue_id=issue_id,
                title=question[:100],
                status="unsubstantiated",
                category="Other",
                severity="Low",
                summary=(
                    "Unable to parse structured verification response. "
                    + last_raw.strip()[:400]
                ).strip(),
                support_docs=sorted(d for d in seen_doc_ids if d in docs_by_id),
            )

        action = str(obj.get("action") or "").strip().lower()
        if action == "conclude" or (not action and "status" in obj):
            return _build_finding_from_obj(
                obj,
                issue_id=issue_id,
                question=question,
                seen_doc_ids=seen_doc_ids,
                docs_by_id=docs_by_id,
            )

        hops_used += 1
        messages.append({"role": "assistant", "content": last_raw})

        if action == "search":
            query = str(obj.get("query") or question).strip()
            try:
                hits = search_fn(query, 8)
                for h in hits:
                    did = h.get("doc_id")
                    if did:
                        seen_doc_ids.add(did)
                obs = _format_search_results(hits)
            except Exception as exc:
                obs = f"Search error: {type(exc).__name__}: {exc}"
        elif action == "read":
            doc_id = str(obj.get("doc_id") or "").strip()
            try:
                start_line = int(obj.get("start_line") or 1)
            except (ValueError, TypeError):
                start_line = 1
            try:
                win = read_fn(doc_id, start_line)
                if win.get("doc_id"):
                    seen_doc_ids.add(win["doc_id"])
                obs = _format_doc_window(win)
            except (LookupError, ValueError) as exc:
                obs = f"Read error for doc_id={doc_id!r}: {exc}"
            except Exception as exc:
                obs = f"Read error: {type(exc).__name__}: {exc}"
        else:
            obs = f"Unknown action {action!r}. Respond with search, read, or conclude JSON."

        remaining = budget - hops_used
        if remaining > 0:
            messages.append(
                {
                    "role": "user",
                    "content": f"Observation:\n{obs}\n\nHops remaining: {remaining}.",
                }
            )
        else:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Observation:\n{obs}\n\n"
                        "Hop budget exhausted (0 hops remaining). "
                        "You MUST now respond with {\"action\": \"conclude\", ...} JSON using ONLY retrieved evidence."
                    ),
                }
            )

    # Final forced conclude step after hop_budget search/read hops.
    try:
        raw = lm(messages)
    except OutputTruncated as exc:
        raw = exc.text or ""
    except Exception as exc:
        return FindingRecord(
            issue_id=issue_id,
            title=question[:100],
            status="unsubstantiated",
            category="Other",
            severity="Low",
            summary=f"Final conclusion call failed safely: {type(exc).__name__}: {exc}",
            support_docs=sorted(d for d in seen_doc_ids if d in docs_by_id),
        )

    obj = _extract_json_obj(raw or "")
    if obj is not None:
        return _build_finding_from_obj(
            obj,
            issue_id=issue_id,
            question=question,
            seen_doc_ids=seen_doc_ids,
            docs_by_id=docs_by_id,
        )

    return FindingRecord(
        issue_id=issue_id,
        title=question[:100],
        status="unsubstantiated",
        category="Other",
        severity="Low",
        summary=(
            f"Hop budget ({budget}) exhausted without parseable conclude JSON. "
            + (raw or "").strip()[:400]
        ).strip(),
        support_docs=sorted(d for d in seen_doc_ids if d in docs_by_id),
    )
