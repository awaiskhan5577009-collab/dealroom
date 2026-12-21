"""Deterministic ($0, pure stdlib) tests for Part 3 eval harness, adapters, and show."""

from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List

from dealroom_harness.eval.checks import extract_deliverable_text, run_deliverable_checks
from dealroom_harness.eval.judge import judge_criteria, summarize_verdicts
from dealroom_harness.eval.record import load_run_record, save_run_record
from dealroom_harness.eval.runner import (
    DEFAULT_TASKS_ROOT,
    _write_minimal_docx,
    _write_minimal_xlsx,
    discover_tasks,
    evaluate_task,
    rescore_run,
)
from dealroom_harness.types import CriterionSpec, EvalAnswerKey, Message, SolverTaskInput

RIDGELINE_TASK_JSON = (
    DEFAULT_TASKS_ROOT / "corporate-ma" / "review-data-room-red-flag-review" / "task.json"
)
RIDGELINE_DOCS_DIR = RIDGELINE_TASK_JSON.parent / "documents"


class _FakeScriptedLM:
    """Minimal deterministic scripted LM callable ($0, zero external deps)."""

    def __init__(self, handler) -> None:
        self._handler = handler
        self.calls: List[List[Message]] = []

    def __call__(self, messages: List[Message]) -> str:
        self.calls.append(messages)
        return self._handler(messages, len(self.calls) - 1)


def _extract_batch_ids(prompt: str) -> List[str]:
    marker = "CRITERIA TO GRADE"
    idx = prompt.find(marker)
    sub = prompt[idx:] if idx != -1 else prompt
    return re.findall(r'"id":\s*"(C-\d+)"', sub)


def _load_ridgeline_key() -> EvalAnswerKey:
    raw = json.loads(RIDGELINE_TASK_JSON.read_text(encoding="utf-8"))
    criteria = [
        CriterionSpec(
            id=c["id"],
            title=c["title"],
            deliverables=list(c["deliverables"]),
            match_criteria=c["match_criteria"],
        )
        for c in raw["criteria"]
    ]
    return EvalAnswerKey(
        task_id="corporate-ma/review-data-room-red-flag-review",
        title=raw["title"],
        deliverables=dict(raw["deliverables"]),
        criteria=criteria,
    )


def _make_ridgeline_input() -> SolverTaskInput:
    return SolverTaskInput(
        task_id="corporate-ma/review-data-room-red-flag-review",
        title="Review Data Room",
        work_type="review",
        tags=["due-diligence"],
        instructions="Prepare red-flag-memo.docx and red-flag-tracker.xlsx",
        deliverables={
            "red-flag-memo.docx": "red-flag-memo.docx",
            "red-flag-tracker.xlsx": "red-flag-tracker.xlsx",
        },
        documents_dir=str(RIDGELINE_DOCS_DIR),
    )


