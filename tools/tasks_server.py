#!/usr/bin/env python3
"""API & Static Server for the Dealroom 12-Task React Dashboard + Temporal Triage UI.

Serves:
  - GET  /api/health
  - GET  /api/tasks                          (all 12 task.json benchmarks profiled)
  - GET  /api/tasks/<slug>/detail            (manifest + deliverables + criteria summary)
  - GET  /api/tasks/<slug>/manifest          (live/cached Turn-0 manifest markdown)
  - POST /api/tasks/<slug>/estimate          (Hop-0 candidate scan + token/USD estimate)
  - GET  /api/triage/runs                    (all triage workflow runs)
  - POST /api/triage/start                   (start batched, concurrent, dollar-capped workflow)
  - GET  /api/triage/runs/<run_id>           (live workflow state, batches, events)
  - POST /api/triage/runs/<run_id>/signal    (pause | resume | cancel)

Static React UI served from tools/tasks_ui/dist/.

Run:
  python3 /Users/dc/dealroom/tools/tasks_server.py --port 8770
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import mimetypes
import sys
import uuid
from collections import Counter
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, unquote, urlparse

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dealroom_harness.data import load_eval_answer_key, load_task_for_solver, load_vdr_corpus  # noqa: E402
from dealroom_harness.eval.runner import DEFAULT_TASKS_ROOT, discover_tasks  # noqa: E402
from dealroom_harness.llm import ledger_total_usd  # noqa: E402
from dealroom_harness.pipelines.doc_triage import select_triage_candidates  # noqa: E402
from dealroom_harness.temporal_triage import DEFAULT_RUNNER, TriageWorkflowConfig  # noqa: E402
from tools.room_manifest import get_room_manifest  # noqa: E402

UI_DIST_DIR = TOOLS_DIR / "tasks_ui" / "dist"


def _slug_for(task_json: Path) -> str:
    rel = task_json.parent.relative_to(DEFAULT_TASKS_ROOT).as_posix()
    return rel.replace("/", "__")


def _list_all_tasks() -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = []
    for tj in discover_tasks(DEFAULT_TASKS_ROOT):
        si = load_task_for_solver(tj)
        ak = load_eval_answer_key(tj)
        slug = _slug_for(tj)
        docs_dir = Path(si.documents_dir)
        files = (
            [p for p in docs_dir.rglob("*") if p.is_file() and not p.name.startswith(".")]
            if docs_dir.is_dir()
            else []
        )
        exts = dict(Counter(p.suffix.lower() or "(none)" for p in files))
        manifest_path = REPO_ROOT / "manifests" / slug / "manifest.json"

        issue_count = sum(1 for c in ak.criteria if c.title.startswith("ISSUE_"))
        distractor_count = sum(1 for c in ak.criteria if c.title.startswith("DISTRACTOR_"))
        # Estimate rough doc-level triage cost using fast file-size heuristic (instant, zero disk content reads)
        total_bytes = sum(p.stat().st_size for p in files)
        est_ratio = 1.0 if len(files) <= 50 else 0.30
        est_triggered = max(1, int(len(files) * est_ratio))
        est_usd_fast = round((est_triggered * 1400 / 1_000_000) * 0.15 + (est_triggered * 350 / 1_000_000) * 0.60, 3)

        runs = DEFAULT_RUNNER.list_runs(task_id=si.task_id)
        tasks.append(
            {
                "slug": slug,
                "task_id": si.task_id,
                "category": si.task_id.split("/")[0],
                "title": si.title,
                "work_type": si.work_type,
                "tags": si.tags,
                "instructions": si.instructions,
                "deliverables": list(si.deliverables.values()),
                "documents_dir": si.documents_dir,
                "doc_count": len(files),
                "total_mb": round(total_bytes / (1024 * 1024), 1),
                "extensions": exts,
                "criteria_count": len(ak.criteria),
                "issue_criteria": issue_count,
                "distractor_criteria": distractor_count,
                "has_cached_manifest": manifest_path.is_file(),
                "mode": "single_tier" if len(files) <= 50 else "two_tier_vdr",
                "est_triggered_docs": est_triggered,
                "est_triage_usd": est_usd_fast,
                "latest_run": runs[0] if runs else None,
            }
        )
    # Sort easiest first (small doc count first)
    tasks.sort(key=lambda t: (t["doc_count"], t["task_id"]))
    return tasks


def _find_task_json(slug_or_id: str) -> Optional[Path]:
    for tj in discover_tasks(DEFAULT_TASKS_ROOT):
        if _slug_for(tj) == slug_or_id:
            return tj
        rel = tj.parent.relative_to(DEFAULT_TASKS_ROOT).as_posix()
        if rel == slug_or_id:
            return tj
    return None


def _build_task_detail(slug: str) -> Dict[str, Any]:
    tj = _find_task_json(slug)
    if not tj:
        raise FileNotFoundError(f"Task not found: {slug}")
    si = load_task_for_solver(tj)
    ak = load_eval_answer_key(tj)
    canonical_slug = _slug_for(tj)

    manifest_path = REPO_ROOT / "manifests" / canonical_slug / "manifest.json"
    manifest_summary = None
    if manifest_path.is_file():
        manifest_summary = get_room_manifest(si.documents_dir, max_tokens=2200, refresh=False)

    criteria_preview = [
        {
            "id": c.id,
            "title": c.title,
            "deliverables": c.deliverables,
            "kind": (
                "distractor"
                if c.title.startswith("DISTRACTOR_")
                else ("issue" if c.title.startswith("ISSUE_") else "rubric")
            ),
        }
        for c in ak.criteria[:40]
    ]
    return {
        "slug": canonical_slug,
        "task_id": si.task_id,
        "title": si.title,
        "work_type": si.work_type,
        "tags": si.tags,
        "instructions": si.instructions,
        "deliverables": list(si.deliverables.values()),
        "documents_dir": si.documents_dir,
        "criteria_count": len(ak.criteria),
        "criteria_preview": criteria_preview,
        "manifest": manifest_summary,
        "runs": DEFAULT_RUNNER.list_runs(task_id=si.task_id),
    }


class TasksHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:  # quiet
        pass

    def _send_json(self, code: int, payload: Any) -> None:
        raw = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_OPTIONS(self) -> None:
        self._send_json(HTTPStatus.OK, {})

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        qs = parse_qs(parsed.query)

        try:
            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "ledger_total_usd": round(ledger_total_usd(), 6),
                        "engine": DEFAULT_RUNNER.engine_info(),
                    },
                )
                return

            if path == "/api/tasks":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "tasks": _list_all_tasks(),
                        "engine": DEFAULT_RUNNER.engine_info(),
                        "ledger_total_usd": round(ledger_total_usd(), 6),
                    },
                )
                return

            if path.startswith("/api/tasks/") and path.endswith("/detail"):
                slug = path[len("/api/tasks/") : -len("/detail")].strip("/")
                self._send_json(HTTPStatus.OK, _build_task_detail(slug))
                return

            if path.startswith("/api/tasks/") and path.endswith("/manifest"):
                slug = path[len("/api/tasks/") : -len("/manifest")].strip("/")
                tj = _find_task_json(slug)
                if not tj:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Task not found: {slug}"})
                    return
                si = load_task_for_solver(tj)
                refresh = (qs.get("refresh", ["0"])[0] == "1")
                self._send_json(HTTPStatus.OK, get_room_manifest(si.documents_dir, max_tokens=2400, refresh=refresh))
                return

            if path == "/api/triage/runs":
                task_id = qs.get("task_id", [None])[0]
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "runs": DEFAULT_RUNNER.list_runs(task_id=task_id),
                        "engine": DEFAULT_RUNNER.engine_info(),
                    },
                )
                return

            if path.startswith("/api/triage/runs/"):
                run_id = path[len("/api/triage/runs/") :].strip("/")
                st = DEFAULT_RUNNER.get_run(run_id)
                if st is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Run not found: {run_id}"})
                    return
                self._send_json(HTTPStatus.OK, st)
                return

            # Static React UI fallback
            self._serve_static(path)
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"{type(exc).__name__}: {exc}"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        try:
            body = self._read_json()

            if path.startswith("/api/tasks/") and path.endswith("/estimate"):
                slug = path[len("/api/tasks/") : -len("/estimate")].strip("/")
                tj = _find_task_json(slug)
                if not tj:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Task not found: {slug}"})
                    return
                si = load_task_for_solver(tj)
                use_filter = bool(body.get("use_trigger_filter", True))
                in_price = float(body.get("input_usd_per_mtok", 0.15))
                out_price = float(body.get("output_usd_per_mtok", 0.60))
                docs, _ = load_vdr_corpus(si.documents_dir)
                plan = select_triage_candidates(
                    docs,
                    use_trigger_filter=use_filter,
                    input_usd_per_mtok=in_price,
                    output_usd_per_mtok=out_price,
                )
                # Keep payload compact for the UI
                plan["candidates"] = plan["candidates"][:40]
                self._send_json(HTTPStatus.OK, plan)
                return

            if path == "/api/triage/start":
                slug = str(body.get("slug") or "")
                tj = _find_task_json(slug)
                if not tj:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Task not found: {slug}"})
                    return
                si = load_task_for_solver(tj)
                ts = dt.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
                run_id = f"tri-{ts}-{uuid.uuid4().hex[:6]}"
                cfg = TriageWorkflowConfig(
                    run_id=run_id,
                    task_id=si.task_id,
                    documents_dir=si.documents_dir,
                    batch_size=max(1, min(100, int(body.get("batch_size", 5)))),
                    max_concurrency=max(1, min(16, int(body.get("max_concurrency", 4)))),
                    max_budget_usd=max(0.0, float(body.get("max_budget_usd", 1.50))),
                    use_trigger_filter=bool(body.get("use_trigger_filter", True)),
                    dry_run=bool(body.get("dry_run", True)),
                    input_usd_per_mtok=float(body.get("input_usd_per_mtok", 0.15)),
                    output_usd_per_mtok=float(body.get("output_usd_per_mtok", 0.60)),
                    model=str(body.get("model", "openai/gpt-4.1-mini")),
                )
                st = DEFAULT_RUNNER.start_run(cfg, blocking=False)
                self._send_json(HTTPStatus.ACCEPTED, st)
                return

            if path.startswith("/api/triage/runs/") and path.endswith("/signal"):
                run_id = path[len("/api/triage/runs/") : -len("/signal")].strip("/")
                action = str(body.get("action") or "")
                st = DEFAULT_RUNNER.signal(run_id, action)
                self._send_json(HTTPStatus.OK, st)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"{type(exc).__name__}: {exc}"})

    def _serve_static(self, req_path: str) -> None:
        if not UI_DIST_DIR.is_dir():
            self._send_json(
                HTTPStatus.OK,
                {"message": "UI not built yet. Run npm --prefix tools/tasks_ui run build"},
            )
            return
        rel = req_path.lstrip("/") or "index.html"
        target = (UI_DIST_DIR / rel).resolve()
        if not str(target).startswith(str(UI_DIST_DIR.resolve())) or not target.is_file():
            target = UI_DIST_DIR / "index.html"
        ctype, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> int:
    ap = argparse.ArgumentParser(description="Dealroom 12-Task Dashboard & Temporal Triage Server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8770)
    args = ap.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), TasksHandler)
    print(f"Dealroom 12-Task + Temporal Triage UI running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
