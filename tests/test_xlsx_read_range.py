"""Unit tests for Strategy 2: tools.xlsx_tools.read_range ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import unittest

from tools.xlsx_tools import read_range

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


class TestXlsxReadRange(unittest.TestCase):
    def test_reads_ebitda_bridge_reconciliation_note(self) -> None:
        res = read_range(
            str(QOE_XLSX),
            sheet="EBITDA Bridge & Adjustments",
            start_row=1,
            end_row=25,
        )
        self.assertEqual(res["sheet"], "EBITDA Bridge & Adjustments")
        self.assertGreater(len(res["rows"]), 5)
        flat = " ".join(
            str(v)
            for row in res["rows"]
            for v in (row.get("cells") or {}).values()
        )
        self.assertIn("RECONCILIATION NOTE", flat)

    def test_row_slice_bounds_are_respected(self) -> None:
        res = read_range(
            str(QOE_XLSX),
            sheet="EBITDA Bridge & Adjustments",
            start_row=1,
            end_row=5,
        )
        row_nums = [r["row"] for r in res["rows"]]
        self.assertTrue(all(1 <= r <= 5 for r in row_nums))

    def test_unknown_sheet_raises_value_error(self) -> None:
        with self.assertRaises((ValueError, KeyError)):
            read_range(str(QOE_XLSX), sheet="NonExistentSheetXYZ", start_row=1, end_row=5)


if __name__ == "__main__":
    unittest.main()
