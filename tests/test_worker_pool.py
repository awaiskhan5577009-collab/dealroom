"""Tests for Temporal Worker Pool Registry & Colab vLLM / High-RAM llama.cpp bootstrap scripts."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from dealroom_harness.temporal_worker import (
    WorkerPoolRegistry,
    render_colab_bootstrap_script,
)


class TestWorkerPoolRegistry(unittest.TestCase):
    def test_seeds_default_colab_vllm_and_llamacpp_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = WorkerPoolRegistry(base_dir=Path(tmp))
            workers = reg.list_workers()
            ids = {w["worker_id"] for w in workers}
            self.assertIn("colab-a100-vllm", ids)
            self.assertIn("colab-a100-highram-llamacpp", ids)
            self.assertIn("local-cpu-api", ids)

            vllm_w = reg.get_worker("colab-a100-vllm")
            assert vllm_w is not None
            self.assertEqual(vllm_w["runtime"], "vllm")
            self.assertIn("Qwen/Qwen3-32B-AWQ", vllm_w["alt_models"])
            self.assertIn("Qwen/Qwen3-14B-AWQ", vllm_w["alt_models"])

            llama_w = reg.get_worker("colab-a100-highram-llamacpp")
            assert llama_w is not None
            self.assertEqual(llama_w["runtime"], "llama.cpp")
            self.assertEqual(llama_w["task_queue"], "llm-colab-highram")

    def test_toggle_heartbeat_upsert_and_colab_scripts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = WorkerPoolRegistry(base_dir=Path(tmp))

            # Heartbeat flips configured -> online
            hb = reg.record_heartbeat("colab-a100-vllm", {"vram_gb": 40, "ram_gb": 51})
            self.assertEqual(hb["status"], "online")
            self.assertEqual(hb["vram_gb"], 40)

            # Drain flips online -> drained
            drained = reg.toggle_worker("colab-a100-vllm", enabled=False)
            self.assertEqual(drained["status"], "drained")
            re_enabled = reg.toggle_worker("colab-a100-vllm", enabled=True)
            self.assertEqual(re_enabled["status"], "online")

            # Bootstrap scripts include vLLM AWQ & llama.cpp High-RAM CPU expert offload flags
            vllm_script = render_colab_bootstrap_script(re_enabled, ui_heartbeat_url="http://127.0.0.1:8770/api/workers/colab-a100-vllm/heartbeat")
            self.assertIn("vllm.entrypoints.openai.api_server", vllm_script)
            self.assertIn("dealroom_harness.temporal_worker", vllm_script)

            llama_w = reg.get_worker("colab-a100-highram-llamacpp")
            assert llama_w is not None
            llama_script = render_colab_bootstrap_script(llama_w)
            self.assertIn("llama-server", llama_script)
            self.assertIn(".ffn_.*_exps.=CPU", llama_script)
            self.assertIn("llm-colab-highram", llama_script)


if __name__ == "__main__":
    unittest.main()
