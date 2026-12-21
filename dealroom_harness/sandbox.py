"""Stdlib read-only workspace & terminal runner (macOS sandbox-exec when permitted)."""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

ALLOWED_BINARIES = frozenset(
    {
        "ls",
        "find",
        "grep",
        "head",
        "tail",
        "wc",
        "sort",
        "uniq",
        "awk",
        "cut",
        "cat",
        "python3",
    }
)

BLOCKED_BINARIES = frozenset(
    {
        "rm",
        "mv",
        "cp",
        "chmod",
        "chown",
        "curl",
        "wget",
        "git",
        "ssh",
        "scp",
        "rsync",
        "sudo",
        "su",
        "dd",
        "mkfs",
        "mkdir",
        "rmdir",
        "touch",
        "ln",
        "truncate",
    }
)

_PARENT_TRAVERSAL_RE = re.compile(r"(?:^|[\s/'\"=])\.\.(?:$|[\s/'\"])")
_REDIRECT_WRITE_RE = re.compile(r"(?<![0-9&])>(?!>?\s*/dev/null\b|&\d\b)")


def jail() -> str:
    """Return the active OS sandbox backend ('sandbox-exec' on macOS if available, else 'none')."""
    if sys.platform == "darwin" and Path("/usr/bin/sandbox-exec").is_file():
        return "sandbox-exec"
    return "none"


def make_workspace(documents_dir: Path) -> Path:
    """Create a temporary workspace exposing ONLY a symlink to `documents_dir`."""
    resolved = Path(documents_dir).expanduser().resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"documents_dir does not exist or is not a directory: {resolved}")
    ws = Path(tempfile.mkdtemp(prefix="dealroom_ws_"))
    (ws / "documents").symlink_to(resolved)
    return ws


def _split_shell_segments(cmd: str) -> List[str]:
    """Split a command string on |, ;, &&, || outside single/double quotes."""
    segments: List[str] = []
    cur: List[str] = []
    quote: Optional[str] = None
    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]
        if quote:
            cur.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < n:
                cur.append(cmd[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            cur.append(ch)
            i += 1
            continue
        if ch == "\\" and i + 1 < n:
            cur.append(ch)
            cur.append(cmd[i + 1])
            i += 2
            continue
        if ch in ("|", ";"):
            seg = "".join(cur).strip()
            if seg:
                segments.append(seg)
            cur = []
            if ch == "|" and i + 1 < n and cmd[i + 1] == "|":
                i += 2
            else:
                i += 1
            continue
        if ch == "&" and i + 1 < n and cmd[i + 1] == "&":
            seg = "".join(cur).strip()
            if seg:
                segments.append(seg)
            cur = []
            i += 2
            continue
        cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        segments.append(tail)
    return segments


def _validate_command(cmd: str) -> Optional[str]:
    if not cmd or not cmd.strip():
        return "Empty command rejected."
    if "<<" in cmd:
        return "Heredocs ('<<') are not permitted."
    if "task.json" in cmd.lower():
        return "Access to task.json is strictly forbidden."
    if _PARENT_TRAVERSAL_RE.search(cmd):
        return "Parent directory traversal ('..') is not permitted."
    # Check shell redirects outside quotes to block file writes
    quote: Optional[str] = None
    unquoted_chars: List[str] = []
    i = 0
    while i < len(cmd):
        ch = cmd[i]
        if quote:
            if ch == "\\" and quote == '"' and i + 1 < len(cmd):
                i += 2
                continue
            if ch == quote:
                quote = None
            unquoted_chars.append(" ")
            i += 1
            continue
        if ch in ("'", '"'):
            quote = ch
            unquoted_chars.append(" ")
            i += 1
            continue
        if ch == "`" or (ch == "$" and i + 1 < len(cmd) and cmd[i + 1] == "("):
            return "Command substitution is not permitted."
        unquoted_chars.append(ch)
        i += 1
    unquoted = "".join(unquoted_chars)
    if _REDIRECT_WRITE_RE.search(unquoted):
        return "Output redirection writes are not permitted."

    segments = _split_shell_segments(cmd)
    if not segments:
        return "Empty command rejected."
    for seg in segments:
        try:
            tokens = shlex.split(seg)
        except ValueError as exc:
            return f"Unparseable shell command: {exc}"
        if not tokens:
            continue
        first = Path(tokens[0]).name
        if first in BLOCKED_BINARIES:
            return f"Blocked binary '{first}' is not permitted."
        if first not in ALLOWED_BINARIES:
            return f"Command '{first}' is not in the read-only allowlist ({', '.join(sorted(ALLOWED_BINARIES))})."
    return None


def _seatbelt_profile() -> str:
    return (
        "(version 1)\n"
        "(allow default)\n"
        "(deny network*)\n"
        "(deny file-write*)\n"
        '(allow file-write* (subpath "/tmp") (subpath "/private/tmp") '
        '(literal "/dev/null") (literal "/dev/stdout") (literal "/dev/stderr"))\n'
        '(deny file-read* (regex #".*task\\.json.*"))\n'
    )


def _scrubbed_env() -> Dict[str, str]:
    repo_root = str(Path(__file__).resolve().parent.parent)
    return {
        "PATH": "/usr/bin:/bin:/usr/local/bin",
        "HOME": "/tmp",
        "TMPDIR": "/tmp",
        "LANG": "en_US.UTF-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": repo_root,
    }


def _is_nested_sandbox_error(returncode: int, stderr: str) -> bool:
    low = (stderr or "").lower()
    return returncode != 0 and (
        "sandbox_apply" in low
        or "cannot apply sandbox" in low
        or ("sandbox-exec:" in low and "operation not permitted" in low)
    )


def run_terminal(
    cmd: str,
    workspace: Optional[Path] = None,
    timeout: float = 10.0,
) -> Dict[str, Any]:
    """Execute a validated read-only shell/Python command inside `workspace`."""
    reason = _validate_command(cmd)
    if reason:
        return {
            "ok": False,
            "returncode": -1,
            "stdout": "",
            "stderr": reason,
            "timed_out": False,
            "rejected": True,
            "reason": reason,
        }

    cwd = str(Path(workspace).resolve()) if workspace is not None else os.getcwd()
    env = _scrubbed_env()
    shell_argv = ["/bin/sh", "-c", cmd]

    use_seatbelt = jail() == "sandbox-exec"
    argv = (
        ["/usr/bin/sandbox-exec", "-p", _seatbelt_profile(), *shell_argv]
        if use_seatbelt
        else shell_argv
    )

    try:
        proc = subprocess.run(
            argv,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        # Gracefully fall back if running inside an outer macOS sandbox that forbids nested sandbox-exec
        if use_seatbelt and _is_nested_sandbox_error(proc.returncode, proc.stderr):
            proc = subprocess.run(
                shell_argv,
                cwd=cwd,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                stdin=subprocess.DEVNULL,
            )
    except subprocess.TimeoutExpired as exc:
        out_s = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err_s = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        msg = f"Command timed out after {timeout}s."
        return {
            "ok": False,
            "returncode": -1,
            "stdout": out_s,
            "stderr": err_s or msg,
            "timed_out": True,
            "rejected": False,
            "reason": msg,
        }

    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "timed_out": False,
        "rejected": False,
        "reason": "" if proc.returncode == 0 else f"Exited with code {proc.returncode}",
    }
