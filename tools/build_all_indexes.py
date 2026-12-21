#!/usr/bin/env python3
"""Build persistent SQLite BM25 indexes (`indexes/<slug>/bm25.sqlite`) for all 12 VDRs in parallel."""

from __future__ import annotations

import argparse
import concurrent.futures
import time
from pathlib import Path
from typing import Any, Dict, Tuple

from dealroom_harness.eval.runner import DEFAULT_TASKS_ROOT, discover_tasks
from dealroom_harness.pipelines.room_index import build_or_open_vdr_index


def _build_one(args: Tuple[str, bool]) -> Dict[str, Any]:
    tj_str, refresh = args
    tj = Path(tj_str)
    docs_dir = (tj.parent / "documents").resolve()
    t0 = time.time()
    idx = build_or_open_vdr_index(docs_dir, refresh=refresh)
    elapsed = round(time.time() - t0, 2)
    size_mb = round(idx.db_path.stat().st_size / (1024 * 1024), 2)
    # Smoke-test query latency
    tq = time.time()
    hits = idx.search("change of control consent", k=3)
    q_ms = round((time.time() - tq) * 1000.0, 1)
    return {
        "slug": idx.db_path.parent.name,
        "docs": idx.n_docs,
        "chunks": idx.n_chunks,
        "size_mb": size_mb,
        "sec": elapsed,
        "q_ms": q_ms,
        "hits": len(hits),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Build persistent SQLite BM25 indexes for all 12 VDRs.")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    tasks = [(str(p), args.refresh) for p in discover_tasks(DEFAULT_TASKS_ROOT)]
    print(f"Building SQLite BM25 indexes for {len(tasks)} VDRs ({args.workers} workers)...", flush=True)
    t_all = time.time()
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        for res in pool.map(_build_one, tasks):
            print(
                f"  [OK] {res['slug']:48s} | docs={res['docs']:4d} | chunks={res['chunks']:6d} | "
                f"{res['size_mb']:6.2f} MB | build={res['sec']:6.1f}s | q={res['q_ms']:4.1f}ms",
                flush=True,
            )
    print(f"Done all {len(tasks)} SQLite BM25 indexes in {time.time() - t_all:.1f}s.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
