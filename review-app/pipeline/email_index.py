#!/usr/bin/env python3
"""A separate vector index over one deal's emails. Emails are read with Python's email parser (docling is not used): each chunk carries the
subject, date, sender and recipients, then whole paragraphs of the body. Stored in data/vectors/<deal>-email/.

  PY=~/.pyenv/versions/3.12.13/bin/python
  $PY pipeline/email_index.py build
  $PY pipeline/email_index.py search "termination of the license" [--after 2005-06-30]
"""
import argparse, email, email.policy, email.utils, os, re, sqlite3, time
import vector_index as v
from common import DB, SOURCE

MAX_CHARS = 1_600      # about 450 tokens, inside the model's 512

def parse(path):
    with open(os.path.join(SOURCE, path), "rb") as f: msg = email.message_from_binary_file(f, policy=email.policy.default)
    body = msg.get_body(preferencelist=("plain", "html"))
    text = body.get_content() if body is not None else ""
    if body is not None and body.get_content_subtype() == "html": text = re.sub(r"<[^>]+>", " ", text)
    head = {k: str(msg.get(k, "") or "") for k in ("Subject", "Date", "From", "To", "Cc")}
    head["Attachments"] = ", ".join(a.get_filename() or "(unnamed)" for a in msg.iter_attachments())
    return head, text

def header_lines(head):
    out = [f"Subject: {head['Subject']}"]
    try: out.append("Dated " + email.utils.parsedate_to_datetime(head["Date"]).strftime("%B %-d, %Y"))
    except (TypeError, ValueError): pass
    out += [f"{k}: {head[k][:200]}" for k in ("From", "To", "Cc", "Attachments") if head.get(k)]
    return "\n".join(out)

def split(text, limit):
    """Whole paragraphs packed up to the limit; a paragraph longer than it is cut at sentence ends (or hard, if it has none)."""
    pieces = []
    for p in (x.strip() for x in re.split(r"\n\s*\n", text.replace("\r", ""))):
        if not p: continue
        if len(p) <= limit: pieces.append(p); continue
        cur = ""
        for s in re.split(r"(?<=[.;?!])\s+", p):
            while len(s) > limit: pieces.append(s[:limit]); s = s[limit:]
            if cur and len(cur) + len(s) + 1 > limit: pieces.append(cur); cur = ""
            cur = f"{cur} {s}".strip()
        if cur: pieces.append(cur)
    chunks, cur = [], ""
    for p in pieces:
        if cur and len(cur) + len(p) + 2 > limit: chunks.append(cur); cur = ""
        cur = f"{cur}\n\n{p}".strip()
    return chunks + ([cur] if cur else [])

def chunks_of(head, body):
    top = header_lines(head)
    return [f"{top}\n\n{part}" for part in split(body, max(400, MAX_CHARS - len(top)))] or [top]

def build(deal):
    name = deal + "-email"
    db = v.connect(name)
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = src.execute("select id, path from docs where deal=? and type='eml' order by id", (deal,)).fetchall()
    db.execute("delete from chunks"); db.execute("delete from done")
    bad, t0 = 0, time.time()
    for doc, path in rows:
        try:
            head, body = parse(path); parts, err = chunks_of(head, body), None
        except Exception as ex:
            head, parts, err, bad = {"Subject": ""}, [], f"{type(ex).__name__}: {ex}"[:300], bad + 1
        db.executemany("insert into chunks(doc, n, headings, text) values (?,?,?,?)", [(doc, k, head["Subject"], t) for k, t in enumerate(parts)])
        db.execute("insert into done values (?,?,?)", (doc, len(parts), err))
    db.commit()
    total, = db.execute("select count(*) from chunks").fetchone()
    print(f"{len(rows) - bad} emails ({bad} failed) into {total} chunks in {time.time() - t0:.0f}s", flush=True)
    v.embed(name)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["build", "search"]); ap.add_argument("query", nargs="*")
    ap.add_argument("--deal", default="aerospace-vertical-integration"); ap.add_argument("--after"); ap.add_argument("-k", type=int, default=10)
    a = ap.parse_args()
    if a.what == "build": build(a.deal)
    else:
        for h in v.search(a.deal + "-email", a.query, a.k, a.after): print(f"{h['score']:.3f}  {h['doc_id']:5}  {h['date'] or 'undated':10}  {h['name'][:70]}\n         {' '.join(h['chunk'].split())[:220]}")