class TestChecks(unittest.TestCase):
    def test_valid_docx_and_xlsx_pass_all_checks(self) -> None:
        task_input = _make_ridgeline_input()
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            tracker = Path(tmp) / "red-flag-tracker.xlsx"
            _write_minimal_docx(
                memo,
                [
                    "TO: Sycamore Capital Partners",
                    "FROM: Thornfield & Associates LLP",
                    "RE: Project Ridgeline Due Diligence",
                    "Executive Summary",
                    "Key findings across financial, environmental, contractual, employment, insurance, and litigation risk categories.",
                    "See confidential-information-memorandum.docx, qoe-data-request-response.xlsx, and executed-loi.docx.",
                    "Summary also cross-referenced in red-flag-tracker.xlsx.",
                    "Non-Issues / Cleared Diligence Items",
                    "Wyoming permit renewal is timely filed and adequately addressed.",
                ],
            )
            _write_minimal_xlsx(
                tracker,
                "Red Flag Tracker",
                [
                    [
                        "Issue Number",
                        "Risk Category",
                        "Description",
                        "Severity",
                        "Estimated Financial Exposure",
                        "Source Document(s)",
                        "Recommended Action",
                        "Status",
                    ],
                    [
                        "ISSUE_001",
                        "Financial/Valuation",
                        "Unreconciled $1.0M Adjusted EBITDA discrepancy",
                        "Critical",
                        "$8.0M-$9.0M EV impact",
                        "confidential-information-memorandum.docx; qoe-data-request-response.xlsx",
                        "Reconcile prior to finalizing valuation",
                        "Open",
                    ],
                ],
            )
            clean_transcript = [
                {"type": "tool_call", "name": "search_room", "args": {"query": "UTH-0441"}},
                {"type": "tool_result", "name": "search_room", "status": "ok", "content": "hit"},
            ]
            checks = run_deliverable_checks(
                task_input,
                {"red-flag-memo.docx": str(memo), "red-flag-tracker.xlsx": str(tracker)},
                transcript=clean_transcript,
            )
            by_name = {c.name: c for c in checks}
            for c in checks:
                self.assertTrue(c.passed, f"Expected {c.name} to pass, got detail={c.detail}")
            self.assertIn("citations_grounded", by_name)
            self.assertIn("100.0%", by_name["citations_grounded"].detail)
            self.assertIn("no_task_json_leak", by_name)

    def test_invalid_deliverables_and_hallucinated_citation_fail(self) -> None:
        task_input = _make_ridgeline_input()
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            tracker = Path(tmp) / "red-flag-tracker.xlsx"
            _write_minimal_docx(
                memo,
                [
                    "Short stub memo without header or categories.",
                    "Fabricated cite: nonexistent-side-letter-2099.docx",
                ],
            )
            _write_minimal_xlsx(tracker, "OnlyOne", [["Note"], ["Only one column"]])
            checks = run_deliverable_checks(
                task_input,
                {"red-flag-memo.docx": str(memo), "red-flag-tracker.xlsx": str(tracker)},
            )
            by_name = {c.name: c for c in checks}
            self.assertTrue(by_name["deliverables_exist"].passed)
            self.assertFalse(by_name["memo_header_present"].passed)
            self.assertFalse(by_name["memo_executive_summary"].passed)
            self.assertFalse(by_name["memo_risk_categories"].passed)
            self.assertFalse(by_name["memo_cleared_section"].passed)
            self.assertFalse(by_name["tracker_required_columns"].passed)
            self.assertFalse(by_name["citations_grounded"].passed)
            self.assertIn("nonexistent-side-letter-2099.docx", by_name["citations_grounded"].detail)

    def test_missing_and_corrupt_deliverables_fail(self) -> None:
        task_input = _make_ridgeline_input()
        with tempfile.TemporaryDirectory() as tmp:
            corrupt_docx = Path(tmp) / "red-flag-memo.docx"
            corrupt_docx.write_text("not a zip archive", encoding="utf-8")
            checks = run_deliverable_checks(
                task_input,
                {"red-flag-memo.docx": str(corrupt_docx)},
            )
            by_name = {c.name: c for c in checks}
            self.assertFalse(by_name["deliverables_exist"].passed)
            self.assertFalse(by_name["docx_valid_ooxml"].passed)
            self.assertFalse(by_name["xlsx_valid_ooxml"].passed)

    def test_no_task_json_leak_detects_transcript_access(self) -> None:
        task_input = _make_ridgeline_input()
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            tracker = Path(tmp) / "red-flag-tracker.xlsx"
            _write_minimal_docx(memo, ["Simple memo"])
            _write_minimal_xlsx(tracker, "S", [["A"], ["B"]])
            leaked_transcript = [
                {"type": "tool_call", "name": "run_terminal", "args": {"cmd": "cat ../task.json"}},
            ]
            checks = run_deliverable_checks(
                task_input,
                {"red-flag-memo.docx": str(memo), "red-flag-tracker.xlsx": str(tracker)},
                transcript=leaked_transcript,
            )
            leak_check = next(c for c in checks if c.name == "no_task_json_leak")
            self.assertFalse(leak_check.passed)

            leaked_criteria = [
                {"type": "tool_call", "name": "search_room", "args": {"query": "match_criteria"}},
            ]
            checks2 = run_deliverable_checks(
                task_input,
                {"red-flag-memo.docx": str(memo), "red-flag-tracker.xlsx": str(tracker)},
                transcript=leaked_criteria,
            )
            leak_check2 = next(c for c in checks2 if c.name == "no_task_json_leak")
            self.assertFalse(leak_check2.passed)

    def test_markdown_deliverable_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs_dir = Path(tmp) / "docs"
            docs_dir.mkdir()
            (docs_dir / "merger-agreement.docx").write_text("stub", encoding="utf-8")
            md = Path(tmp) / "red-flags-report.md"
            md.write_text(
                "# Red Flags Report\n\n## Executive Summary\nTop issue.\n\n## Detailed Findings\nSee merger-agreement.docx.\n",
                encoding="utf-8",
            )
            task_input = SolverTaskInput(
                task_id="diligence/sample",
                title="Sample",
                work_type="review",
                tags=[],
                instructions="Write red-flags-report.md",
                deliverables={"red-flags-report.md": "red-flags-report.md"},
                documents_dir=str(docs_dir),
            )
            checks = run_deliverable_checks(task_input, {"red-flags-report.md": str(md)})
            by_name = {c.name: c for c in checks}
            self.assertTrue(by_name["md_non_empty_structured"].passed)
            self.assertTrue(by_name["citations_grounded"].passed)
            self.assertIn("merger-agreement.docx", extract_deliverable_text(md))


