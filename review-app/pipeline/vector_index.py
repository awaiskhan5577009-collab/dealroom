#!/usr/bin/env python3
"""A vector index over ONE deal's Word and PowerPoint files, chunked with docling. Spreadsheets, emails and text files are not included.
Everything runs on this computer (cached models, no network).

  PY=~/.pyenv/versions/3.12.13/bin/python          # the environment that has docling and sentence-transformers
  $PY pipeline/vector_index.py chunk               # docling HybridChunker -> data/vectors/<deal>/chunks.db (resumes where it stopped)
  $PY pipeline/vector_index.py embed               # BAAI/bge-base-en-v1.5 -> data/vectors/<deal>/vectors.npy
  $PY pipeline/vector_index.py search "who can end the Trentwood license" [--after 2005-06-30]
"""
import argparse, logging, multiprocessing, os, re, sqlite3, sys, time
os.environ.setdefault("HF_HUB_OFFLINE", "1"); os.environ.setdefault("TRANSFORMERS_OFFLINE", "1"); os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
from common import DATA, DB, SOURCE

MODEL = "BAAI/bge-base-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TYPES = ("docx", "pptx")
MAX_TOKENS = 480

def store(deal):
    if not re.fullmatch(r"[a-z0-9-]+", deal): raise KeyError(deal)
    return os.path.join(DATA, "vectors", deal)

def connect(deal):
    os.makedirs(store(deal), exist_ok=True)
    db = sqlite3.connect(os.path.join(store(deal), "chunks.db"), timeout=60)
    db.executescript("""create table if not exists chunks(id integer primary key, doc integer, n integer, headings text, text text);
                        create index if not exists chunks_doc on chunks(doc);
                        create table if not exists done(doc integer primary key, chunks integer, error text);""")
    return db

# ---------- chunking (docling) ----------
_tools = None

def _init():
    global _tools
    logging.disable(logging.WARNING)
    import torch; torch.set_num_threads(1)
    from docling.document_converter import DocumentConverter
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
    from transformers import AutoTokenizer
    _tools = DocumentConverter(), HybridChunker(tokenizer=HuggingFaceTokenizer(tokenizer=AutoTokenizer.from_pretrained(MODEL), max_tokens=MAX_TOKENS))

def _chunk_one(item):
    doc, path = item
    converter, chunker = _tools
    try:
        d = converter.convert(os.path.join(SOURCE, path)).document
        return doc, [(" > ".join(c.meta.headings or []), chunker.contextualize(c)) for c in chunker.chunk(d)], None
    except Exception as ex:
        return doc, [], f"{type(ex).__name__}: {ex}"[:300]

def chunk(deal, workers):
    db = connect(deal)
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    have = {d for d, in db.execute("select doc from done where error is null")}
    todo = [(i, p) for i, p in src.execute(f"select id, path from docs where deal=? and type in ({','.join('?' * len(TYPES))}) order by id", (deal, *TYPES)) if i not in have]
    print(f"{len(todo)} files to chunk, {len(have)} already done", flush=True)
    t0 = time.time()
    with multiprocessing.get_context("spawn").Pool(workers, initializer=_init) as pool:
        for n, (doc, chunks, err) in enumerate(pool.imap_unordered(_chunk_one, todo, chunksize=4), 1):
            db.execute("delete from chunks where doc=?", (doc,))
            db.executemany("insert into chunks(doc, n, headings, text) values (?,?,?,?)", [(doc, k, h, t) for k, (h, t) in enumerate(chunks)])
            db.execute("insert or replace into done values (?,?,?)", (doc, len(chunks), err))
            if n % 100 == 0: db.commit(); print(f"  {n}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
    db.commit()
    ok, bad, total = db.execute("select sum(error is null), sum(error is not null), sum(chunks) from done").fetchone()
    print(f"chunked {ok} files ({bad} failed) into {total} chunks in {time.time() - t0:.0f}s", flush=True)

# ---------- embedding ----------
def model():
    logging.disable(logging.WARNING)
    import torch
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL, device="mps" if torch.backends.mps.is_available() else "cpu")

