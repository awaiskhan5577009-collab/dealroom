"""Unit tests for Issue #17 generalizable pipeline quality improvements ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from dealroom_harness.eval.checks import extract_deliverable_text
from dealroom_harness.llm import ScriptedLM
from dealroom_harness.pipelines.anchor_digest import build_anchor_digest
from dealroom_harness.pipelines.deliverable_compiler import compile_deliverables
from dealroom_harness.types import DealBaselineCard, DocRecord, FindingRecord


class TestIssue17PipelineQuality(unittest.TestCase):
    def test_anchor_digest_includes_task_instructions_and_strips_think(self) -> None:
        lm = ScriptedLM(
            [
                "<think>Check buyer counsel {draft} vs seller counsel</think>\n"
                '{"deal_name": "Project Ridgeline", "buyer": "Sycamore Capital Partners, LP", '
                '"buyer_recipients": "Marcus Hahn; Elaine Whitford", '
                '"buyer_counsel": "Thornfield & Associates LLP", '
                '"holdback_and_survival": "10% indemnity holdback; 18-month general / 6-year fundamental"}'
            ]
        )
        doc = DocRecord(
            doc_id="executed-loi.docx",
            rel_path="executed-loi.docx",
            title="Executed LOI",
            ext=".docx",
            doc_type="loi_or_term_sheet",
            is_anchor=True,
            text="Section 5. Indemnification Holdback: 10% for 18 months general, 6 years fundamental.",
            lines=["Section 5. Indemnification Holdback: 10% for 18 months general, 6 years fundamental."],
        )
        card = build_anchor_digest(
            [doc],
            {"compact_markdown": "# Manifest"},
            lm,
            task_instructions="Prepare memo from Thornfield & Associates LLP to Marcus Hahn and Elaine Whitford.",
        )
        self.assertEqual(card.buyer_counsel, "Thornfield & Associates LLP")
        self.assertIn("Marcus Hahn", card.buyer_recipients)
        self.assertIn("10%", card.holdback_and_survival)
        self.assertIn("Thornfield & Associates LLP", lm.calls[0][1]["content"])

    def test_exec_summary_renders_top_5_findings_across_critical_and_high(self) -> None:
        baseline = DealBaselineCard(
            deal_name="Project Ridgeline",
            buyer="Sycamore Capital Partners, LP",
            buyer_recipients="Marcus Hahn",
            buyer_counsel="Thornfield & Associates LLP",
            target="Ridgeline Environmental Services, Inc.",
            headline_claims=["DOE 19.2% of TTM revenue", "EBITDA add-backs total $5.4M"],
        )
        titles = [
            "Unreconciled $1.0M EBITDA Discrepancy",
            "Untransferred Utah Permit UTH-0441",
            "Stale 2019 Phase II ESA Remediation",
            "DOE Contract Customer Concentration",
            "CDPHE RCRA Penalty Disparity",
            "Omitted NLRB Union Election Petition",
        ]
        # Only 1 Critical + 5 High findings — Top 5 summary must still list 5 findings!
        red_flags = [
            FindingRecord(
                issue_id=f"RF-0{i}",
                title=title,
                status="confirmed_red_flag",
                category="Financial/Valuation",
                severity="Critical" if i == 1 else "High",
                summary=f"Detailed evidence for {title}.",
                financial_exposure=f"${i}.0M",
                exposure_usd=float(i) * 1_000_000.0,
                support_docs=["executed-loi.docx"],
            )
            for i, title in enumerate(titles, start=1)
        ]
        with tempfile.TemporaryDirectory() as tmp:
            doc_rec = DocRecord(
                doc_id="executed-loi.docx",
                rel_path="executed-loi.docx",
                title="Executed LOI",
                ext=".docx",
                doc_type="loi_or_term_sheet",
                is_anchor=True,
                text="Executed LOI",
                lines=["Executed LOI"],
            )
            written = compile_deliverables(
                {"memo": "red-flag-memo.docx"},
                Path(tmp),
                baseline,
                red_flags,
                {"executed-loi.docx": doc_rec},
            )
            txt = extract_deliverable_text(Path(next(iter(written.values()))))
        for rank in range(1, 6):
            self.assertIn(f"Top Finding #{rank}:", txt)
        self.assertNotIn("Top Finding #6:", txt)
        self.assertIn("DOE 19.2% of TTM revenue", txt)


if __name__ == "__main__":
    unittest.main()
