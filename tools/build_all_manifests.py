#!/usr/bin/env python3
"""Build and cache Turn-0 Data Room Manifests for all 12 task.json VDRs in parallel."""

from __future__ import annotations

import concurrent.futures
import time
from pathlib import Path
from typing import Any, Dict

from dealroom_harness.eval.runner import DEFAULT_TASKS_ROOT, discover_tasks
from tools.room_manifest import get_room_manifest


def _build_one(tj_str: str) -> Dict[str, Any]:
    tj = Path(tj_str)
    docs_dir = str((tj.parent / "documents").resolve())
    t0 = time.time()
    m = get_room_manifest(docs_dir, max_tokens=2400, refresh=False)
    return {
        "slug": m["deal_slug"],
        "files": m["file_count"],
        "mode": m["mode"],
        "anchors": len(m["anchor_files"]),
        "folders": len(m["folders"]) if m["folders"] else 1,
        "tokens": m["estimated_tokens"],
        "from_cache": m["from_cache"],
        "sec": round(time.time() - t0, 1),
    }


def main() -> int:
    tasks = [str(p) for p in discover_tasks(DEFAULT_TASKS_ROOT)]
    print(f"Building manifests for {len(tasks)} task VDRs (4 parallel workers)...", flush=True)
    t_all = time.time()
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        for res in pool.map(_build_one, tasks):
            flag = "CACHED" if res["from_cache"] else "BUILT "
            print(
                f"  [{flag}] {res['slug']:48s} | files={res['files']:4d} | "
                f"folders={res['folders']:2d} | anchors={res['anchors']:2d} | "
                f"tok={res['tokens']:4d} | {res['sec']:5.1f}s",
                flush=True,
            )
    print(f"Done all {len(tasks)} manifests in {time.time() - t_all:.1f}s.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
