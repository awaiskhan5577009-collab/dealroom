"""BM25 full-text index over every document, kept in data/search.db (SQLite FTS5). No model calls.

    python3 pipeline/search_index.py                 # index new or changed documents only
    python3 pipeline/search_index.py --rebuild       # start over
    python3 pipeline/search_index.py --q 'HO-14327'  # try a query from the terminal

The index is contentless: it holds words and positions, not text. Snippets are cut from the saved text in docs.db.
Ranking is FTS5's bm25() with weights: name 10, deal 1, body 1. Query syntax: words are ANDed, "quoted phrases",
OR between words (or -any), a trailing * for prefixes, -word to exclude.
"""
import os, re, sqlite3, sys, time, zlib, html
from common import DATA, DB

SEARCH_DB = os.path.join(DATA, "search.db")
WEIGHTS = (10.0, 1.0, 1.0)  # name, deal, body
TOKEN = re.compile(r'-?"[^"]+"|\S+')

def connect():
    db = sqlite3.connect(SEARCH_DB, timeout=60)
    db.execute("create virtual table if not exists fts using fts5(name, deal, body, content='', contentless_delete=1, "
               "tokenize='porter unicode61 remove_diacritics 2')")
    db.execute("create table if not exists indexed(id integer primary key, texthash text)")
    return db

def build(rebuild=False):
    if rebuild and os.path.exists(SEARCH_DB): os.remove(SEARCH_DB)
    db = connect()
    src = sqlite3.connect(DB)
    have = dict(db.execute("select id, texthash from indexed"))
    seen, todo = set(), []
    for i, h in src.execute("select id, texthash from docs"):
        seen.add(i)
        if have.get(i) != h: todo.append(i)
    gone = [i for i in have if i not in seen]
    for i in gone:
        db.execute("delete from fts where rowid=?", (i,)); db.execute("delete from indexed where id=?", (i,))
    t0 = time.time()
    for n, i in enumerate(todo, 1):
        name, deal, h, text = src.execute("select name, deal, texthash, text from docs where id=?", (i,)).fetchone()
        body = zlib.decompress(text).decode("utf-8", "replace") if text else ""
        if i in have: db.execute("delete from fts where rowid=?", (i,))
        db.execute("insert into fts(rowid, name, deal, body) values (?,?,?,?)", (i, re.sub(r"[-_.]+", " ", name), deal.replace("-", " "), body))
        db.execute("insert or replace into indexed values (?,?)", (i, h))
        if n % 2000 == 0:
            db.commit(); print(f"  indexed {n}/{len(todo)}  {time.time()-t0:.0f}s", flush=True)
    db.commit()
    if todo: db.execute("insert into fts(fts) values('optimize')"); db.commit()
    total = db.execute("select count(*) from indexed").fetchone()[0]
    print(f"indexed {len(todo)} new/changed, removed {len(gone)}, total {total} documents in {time.time()-t0:.0f}s", flush=True)
    return len(todo)

def stem(w):
    """Rough match for the index's porter stemming, so highlights also catch 'Reuter' for 'reuters'."""
    return re.sub(r"(ing|ed|es|s|ly)$", "", w) if len(w) > 4 else w

def parse(q, any_word=False):
    """User text -> (FTS5 MATCH string, list of highlight regexes). Never passes raw user text to FTS5."""
    pos, neg, hl = [], [], []
    for tok in TOKEN.findall(q):
        minus = tok.startswith("-") and len(tok) > 1
        tok = tok[1:] if minus else tok
        if tok == "OR": pos.append("OR"); continue
        phrase = tok.startswith('"')
        words = re.findall(r"\w+", tok)
        if not words: continue
        if phrase or len(words) > 1:   # "HO-14327" splits into two words: keep them adjacent
            term = '"' + " ".join(words) + '"'
        else:
            term = '"' + words[0] + '"' + ("*" if tok.endswith("*") else "")
        if minus: neg.append(term); continue
        pos.append(term)
        hl.append(r"\W+".join(re.escape(w) for w in words[:-1] + [stem(words[-1])]) + r"\w*")
    while pos and pos[0] == "OR": pos.pop(0)
    while pos and pos[-1] == "OR": pos.pop()
    pos = [p for i, p in enumerate(pos) if not (p == "OR" and pos[i - 1] == "OR")]
    if not pos: return None, []
    expr = " OR ".join(p for p in pos if p != "OR") if any_word else " ".join(pos)  # juxtaposition is AND; AND binds tighter than OR
    if neg: expr = f"({expr}) NOT ({' OR '.join(neg)})"
    return expr, hl

def search(q, any_word=False, db=None):
    """All matching document ids with scores, best first: [(id, score)]. Higher score = better match."""
    expr, hl = parse(q, any_word)
    if not expr: return [], []
    own = db is None
    db = db or sqlite3.connect(SEARCH_DB, timeout=60)
    try:
        rows = db.execute("select rowid, -bm25(fts, ?, ?, ?) s from fts where fts match ? order by s desc", (*WEIGHTS, expr)).fetchall()
    except sqlite3.OperationalError as ex:
        raise ValueError(str(ex))
    finally:
        if own: db.close()
    return rows, hl

def snippet(text, hl, width=260, count=2):
    """Up to `count` windows of text around matches, as safe HTML with <mark> around the words."""
    if not hl: return ""
    rx = re.compile("|".join(f"(?:{h})" for h in hl), re.I)
    spots, last = [], -10**9
    for m in rx.finditer(text):
        if m.start() - last > width: spots.append(m.start()); last = m.start()
        if len(spots) >= count: break
    parts = []
    for s in spots:
        a, b = max(0, s - width // 3), min(len(text), s + 2 * width // 3)
        chunk, out, k = text[a:b].replace("\n", " "), "", 0
        for m in rx.finditer(chunk):
            out += html.escape(chunk[k:m.start()]) + "<mark>" + html.escape(m.group(0)) + "</mark>"; k = m.end()
        out += html.escape(chunk[k:])
        parts.append(("… " if a else "") + out + (" …" if b < len(text) else ""))
    return " ".join(parts)

def count_hits(text, hl):
    return len(re.findall("|".join(f"(?:{h})" for h in hl), text, re.I)) if hl else 0

if __name__ == "__main__":
    if "--q" in sys.argv:
        q = sys.argv[sys.argv.index("--q") + 1]
        rows, hl = search(q, "-any" in sys.argv)
        print(f"{len(rows)} documents match {parse(q)[0]}")
        src = sqlite3.connect(DB)
        for i, s in rows[:10]:
            name, deal, text = src.execute("select name, deal, text from docs where id=?", (i,)).fetchone()
            print(f"{s:7.2f}  {deal}  {name}\n         {snippet(zlib.decompress(text).decode('utf-8', 'replace'), hl, count=1)}")
    else:
        build("--rebuild" in sys.argv)
