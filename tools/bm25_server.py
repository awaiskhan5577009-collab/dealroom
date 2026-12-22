#!/usr/bin/env python3
"""HTTP server for the Dealroom .docx/.pptx BM25 Search UI (no .xlsx).

Run from the repository root:
    python3 tools/bm25_server.py --port 8768
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import unquote, urlparse

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR.parent))

from tools.bm25_docs import (  # noqa: E402
    B,
    DEFAULT_TASK_DIR,
    K1,
    ISSUE_PROBES,
    build_index,
    evaluate_task,
    tokenize,
)

UI_DIST_DIR = TOOLS_DIR / "bm25_ui" / "dist"


class DealroomBM25State:
    def __init__(self, task_dir: Path = DEFAULT_TASK_DIR) -> None:
        self.task_dir = task_dir
        t0 = time.time()
        self.index, self.stats = build_index(task_dir / "documents")
        self.build_seconds = round(time.time() - t0, 3)
        task_json = task_dir / "task.json"
        self.task = json.loads(task_json.read_text(encoding="utf-8")) if task_json.exists() else {}
        self.eval_report = evaluate_task(task_dir, k=8)

    def search(self, query: str, k: int = 8, doc_filter: str | None = None) -> Dict[str, Any]:
        k = max(1, min(int(k or 8), 40))
        t0 = time.time()
        terms = list(dict.fromkeys(tokenize(query)))
        term_info = []
        for term in terms:
            plist = self.index.postings.get(term)
            df = len(plist) if plist else 0
            idf = round(float(self.index.idf.get(term, 0.0)), 4)
            term_info.append({"term": term, "df": df, "idf": idf, "in_corpus": df > 0})

        fetch_k = self.index.n_docs if doc_filter else k
        raw_hits = self.index.search(query, k=fetch_k)
        if doc_filter:
            raw_hits = [(ch, sc) for ch, sc in raw_hits if ch.doc_name == doc_filter][:k]
        ms = round((time.time() - t0) * 1000, 2)

        k1_plus_1 = K1 + 1.0
        hits = []
        for rank, (ch, score) in enumerate(raw_hits, start=1):
            dn = self.index.doc_norm[ch.chunk_id]
            contribs = []
            for ti in term_info:
                if not ti["in_corpus"]:
                    continue
                term = ti["term"]
                tf = next((f for d, f in self.index.postings.get(term, []) if d == ch.chunk_id), 0)
                if tf > 0:
                    sc = self.index.idf[term] * (tf * k1_plus_1) / (tf + dn)
                    contribs.append({"term": term, "tf": tf, "idf": ti["idf"], "score": round(sc, 4)})
            contribs.sort(key=lambda x: -x["score"])
            hits.append(
                {
                    "rank": rank,
                    "chunk_id": ch.chunk_id,
                    "doc_name": ch.doc_name,
                    "doc_type": ch.doc_type,
                    "start_line": ch.start_line,
                    "end_line": ch.end_line,
                    "score": round(score, 4),
                    "matched_terms": contribs,
                    "text": ch.text,
                }
            )
        return {
            "query": query,
            "k": k,
            "ms": ms,
            "terms": term_info,
            "hits": hits,
        }


def make_handler(state: DealroomBM25State):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args) -> None:
            sys.stderr.write(f"[dealroom-bm25] {self.address_string()} - {fmt % args}\n")

        def _cors(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:
            path = unquote(urlparse(self.path).path)
            if path == "/api/info":
                self._send_json(
                    {
                        "title": state.task.get("title", "Dealroom BM25 Search"),
                        "stats": state.stats,
                        "build_seconds": state.build_seconds,
                        "k1": K1,
                        "b": B,
                        "probes": ISSUE_PROBES,
                        "eval_report": state.eval_report,
                        "criteria": state.task.get("criteria", []),
                    }
                )
                return
            self._serve_static(path)

        def do_POST(self) -> None:
            path = unquote(urlparse(self.path).path)
            if path == "/api/search":
                try:
                    body = self._read_json()
                    q = str(body.get("query") or "").strip()
                    if not q:
                        self._send_json({"error": "Query cannot be empty"}, status=400)
                        return
                    k = int(body.get("k") or 8)
                    doc_filter = body.get("doc_filter") or None
                    self._send_json(state.search(q, k=k, doc_filter=doc_filter))
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return
            self._send_json({"error": "Not found"}, status=404)

        def _serve_static(self, path: str) -> None:
            if not UI_DIST_DIR.exists():
                msg = b"Dealroom BM25 UI not built yet. Run npm install && npm run build in tools/bm25_ui."
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
                return
            rel = path.lstrip("/") or "index.html"
            target = (UI_DIST_DIR / rel).resolve()
            if not str(target).startswith(str(UI_DIST_DIR.resolve())) or not target.is_file():
                target = UI_DIST_DIR / "index.html"
            data_bytes = target.read_bytes()
            ctype, _ = mimetypes.guess_type(str(target))
            self.send_response(200)
            self.send_header("Content-Type", ctype or "application/octet-stream")
            self.send_header("Content-Length", str(len(data_bytes)))
            self.end_headers()
            self.wfile.write(data_bytes)

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Dealroom .docx/.pptx BM25 UI Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--task-dir", type=Path, default=DEFAULT_TASK_DIR)
    args = parser.parse_args()

    state = DealroomBM25State(args.task_dir)
    print(
        f"Indexed {len(state.stats['indexed_files'])} docx/pptx files -> {state.stats['n_chunks']} chunks "
        f"(skipped: {state.stats['skipped_files']})",
        flush=True,
    )
    server = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    print(f"Dealroom BM25 UI listening on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
