#!/usr/bin/env python3
"""Temporal Worker Pool manager & Colab GPU worker runner (vLLM A100 + High-RAM llama.cpp).

Provides:
  1. WorkerPoolRegistry persisted under `runs/workers/registry.json` (pre-seeded with
     3 profiles: Local CPU API, Colab A100 vLLM [Qwen3-30B-A3B / Qwen3-32B], and
     Colab A100 High-RAM llama.cpp [GGUF MoE with CPU expert offload]).
  2. One-click Colab bootstrap script generator (`render_colab_bootstrap_script`) so
     you can paste a single cell into Google Colab A100 to start vLLM or llama.cpp +
     attach the Colab GPU to the Temporal triage worker pool.
  3. Real `temporalio` Worker CLI (`python3 -m dealroom_harness.temporal_worker`)
     supporting both Temporal Cloud (API key / TLS) and local `temporal server start-dev`.

CLI usage:
  python3 -m dealroom_harness.temporal_worker --profile colab-a100-vllm --print-colab-script
  python3 -m dealroom_harness.temporal_worker --profile colab-a100-highram-llamacpp --print-colab-script
  python3 -m dealroom_harness.temporal_worker --queue llm-colab-a100 --address localhost:7233
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import os
import threading
import time
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from dealroom_harness.temporal_triage import HAS_TEMPORALIO

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WORKERS_DIR = REPO_ROOT / "runs" / "workers"
HEARTBEAT_STALE_SEC = 90.0


def _now_iso() -> str:
    return dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class WorkerProfile:
    worker_id: str
    name: str
    runtime: str  # "vllm" | "llama.cpp" | "api"
    hardware: str
    model: str
    alt_models: List[str]
    task_queue: str
    endpoint_url: str
    max_concurrency: int = 4
    enabled: bool = True
    temporal_address: str = "quickstart-dougchang-c1d4bacb.jqhur.tmprl.cloud:7233"
    temporal_namespace: str = "quickstart-dougchang-c1d4bacb.jqhur"
    status: str = "configured"  # configured | online | stale | drained
    last_heartbeat: Optional[str] = None
    last_heartbeat_epoch: float = 0.0
    vram_gb: Optional[float] = None
    ram_gb: Optional[float] = None
    batches_completed: int = 0
    notes: str = ""


def default_worker_profiles() -> List[WorkerProfile]:
    return [
        WorkerProfile(
            worker_id="colab-a100-vllm",
            name="Colab A100 — vLLM (Qwen3-32B / Qwen3-30B-A3B)",
            runtime="vllm",
            hardware="Colab A100 40GB VRAM",
            model="Qwen/Qwen3-32B-AWQ",
            alt_models=[
                "Qwen/Qwen3-32B-AWQ",
                "Qwen/Qwen3-14B-AWQ",
                "Qwen/Qwen3-30B-A3B-FP8",
                "Qwen/QwQ-32B-AWQ",
            ],
            task_queue="llm-colab-a100",
            endpoint_url="http://127.0.0.1:8000/v1",
            max_concurrency=6,
            enabled=True,
            notes="100% on-GPU 4-bit AWQ via vLLM continuous batching (~60-120 tok/s). Use Qwen3-30B-A3B for fast VDR triage or Qwen3-32B for deeper reasoning.",
        ),
        WorkerProfile(
            worker_id="colab-a100-highram-llamacpp",
            name="Colab A100 High-RAM — llama.cpp (80B MoE CPU+GPU Offload)",
            runtime="llama.cpp",
            hardware="Colab A100 40GB VRAM + 83.5GB High-RAM",
            model="Qwen3-Next-80B-A3B-Instruct-Q4_K_M.gguf",
            alt_models=[
                "Qwen3-Next-80B-A3B-Instruct-Q4_K_M.gguf",
                "Qwen3-32B-Q4_K_M.gguf",
                "DeepSeek-R1-Distill-Qwen-32B-Q4_K_M.gguf",
            ],
            task_queue="llm-colab-highram",
            endpoint_url="http://127.0.0.1:8001/v1",
            max_concurrency=2,
            enabled=True,
            notes="Hybrid GPU+CPU expert offload (-ot '.ffn_.*_exps.=CPU') leveraging Colab's 83.5GB High-RAM + 40GB A100 VRAM for larger sparse MoE testing.",
        ),
        WorkerProfile(
            worker_id="local-cpu-api",
            name="Local CPU — Fireworks / DeepSeek API Pool",
            runtime="api",
            hardware="Local Mac / CPU VM (No GPU Needed)",
            model="accounts/fireworks/models/qwen3-30b-a3b",
            alt_models=[
                "accounts/fireworks/models/qwen3-30b-a3b",
                "accounts/fireworks/models/deepseek-v3",
                "deepseek-chat",
                "deepseek-reasoner",
            ],
            task_queue="dealroom-triage",
            endpoint_url="https://api.fireworks.ai/inference/v1",
            max_concurrency=8,
            enabled=True,
            status="online",
            last_heartbeat=_now_iso(),
            last_heartbeat_epoch=time.time(),
            notes="Network I/O bound CPU worker calling Fireworks AI or DeepSeek direct APIs concurrently.",
        ),
    ]


class WorkerPoolRegistry:
    """Thread-safe persistent registry of Temporal triage workers (Colab + Local + Cloud)."""

    def __init__(self, base_dir: Path = DEFAULT_WORKERS_DIR) -> None:
        self.base_dir = Path(base_dir)
        self.registry_path = self.base_dir / "registry.json"
        self._lock = threading.Lock()
        self._workers: Dict[str, Dict[str, Any]] = {}
        self._load_or_seed()

    def _load_or_seed(self) -> None:
        if self.registry_path.is_file():
            try:
                raw = json.loads(self.registry_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict) and isinstance(raw.get("workers"), dict):
                    self._workers = raw["workers"]
                    return
            except Exception:
                pass
        self._workers = {w.worker_id: asdict(w) for w in default_worker_profiles()}
        self._save()

    def _save(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)
        tmp = self.registry_path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps({"updated_at": _now_iso(), "workers": self._workers}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp.replace(self.registry_path)

    def _latest_ledger_activity(self) -> Dict[str, Tuple[float, str, int]]:
        """Read tail of .lm_cache/ledger.jsonl to infer live worker activity by model name."""
        # Only infer from global ledger when using the default workers registry (keeps unit tests isolated)
        if self.base_dir != DEFAULT_WORKERS_DIR:
            return {}
        ledger_path = REPO_ROOT / ".lm_cache" / "ledger.jsonl"
        if not ledger_path.is_file():
            return {}
        try:
            with ledger_path.open("rb") as fh:
                fh.seek(0, 2)
                size = fh.tell()
                fh.seek(max(0, size - 32_768))
                tail_lines = fh.read().decode("utf-8", errors="replace").splitlines()[-80:]
        except OSError:
            return {}
        out: Dict[str, Tuple[float, str, int]] = {}
        for line in tail_lines:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                model = str(rec.get("model") or "").strip().lower()
                ts_str = str(rec.get("timestamp") or "").strip()
                if not model or not ts_str:
                    continue
                iso = ts_str.replace("Z", "+00:00")
                epoch = dt.datetime.fromisoformat(iso).timestamp()
                prev_ep, prev_ts, cnt = out.get(model, (0.0, "", 0))
                if epoch >= prev_ep:
                    out[model] = (epoch, ts_str[:19] + "Z (ledger)", cnt + 1)
                else:
                    out[model] = (prev_ep, prev_ts, cnt + 1)
            except Exception:
                continue
        return out

    def _compute_live_status(
        self,
        w: Dict[str, Any],
        ledger_activity: Optional[Dict[str, Tuple[float, str, int]]] = None,
    ) -> Dict[str, Any]:
        out = dict(w)
        if not out.get("enabled", True):
            out["status"] = "drained"
            return out
        if out.get("runtime") == "api":
            out["status"] = "online"
            return out
        hb = float(out.get("last_heartbeat_epoch") or 0.0)
        # Also infer liveness from recent .lm_cache/ledger.jsonl activity for this worker's models
        if ledger_activity:
            model_keys = [str(out.get("model") or "").strip().lower()] + [
                str(m).strip().lower() for m in (out.get("alt_models") or [])
            ]
            for mk in model_keys:
                if mk and mk in ledger_activity:
                    ep, ts_label, recent_cnt = ledger_activity[mk]
                    if ep > hb:
                        hb = ep
                        out["last_heartbeat"] = ts_label
                        out["last_heartbeat_epoch"] = ep
                        if int(out.get("batches_completed") or 0) == 0:
                            out["batches_completed"] = recent_cnt
                    break
        if hb <= 0.0:
            out["status"] = "configured"
        elif time.time() - hb <= max(HEARTBEAT_STALE_SEC, 300.0):
            out["status"] = "online"
        else:
            out["status"] = "stale"
        return out

    def list_workers(self) -> List[Dict[str, Any]]:
        activity = self._latest_ledger_activity()
        with self._lock:
            return [self._compute_live_status(w, activity) for w in self._workers.values()]

    def get_worker(self, worker_id: str) -> Optional[Dict[str, Any]]:
        activity = self._latest_ledger_activity()
        with self._lock:
            w = self._workers.get(worker_id)
            return self._compute_live_status(w, activity) if w else None

    def upsert_worker(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        wid = str(payload.get("worker_id") or "").strip()
        if not wid:
            raise ValueError("worker_id is required")
        with self._lock:
            existing = self._workers.get(wid, {})
            merged = {
                "worker_id": wid,
                "name": str(payload.get("name") or existing.get("name") or wid),
                "runtime": str(payload.get("runtime") or existing.get("runtime") or "vllm"),
                "hardware": str(payload.get("hardware") or existing.get("hardware") or "Colab A100 40GB VRAM"),
                "model": str(payload.get("model") or existing.get("model") or "Qwen/Qwen3-32B-AWQ"),
                "alt_models": list(payload.get("alt_models") or existing.get("alt_models") or []),
                "task_queue": str(payload.get("task_queue") or existing.get("task_queue") or "dealroom-triage"),
                "endpoint_url": str(payload.get("endpoint_url") or existing.get("endpoint_url") or "http://127.0.0.1:8000/v1"),
                "max_concurrency": max(1, min(32, int(payload.get("max_concurrency", existing.get("max_concurrency", 4))))),
                "enabled": bool(payload.get("enabled", existing.get("enabled", True))),
                "temporal_address": str(payload.get("temporal_address") or existing.get("temporal_address") or "quickstart-dougchang-c1d4bacb.jqhur.tmprl.cloud:7233"),
                "temporal_namespace": str(payload.get("temporal_namespace") or existing.get("temporal_namespace") or "quickstart-dougchang-c1d4bacb.jqhur"),
                "status": str(existing.get("status") or "configured"),
                "last_heartbeat": existing.get("last_heartbeat"),
                "last_heartbeat_epoch": float(existing.get("last_heartbeat_epoch") or 0.0),
                "vram_gb": payload.get("vram_gb", existing.get("vram_gb")),
                "ram_gb": payload.get("ram_gb", existing.get("ram_gb")),
                "batches_completed": int(existing.get("batches_completed") or 0),
                "notes": str(payload.get("notes") if "notes" in payload else existing.get("notes", "")),
            }
            self._workers[wid] = merged
            self._save()
            return self._compute_live_status(merged)

    def toggle_worker(self, worker_id: str, enabled: Optional[bool] = None) -> Dict[str, Any]:
        with self._lock:
            w = self._workers.get(worker_id)
            if not w:
                raise KeyError(f"Unknown worker_id: {worker_id}")
            w["enabled"] = (not bool(w.get("enabled", True))) if enabled is None else bool(enabled)
            self._save()
            return self._compute_live_status(w)

    def record_heartbeat(self, worker_id: str, stats: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        stats = stats or {}
        with self._lock:
            w = self._workers.get(worker_id)
            if not w:
                raise KeyError(f"Unknown worker_id: {worker_id}")
            w["last_heartbeat"] = _now_iso()
            w["last_heartbeat_epoch"] = time.time()
            if "vram_gb" in stats:
                w["vram_gb"] = stats["vram_gb"]
            if "ram_gb" in stats:
                w["ram_gb"] = stats["ram_gb"]
            if "batches_completed" in stats:
                w["batches_completed"] = int(stats["batches_completed"])
            if "model" in stats and stats["model"]:
                w["model"] = str(stats["model"])
            self._save()
            return self._compute_live_status(w)

    def delete_worker(self, worker_id: str) -> None:
        with self._lock:
            if worker_id not in self._workers:
                raise KeyError(f"Unknown worker_id: {worker_id}")
            del self._workers[worker_id]
            self._save()


def render_colab_bootstrap_script(worker: Dict[str, Any], ui_heartbeat_url: str = "") -> str:
    """Generate a ready-to-paste Google Colab A100 cell that launches vLLM or llama.cpp + Temporal worker."""
    wid = worker["worker_id"]
    runtime = worker.get("runtime", "vllm")
    model = worker.get("model", "Qwen/Qwen3-32B-AWQ")
    queue = worker.get("task_queue", "llm-colab-a100")
    conc = int(worker.get("max_concurrency", 4))
    t_addr = worker.get("temporal_address", "localhost:7233")
    t_ns = worker.get("temporal_namespace", "default")
    hb_flag = f'--heartbeat-url "{ui_heartbeat_url}"' if ui_heartbeat_url else ""

    if runtime == "llama.cpp":
        return f"""# === Google Colab A100 High-RAM (40GB VRAM + 83.5GB RAM) — llama.cpp Temporal Worker ===
