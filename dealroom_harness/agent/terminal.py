"""Read-only sandboxed terminal ToolSpec for exact spreadsheet/file inspection & math."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from dealroom_harness.sandbox import make_workspace, run_terminal
from dealroom_harness.types import AgentConfig, ToolSpec


def make_terminal_tool(config: AgentConfig) -> ToolSpec:
    """Create the `run_terminal` tool bound to `config.workspace` (or lazily built from `documents_dir`)."""
    cached_ws: Optional[Path] = Path(config.workspace).resolve() if config.workspace else None

    def _get_workspace() -> Optional[Path]:
        nonlocal cached_ws
        if cached_ws is not None:
            return cached_ws
        if config.documents_dir is not None:
            cached_ws = make_workspace(Path(config.documents_dir))
            return cached_ws
        return None

    def _run(cmd: str) -> str:
        res = run_terminal(cmd, workspace=_get_workspace(), timeout=config.terminal_timeout)
        stdout = (res.get("stdout") or "").rstrip()
        stderr = (res.get("stderr") or "").rstrip()
        if res.get("rejected"):
            raise RuntimeError(f"Command rejected: {res.get('reason') or stderr}")
        if res.get("timed_out"):
            parts = [f"Command timed out after {config.terminal_timeout}s."]
            if stdout:
                parts.append(f"STDOUT:\n{stdout}")
            if stderr:
                parts.append(f"STDERR:\n{stderr}")
            raise RuntimeError("\n".join(parts))
        if not res.get("ok"):
            parts = [f"Command failed (exit code {res.get('returncode')})."]
            if stdout:
                parts.append(f"STDOUT:\n{stdout}")
            if stderr:
                parts.append(f"STDERR:\n{stderr}")
            raise RuntimeError("\n".join(parts))
        if stdout and stderr:
            return f"{stdout}\n[stderr]\n{stderr}"
        return stdout or stderr or "(no output)"

    return ToolSpec(
        name="run_terminal",
        description=(
            "Run a read-only shell or python3 command inside the sandboxed workspace "
            "(where `documents/` holds the data room files). Allowed binaries: ls, find, grep, "
            "head, tail, wc, sort, uniq, awk, cut, cat, python3. Use for exact arithmetic, "
            "reconciliations, and verifying numbers. No network, no file writes, no task.json."
        ),
        parameters={
            "type": "object",
            "properties": {
                "cmd": {
                    "type": "string",
                    "description": "Read-only shell command to execute inside the workspace.",
                }
            },
            "required": ["cmd"],
        },
        fn=_run,
        read_only=False,
    )
