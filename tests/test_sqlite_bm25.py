"""Tests verifying exact Okapi BM25 & read_doc parity between in-memory RoomIndex and SQLiteRoomIndex."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from dealroom_harness.data import load_vdr_corpus
from dealroom_harness.pipelines.room_index import (
    SQLiteRoomIndex,
    build_or_open_vdr_index,
    build_room_index,
    read_doc,
    save_room_index_sqlite,
    search_room,
)

RIDGELINE_DOCS = (
    Path(__file__).resolve().parent.parent
    / "dealroom_data"
    / "harvey-labs"
    / "tasks"
    / "corporate-ma"
    / "review-data-room-red-flag-review"
    / "documents"
)


class TestSQLiteBM25Index(unittest.TestCase):
    def test_exact_search_and_read_doc_parity_with_memory_index(self) -> None:
        docs, _ = load_vdr_corpus(RIDGELINE_DOCS)
        mem_idx = build_room_index(docs)

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "bm25.sqlite"
            save_room_index_sqlite(mem_idx, db_path, fingerprint="fp-test")
            disk_idx = SQLiteRoomIndex(db_path)

            self.assertEqual(disk_idx.n_docs, len(docs))
            self.assertEqual(disk_idx.n_chunks, len(mem_idx.chunks))

            for q in (
                "UTH-0441 Pinnacle Waste Solutions",
                "DE-EM-0005523 ceiling remaining",
                "CDPHE-HW-2024-0093 penalty",
                "RECONCILIATION NOTE EBITDA",
                "safe harbor 401k",
            ):
                mem_hits = search_room(mem_idx, q, k=5)
                disk_hits = search_room(disk_idx, q, k=5)
                self.assertEqual(len(disk_hits), len(mem_hits))
                for m, d in zip(mem_hits, disk_hits):
                    self.assertEqual(d["doc_id"], m["doc_id"])
                    self.assertEqual(d["start_line"], m["start_line"])
                    self.assertAlmostEqual(d["score"], m["score"], places=5)
                    self.assertEqual(d["snippet"], m["snippet"])

            # Verify read_doc window parity
            w_mem = read_doc(mem_idx, "qoe-data-request-response.xlsx", start_line=1)
            w_disk = read_doc(disk_idx, "qoe-data-request-response.xlsx", start_line=1)
            self.assertEqual(w_disk, w_mem)

            with self.assertRaises(LookupError):
                read_doc(disk_idx, "nonexistent.docx", start_line=1)

    def test_build_or_open_vdr_index_reuses_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            idx1 = build_or_open_vdr_index(RIDGELINE_DOCS, indexes_dir=Path(tmp))
            mtime1 = idx1.db_path.stat().st_mtime_ns
            idx2 = build_or_open_vdr_index(RIDGELINE_DOCS, indexes_dir=Path(tmp))
            mtime2 = idx2.db_path.stat().st_mtime_ns
            self.assertEqual(mtime1, mtime2)
            hits = search_room(idx2, "UTH-0441", k=3)
            self.assertGreater(len(hits), 0)
            self.assertEqual(hits[0]["doc_id"], "environmental-permit-schedule.docx")


if __name__ == "__main__":
    unittest.main()
