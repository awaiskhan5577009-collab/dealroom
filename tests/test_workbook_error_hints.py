"""Regression unit tests for actionable FileNotFoundError workbook hints ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from dealroom_harness.agent.memory import FindingsStore
from dealroom_harness.agent.tools import _resolve_workbook_path, build_dealroom_tools
from dealroom_harness.llm import ScriptedLM
from dealroom_harness.types import AgentConfig

RIDGELINE_DOCS = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)


class TestWorkbookErrorHints(unittest.TestCase):
    def test_resolve_relative_workbook_name_in_documents_dir(self) -> None:
        resolved = _resolve_workbook_path("qoe-data-request-response.xlsx", RIDGELINE_DOCS)
        self.assertTrue(Path(resolved).is_file())
        self.assertEqual(Path(resolved).name, "qoe-data-request-response.xlsx")

    def test_missing_workbook_error_lists_available_vdr_workbooks(self) -> None:
        with self.assertRaises(FileNotFoundError) as ctx:
            _resolve_workbook_path("2023 Audited Financials.xlsx", RIDGELINE_DOCS)
        msg = str(ctx.exception)
        self.assertIn("2023 Audited Financials.xlsx", msg)
        self.assertIn("Available .xlsx workbooks in VDR:", msg)
        self.assertIn("qoe-data-request-response.xlsx", msg)
        self.assertIn("customer-contract-summary.xlsx", msg)

    def test_list_sheets_tool_surfaces_available_workbooks_on_hallucinated_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = FindingsStore(Path(tmp))
            cfg = AgentConfig(
                documents_dir=RIDGELINE_DOCS,
                memory_dir=Path(tmp),
                workspace=Path(tmp),
            )
            tools = build_dealroom_tools(ScriptedLM([]), cfg, store)
            list_sheets_spec = next(t for t in tools if t.name == "list_sheets")
            with self.assertRaises(FileNotFoundError) as ctx:
                list_sheets_spec.fn(workbook="2023 Audited Financials.xlsx")
            self.assertIn("qoe-data-request-response.xlsx", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