# Worker ID: {wid} | Task Queue: {queue} | Model: {model}

!pip install -q temporalio huggingface_hub
!apt-get -qq update && apt-get -qq install -y cmake build-essential libcurl4-openssl-dev >/dev/null
!git clone --depth 1 https://github.com/ggml-org/llama.cpp /content/llama.cpp 2>/dev/null || true
!cmake -B /content/llama.cpp/build -S /content/llama.cpp -DGGML_CUDA=ON -DLLAMA_CURL=ON && \\
  cmake --build /content/llama.cpp/build --target llama-server -j$(nproc)

# 1) Download GGUF model into High-RAM / local SSD (replace repo_id with your GGUF repo if custom)
import os, subprocess, time
os.environ["DEALROOM_BASE_URL"] = "http://127.0.0.1:8001/v1"
os.environ["DEALROOM_API_KEY"] = "EMPTY"
os.environ["DEALROOM_MODEL"] = "{model}"
os.environ["TEMPORAL_ADDRESS"] = "{t_addr}"      # e.g. <your-ns>.tmprl.cloud:7233
os.environ["TEMPORAL_NAMESPACE"] = "{t_ns}"
# os.environ["TEMPORAL_API_KEY"] = "YOUR_TEMPORAL_CLOUD_API_KEY"