def embed(deal):
    import numpy as np
    db = connect(deal)
    rows = db.execute("select id, text from chunks order by id").fetchall()
    # identical chunk texts are embedded once
    texts = list(dict.fromkeys(t for _, t in rows))
    print(f"{len(rows)} chunks, {len(texts)} distinct texts", flush=True)
    m, t0 = model(), time.time()
    out = []
    for i in range(0, len(texts), 2048):
        out.append(m.encode(texts[i:i + 2048], batch_size=64, normalize_embeddings=True, show_progress_bar=False).astype(np.float16))
        print(f"  embedded {min(i + 2048, len(texts))}/{len(texts)}  {time.time() - t0:.0f}s", flush=True)
    vec = np.vstack(out)
    at = {t: k for k, t in enumerate(texts)}
    np.save(os.path.join(store(deal), "vectors.npy"), vec[[at[t] for _, t in rows]])
    np.save(os.path.join(store(deal), "ids.npy"), np.array([i for i, _ in rows], dtype=np.int64))
    print(f"saved {len(rows)} vectors of {vec.shape[1]} numbers in {time.time() - t0:.0f}s", flush=True)

# ---------- search ----------
MONTHS = {m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
DATED = re.compile(r"(?i)(?:dated(?: as of)?|effective(?: date:?| as of)?|^date:)\s*(" + "|".join(MONTHS) + r")\s+(\d{1,2}),\s+((?:19|20)\d\d)")

def doc_date(name, head):
    """The date a document calls its own: from its file name, else its first 'dated / effective' phrase. None if neither."""
    m = re.search(r"((?:19|20)\d\d)-(\d\d)-(\d\d)", name)
    if m: return m[0]
    m = DATED.search(head)
    return f"{m[3]}-{MONTHS[m[1].lower()]:02d}-{int(m[2]):02d}" if m else None

def search(deal, queries, k=10, after=None, encoder=None):
    """Best chunk per document for one or more queries (a document's score is its best chunk over all of them).
    With `after`, documents dated on or before it are dropped; undated ones stay."""
    import numpy as np
    vec = np.load(os.path.join(store(deal), "vectors.npy")).astype(np.float32)
    ids = np.load(os.path.join(store(deal), "ids.npy"))
    m = encoder or model()
    q = m.encode([QUERY_PREFIX + x for x in queries], normalize_embeddings=True).astype(np.float32)
    scores = (vec @ q.T).max(axis=1)
    db, src = connect(deal), sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    seen, out = set(), []
    for j in np.argsort(-scores):
        doc, headings, text = db.execute("select doc, headings, text from chunks where id=?", (int(ids[j]),)).fetchone()
        if doc in seen: continue
        seen.add(doc)
        path, = src.execute("select path from docs where id=?", (doc,)).fetchone()
        head = " ".join(t for t, in db.execute("select text from chunks where doc=? order by n limit 3", (doc,)))
        date = doc_date(path.rsplit("/", 1)[-1], head)
        if after and date and date <= after: continue
        out.append({"doc_id": doc, "score": round(float(scores[j]), 3), "date": date, "name": path.rsplit("/", 1)[-1], "headings": headings, "chunk": text})
        if len(out) == k: break
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["chunk", "embed", "search"]); ap.add_argument("query", nargs="*")
    ap.add_argument("--deal", default="aerospace-vertical-integration"); ap.add_argument("--workers", type=int, default=6); ap.add_argument("--after"); ap.add_argument("-k", type=int, default=10)
    a = ap.parse_args()
    if a.what == "chunk": chunk(a.deal, a.workers)
    elif a.what == "embed": embed(a.deal)
    else:
        for h in search(a.deal, a.query, a.k, a.after): print(f"{h['score']:.3f}  {h['doc_id']:5}  {h['date'] or 'undated':10}  {h['name'][:70]}\n         {' '.join(h['chunk'].split())[:200]}")
