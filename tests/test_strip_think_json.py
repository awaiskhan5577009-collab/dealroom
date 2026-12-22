"""Regression unit tests for stripping <think>...</think> before JSON parsing ($0, deterministic)."""

from __future__ import annotations

import unittest

from dealroom_harness.llm import split_thinking
from dealroom_harness.pipelines.cross_doc_qa import _extract_json_obj
from dealroom_harness.pipelines.doc_triage import _extract_json_items


class TestStripThinkBeforeJsonParse(unittest.TestCase):
    def test_cross_doc_qa_ignores_braces_and_draft_json_inside_think_block(self) -> None:
        raw = (
            "<think>\n"
            'Let me think... maybe I should call {"action": "search", "query": "EBITDA"} first,\n'
            "or draft {invalid json here} before concluding.\n"
            "</think>\n"
            '{"action": "conclude", "title": "Unreconciled $1.0M EBITDA Discrepancy", '
            '"status": "confirmed_red_flag", "severity": "Critical"}'
        )
        obj = _extract_json_obj(raw)
        self.assertIsNotNone(obj)
        assert obj is not None
        self.assertEqual(obj["action"], "conclude")
        self.assertEqual(obj["status"], "confirmed_red_flag")
        self.assertEqual(obj["title"], "Unreconciled $1.0M EBITDA Discrepancy")

    def test_doc_triage_ignores_braces_inside_think_block(self) -> None:
        raw = (
            "<think>\n"
            'Drafting {not valid json} and ["example"] inside reasoning...\n'
            "</think>\n"
            '{"items": [{"classification": "candidate_red_flag", "title": "Untransferred Permit UTH-0441"}]}'
        )
        items = _extract_json_items(raw)
        self.assertIsNotNone(items)
        assert items is not None
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["title"], "Untransferred Permit UTH-0441")

    def test_split_thinking_handles_closed_and_unclosed_tags(self) -> None:
        thought, visible = split_thinking("<think>step 1 {a}</think>\n{\"ok\": true}")
        self.assertEqual(thought, "step 1 {a}")
        self.assertEqual(visible, '{"ok": true}')

        thought2, visible2 = split_thinking("<think>truncated reasoning without closing tag")
        self.assertIn("truncated reasoning", thought2)
        self.assertEqual(visible2, "")


if __name__ == "__main__":
    unittest.main()
