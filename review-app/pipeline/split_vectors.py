#!/usr/bin/env python3
"""Split one deal's finished vector index into a Word index and a PowerPoint index, without chunking or embedding again.
data/vectors/<deal>/ becomes data/vectors/<deal>-word/ and data/vectors/<deal>-pptx/. The combined one is removed once the two add up to it.

  ~/.pyenv/versions/3.12.13/bin/python pipeline/split_vectors.py
"""
import argparse, os, shutil, sqlite3
import numpy as np
import vector_index as v
from common import DB

PARTS = {"word": "docx", "pptx": "pptx"}

def split(deal):
    whole = v.store(deal)
    vec, ids = np.load(os.path.join(whole, "vectors.npy")), np.load(os.path.join(whole, "ids.npy"))
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    types = dict(src.execute("select id, type from docs where deal=?", (deal,)))
    old = v.connect(deal)
    chunks = old.execute("select id, doc, n, headings, text from chunks").fetchall()
    done = old.execute("select doc, chunks, error from done").fetchall()
    if sorted(c[0] for c in chunks) != sorted(int(i) for i in ids): raise SystemExit("the vectors and the chunks do not match: embed again before splitting")
    total = 0
    for part, kind in PARTS.items():
        name = f"{deal}-{part}"
        shutil.rmtree(v.store(name), ignore_errors=True)
        db = v.connect(name)
        mine = [c for c in chunks if types[c[1]] == kind]
        db.executemany("insert into chunks(id, doc, n, headings, text) values (?,?,?,?,?)", mine)
        db.executemany("insert into done values (?,?,?)", [d for d in done if types[d[0]] == kind])
        db.commit(); db.close()
        keep = np.isin(ids, np.array([c[0] for c in mine], dtype=np.int64))
        np.save(os.path.join(v.store(name), "vectors.npy"), vec[keep]); np.save(os.path.join(v.store(name), "ids.npy"), ids[keep])
        files = sum(1 for d in done if types[d[0]] == kind and not d[2])
        print(f"{name}: {files} files, {len(mine)} chunks, {int(keep.sum())} vectors")
        total += int(keep.sum())
    old.close()
    if total != len(ids): raise SystemExit(f"the two parts hold {total} vectors of {len(ids)}: the combined index is kept")
    shutil.rmtree(whole)
    print(f"removed the combined index ({total} vectors are now in the two parts)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--deal", default="aerospace-vertical-integration")
    split(ap.parse_args().deal)
