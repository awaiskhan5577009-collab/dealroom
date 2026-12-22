"""Unit tests for Strategy 3: tools.xlsx_tools.query_sql ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import unittest

from tools.xlsx_tools import query_sql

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


class TestXlsxQuerySql(unittest.TestCase):
    def test_snake_case_table_query_succeeds(self) -> None:
        res = query_sql(
            str(QOE_XLSX),
            "SELECT * FROM ebitda_bridge_adjustments LIMIT 10",
        )
        self.assertGreater(res["row_count"], 0)
        self.assertIn("ebitda_bridge_adjustments", res["tables"])
        self.assertIn("_row", res["columns"])

    def test_raw_excel_sheet_name_alias_succeeds(self) -> None:
        res = query_sql(
            str(QOE_XLSX),
            "SELECT * FROM [EBITDA Bridge & Adjustments] LIMIT 5",
        )
        self.assertGreater(res["row_count"], 0)
        self.assertLessEqual(res["row_count"], 5)

    def test_blocks_non_readonly_sql_statements(self) -> None:
        for bad_sql in (
            "DROP TABLE ebitda_bridge_adjustments",
            "DELETE FROM ebitda_bridge_adjustments",
            "INSERT INTO ebitda_bridge_adjustments (_row) VALUES (999)",
        ):
            with self.assertRaises(ValueError):
                query_sql(str(QOE_XLSX), bad_sql)

    def test_operational_error_includes_available_tables_hint(self) -> None:
        with self.assertRaises(sqlite3.OperationalError) as ctx:
            query_sql(str(QOE_XLSX), "SELECT * FROM no_such_table_xyz")
        msg = str(ctx.exception)
        self.assertIn("Available tables & columns:", msg)
        self.assertIn("ebitda_bridge_adjustments", msg)


if __name__ == "__main__":
    unittest.main()