# 2) Start llama-server with hybrid GPU + High-RAM CPU expert offload (for 80B MoE)
#    (For dense 32B Q4_K_M, omit -ot and use -ngl 99 to keep 100% on A100 VRAM)
llama_cmd = [
    "/content/llama.cpp/build/bin/llama-server",
    "-m", "/content/models/{model}",
    "--host", "127.0.0.1", "--port", "8001",
    "--ctx-size", "24576",
    "--parallel", "{conc}",
    "-ngl", "99",
    "-ot", ".ffn_.*_exps.=CPU",
]
llama_proc = subprocess.Popen(llama_cmd)
time.sleep(10)

# 3) Start outbound Temporal Worker polling queue `{queue}` (no inbound port/tunnel needed!)
!PYTHONPATH=/content/dealroom python3 -m dealroom_harness.temporal_worker \\
  --worker-id "{wid}" \\
  --queue "{queue}" \\
  --address "$TEMPORAL_ADDRESS" \\
  --namespace "$TEMPORAL_NAMESPACE" \\
  --max-concurrent-activities {conc} {hb_flag}
"""

    if runtime == "vllm":
        return f"""# === Google Colab A100 (40GB VRAM) — vLLM Temporal Worker ===
# Worker ID: {wid} | Task Queue: {queue} | Model: {model}

