"""Read documents: text, features, MinHash signature -> data/docs.db

Saved results are reused. Only files that are new or whose size or modification
time changed are read again. --rescan forces a full scan.
"""
import os, sys, json, zlib, hashlib, sqlite3, re
from multiprocessing import Pool
import numpy as np
from common import *

NPERM = 126
SHINGLE = 5
_rng = np.random.default_rng(1)
MA = _rng.integers(1, 2**63, NPERM, dtype=np.uint64) * 2 + 1
MB = _rng.integers(0, 2**63, NPERM, dtype=np.uint64)

def one(item):
    i, (rel, ext) = item
    path = os.path.join(SOURCE, rel)
    with open(path, "rb") as f:
        md5 = hashlib.md5(f.read()).hexdigest()
    try:
        lines, feats = extract(path, ext)
        error = None
    except Exception as e:
        lines, feats, error = [], {}, f"{type(e).__name__}: {e}"
    text = "\n".join(lines)
    norm = re.sub(r"\s+", " ", text.lower()).strip()
    words = re.findall(r"\w+(?:[.,]\d+)*", norm)
    grams = [" ".join(words[j:j + SHINGLE]) for j in range(max(1, len(words) - SHINGLE + 1))] if words else []
    sh = np.unique(np.fromiter((zlib.crc32(g.encode()) | (zlib.adler32(g.encode()) << 32) for g in grams), np.uint64, len(grams)))
    sig = np.full(NPERM, np.iinfo(np.uint32).max, np.uint32)
    for k in range(0, len(sh), 4000):
        h = ((sh[k:k + 4000, None] * MA + MB) >> np.uint64(32)).astype(np.uint32)
        np.minimum(sig, h.min(axis=0), out=sig)
    parts = rel.split(os.sep)
    d = parts.index("documents")
    feats.update(words=len(words), chars=len(norm), lines=len(lines))
    return (i, rel, ext, parts[d - 1], "/".join(parts[d + 1:-1]), parts[-1], os.path.getsize(path), md5,
            hashlib.md5(norm.encode()).hexdigest() if words else "empty-" + str(i),
            json.dumps(feats), error, zlib.compress(text.encode()), sh.tobytes(), sig.tobytes(),
            os.stat(path).st_mtime_ns)

COLUMNS = "id integer primary key, path, type, deal, folder, name, bytes integer, md5, texthash, features, error, text blob, shingles blob, sig blob, mtime integer"

def forget(db, doc_id):
    """Drop a changed or deleted document and its cached rendering."""
    db.execute("delete from docs where id=?", (doc_id,))
    if db.execute("select 1 from sqlite_master where name='pages'").fetchone():
        db.execute("delete from pages where doc=?", (doc_id,))
    pdf = os.path.join(CACHE, f"{doc_id}.pdf")
    if os.path.exists(pdf): os.remove(pdf)

def main(rescan=False):
    """-> True when the saved results changed (so clusters need rebuilding)."""
    os.makedirs(DATA, exist_ok=True)
    files = find_files()
    if not files:
        sys.exit(f"No documents under {SOURCE}; keeping the saved results.")
    db = sqlite3.connect(DB)
    db.execute(f"create table if not exists docs({COLUMNS})")
    saved = {p: (i, size, mtime) for i, p, size, mtime in db.execute("select id, path, bytes, mtime from docs")}
    next_id = max((v[0] for v in saved.values()), default=-1) + 1
    todo = []
    present = set()
    for rel, ext in files:
        present.add(rel)
        st = os.stat(os.path.join(SOURCE, rel))
        old = saved.get(rel)
        if old and not rescan and (old[1], old[2]) == (st.st_size, st.st_mtime_ns):
            continue
        if old:
            doc_id = old[0]
        else:
            doc_id, next_id = next_id, next_id + 1
        todo.append((doc_id, (rel, ext)))
    gone = [v[0] for p, v in saved.items() if p not in present]
    changed = [i for i, (rel, _) in todo if rel in saved]
    print(f"{len(files)} documents: {len(files) - len(todo)} reused, {len(todo)} to scan, {len(gone)} removed", flush=True)
    for doc_id in gone + changed:
        forget(db, doc_id)
    if todo:
        with Pool() as pool:
            for n, row in enumerate(pool.imap_unordered(one, todo, chunksize=20), 1):
                db.execute(f"insert into docs values({','.join('?' * len(row))})", row)
                if n % 5000 == 0: print(f"  {n}/{len(todo)}", flush=True)
    db.commit()
    db.close()
    return bool(todo or gone)

if __name__ == "__main__":
    main("--rescan" in sys.argv)
