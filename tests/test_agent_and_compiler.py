"""Comprehensive $0 pure-stdlib unit tests for Pipeline 5 compiler & Part 2 agent harness."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional

from dealroom_harness.agent.compaction import (
    MEMORY_HEADER,
    MultiHeadMemory,
    clip_tool_result,
    compact_messages,
    update_one_head,
)
from dealroom_harness.agent.memory import FindingsStore, make_memory_tools
from dealroom_harness.agent.terminal import make_terminal_tool
from dealroom_harness.agent.tools import (
    MemorySession,
    ToolRegistry,
    build_dealroom_tools,
    format_tool_call,
    parse_response,
    validate_json_schema,
)
from dealroom_harness.pipelines.deliverable_compiler import (
    CANONICAL_CATEGORIES,
    compile_deliverables,
    normalize_category,
    verify_findings_register,
    write_memo_docx,
    write_report_md,
    write_tracker_xlsx,
)
from dealroom_harness.sandbox import jail, make_workspace, run_terminal
from dealroom_harness.tokens import count_message_tokens, count_tokens
from dealroom_harness.types import (
    AgentConfig,
    ApprovalDecision,
    DealBaselineCard,
    DocRecord,
    FindingRecord,
    Message,
    ToolCall,
    ToolSpec,
)
from tools.bm25_docs import extract_docx_lines
from tools.xlsx_tools import list_sheets, parse_workbook, query_sql


class _FakeOutputTruncated(Exception):
    def __init__(self, text: str) -> None:
        super().__init__("output truncated")
        self.text = text


class _MockUserIO:
    def __init__(self, approve_result: bool = True, pending: Optional[List[str]] = None) -> None:
        self.approve_result = approve_result
        self.approve_calls: List[ToolCall] = []
        self.asks: List[str] = []
        self._pending = list(pending or [])

    def ask(self, question: str) -> str:
        self.asks.append(question)
        return "Proceed with focus on environmental liabilities."

    def approve(self, call: ToolCall) -> ApprovalDecision:
        self.approve_calls.append(call)
        return ApprovalDecision(approved=self.approve_result, reason="user decision")

    def pending_message(self) -> Optional[str]:
        if self._pending:
            return self._pending.pop(0)
        return None


def _sample_docs() -> Dict[str, DocRecord]:
    d1_text = (
        "Executive Summary: FY2024 Reported EBITDA is $18.4M with ~$4.4M in adjustments "
        "yielding Adjusted EBITDA of $22.8M. UTH-0441 is listed under RES permits."
    )
    d2_text = (
        "RECONCILIATION NOTE: Management has not yet reconciled the $1.0M discrepancy between "
        "the CIM ($22.8M Adjusted EBITDA) and the itemized $5.4M add-back schedule ($23.8M)."
    )
    d3_text = (
        "KEY EXCLUSION — Gradual Contamination at Owned Facilities: Excludes gradual release, "
        "migration, or discharge at 8750 Industrial Parkway, Grand Junction, CO."
    )
    d4_text = (
        "Wyoming Permit WY-HW-2019-033 was timely renewed in August 2024 and remains in full "
        "force and effect through 2029 with zero violations."
    )
    return {
        "confidential-information-memorandum.docx": DocRecord(
            doc_id="confidential-information-memorandum.docx",
            rel_path="confidential-information-memorandum.docx",
            title="CIM",
            ext=".docx",
            doc_type="cim",
            is_anchor=True,
            text=d1_text,
            lines=[d1_text],
        ),
        "financials/qoe-data-request-response.xlsx": DocRecord(
            doc_id="financials/qoe-data-request-response.xlsx",
            rel_path="financials/qoe-data-request-response.xlsx",
            title="QoE",
            ext=".xlsx",
            doc_type="qoe",
            is_anchor=True,
            text=d2_text,
            lines=[d2_text],
        ),
        "insurance-program-summary.docx": DocRecord(
            doc_id="insurance-program-summary.docx",
            rel_path="insurance-program-summary.docx",
            title="Insurance",
            ext=".docx",
            doc_type="insurance",
            is_anchor=False,
            text=d3_text,
            lines=[d3_text],
        ),
        "environmental-permit-schedule.docx": DocRecord(
            doc_id="environmental-permit-schedule.docx",
            rel_path="environmental-permit-schedule.docx",
            title="Permits",
            ext=".docx",
            doc_type="permits",
            is_anchor=False,
            text=d4_text,
            lines=[d4_text],
        ),
    }


def _sample_baseline() -> DealBaselineCard:
    return DealBaselineCard(
        deal_name="Project Ridgeline — M&A Due Diligence Red Flag Review",
        buyer="Sycamore Capital Partners, LP",
        buyer_recipients="Marcus Hahn & Elaine Whitford, Sycamore Capital Partners, LP",
        buyer_counsel="Thornfield & Associates LLP (Naomi Vance & Ryan Sato)",
        target="Ridgeline Environmental Services, Inc.",
        subsidiaries=["Pinnacle Waste Solutions, LLC"],
        structure="100% Stock Purchase",
        enterprise_value="$182M–$205M",
        valuation_multiple="8.0x–9.0x Adjusted EBITDA",
        net_debt_definition="Funded debt less cash (silent on prepayment premiums).",
        transaction_expense_definition="Advisory fees (silent on CoC severance).",
        holdback_and_survival="10% indemnity escrow; 18-month general survival / 6-year fundamental.",
        raw_summary="Comprehensive red-flag review of the Ridgeline data room.",
    )


class TestDeliverableCompiler(unittest.TestCase):
    def test_verify_findings_register_filters_dedupes_sorts_and_numbers(self) -> None:
        docs = _sample_docs()
        raw = [
            FindingRecord(
                issue_id="TMP-1",
                title="Uninsured gradual pollution liability gap at Grand Junction",
                status="confirmed_red_flag",
                category="pollution liability",
                severity="High",
                summary="PLL policy excludes gradual contamination at Grand Junction.",
                financial_exposure="$1.8M–$2.6M+ (2019 dollars)",
                exposure_usd=2_600_000,
                support_docs=["insurance-program-summary.docx", "nonexistent-doc.docx"],
                verified_quotes=[
                    {
                        "doc_id": "insurance-program-summary.docx",
                        "location": "Section 4",
                        "quote": "Excludes gradual release, migration, or discharge at 8750 Industrial Parkway, Grand Junction, CO.",
                    },
                    {
                        "doc_id": "insurance-program-summary.docx",
                        "location": "Section 4",
                        "quote": "This quote is totally hallucinated and does not appear anywhere.",
                    },
                ],
                recommended_action="Obtain special environmental indemnity and dedicated escrow.",
            ),
            FindingRecord(
                issue_id="TMP-2",
                title="Unreconciled $1.0M Adjusted EBITDA discrepancy",
                status="confirmed_red_flag",
                category="QofE / Valuation",
                severity="Critical",
                summary="CIM reports $22.8M vs QoE itemized bridge of $23.8M.",
                financial_exposure="$8.0M–$9.0M EV impact at 8.0x–9.0x",
                exposure_usd=9_000_000,
                # Basename fallback test: "qoe-data-request-response.xlsx" -> "financials/qoe-data-request-response.xlsx"
                support_docs=["confidential-information-memorandum.docx", "qoe-data-request-response.xlsx"],
                verified_quotes=[
                    {
                        "doc_id": "qoe-data-request-response.xlsx",
                        "location": "EBITDA Bridge",
                        # Slightly altered punctuation/spacing to exercise fuzzy SequenceMatcher >= 0.88
                        "quote": "Management has not yet reconciled the $1.0M discrepancy between the CIM ($22.8M Adjusted EBITDA) and the itemized $5.4M add-back schedule ($23.8M)",
                    }
                ],
                recommended_action="Require full reconciliation prior to signing.",
            ),
            # Near-duplicate title should be merged into TMP-2
            FindingRecord(
                issue_id="TMP-3",
                title="Unreconciled $1.0M Adjusted EBITDA discrepancy!",
                status="confirmed_red_flag",
                category="Financial/Valuation",
                severity="High",
                summary="Duplicate shorter note.",
                support_docs=["confidential-information-memorandum.docx"],
            ),
            # Unsubstantiated must be dropped
            FindingRecord(
                issue_id="TMP-4",
                title="Unverified rumor",
                status="unsubstantiated",
                category="Litigation",
                severity="Low",
                summary="Should be dropped.",
            ),
            # Cleared non-issue must land in cleared_items
            FindingRecord(
                issue_id="TMP-5",
                title="Timely Wyoming hazardous waste permit renewal",
                status="cleared_non_issue",
                category="regulatory",
                severity="Low",
                summary="Permit WY-HW-2019-033 was timely renewed in August 2024.",
                support_docs=["environmental-permit-schedule.docx"],
                verified_quotes=[
                    {
                        "doc_id": "environmental-permit-schedule.docx",
                        "location": "Section 3",
                        "quote": "timely renewed in August 2024 and remains in full force and effect through 2029",
                    }
                ],
            ),
            # Extra Tier 2 category preserved
            FindingRecord(
                issue_id="TMP-6",
                title="Missing IIA Section 12.2 undertaking",
                status="confirmed_red_flag",
                category="Corporate/Governance",
                severity="Medium",
                summary="Missing undertaking on Schedule 4.5(a).",
                support_docs=["confidential-information-memorandum.docx"],
            ),
        ]

        reds, cleared = verify_findings_register(raw, docs)
        self.assertEqual(len(reds), 3)
        self.assertEqual(len(cleared), 1)
        # Sorted Critical -> High -> Medium with sequential IDs
        self.assertEqual([r.issue_id for r in reds], ["RF-01", "RF-02", "RF-03"])
        self.assertEqual([r.severity for r in reds], ["Critical", "High", "Medium"])
        self.assertEqual(reds[0].category, "Financial/Valuation")
        self.assertIn("financials/qoe-data-request-response.xlsx", reds[0].support_docs)
        self.assertEqual(len(reds[0].verified_quotes), 1)
        self.assertEqual(reds[1].category, "Insurance")
        # Nonexistent doc & hallucinated quote dropped
        self.assertEqual(reds[1].support_docs, ["insurance-program-summary.docx"])
        self.assertEqual(len(reds[1].verified_quotes), 1)
        self.assertEqual(reds[2].category, "Corporate/Governance")
        self.assertEqual(cleared[0].issue_id, "CL-01")
        self.assertEqual(cleared[0].category, "Environmental/Regulatory")
        self.assertEqual(normalize_category("Data Privacy & GDPR"), "Data Privacy/Cybersecurity")
        self.assertEqual(normalize_category("Tax Withholding"), "Tax")

    def test_docx_xlsx_md_compile_and_roundtrip(self) -> None:
        docs = _sample_docs()
        baseline = _sample_baseline()
        findings = [
            FindingRecord(
                issue_id="",
                title="Unreconciled $1.0M Adjusted EBITDA Discrepancy",
                status="confirmed_red_flag",
                category="Financial/Valuation",
                severity="Critical",
                summary="CIM shows $22.8M vs QoE itemized $23.8M.",
                financial_exposure="$8.0M–$9.0M EV impact",
                exposure_usd=9_000_000,
                support_docs=["confidential-information-memorandum.docx", "qoe-data-request-response.xlsx"],
                verified_quotes=[
                    {
                        "doc_id": "qoe-data-request-response.xlsx",
                        "location": "Bridge",
                        "quote": "discrepancy between the CIM ($22.8M Adjusted EBITDA) and the itemized $5.4M add-back schedule",
                    }
                ],
                recommended_action="Reconcile line-by-line before signing.",
                open_questions="Which add-back accounts for the $1.0M gap?",
            ),
            FindingRecord(
                issue_id="",
                title="Grand Junction Gradual Pollution Exclusion",
                status="confirmed_red_flag",
                category="Insurance",
                severity="High",
                summary="PLL policy excludes gradual releases at Grand Junction.",
                financial_exposure="$1.8M–$2.6M+",
                exposure_usd=2_600_000,
                support_docs=["insurance-program-summary.docx"],
                recommended_action="Carve out special environmental indemnity.",
            ),
            FindingRecord(
                issue_id="",
                title="Wyoming Permit Timely Renewed",
                status="cleared_non_issue",
                category="Environmental/Regulatory",
                severity="Low",
                summary="WY-HW-2019-033 renewed timely through 2029.",
                support_docs=["environmental-permit-schedule.docx"],
            ),
        ]

        with tempfile.TemporaryDirectory() as tmp:
            written = compile_deliverables(
                {
                    "memo": "red-flag-memo.docx",
                    "tracker": "red-flag-tracker.xlsx",
                    "report": "red-flags-report.md",
                },
                tmp,
                baseline,
                findings,
                docs,
            )
            self.assertEqual(set(written), {"memo", "tracker", "report"})

            # 1. Read .docx back through tools.bm25_docs.extract_docx_lines
            docx_lines = extract_docx_lines(Path(written["memo"]))
            joined_docx = "\n".join(docx_lines)
            for needle in [
                "TO:",
                "FROM:",
                "DATE:",
                "RE:",
                "Sycamore Capital Partners",
                "Thornfield & Associates",
                "1. Executive Summary",
                "10% indemnity escrow",
                "Net Debt Definition Context",
                "Transaction Expense Definition Context",
                "2. Detailed Red Flag Analysis by Risk Category",
                "3. Non-Issues / Cleared Diligence Items",
                "[RF-01]",
                "[RF-02]",
                "Wyoming Permit Timely Renewed",
                "Severity:",
                "Source Document(s):",
                "Estimated Financial Exposure:",
                "Recommended Next Steps / Closing Conditions:",
            ] + CANONICAL_CATEGORIES:
                self.assertIn(needle, joined_docx, f"Missing {needle!r} in compiled DOCX")

            # 2. Read .xlsx back through tools.xlsx_tools.list_sheets & query_sql
            xlsx_path = written["tracker"]
            meta = list_sheets(xlsx_path)
            self.assertEqual(len(meta["sheets"]), 1)
            sh = meta["sheets"][0]
            self.assertEqual(sh["name"], "Red Flag Tracker")
            expected_8 = [
                "Issue Number",
                "Risk Category",
                "Description",
                "Severity",
                "Estimated Financial Exposure",
                "Source Document(s)",
                "Recommended Action",
                "Status",
            ]
            for col in expected_8:
                self.assertIn(col, sh["headers"])
            self.assertIn("Amount (USD)", sh["headers"])
            self.assertIn("Open Questions", sh["headers"])

            sql_res = query_sql(
                xlsx_path,
                "SELECT issue_number, risk_category, severity, amount_usd FROM red_flag_tracker ORDER BY issue_number",
            )
            self.assertEqual(sql_res["row_count"], 2)
            self.assertEqual(sql_res["rows"][0]["issue_number"], "RF-01")
            self.assertEqual(sql_res["rows"][0]["severity"], "Critical")
            self.assertEqual(sql_res["rows"][0]["amount_usd"], 9000000)
            self.assertEqual(sql_res["rows"][1]["issue_number"], "RF-02")
            self.assertEqual(sql_res["rows"][1]["amount_usd"], 2600000)

            parsed_sheets = parse_workbook(xlsx_path)
            self.assertEqual(parsed_sheets[0].maxr, 3)  # header + 2 rows

            # 3. Check Markdown report
            md_text = Path(written["report"]).read_text(encoding="utf-8")
            self.assertIn("## 1. Executive Summary", md_text)
            self.assertIn("## 2. Detailed Red Flag Analysis by Risk Category", md_text)
            self.assertIn("## 3. Non-Issues / Cleared Diligence Items", md_text)
            self.assertIn("RF-01", md_text)
            self.assertIn("CL-01", md_text)


class TestSandbox(unittest.TestCase):
    def test_jail_and_workspace_and_terminal_guardrails(self) -> None:
        self.assertIn(jail(), ("sandbox-exec", "none"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs_dir = root / "documents"
            docs_dir.mkdir()
            (docs_dir / "note.txt").write_text("EBITDA=22.8\n", encoding="utf-8")
            (root / "task.json").write_text('{"criteria": ["secret"]}', encoding="utf-8")

            ws = make_workspace(docs_dir)
            self.assertTrue((ws / "documents").is_symlink())
            self.assertEqual(sorted(p.name for p in ws.iterdir()), ["documents"])
            self.assertFalse((ws / "task.json").exists())

            # Safe commands succeed
            ok_ls = run_terminal("ls documents", workspace=ws)
            self.assertTrue(ok_ls["ok"], ok_ls)
            self.assertIn("note.txt", ok_ls["stdout"])

            ok_py = run_terminal('python3 -c "print(12 * 37500, 31 * 37500)"', workspace=ws)
            self.assertTrue(ok_py["ok"], ok_py)
            self.assertIn("450000 1162500", ok_py["stdout"])

            # Rejected commands
            for bad_cmd in [
                "",
                "cat << EOF\nhello\nEOF",
                "cat task.json",
                "cat ../task.json",
                "ls ..",
                "rm documents/note.txt",
                "curl https://example.com",
                "git status",
            ]:
                res = run_terminal(bad_cmd, workspace=ws)
                self.assertFalse(res["ok"], f"Should reject {bad_cmd!r}")
                self.assertTrue(res["rejected"], f"Should mark rejected for {bad_cmd!r}: {res}")

            # Timeout enforced
            to_res = run_terminal('python3 -c "import time; time.sleep(5)"', workspace=ws, timeout=0.2)
            self.assertFalse(to_res["ok"])
            self.assertTrue(to_res["timed_out"])


class TestToolRegistryAndProtocol(unittest.TestCase):
    def test_validate_json_schema_bool_vs_int(self) -> None:
        schema = {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "ratio": {"type": "number"},
                "mode": {"type": "string", "enum": ["a", "b"]},
            },
            "required": ["count"],
        }
        self.assertIsNone(validate_json_schema({"count": 3, "ratio": 1.5, "mode": "a"}, schema))
        # Crucial pitfall: True/False must NOT satisfy integer or number
        self.assertIsNotNone(validate_json_schema({"count": True}, schema))
        self.assertIsNotNone(validate_json_schema({"count": 1, "ratio": False}, schema))
        self.assertIsNotNone(validate_json_schema({"count": 1, "mode": "z"}, schema))
        self.assertIsNotNone(validate_json_schema({}, schema))

    def test_registry_statuses(self) -> None:
        def add(a: int, b: int) -> int:
            return a + b

        def boom() -> str:
            raise ValueError("boom!")

        reg = ToolRegistry(
            [
                ToolSpec(
                    name="add",
                    description="Add two ints",
                    parameters={
                        "type": "object",
                        "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                        "required": ["a", "b"],
                    },
                    fn=add,
                ),
                ToolSpec(
                    name="boom",
                    description="Always raises",
                    parameters={"type": "object", "properties": {}, "required": []},
                    fn=boom,
                ),
            ]
        )
        self.assertEqual(reg.execute("nope", {}).status, "unknown_tool")
        self.assertEqual(reg.execute("add", {"a": True, "b": 2}).status, "invalid_args")
        self.assertEqual(reg.execute("add", {"a": 2}).status, "invalid_args")
        err_res = reg.execute("boom", {})
        self.assertEqual(err_res.status, "tool_error")
        self.assertIn("boom!", err_res.content)
        ok_res = reg.execute("add", {"a": 2, "b": 5})
        self.assertEqual(ok_res.status, "ok")
        self.assertEqual(ok_res.content, "7")

    def test_parse_response_truncation_nesting_and_multiple_calls(self) -> None:
        call = ToolCall(
            name="echo",
            args={"text": "Literal </TOOL_CALL> and <TOOL_CALL> inside JSON string"},
        )
        formatted = format_tool_call("Checking markers.", call)
        parsed = parse_response(formatted)
        self.assertIsNone(parsed.error)
        self.assertIsNotNone(parsed.tool_call)
        assert parsed.tool_call is not None
        self.assertEqual(parsed.tool_call.name, "echo")
        self.assertEqual(parsed.tool_call.args, call.args)
        self.assertEqual(parsed.text, "Checking markers.")

        # Cut-off JSON at EVERY prefix after <TOOL_CALL> up to the end must produce error & no tool_call
        open_end = formatted.index("<TOOL_CALL>") + len("<TOOL_CALL>")
        for cut in range(open_end, len(formatted)):
            prefix = formatted[:cut]
            p = parse_response(prefix)
            self.assertIsNone(p.tool_call, f"Prefix at {cut} unexpectedly parsed: {prefix!r}")
            self.assertIsNotNone(p.error, f"Prefix at {cut} missing error: {prefix!r}")

        # Multiple tool calls rejected
        multi = (
            format_tool_call("", ToolCall("a", {}))
            + "\n"
            + format_tool_call("", ToolCall("b", {}))
        )
        pm = parse_response(multi)
        self.assertIsNone(pm.tool_call)
        self.assertIsNotNone(pm.error)
        self.assertIn("Multiple", pm.error or "")

        # Plain text final answer
        plain = parse_response("Final diligence summary complete.")
        self.assertIsNone(plain.error)
        self.assertIsNone(plain.tool_call)
        self.assertEqual(plain.text, "Final diligence summary complete.")


class TestCompactionAndMHM(unittest.TestCase):
    def test_mhm_lru_selects_0_1_2_3_0_and_shields_others(self) -> None:
        mhm = MultiHeadMemory(num_heads=4)
        seen_prompts: List[str] = []

        def fake_aux(messages: List[Message]) -> str:
            seen_prompts.append(messages[-1]["content"])
            return f"fact-{len(seen_prompts)}"

        order = [
            update_one_head(mhm, [{"role": "user", "content": f"evicted-{i}"}], fake_aux, 120)
            for i in range(5)
        ]
        self.assertEqual(order, [0, 1, 2, 3, 0])
        # Heads 1, 2, 3 untouched during step 5 (updating head 0)
        self.assertEqual(mhm.heads[1], "fact-2")
        self.assertEqual(mhm.heads[2], "fact-3")
        self.assertEqual(mhm.heads[3], "fact-4")
        self.assertEqual(mhm.heads[0], "fact-5")
        # Read-only context on step 5 explicitly shows heads 1, 2, 3
        self.assertIn("[Head 1]: fact-2", seen_prompts[4])
        self.assertIn("[Head 2]: fact-3", seen_prompts[4])
        self.assertIn("[Head 3]: fact-4", seen_prompts[4])

        # OutputTruncated partial .text handled safely
        def trunc_aux(_: List[Message]) -> str:
            raise _FakeOutputTruncated("partial-safe-fact")

        idx = update_one_head(mhm, [{"role": "user", "content": "ev"}], trunc_aux, 120)
        self.assertEqual(idx, 1)
        self.assertEqual(mhm.heads[1], "partial-safe-fact")

        # Hard exception keeps previous head intact
        def fail_aux(_: List[Message]) -> str:
            raise RuntimeError("network down")

        idx2 = update_one_head(mhm, [{"role": "user", "content": "ev"}], fail_aux, 120)
        self.assertEqual(idx2, 2)
        self.assertEqual(mhm.heads[2], "fact-3")

    def test_clip_tool_result(self) -> None:
        huge = "X" * 100_000
        clipped = clip_tool_result(huge, context_budget=4_000)
        self.assertLessEqual(count_tokens(clipped), 2_000)
        self.assertIn("truncated", clipped)

    def test_compact_messages_40_turns_huge_tool_output(self) -> None:
        budget = 2_000
        mhm = MultiHeadMemory(num_heads=4)
        aux_calls = 0

        def aux_lm(msgs: List[Message]) -> str:
            nonlocal aux_calls
            aux_calls += 1
            return "Summary: budget=$18,450; location=Boulder; UTH-0441 pending. " * 20  # intentionally long

        messages: List[Message] = [{"role": "system", "content": "You are an M&A diligence agent."}]
        for turn in range(1, 41):
            cur_msg = f"Turn {turn}: check document {turn}."
            messages.append({"role": "user", "content": cur_msg})
            if turn == 5:
                # 100,000-char tool output
                messages.append(
                    {
                        "role": "user",
                        "content": "Tool read_doc returned: [ok]\n" + ("A" * 100_000),
                    }
                )
            else:
                messages.append(
                    {
                        "role": "user",
                        "content": "Tool search_room returned: [ok]\n" + ("finding detail " * 80),
                    }
                )
            messages.append({"role": "assistant", "content": f"Checked turn {turn}."})
            messages = compact_messages(messages, budget, aux_lm, cur_msg, mhm=mhm)
            used = count_message_tokens(messages)
            self.assertLessEqual(used, budget, f"Turn {turn} exceeded budget: {used} > {budget}")
            self.assertTrue(any(cur_msg in m["content"] for m in messages if m["role"] == "user"))

        self.assertGreater(aux_calls, 0, "aux_lm should have been invoked for compaction")
        self.assertTrue(mhm.has_content())
        self.assertTrue(mhm.render().startswith(MEMORY_HEADER))


class TestMemoryAndSession(unittest.TestCase):
    def test_findings_store_isolation_and_empty_recall(self) -> None:
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            s1 = FindingsStore(Path(d1))
            s2 = FindingsStore(Path(d2))
            self.assertEqual(s1.recall("anything"), "No saved findings yet.")
            msg = s1.upsert_finding(
                title="Untransferred Permit UTH-0441",
                category="Environmental/Regulatory",
                severity="Critical",
                summary="Still in Pinnacle's name.",
                support_docs=["environmental-permit-schedule.docx"],
            )
            self.assertIn("RF-01", msg)
            s1.record_cleared_item(
                title="Wyoming Permit Renewal",
                category="Environmental/Regulatory",
                summary="Renewed timely.",
            )
            # Reload from disk in same dir
            s1_reloaded = FindingsStore(Path(d1))
            self.assertEqual(len(s1_reloaded.list_all()), 2)
            self.assertIn("UTH-0441", s1_reloaded.recall("UTH-0441"))
            # Isolated dir remains empty
            self.assertEqual(len(s2.list_all()), 0)
            self.assertEqual(s2.recall("UTH-0441"), "No saved findings yet.")

    def test_session_max_turns_and_token_budget(self) -> None:
        echo_tool = ToolSpec(
            name="echo",
            description="Echo text",
            parameters={"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"]},
            fn=lambda x: f"echo:{x}",
            read_only=True,
        )

        # max_turns
        def looping_lm(_: List[Message]) -> str:
            return format_tool_call("calling again", ToolCall("echo", {"x": "hi"}))

        s_turns = MemorySession(looping_lm, [echo_tool], AgentConfig(max_turns=3))
        res_turns = s_turns.send("Loop forever")
        self.assertEqual(res_turns.status, "max_turns")

        # token_budget
        s_tok = MemorySession(looping_lm, [echo_tool], AgentConfig(max_turns=20, token_budget=600))
        res_tok = s_tok.send("Spend budget")
        self.assertEqual(res_tok.status, "token_budget")

    def test_session_three_strike_malformed(self) -> None:
        def bad_lm(_: List[Message]) -> str:
            return '<TOOL_CALL>{"name": "echo", "args": '

        s = MemorySession(bad_lm, [], AgentConfig(max_turns=10))
        res = s.send("Go")
        self.assertEqual(res.status, "malformed")
        errors = [e for e in res.transcript if e.get("event") == "parse_error"]
        self.assertEqual(len(errors), 3)

        # 3-strike via OutputTruncated
        def trunc_lm(_: List[Message]) -> str:
            raise _FakeOutputTruncated("cut off...")

        s2 = MemorySession(trunc_lm, [], AgentConfig(max_turns=10))
        res2 = s2.send("Go")
        self.assertEqual(res2.status, "malformed")

    def test_session_deny_rules_before_approval_and_modes_and_steering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs_dir = Path(tmp) / "documents"
            docs_dir.mkdir()
            (docs_dir / "a.txt").write_text("hello dealroom\n", encoding="utf-8")

            user = _MockUserIO(approve_result=False, pending=["Remember to check DOE cap"])
            cfg = AgentConfig(
                mode="confirm",
                documents_dir=docs_dir,
                memory_dir=Path(tmp) / "mem",
                user=user,
                max_turns=6,
            )
            term_tool = make_terminal_tool(cfg)
            read_tool = ToolSpec(
                name="read_any",
                description="Read a file",
                parameters={"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
                fn=lambda path: "ok",
                read_only=True,
            )
            replies = iter(
                [
                    # 1. task.json on read-only tool -> denied BEFORE approval
                    format_tool_call("", ToolCall("read_any", {"path": "../task.json"})),
                    # 2. rm on run_terminal -> denied BEFORE approval
                    format_tool_call("", ToolCall("run_terminal", {"cmd": "rm -rf documents"})),
                    # 3. Safe run_terminal in confirm mode -> asks user, user denies
                    format_tool_call("", ToolCall("run_terminal", {"cmd": "ls documents"})),
                    # 4. Final answer
                    "Done with denials verified.",
                ]
            )
            session = MemorySession(lambda _: next(replies), [term_tool, read_tool], cfg)
            res = session.send("Test guardrails")
            self.assertEqual(res.status, "done")

            tool_results = [e for e in res.transcript if e.get("event") == "tool_result"]
            self.assertEqual([r["status"] for r in tool_results], ["denied", "denied", "denied"])
            # user.approve was ONLY called for step 3 (not steps 1 or 2!)
            self.assertEqual(len(user.approve_calls), 1)
            self.assertEqual(user.approve_calls[0].name, "run_terminal")
            self.assertEqual(user.approve_calls[0].args["cmd"], "ls documents")
            # Steering message recorded
            self.assertTrue(any(e.get("event") == "steering" for e in res.transcript))

            # Switch to auto mode -> safe run_terminal succeeds without asking user
            session.set_mode("auto")
            auto_replies = iter(
                [
                    format_tool_call("", ToolCall("run_terminal", {"cmd": "ls documents"})),
                    "Auto mode succeeded.",
                ]
            )
            session.lm = lambda _: next(auto_replies)
            res_auto = session.send("Try auto")
            self.assertEqual(res_auto.status, "done")
            self.assertEqual(len(user.approve_calls), 1)  # unchanged
            auto_results = [e for e in res_auto.transcript if e.get("event") == "tool_result"]
            self.assertEqual(auto_results[-1]["status"], "ok")
            self.assertIn("a.txt", auto_results[-1]["content"])

    def test_build_dealroom_tools_wiring(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs_dir = Path(tmp) / "documents"
            docs_dir.mkdir()
            wb_path = docs_dir / "tracker.xlsx"
            write_tracker_xlsx(
                wb_path,
                [
                    FindingRecord(
                        issue_id="RF-01",
                        title="Test Gap",
                        status="confirmed_red_flag",
                        category="Financial/Valuation",
                        severity="High",
                        summary="Gap of $1M",
                        financial_exposure="$1M",
                        exposure_usd=1_000_000,
                        support_docs=["tracker.xlsx"],
                    )
                ],
            )
            store = FindingsStore(Path(tmp) / "mem")
            cfg = AgentConfig(documents_dir=docs_dir, memory_dir=Path(tmp) / "mem")
            tools = build_dealroom_tools(lambda _: "ok", cfg, store)
            reg = ToolRegistry(tools)
            names = {s["name"] for s in reg.schemas()}
            for expected in (
                "get_room_manifest",
                "get_folder_manifest",
                "list_sheets",
                "search_sheets",
                "query_sql",
                "read_range",
                "formula_audit",
                "search_room",
                "read_doc",
                "run_terminal",
                "upsert_finding",
                "record_cleared_item",
                "recall_findings",
            ):
                self.assertIn(expected, names)
            # Relative workbook filename resolves automatically inside documents_dir
            r = reg.execute("list_sheets", {"workbook": "tracker.xlsx"})
            self.assertEqual(r.status, "ok", r.content)
            payload = json.loads(r.content)
            self.assertEqual(payload["sheets"][0]["name"], "Red Flag Tracker")


if __name__ == "__main__":
    unittest.main()
