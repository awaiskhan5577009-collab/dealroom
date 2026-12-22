"""Unit tests for Strategy 4: tools.xlsx_tools.search_sheets ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import unittest

from tools.xlsx_tools import search_sheets

RIDGELINE_DOCS = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)


class TestXlsxSearchSheets(unittest.TestCase):
    def test_finds_ebitda_bridge_in_ridgeline_workbooks(self) -> None:
        res = search_sheets("EBITDA Bridge reconciliation", k=5, root=str(RIDGELINE_DOCS))
        hits = res.get("hits") or []
        self.assertGreater(len(hits), 0)
        top_sheets = [h.get("sheet", "") for h in hits]
        self.assertIn("EBITDA Bridge & Adjustments", top_sheets)

    def test_finds_doe_contract_in_customer_summary(self) -> None:
        res = search_sheets("DE-EM-0005523 Department of Energy", k=5, root=str(RIDGELINE_DOCS))
        hits = res.get("hits") or []
        self.assertGreater(len(hits), 0)
        self.assertTrue(
            any("customer-contract-summary.xlsx" in str(h.get("workbook", "")) for h in hits)
        )

    def test_empty_query_returns_empty_hits(self) -> None:
        res = search_sheets("   ", k=5, root=str(RIDGELINE_DOCS))
        self.assertEqual(res["hits"], [])


if __name__ == "__main__":
    unittest.main()
