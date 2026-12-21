"""Inspect any single Part 1 pipeline on real VDR data from the terminal.

Usage:
  python3 -m dealroom_harness.show manifest [--documents DIR]
  python3 -m dealroom_harness.show search_room "<query>" [--documents DIR] [--k 5]
  python3 -m dealroom_harness.show read_doc "<doc_id>" [--start-line 1] [--documents DIR]
  python3 -m dealroom_harness.show anchor_digest [--documents DIR]
  python3 -m dealroom_harness.show doc_triage "<doc_id>" [--documents DIR]
  python3 -m dealroom_harness.show cross_doc_qa "<question>" [--documents DIR]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DEFAULT_DOCUMENTS_DIR = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)

_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
_CODES = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33", "cyan": "36"}


def _paint(text: Any, *styles: str) -> str:
    if not _COLOR or not styles:
        return str(text)
    return "".join(f"\033[{_CODES[s]}m" for s in styles) + str(text) + "\033[0m"


def _ledger_total() -> float:
    try:
        from dealroom_harness.llm import ledger_total_usd

        return float(ledger_total_usd())
    except Exception:
        return 0.0


def _finish(started: float, cost_before: float) -> None:
    elapsed = time.time() - started
    delta = max(0.0, _ledger_total() - cost_before)
    print(_paint(f"\n[new USD: ${delta:.4f}; elapsed: {elapsed:.2f} s]", "dim"))


def _resolve_docs_dir(raw: Optional[str]) -> str:
    return str(Path(raw or DEFAULT_DOCUMENTS_DIR).expanduser().resolve())


def _dump(obj: Any) -> str:
    if is_dataclass(obj) and not isinstance(obj, type):
        obj = asdict(obj)
    return json.dumps(obj, indent=2, ensure_ascii=False, default=str)


def show_manifest(args: argparse.Namespace) -> None:
    from tools.room_manifest import get_room_manifest

    docs_dir = _resolve_docs_dir(args.documents)
    started = time.time()
    cost_before = _ledger_total()
    manifest = get_room_manifest(docs_dir)
    md = manifest.get("compact_markdown")
    if md:
        print(md)
    else:
        print(_dump(manifest))
    _finish(started, cost_before)


def show_search_room(args: argparse.Namespace) -> None:
    from dealroom_harness import adapters
    from dealroom_harness.data import load_vdr_corpus

    docs_dir = _resolve_docs_dir(args.documents)
    started = time.time()
    cost_before = _ledger_total()
    docs, _ = load_vdr_corpus(docs_dir)
    index = adapters.run_build_room_index(docs)
    hits = adapters.run_search_room(index, args.query, k=args.k)
    print(_paint(f"search_room({args.query!r}, k={args.k}) -> {len(hits)} hit(s)\n", "bold"))
    for i, h in enumerate(hits, start=1):
        score_str = f"{h.get('score', 0.0):.3f}"
        print(
            f"#{i} [{_paint(score_str, 'yellow', 'bold')}] "
            f"{_paint(h.get('doc_id', ''), 'cyan')} (line {h.get('start_line', 1)})"
        )
        print(f"   {h.get('snippet', '')}\n")
    _finish(started, cost_before)


def show_read_doc(args: argparse.Namespace) -> None:
    from dealroom_harness import adapters
    from dealroom_harness.data import load_vdr_corpus

    docs_dir = _resolve_docs_dir(args.documents)
    started = time.time()
    cost_before = _ledger_total()
    docs, _ = load_vdr_corpus(docs_dir)
    index = adapters.run_build_room_index(docs)
    win = adapters.run_read_doc(index, args.doc_id, start_line=args.start_line)
    print(
        _paint(
            f"{win.get('doc_id')} (lines {win.get('start_line')}–{win.get('end_line')} "
            f"of {win.get('total_lines')})\n",
            "bold",
        )
    )
    print(win.get("text", ""))
    _finish(started, cost_before)


def show_anchor_digest(args: argparse.Namespace) -> None:
    from dealroom_harness import adapters
    from dealroom_harness.data import load_vdr_corpus
    from dealroom_harness.llm import LM
    from tools.room_manifest import get_room_manifest

    docs_dir = _resolve_docs_dir(args.documents)
    started = time.time()
    cost_before = _ledger_total()
    manifest = get_room_manifest(docs_dir)
    docs, _ = load_vdr_corpus(docs_dir)
    lm = LM(tag="show/anchor_digest")
    baseline = adapters.run_anchor_digest(docs, manifest, lm)
    print(_paint("Deal Baseline Card:\n", "bold"))
    print(_dump(baseline))
    _finish(started, cost_before)


def show_doc_triage(args: argparse.Namespace) -> None:
    from dealroom_harness import adapters
    from dealroom_harness.data import load_vdr_corpus
    from dealroom_harness.llm import LM
    from dealroom_harness.pipelines.doc_triage import triage_document
    from tools.room_manifest import get_room_manifest

    docs_dir = _resolve_docs_dir(args.documents)
    started = time.time()
    cost_before = _ledger_total()
    manifest = get_room_manifest(docs_dir)
    docs, _ = load_vdr_corpus(docs_dir)
    target = next(
        (d for d in docs if d.doc_id == args.doc_id or Path(d.doc_id).name == args.doc_id),
        None,
    )
    if target is None:
        sys.exit(f"Document not found: {args.doc_id}")
    lm = LM(tag="show/doc_triage")
    baseline = adapters.run_anchor_digest(docs, manifest, lm)
    cards = triage_document(target, baseline, lm)
    print(_paint(f"Triage cards for {target.doc_id} ({len(cards)}):\n", "bold"))
    print(_dump([asdict(c) if is_dataclass(c) else c for c in cards]))
    _finish(started, cost_before)


def show_cross_doc_qa(args: argparse.Namespace) -> None:
    from dealroom_harness import adapters
    from dealroom_harness.data import load_vdr_corpus
    from dealroom_harness.llm import LM

    docs_dir = _resolve_docs_dir(args.documents)
    started = time.time()
    cost_before = _ledger_total()
    docs, _ = load_vdr_corpus(docs_dir)
    index = adapters.run_build_room_index(docs)
    docs_by_id = {d.doc_id: d for d in docs}
    lm = LM(tag="show/cross_doc_qa")
    finding = adapters.run_cross_doc_qa(
        args.question,
        lambda q, k=8, folder=None: adapters.run_search_room(index, q, k=k, folder=folder),
        lambda doc_id, start_line=1: adapters.run_read_doc(index, doc_id, start_line=start_line),
        docs_by_id,
        lm,
        hop_budget=3,
    )
    print(_paint(f"Question: {args.question}\n", "bold"))
    print(_dump(finding))
    _finish(started, cost_before)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run one Part 1 pipeline on real VDR data and print output, cost, and time."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("manifest", help="Print the Turn-0 Data Room Manifest")
    p.add_argument("--documents", default=None)
    p.set_defaults(fn=show_manifest)

    p = sub.add_parser("search_room", help="Search the VDR room index")
    p.add_argument("query")
    p.add_argument("--documents", default=None)
    p.add_argument("--k", type=int, default=5)
    p.set_defaults(fn=show_search_room)

    p = sub.add_parser("read_doc", help="Read a bounded window of one document")
    p.add_argument("doc_id")
    p.add_argument("--start-line", type=int, default=1)
    p.add_argument("--documents", default=None)
    p.set_defaults(fn=show_read_doc)

    p = sub.add_parser("anchor_digest", help="Run Pipeline 2 anchor digest")
    p.add_argument("--documents", default=None)
    p.set_defaults(fn=show_anchor_digest)

    p = sub.add_parser("doc_triage", help="Run Pipeline 3 triage on one document")
    p.add_argument("doc_id")
    p.add_argument("--documents", default=None)
    p.set_defaults(fn=show_doc_triage)

    p = sub.add_parser("cross_doc_qa", help="Run Pipeline 4 bounded 3-hop cross-doc QA")
    p.add_argument("question")
    p.add_argument("--documents", default=None)
    p.set_defaults(fn=show_cross_doc_qa)

    args = parser.parse_args(argv)
    args.fn(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
