#!/usr/bin/env python3
"""Zero-dependency stdio MCP server exposing dealroom VDR manifest & .xlsx tools.

Speaks JSON-RPC 2.0 over stdin/stdout (Model Context Protocol).
Loads tool schemas directly from tools/schemas/*.json, dispatches calls
to tools/xlsx_tools.py, and logs every tool call to a per-run trajectory file:
  runs/mcp/<run_id>/mcp_trajectory.jsonl

Usage (in MCP client config):
  {
    "mcpServers": {
      "dealroom-xlsx": {
        "command": "python3",
        "args": ["/Users/dc/dealroom/tools/mcp_server.py"]
      }
    }
  }
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

TOOLS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOLS_DIR.parent
SCHEMAS_DIR = TOOLS_DIR / "schemas"
DEFAULT_TRAJECTORY_ROOT = REPO_ROOT / "runs" / "mcp"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.xlsx_tools import dispatch  # noqa: E402

PROTOCOL_VERSION = "2024-11-05"
MAX_STORED_RESULT_CHARS = 24_000


def _now_iso() -> str:
    return dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


class TrajectoryLogger:
    """Append-only JSONL logger saving one MCP session into runs/mcp/<run_id>/."""

    def __init__(
        self,
        base_dir: Optional[Path] = None,
        run_id: Optional[str] = None,
        label: Optional[str] = None,
    ) -> None:
        env_dir = os.environ.get("DEALROOM_MCP_TRAJECTORY_DIR", "").strip()
        root = Path(env_dir) if env_dir else (base_dir or DEFAULT_TRAJECTORY_ROOT)
        env_run_id = os.environ.get("DEALROOM_MCP_RUN_ID", "").strip()
        ts = dt.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
        self.run_id = run_id or env_run_id or f"mcp-{ts}-{uuid.uuid4().hex[:6]}"
        self.run_dir = root / self.run_id
        self.jsonl_path = self.run_dir / "mcp_trajectory.jsonl"
        self.meta_path = self.run_dir / "meta.json"
        self.started_at = _now_iso()
        self.client_name = ""
        self.label = label or os.environ.get("DEALROOM_MCP_LABEL", "").strip()
        self.step = 0
        self._initialized_dir = False

    def _ensure_dir(self) -> None:
        if not self._initialized_dir:
            self.run_dir.mkdir(parents=True, exist_ok=True)
            self._initialized_dir = True
            self._write_meta()

    def _write_meta(self) -> None:
        meta = {
            "run_id": self.run_id,
            "label": self.label,
            "client_name": self.client_name,
            "started_at": self.started_at,
            "updated_at": _now_iso(),
            "step_count": self.step,
            "trajectory_file": str(self.jsonl_path),
        }
        tmp = self.meta_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.meta_path)

    def record_initialize(self, params: Dict[str, Any]) -> None:
        client = params.get("clientInfo") or {}
        if isinstance(client, dict):
            name = str(client.get("name") or "").strip()
            ver = str(client.get("version") or "").strip()
            self.client_name = f"{name} {ver}".strip() if name else self.client_name
        if self._initialized_dir:
            self._write_meta()

    def record_tool_call(
        self,
        *,
        req_id: Any,
        tool: str,
        args: Dict[str, Any],
        duration_ms: float,
        is_error: bool,
        result_text: str,
    ) -> None:
        self._ensure_dir()
        self.step += 1
        preview = result_text[:400] + ("..." if len(result_text) > 400 else "")
        stored_full = (
            result_text
            if len(result_text) <= MAX_STORED_RESULT_CHARS
            else result_text[:MAX_STORED_RESULT_CHARS] + "\n... [truncated for trajectory log]"
        )
        entry = {
            "step": self.step,
            "ts": _now_iso(),
            "run_id": self.run_id,
            "req_id": req_id,
            "tool": tool,
            "args": args,
            "duration_ms": round(duration_ms, 2),
            "is_error": is_error,
            "result_bytes": len(result_text.encode("utf-8")),
            "result_preview": preview,
            "result_text": stored_full,
        }
        with self.jsonl_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        self._write_meta()


def load_schemas() -> List[Dict[str, Any]]:
    schemas = []
    for path in sorted(SCHEMAS_DIR.glob("*.json")):
        schemas.append(json.loads(path.read_text(encoding="utf-8")))
    return schemas


def _send(obj: Dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, default=str) + "\n")
    sys.stdout.flush()


def handle_request(
    req: Dict[str, Any],
    schemas: List[Dict[str, Any]],
    logger: Optional[TrajectoryLogger] = None,
) -> Optional[Dict[str, Any]]:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    # Notifications have no id and expect no response
    if req_id is None:
        return None

    if method == "initialize":
        if logger is not None:
            logger.record_initialize(params)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "dealroom-xlsx", "version": "0.2.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": schemas},
        }

    if method == "tools/call":
        name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        t0 = time.perf_counter()
        try:
            result = dispatch(name, arguments)
            result_text = json.dumps(result, indent=2, ensure_ascii=False, default=str)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if logger is not None:
                logger.record_tool_call(
                    req_id=req_id,
                    tool=name,
                    args=arguments,
                    duration_ms=elapsed_ms,
                    is_error=False,
                    result_text=result_text,
                )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": result_text}],
                    "isError": False,
                },
            }
        except Exception as exc:
            err_text = f"{type(exc).__name__}: {exc}"
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if logger is not None:
                logger.record_tool_call(
                    req_id=req_id,
                    tool=name,
                    args=arguments,
                    duration_ms=elapsed_ms,
                    is_error=True,
                    result_text=err_text,
                )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": err_text}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    schemas = load_schemas()
    logger = TrajectoryLogger()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}})
            continue
        resp = handle_request(req, schemas, logger=logger)
        if resp is not None:
            _send(resp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
