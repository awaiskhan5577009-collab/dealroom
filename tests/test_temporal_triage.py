"""Unit tests for batched, concurrent, dollar-capped Temporal-compatible triage workflow."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from dealroom_harness.data import load_vdr_corpus
from dealroom_harness.llm import ScriptedLM
from dealroom_harness.pipelines.doc_triage import select_triage_candidates
from dealroom_harness.temporal_triage import LocalTemporalRunner, TriageWorkflowConfig

RIDGELINE_DOCS = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)


class TestTemporalTriageWorkflow(unittest.TestCase):
    def test_select_triage_candidates_cost_estimate(self) -> None:
        docs, _ = load_vdr_corpus(RIDGELINE_DOCS)
        plan = select_triage_candidates(docs, use_trigger_filter=False)
        self.assertEqual(plan["total_docs"], 13)
        self.assertEqual(plan["candidate_count"], 13)
        self.assertGreater(plan["est_usd"], 0.0)
        self.assertGreater(plan["total_windows"], 0)

    def test_local_temporal_runner_batching_and_concurrency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = LocalTemporalRunner(runs_dir=Path(tmp))
            cfg = TriageWorkflowConfig(
                run_id="test-batch-run",
                task_id="corporate-ma/review-data-room-red-flag-review",
                documents_dir=str(RIDGELINE_DOCS),
                batch_size=4,
                max_concurrency=3,
                max_budget_usd=5.0,
                use_trigger_filter=False,
                dry_run=True,
            )
            st = runner.start_run(cfg, blocking=True)
            self.assertEqual(st["status"], "completed")
            self.assertEqual(st["batches_total"], 4)  # 13 docs / 4 = 4 batches
            self.assertEqual(st["batches_completed"], 4)
            self.assertEqual(st["batches_skipped_budget"], 0)
            self.assertGreater(st["spent_usd"], 0.0)
            self.assertTrue((Path(tmp) / "test-batch-run" / "state.json").is_file())
            self.assertEqual(len(runner.list_runs()), 1)

    def test_local_temporal_runner_enforces_hard_dollar_cap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = LocalTemporalRunner(runs_dir=Path(tmp))
            docs, _ = load_vdr_corpus(RIDGELINE_DOCS)
            plan = select_triage_candidates(docs, use_trigger_filter=False)
            tiny_cap = round(plan["est_usd"] * 0.45, 5)  # Forces budget_cap_reached mid-run

            cfg = TriageWorkflowConfig(
                run_id="test-cap-run",
                task_id="corporate-ma/review-data-room-red-flag-review",
                documents_dir=str(RIDGELINE_DOCS),
                batch_size=3,
                max_concurrency=2,
                max_budget_usd=tiny_cap,
                use_trigger_filter=False,
                dry_run=True,
            )
            st = runner.start_run(cfg, blocking=True)
            self.assertEqual(st["status"], "budget_cap_reached")
            self.assertGreater(st["batches_skipped_budget"], 0)
            self.assertLessEqual(st["spent_usd"], tiny_cap + 1e-6)

    def test_live_mode_with_scripted_lm(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runner = LocalTemporalRunner(runs_dir=Path(tmp))
            lm = ScriptedLM(
                [
                    json.dumps(
                        {
                            "items": [
                                {
                                    "classification": "candidate_red_flag",
                                    "risk_category": "Environmental/Regulatory",
                                    "title": "Test finding",
                                    "entities": ["RES"],
                                    "numbers": ["UTH-0441"],
                                    "location": "S1",
                                    "verbatim_quote": "UTH-0441",
                                    "reason": "Untransferred permit",
                                }
                            ]
                        }
                    )
                    for _ in range(40)
                ]
            )
            cfg = TriageWorkflowConfig(
                run_id="test-live-scripted",
                task_id="corporate-ma/review-data-room-red-flag-review",
                documents_dir=str(RIDGELINE_DOCS),
                batch_size=5,
                max_concurrency=2,
                max_budget_usd=5.0,
                use_trigger_filter=True,
                dry_run=False,
            )
            st = runner.start_run(cfg, lm=lm, blocking=True)
            self.assertEqual(st["status"], "completed")
            self.assertGreater(st["cards_found"], 0)
            self.assertTrue((Path(tmp) / "test-live-scripted" / "cards.json").is_file())


if __name__ == "__main__":
    unittest.main()
