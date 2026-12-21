"""Atomic run record persistence under runs/<run_id>/<task_slug>/record.json."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict


def save_run_record(run_dir: Path, record: Dict[str, Any]) -> Path:
    """Save record.json atomically inside run_dir and return its path."""
    target_dir = Path(run_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    record_path = target_dir / "record.json"
    serialized = json.dumps(record, indent=2, ensure_ascii=False, default=str)

    fd, tmp_name = tempfile.mkstemp(prefix=".record-", suffix=".tmp", dir=str(target_dir))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(serialized)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, record_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return record_path


def load_run_record(record_path: Path) -> Dict[str, Any]:
    """Load record.json from a file path or run directory."""
    p = Path(record_path)
    if p.is_dir():
        p = p / "record.json"
    if not p.is_file():
        raise FileNotFoundError(f"Run record not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))
