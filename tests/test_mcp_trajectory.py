"""Tests for MCP server per-run mcp_trajectory.jsonl logging and tasks_server trajectory API helpers."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.tasks_server import _list_mcp_trajectories, _load_mcp_trajectory, _run_mcp_demo_session

REPO_ROOT = Path(__file__).resolve().parent.parent
MCP_SERVER = REPO_ROOT / "tools" / "mcp_server.py"


class TestMcpTrajectory(unittest.TestCase):
    def test_mcp_server_writes_per_run_trajectory_jsonl_and_meta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            env["DEALROOM_MCP_TRAJECTORY_DIR"] = tmp
            env["DEALROOM_MCP_RUN_ID"] = "mcp-unit-test-01"
            env["DEALROOM_MCP_LABEL"] = "corporate-ma/review-data-room-red-flag-review"

            reqs = "\n".join(
                [
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 1,
                            "method": "initialize",
                            "params": {"clientInfo": {"name": "unit-client", "version": "1.0"}},
                        }
                    ),
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/call",
                            "params": {"name": "get_room_manifest", "arguments": {"max_tokens": 1200}},
                        }
                    ),
                    json.dumps(
                        {
                            "jsonrpc": "2.0",
                            "id": 3,
                            "method": "tools/call",
                            "params": {"name": "nonexistent_tool", "arguments": {}},
                        }
                    ),
                ]
            ) + "\n"

            proc = subprocess.run(
                [sys.executable, str(MCP_SERVER)],
                input=reqs,
                text=True,
                capture_output=True,
                env=env,
                check=True,
            )
            responses = [json.loads(ln) for ln in proc.stdout.strip().splitlines()]
            self.assertEqual(len(responses), 3)
            self.assertFalse(responses[1]["result"]["isError"])
            self.assertTrue(responses[2]["result"]["isError"])

            listed = _list_mcp_trajectories(base_dir=Path(tmp))
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["run_id"], "mcp-unit-test-01")
            self.assertEqual(listed[0]["step_count"], 2)
            self.assertEqual(listed[0]["error_count"], 1)
            self.assertEqual(listed[0]["client_name"], "unit-client 1.0")

            detail = _load_mcp_trajectory("mcp-unit-test-01", base_dir=Path(tmp))
            self.assertIsNotNone(detail)
            assert detail is not None
            self.assertEqual(len(detail["events"]), 2)
            self.assertEqual(detail["events"][0]["tool"], "get_room_manifest")
            self.assertFalse(detail["events"][0]["is_error"])
            self.assertEqual(detail["events"][1]["tool"], "nonexistent_tool")
            self.assertTrue(detail["events"][1]["is_error"])

    def test_demo_mcp_session_saves_multi_step_trajectory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            traj = _run_mcp_demo_session(
                "corporate-ma__review-data-room-red-flag-review",
                base_dir=Path(tmp),
            )
            self.assertGreaterEqual(traj["step_count"], 4)
            self.assertEqual(traj["error_count"], 0)
            self.assertIn("get_room_manifest", traj["tools_used"])
            self.assertIn("formula_audit", traj["tools_used"])
            self.assertTrue(Path(traj["trajectory_file"]).is_file())

    def test_combined_reasoning_plus_mcp_trajectory(self) -> None:
        from dealroom_harness.trajectory import list_all_trajectories, load_any_trajectory
        from tools.tasks_server import _run_reasoning_plus_mcp_demo

        with tempfile.TemporaryDirectory() as tmp:
            t_dir = Path(tmp) / "trajectories"
            m_dir = Path(tmp) / "mcp"
            combined = _run_reasoning_plus_mcp_demo(
                "corporate-ma__review-data-room-red-flag-review",
                trajectories_dir=t_dir,
                mcp_dir=m_dir,
            )
            self.assertEqual(combined["trajectory_type"], "full_reasoning")
            self.assertGreaterEqual(combined["reasoning_steps"], 5)
            self.assertGreaterEqual(combined["tool_calls"], 4)
            kinds = {e["kind"] for e in combined["events"]}
            self.assertIn("stage", kinds)
            self.assertIn("assistant", kinds)
            self.assertIn("tool_result", kinds)
            # Both full_reasoning and underlying mcp_wire appear in unified dropdown list
            all_runs = list_all_trajectories(trajectories_dir=t_dir, mcp_dir=m_dir)
            types = {r["trajectory_type"] for r in all_runs}
            self.assertEqual(types, {"full_reasoning", "mcp_wire"})
            reloaded = load_any_trajectory(combined["run_id"], trajectories_dir=t_dir, mcp_dir=m_dir)
            self.assertIsNotNone(reloaded)
            assert reloaded is not None
            self.assertEqual(reloaded["step_count"], combined["step_count"])


if __name__ == "__main__":
    unittest.main()
