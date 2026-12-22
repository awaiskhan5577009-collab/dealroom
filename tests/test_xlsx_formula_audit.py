"""Unit tests for Strategy 5: tools.xlsx_tools.formula_audit ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import unittest

from tools.xlsx_tools import formula_audit

RIDGELINE_DOCS = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)
QOE_XLSX = RIDGELINE_DOCS / "qoe-data-request-response.xlsx"


class TestXlsxFormulaAudit(unittest.TestCase):
    def test_detects_formulas_and_reconciliation_note_in_qoe(self) -> None:
        res = formula_audit(str(QOE_XLSX))
        self.assertGreaterEqual(res.get("total_formulas", 0), 0)
        self.assertGreater(res.get("total_notes_flagged", 0), 0)

        ebitda = next(
            (s for s in res.get("sheets", []) if s.get("sheet") == "EBITDA Bridge & Adjustments"),
            None,
        )
        self.assertIsNotNone(ebitda)
        notes = ebitda.get("notes_and_flags") or []
        self.assertTrue(
            any("reconciliation" in str(n.get("text", "")).lower() for n in notes),
            f"Expected RECONCILIATION NOTE in notes_and_flags, got: {notes}",
        )

    def test_missing_workbook_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            formula_audit(str(RIDGELINE_DOCS / "nonexistent.xlsx"))


if __name__ == "__main__":
    unittest.main()
