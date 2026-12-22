"""Regression unit tests for _seed_findings_store RF-00 overwrite bug ($0, deterministic)."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from dealroom_harness.adapters import _seed_findings_store
from dealroom_harness.agent.memory import FindingsStore
from dealroom_harness.types import FindingRecord


class TestSeedFindingsStore(unittest.TestCase):
    def test_multiple_default_rf00_findings_do_not_overwrite_each_other(self) -> None:
        """All Part 1 verify_cross_doc findings default to issue_id='RF-00' and must all persist."""
        findings = [
            FindingRecord(
                issue_id="RF-00",
                title="Unreconciled $1.0M Adjusted EBITDA Discrepancy",
                status="confirmed_red_flag",
                category="Financial/Valuation",
                severity="Critical",
                summary="CIM reports $22.8M vs QoE $23.8M.",
                support_docs=["confidential-information-memorandum.docx", "qoe-data-request-response.xlsx"],
            ),
            FindingRecord(
                issue_id="RF-00",
                title="Untransferred Utah Hazardous Waste Permit UTH-0441",
                status="confirmed_red_flag",
                category="Environmental/Regulatory",
                severity="Critical",
                summary="Permit remains in dormant Pinnacle Waste Solutions, LLC.",
                support_docs=["environmental-permit-schedule.docx", "org-chart-equity-structure.docx"],
            ),
            FindingRecord(
                issue_id="RF-00",
                title="Stale 2019 Phase II ESA at Grand Junction HQ",
                status="confirmed_red_flag",
                category="Environmental/Regulatory",
                severity="High",
                summary="Phase II ESA is over 5.5 years old.",
                support_docs=["phase-ii-esa-executive-summary.docx"],
            ),
            FindingRecord(
                issue_id="RF-00",
                title="Wyoming Permit WY-HW-2019-033 Timely Renewal",
                status="cleared_non_issue",
                category="Environmental/Regulatory",
                severity="Low",
                summary="Timely filed prior to expiration.",
                support_docs=["environmental-permit-schedule.docx"],
            ),
            FindingRecord(
                issue_id="RF-00",
                title="Unsubstantiated Speculation",
                status="unsubstantiated",
                category="Other",
                severity="Low",
                summary="Should be skipped.",
            ),
        ]

        with tempfile.TemporaryDirectory() as tmp:
            store = FindingsStore(Path(tmp))
            _seed_findings_store(store, findings)
            saved = store.list_all()

        self.assertEqual(len(saved), 4)
        rf_ids = [r.issue_id for r in saved if r.status == "confirmed_red_flag"]
        cl_ids = [r.issue_id for r in saved if r.status == "cleared_non_issue"]
        self.assertEqual(rf_ids, ["RF-01", "RF-02", "RF-03"])
        self.assertEqual(cl_ids, ["CL-01"])

    def test_duplicate_titles_with_default_rf00_still_deduplicate(self) -> None:
        findings = [
            FindingRecord(
                issue_id="RF-00",
                title="Unreconciled $1.0M Adjusted EBITDA Discrepancy",
                status="confirmed_red_flag",
                category="Financial/Valuation",
                severity="High",
                summary="First version.",
            ),
            FindingRecord(
                issue_id="RF-00",
                title="Unreconciled $1.0M Adjusted EBITDA Discrepancy",
                status="confirmed_red_flag",
                category="Financial/Valuation",
                severity="Critical",
                summary="Updated version.",
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            store = FindingsStore(Path(tmp))
            _seed_findings_store(store, findings)
            saved = store.list_all()

        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].issue_id, "RF-01")
        self.assertEqual(saved[0].severity, "Critical")


if __name__ == "__main__":
    unittest.main()