class TestJudgeAndSummary(unittest.TestCase):
    def test_batching_on_uniform_50_criteria_takes_10_calls(self) -> None:
        uniform_criteria = [
            CriterionSpec(
                id=f"C-{i:03d}",
                title=f"ISSUE_{i:03d}: Sample",
                deliverables=["red-flag-memo.docx"],
                match_criteria="PASS if present.",
            )
            for i in range(1, 51)
        ]
        key = EvalAnswerKey(
            task_id="uniform-50",
            title="Uniform 50",
            deliverables={"red-flag-memo.docx": "red-flag-memo.docx"},
            criteria=uniform_criteria,
        )
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            _write_minimal_docx(memo, ["All findings here."])

            def handler(messages: List[Message], call_idx: int) -> str:
                ids = _extract_batch_ids(messages[-1]["content"])
                return json.dumps(
                    {
                        "verdicts": [
                            {"id": cid, "passed": True, "evidence": "All findings", "reason": "Met."}
                            for cid in ids
                        ]
                    }
                )

            lm = _FakeScriptedLM(handler)
            verdicts = judge_criteria(key, {"red-flag-memo.docx": str(memo)}, lm, batch_size=5)
            self.assertEqual(len(lm.calls), 10)
            self.assertEqual(len(verdicts), 50)
            self.assertTrue(all(v.passed for v in verdicts))

    def test_ridgeline_50_criteria_grouping_and_summary_breakdown(self) -> None:
        key = _load_ridgeline_key()
        self.assertEqual(len(key.criteria), 50)
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            tracker = Path(tmp) / "red-flag-tracker.xlsx"
            _write_minimal_docx(memo, ["Ridgeline memo text."])
            _write_minimal_xlsx(tracker, "Tracker", [["Issue"], ["ISSUE_001"]])

            # Pass first 20 ISSUE_ criteria, 3 of 4 DISTRACTOR_ criteria, 10 of 15 remaining
            issue_ids = [c.id for c in key.criteria if c.title.startswith("ISSUE_")]
            dist_ids = [c.id for c in key.criteria if c.title.startswith("DISTRACTOR_")]
            other_ids = [
                c.id
                for c in key.criteria
                if not c.title.startswith("ISSUE_") and not c.title.startswith("DISTRACTOR_")
            ]
            pass_ids = set(issue_ids[:20]) | set(dist_ids[:3]) | set(other_ids[:10])

            def handler(messages: List[Message], call_idx: int) -> str:
                ids = _extract_batch_ids(messages[-1]["content"])
                payload = {
                    "verdicts": [
                        {
                            "id": cid,
                            "passed": cid in pass_ids,
                            "evidence": "quote" if cid in pass_ids else "",
                            "reason": "ok" if cid in pass_ids else "missing",
                        }
                        for cid in ids
                    ]
                }
                # Wrap every other reply in markdown json fences to test resilient parsing
                text = json.dumps(payload)
                return f"```json\n{text}\n```" if call_idx % 2 == 0 else text

            lm = _FakeScriptedLM(handler)
            verdicts = judge_criteria(
                key,
                {"red-flag-memo.docx": str(memo), "red-flag-tracker.xlsx": str(tracker)},
                lm,
                batch_size=5,
            )
            # 47 memo-only -> 10 batches, 2 tracker-only -> 1 batch, 1 both -> 1 batch => 12 calls
            self.assertEqual(len(lm.calls), 12)
            self.assertEqual([v.id for v in verdicts], [c.id for c in key.criteria])

            summary = summarize_verdicts(verdicts)
            self.assertEqual(summary["total"], 50)
            self.assertEqual(summary["passed"], 33)
            self.assertEqual(summary["issue_recall"]["total"], len(issue_ids))
            self.assertEqual(summary["issue_recall"]["passed"], 20)
            self.assertEqual(summary["distractor_precision"]["total"], 4)
            self.assertEqual(summary["distractor_precision"]["passed"], 3)
            self.assertEqual(summary["structure_and_quant"]["total"], 15)
            self.assertEqual(summary["structure_and_quant"]["passed"], 10)

    def test_eval_slice_and_env_var(self) -> None:
        key = _load_ridgeline_key()
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            _write_minimal_docx(memo, ["Slice memo."])

            def handler(messages: List[Message], call_idx: int) -> str:
                ids = _extract_batch_ids(messages[-1]["content"])
                return json.dumps(
                    {"verdicts": [{"id": cid, "passed": False, "evidence": "", "reason": "nope"} for cid in ids]}
                )

            lm = _FakeScriptedLM(handler)
            verdicts = judge_criteria(key, {"red-flag-memo.docx": str(memo)}, lm, eval_slice=7, batch_size=5)
            self.assertEqual(len(verdicts), 7)
            self.assertEqual(len(lm.calls), 2)

            prev = os.environ.get("DEALROOM_EVAL_SLICE")
            os.environ["DEALROOM_EVAL_SLICE"] = "5"
            try:
                lm2 = _FakeScriptedLM(handler)
                verdicts2 = judge_criteria(key, {"red-flag-memo.docx": str(memo)}, lm2, batch_size=5)
                self.assertEqual(len(verdicts2), 5)
                self.assertEqual(len(lm2.calls), 1)
            finally:
                if prev is None:
                    os.environ.pop("DEALROOM_EVAL_SLICE", None)
                else:
                    os.environ["DEALROOM_EVAL_SLICE"] = prev

    def test_malformed_and_partial_judge_replies_never_raise(self) -> None:
        key = _load_ridgeline_key()
        with tempfile.TemporaryDirectory() as tmp:
            memo = Path(tmp) / "red-flag-memo.docx"
            _write_minimal_docx(memo, ["Memo."])

            def handler(messages: List[Message], call_idx: int) -> str:
                if call_idx == 0:
                    return "Sorry, I cannot comply and here is no JSON at all."
                # Truncated partial JSON containing only C-006
                return '{"verdicts": [{"id": "C-006", "passed": true, "evidence": "linked", "reason": "ok"}, {"id": "C-007", "passed":'

            lm = _FakeScriptedLM(handler)
            verdicts = judge_criteria(key, {"red-flag-memo.docx": str(memo)}, lm, eval_slice=8, batch_size=5)
            self.assertEqual(len(verdicts), 8)
            by_id = {v.id: v for v in verdicts}
            self.assertFalse(by_id["C-001"].passed)
            self.assertEqual(by_id["C-001"].reason, "Judge reply could not be parsed.")
            self.assertTrue(by_id["C-006"].passed)
            self.assertFalse(by_id["C-007"].passed)
            self.assertEqual(by_id["C-007"].reason, "Judge reply could not be parsed.")