!pip install -q vllm temporalio

import os, subprocess, time
os.environ["DEALROOM_BASE_URL"] = "http://127.0.0.1:8000/v1"
os.environ["DEALROOM_API_KEY"] = "EMPTY"
os.environ["DEALROOM_MODEL"] = "{model}"
os.environ["TEMPORAL_ADDRESS"] = "{t_addr}"      # e.g. <your-ns>.tmprl.cloud:7233
os.environ["TEMPORAL_NAMESPACE"] = "{t_ns}"
# os.environ["TEMPORAL_API_KEY"] = "YOUR_TEMPORAL_CLOUD_API_KEY"

# 1) Launch vLLM OpenAI-compatible server on A100 40GB (4-bit AWQ + continuous batching)
vllm_cmd = [
    "python3", "-m", "vllm.entrypoints.openai.api_server",
    "--model", "{model}",
    "--quantization", "awq",
    "--max-model-len", "24576",
    "--gpu-memory-utilization", "0.90",
    "--host", "127.0.0.1",
    "--port", "8000",
]
vllm_proc = subprocess.Popen(vllm_cmd)
time.sleep(25)  # Wait for weights to load into A100 VRAM

# 2) Start outbound Temporal Worker polling queue `{queue}` (survives Colab disconnects!)
!PYTHONPATH=/content/dealroom python3 -m dealroom_harness.temporal_worker \\
  --worker-id "{wid}" \\
  --queue "{queue}" \\
  --address "$TEMPORAL_ADDRESS" \\
  --namespace "$TEMPORAL_NAMESPACE" \\
  --max-concurrent-activities {conc} {hb_flag}
