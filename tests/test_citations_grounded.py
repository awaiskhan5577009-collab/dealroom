"""Regression unit tests for citations_grounded punctuation stripping ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from dealroom_harness.eval.checks import _extract_cited_filenames, run_deliverable_checks
from dealroom_harness.types import SolverTaskInput

RIDGELINE_DOCS = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)


class TestCitationsGrounded(unittest.TestCase):
    def test_extract_cited_filenames_strips_parentheses_brackets_and_quotes(self) -> None:
        text = (
            "The headline claim conflicts with the Capex Detail spreadsheet "
            "(qoe-data-request-response.xlsx), the CIM [confidential-information-memorandum.docx], "
            "and `executed-loi.docx`, as well as 'environmental-permit-schedule.docx' and "
            "\"credit-agreement-summary.docx\"."
        )
        cited = _extract_cited_filenames(text, excluded_names={"red-flag-memo.docx", "red-flag-tracker.xlsx"})
        self.assertEqual(
            cited,
            [
                "qoe-data-request-response.xlsx",
                "confidential-information-memorandum.docx",
                "executed-loi.docx",
                "environmental-permit-schedule.docx",
                "credit-agreement-summary.docx",
            ],
        )

    def test_parenthetical_citation_passes_citations_grounded_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_path = Path(tmp) / "red-flags-report.md"
            md_path.write_text(
                "# Red Flags Report\n\n"
                "## Financial/Valuation\n"
                "See Capex Detail (qoe-data-request-response.xlsx) and [executed-loi.docx].\n",
                encoding="utf-8",
            )
            task_input = SolverTaskInput(
                task_id="corporate-ma/review-data-room-red-flag-review",
                title="Test",
                work_type="corporate-ma",
                tags=[],
                instructions="Test",
                deliverables={"report": "red-flags-report.md"},
                documents_dir=str(RIDGELINE_DOCS),
            )
            checks = run_deliverable_checks(task_input, {"red-flags-report.md": str(md_path)})
            cit = next(c for c in checks if c.name == "citations_grounded")
            self.assertTrue(cit.passed, cit.detail)

    def test_hallucinated_parenthetical_filename_still_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_path = Path(tmp) / "red-flags-report.md"
            md_path.write_text(
                "# Red Flags Report\n\n"
                "See (2023-audited-financials.xlsx) for details.\n",
                encoding="utf-8",
            )
            task_input = SolverTaskInput(
                task_id="corporate-ma/review-data-room-red-flag-review",
                title="Test",
                work_type="corporate-ma",
                tags=[],
                instructions="Test",
                deliverables={"report": "red-flags-report.md"},
                documents_dir=str(RIDGELINE_DOCS),
            )
            checks = run_deliverable_checks(task_input, {"red-flags-report.md": str(md_path)})
            cit = next(c for c in checks if c.name == "citations_grounded")
            self.assertFalse(cit.passed)
            self.assertIn("2023-audited-financials.xlsx", cit.detail)


if __name__ == "__main__":
    unittest.main()