class TestRecordRunnerAndLazyImports(unittest.TestCase):
    def test_record_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rec_path = save_run_record(Path(tmp) / "run-1" / "task-a", {"ok": True, "score": 42})
            self.assertTrue(rec_path.is_file())
            loaded = load_run_record(rec_path)
            self.assertEqual(loaded, {"ok": True, "score": 42})
            loaded_from_dir = load_run_record(rec_path.parent)
            self.assertEqual(loaded_from_dir, {"ok": True, "score": 42})

    def test_discover_tasks_finds_all_12(self) -> None:
        tasks = discover_tasks(DEFAULT_TASKS_ROOT)
        self.assertEqual(len(tasks), 12)
        self.assertTrue(any("review-data-room-red-flag-review" in str(p) for p in tasks))

    def test_baseline_empty_and_rescore_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs_dir = Path(tmp) / "runs"

            def fail_judge(messages: List[Message], call_idx: int) -> str:
                ids = _extract_batch_ids(messages[-1]["content"])
                return json.dumps(
                    {"verdicts": [{"id": cid, "passed": False, "evidence": "", "reason": "Empty stub."} for cid in ids]}
                )

            rec = evaluate_task(
                RIDGELINE_TASK_JSON,
                run_id="baseline-test",
                tasks_root=DEFAULT_TASKS_ROOT,
                runs_dir=runs_dir,
                baseline_empty=True,
                judge_lm=_FakeScriptedLM(fail_judge),
            )
            self.assertEqual(rec["summary"]["total"], 50)
            self.assertEqual(rec["summary"]["passed"], 0)
            self.assertEqual(rec["mode"], "baseline_empty")
            self.assertTrue(Path(rec["record_path"]).is_file())

            # Rescore the saved run directory with a judge that passes C-001 only
            def pass_one_judge(messages: List[Message], call_idx: int) -> str:
                ids = _extract_batch_ids(messages[-1]["content"])
                return json.dumps(
                    {
                        "verdicts": [
                            {"id": cid, "passed": cid == "C-001", "evidence": "", "reason": "rescore"}
                            for cid in ids
                        ]
                    }
                )

            rescored = rescore_run(Path(rec["record_path"]).parent, judge_lm=_FakeScriptedLM(pass_one_judge))
            self.assertEqual(rescored["summary"]["total"], 50)
            self.assertEqual(rescored["summary"]["passed"], 1)
            reloaded = load_run_record(Path(rec["record_path"]))
            self.assertEqual(reloaded["summary"]["passed"], 1)

    def test_adapters_and_show_import_cleanly(self) -> None:
        import dealroom_harness.adapters as adapters
        import dealroom_harness.show as show

        self.assertTrue(callable(adapters.run_solve_task))
        self.assertTrue(callable(adapters.run_bm25_build))
        self.assertTrue(callable(adapters.run_agent_session))
        self.assertTrue(callable(show.main))

    def test_full_e2e_solve_task_and_evaluate(self) -> None:
        """Full zero-leakage end-to-end test: Part 1 pipelines + Part 2 MemorySession + Compiler + Checks + Judge."""
        with tempfile.TemporaryDirectory() as tmp:
            runs_dir = Path(tmp) / "runs"

            def aux_router(messages: List[Message], call_idx: int) -> str:
                sys_txt = messages[0].get("content", "")
                usr_txt = messages[-1].get("content", "")
                # Pipeline 2: anchor_digest
                if "DealBaselineCard" in sys_txt or "deal_name" in sys_txt:
                    return json.dumps(
                        {
                            "deal_name": "Project Ridgeline",
                            "buyer": "Sycamore Capital Partners, LP",
                            "buyer_recipients": "Marcus Hahn and Elaine Whitford",
                            "buyer_counsel": "Thornfield & Associates LLP (Naomi Vance / Ryan Sato)",
                            "target": "Ridgeline Environmental Services, Inc.",
                            "subsidiaries": ["Pinnacle Waste Solutions, LLC"],
                            "structure": "100% stock acquisition",
                            "enterprise_value": "$182M-$205M",
                            "valuation_multiple": "8.0x-9.0x Adjusted EBITDA",
                            "net_debt_definition": "All outstanding indebtedness for borrowed money less unrestricted cash",
                            "transaction_expense_definition": "Fees, costs, and expenses incurred in connection with the Transaction",
                            "holdback_and_survival": "10% holdback ($18.2M-$20.5M); 18-month general survival, 6-year environmental/tax survival",
                            "headline_claims": ["Adjusted EBITDA of $22.8M"],
                            "scheduled_approvals_or_disclosures": [],
                        }
                    )
                # Pipeline 4: cross_doc_qa
                if '"action"' in sys_txt and "conclude" in sys_txt:
                    if "Wyoming" in usr_txt or "WY-HW-2019-033" in usr_txt:
                        return json.dumps(
                            {
                                "action": "conclude",
                                "title": "Timely Wyoming Permit Renewal (WY-HW-2019-033)",
                                "status": "cleared_non_issue",
                                "category": "Environmental/Regulatory",
                                "severity": "Low",
                                "summary": "Timely renewal filed October 15, 2024 allows continued operations.",
                                "financial_exposure": "$0",
                                "support_docs": ["environmental-permit-schedule.docx"],
                                "quotes": [],
                                "recommended_action": "Routine closing monitoring only.",
                                "open_questions": "",
                            }
                        )
                    return json.dumps(
                        {
                            "action": "conclude",
                            "title": "Unreconciled $1.0M Adjusted EBITDA Discrepancy",
                            "status": "confirmed_red_flag",
                            "category": "Financial/Valuation",
                            "severity": "Critical",
                            "summary": "CIM states $22.8M Adjusted EBITDA vs $23.8M ($18.4M + $5.4M) in QoE.",
                            "financial_exposure": "$8.0M-$9.0M EV impact at 8x-9x",
                            "exposure_usd": 8500000,
                            "support_docs": [
                                "confidential-information-memorandum.docx",
                                "qoe-data-request-response.xlsx",
                            ],
                            "quotes": [],
                            "recommended_action": "Reconcile EBITDA bridge before relying on valuation multiple.",
                            "open_questions": "Identify exact $1.0M adjustment category difference.",
                        }
                    )
                # Pipeline 3: doc_triage
                if "confidential-information-memorandum.docx" in usr_txt:
                    return json.dumps(
                        {
                            "items": [
                                {
                                    "classification": "candidate_red_flag",
                                    "risk_category": "Financial/Valuation",
                                    "title": "EBITDA Bridge Check",
                                    "entities": ["Ridgeline Environmental Services, Inc."],
                                    "numbers": ["$22.8M"],
                                    "location": "Executive Summary",
                                    "verbatim_quote": "Adjusted EBITDA",
                                    "reason": "Cross-check against QoE.",
                                }
                            ]
                        }
                    )
                return json.dumps({"items": []})

            agent_turn = {"n": 0}

            def agent_router(messages: List[Message], call_idx: int) -> str:
                agent_turn["n"] += 1
                if agent_turn["n"] == 1:
                    call = json.dumps(
                        {
                            "name": "record_cleared_item",
                            "args": {
                                "title": "Wyoming Permit WY-HW-2019-033 Timely Renewal",
                                "category": "Environmental/Regulatory",
                                "rationale": "Renewal filed October 15, 2024 prior to November 30, 2024 expiration.",
                                "support_docs": ["environmental-permit-schedule.docx"],
                            },
                        }
                    )
                    return f"Recording cleared item.\n<TOOL_CALL>{call}</TOOL_CALL>"
                return "Confirmatory diligence checks complete."

            def judge_router(messages: List[Message], call_idx: int) -> str:
                ids = _extract_batch_ids(messages[-1]["content"])
                return json.dumps(
                    {
                        "verdicts": [
                            {"id": cid, "passed": True, "evidence": "verified", "reason": "ok"}
                            for cid in ids
                        ]
                    }
                )

            rec = evaluate_task(
                RIDGELINE_TASK_JSON,
                run_id="e2e-full-test",
                tasks_root=DEFAULT_TASKS_ROOT,
                runs_dir=runs_dir,
                eval_slice=5,
                use_agent=True,
                max_agent_turns=4,
                lm=_FakeScriptedLM(agent_router),
                aux_lm=_FakeScriptedLM(aux_router),
                judge_lm=_FakeScriptedLM(judge_router),
            )
            failed_checks = [c for c in rec["checks"] if not c["passed"]]
            self.assertEqual(failed_checks, [], f"Expected 10/10 checks to pass, got failures: {failed_checks}")
            self.assertEqual(rec["checks_passed"], rec["checks_total"])
            self.assertEqual(rec["summary"]["total"], 5)
            self.assertEqual(rec["summary"]["passed"], 5)



if __name__ == "__main__":
    unittest.main()
