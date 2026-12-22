"""Unit tests for Strategy 1: tools.xlsx_tools.list_sheets ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import unittest

from tools.xlsx_tools import list_sheets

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
CUST_XLSX = RIDGELINE_DOCS / "customer-contract-summary.xlsx"


class TestXlsxListSheets(unittest.TestCase):
    def test_qoe_workbook_sheets_and_metadata(self) -> None:
        res = list_sheets(str(QOE_XLSX))
        self.assertGreaterEqual(len(res["sheets"]), 3)

        names = [s["name"] for s in res["sheets"]]
        self.assertIn("Historical P&L", names)
        self.assertIn("EBITDA Bridge & Adjustments", names)

        ebitda = next(s for s in res["sheets"] if s["name"] == "EBITDA Bridge & Adjustments")
        self.assertGreater(ebitda["rows"], 10)
        self.assertGreater(ebitda["cols"], 2)
        self.assertIsInstance(ebitda["headers"], list)
        self.assertIsInstance(ebitda["linked_sheets"], list)

    def test_customer_workbook_sheets(self) -> None:
        res = list_sheets(str(CUST_XLSX))
        names = [s["name"] for s in res["sheets"]]
        self.assertTrue(any("customer" in n.lower() for n in names), f"Unexpected sheets: {names}")

    def test_missing_workbook_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            list_sheets(str(RIDGELINE_DOCS / "2023 Audited Financials.xlsx"))


if __name__ == "__main__":
    unittest.main()
