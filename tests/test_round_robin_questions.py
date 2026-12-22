"""Unit tests for round-robin per-document selection in build_verification_questions ($0, deterministic)."""

from __future__ import annotations

import unittest

from dealroom_harness.pipelines.cross_doc_qa import build_verification_questions
from dealroom_harness.types import DealBaselineCard, TriageCard


class TestRoundRobinQuestions(unittest.TestCase):
    def test_early_document_cannot_starve_later_documents_under_cap(self) -> None:
        # 10 distinct red flags in doc A, plus 1 red flag each in docs B, C, D
        cards = [
            TriageCard(
                doc_id="a-cim.docx",
                classification="candidate_red_flag",
                risk_category="Financial/Valuation",
                title=f"CIM Financial Issue Alpha{i}",
            )
            for i in range(10)
        ] + [
            TriageCard(
                doc_id="e-environmental-permit-schedule.docx",
                classification="candidate_red_flag",
                risk_category="Environmental/Regulatory",
                title="Untransferred Utah Permit UTH-0441",
            ),
            TriageCard(
                doc_id="i-insurance-program-summary.docx",
                classification="candidate_red_flag",
                risk_category="Insurance",
                title="Uninsured Gradual Contamination Exclusion",
            ),
            TriageCard(
                doc_id="l-litigation-regulatory-summary.docx",
                classification="candidate_red_flag",
                risk_category="Litigation",
                title="CDPHE RCRA Enforcement Penalty Disparity",
            ),
        ]

        qs = build_verification_questions(
            DealBaselineCard(),
            cards,
            {},
            max_questions=5,
        )
        self.assertEqual(len(qs), 5)
        joined = "\n".join(qs)
        self.assertIn("a-cim.docx", joined)
        self.assertIn("e-environmental-permit-schedule.docx", joined)
        self.assertIn("i-insurance-program-summary.docx", joined)
        self.assertIn("l-litigation-regulatory-summary.docx", joined)


if __name__ == "__main__":
    unittest.main()