"""

    return f"""# === Local CPU / Cloud API Temporal Worker ===
# Worker ID: {wid} | Task Queue: {queue} | Model: {model}
export DEALROOM_MODEL="{model}"
export TEMPORAL_ADDRESS="{t_addr}"
export TEMPORAL_NAMESPACE="{t_ns}"
PYTHONPATH=/Users/dc/dealroom python3 -m dealroom_harness.temporal_worker \\
  --worker-id "{wid}" \\
  --queue "{queue}" \\
  --address "$TEMPORAL_ADDRESS" \\
  --namespace "$TEMPORAL_NAMESPACE" \\
  --max-concurrent-activities {conc} {hb_flag}
"""


def _heartbeat_loop(heartbeat_url: str, worker_id: str, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        try:
            payload = json.dumps({"worker_id": worker_id, "ts": _now_iso()}).encode("utf-8")
            req = urllib.request.Request(
                heartbeat_url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5):
                pass
        except Exception:
            pass
        stop_event.wait(20.0)


async def _run_temporal_worker(args: argparse.Namespace) -> int:
    if not HAS_TEMPORALIO:
        raise SystemExit(
            "temporalio is not installed in this Python environment. "
            "Install with `pip install temporalio` (e.g. inside your Colab A100 runtime)."
        )
    from temporalio.client import Client
    from temporalio.worker import Worker

    from dealroom_harness.temporal_triage import (
        TriageDealWorkflow,
        scan_and_filter_activity,
        triage_batch_activity,
    )

    api_key = args.api_key or os.environ.get("TEMPORAL_API_KEY", "").strip()
    connect_kwargs: Dict[str, Any] = {"namespace": args.namespace}
    if api_key:
        connect_kwargs["api_key"] = api_key
        connect_kwargs["tls"] = True

    client = await Client.connect(args.address, **connect_kwargs)

    stop_ev = threading.Event()
    if args.heartbeat_url:
        t = threading.Thread(
            target=_heartbeat_loop,
            args=(args.heartbeat_url, args.worker_id, stop_ev),
            daemon=True,
        )
        t.start()

    print(
        f"Temporal Worker `{args.worker_id}` online | address={args.address} "
        f"| namespace={args.namespace} | queue={args.queue} "
        f"| max_concurrent_activities={args.max_concurrent_activities}",
        flush=True,
    )
    try:
        worker = Worker(
            client,
            task_queue=args.queue,
            workflows=[TriageDealWorkflow],
            activities=[scan_and_filter_activity, triage_batch_activity],
            max_concurrent_activities=args.max_concurrent_activities,
        )
        await worker.run()
    finally:
        stop_ev.set()
    return 0


DEFAULT_WORKER_POOL = WorkerPoolRegistry()


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Dealroom Temporal Worker & Colab GPU Bootstrapper")
    ap.add_argument("--worker-id", default="colab-a100-vllm")
    ap.add_argument("--profile", default=None, help="Predefined worker profile ID (e.g. colab-a100-vllm, colab-a100-highram-llamacpp)")
    ap.add_argument("--queue", default="dealroom-triage")
    ap.add_argument("--address", default=os.environ.get("TEMPORAL_ADDRESS", "quickstart-dougchang-c1d4bacb.jqhur.tmprl.cloud:7233"))
    ap.add_argument("--namespace", default=os.environ.get("TEMPORAL_NAMESPACE", "quickstart-dougchang-c1d4bacb.jqhur"))
    ap.add_argument("--api-key", default="")
    ap.add_argument("--max-concurrent-activities", type=int, default=4)
    ap.add_argument("--heartbeat-url", default="")
    ap.add_argument("--print-colab-script", action="store_true", help="Print the ready-to-paste Colab notebook cell and exit.")
    args = ap.parse_args(argv)

    if args.print_colab_script:
        pid = args.profile or args.worker_id
        w = DEFAULT_WORKER_POOL.get_worker(pid)
        if not w:
            raise SystemExit(f"Unknown profile: {pid}. Available: {[x['worker_id'] for x in DEFAULT_WORKER_POOL.list_workers()]}")
        print(render_colab_bootstrap_script(w, ui_heartbeat_url=args.heartbeat_url))
        return 0

    return asyncio.run(_run_temporal_worker(args))


if __name__ == "__main__":
    raise SystemExit(main())
