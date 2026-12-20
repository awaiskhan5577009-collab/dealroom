#!/usr/bin/env python3
"""Link the cross-references written in workbook cells to the documents and places they cite. No model calls.

  python3 pipeline/xrefs.py                 # reads every workbook, writes the xref table of data/sheets.db
  python3 pipeline/xrefs.py --doc 16        # just one workbook, printed

A cell such as "Section 2.1(b)", "Schedule 5.12; Exhibit C" or "Merger Agreement Section 6.08" is a reference. For each one the resolver
looks for the document it points to in the same deal:
  * "Merger Agreement Section 6.08": the agreement is found by the words in its name, then the heading "Section 6.8" is looked up in its text.
  * "Section 2.1(b)" with no agreement named: the workbook's parent agreement (a Word file in the same folder whose name starts the way the workbook's
    does, "master-transfer-agreement-schedule-2-1-a-..." -> "master-transfer-agreement-europe-...") is used.
  * "Schedule 2.1(a)(ii)": a file whose name has that schedule number ("...schedule-2-1-a-...") is used; if there is none, the headings of the parent
    agreement and of the other Word files in the folder are searched ("Schedule 5.12", "Exhibit C").
  * "Entity Package": a sheet of the same workbook.
How sure each link is: self (the workbook is that schedule), exact (the heading was found in the document, with its line number), file (a schedule or exhibit file matched by its
name), document (the agreement was found but the section was not), sheet (a sheet of the same workbook), statute (a Section of a tax code or statute, not a document), none (nothing found).
"""
import argparse, collections, os, re, sqlite3, sys, time, zlib
from common import DB, SOURCE
import sheets

KINDS = {"section": "section", "sec.": "section", "§": "section", "article": "article", "schedule": "schedule", "exhibit": "exhibit", "annex": "annex", "appendix": "appendix"}
ID = r"(?:\d[\w.\-]*|[A-Z](?![a-z])[\w.\-]*)(?:\([A-Za-z0-9]+\))*"
TOKEN = re.compile(rf"(?P<kind>Section|Sec\.|§|Article|Schedule|Exhibit|Annex|Appendix)\s*(?P<id>{ID})")
HEADING = re.compile(rf"^\s*(?:\d+[.)]\s+)?(?P<kind>Section|Sec\.|§|Article|Schedule|Exhibit|Annex|Appendix)\s*(?P<id>{ID})(?P<rest>.*)$", re.I)
QUALIFIER = re.compile(r"((?:[A-Z][\w&'’.-]*\s+){0,6}(?:Agreement|Merger|Plan|Letter|Lease|Policy|Instrument|Order|Schedules|Schedule|APA|SPA|MTA|MSA|Contract|Deed|Indenture))\s*$")
DOCREF = re.compile(r"^(?P<doc>[A-Z][\w&'’./ -]{3,90}?(?:Agreement|Lease|Plan of Merger|Deed|Letter|Policy))(?:\s+dated\s+[\w ,.-]+)?$")
STOP = set("the a an of and dated by to for in on at with from this that".split())
ABBREV = {"apa": ["asset", "purchase", "agreement"], "spa": ["purchase", "agreement"], "mta": ["master", "transfer", "agreement"], "msa": ["master", "services", "agreement"]}
SKIP_IN_NAME = ("schedule", "exhibit", "annex", "appendix", "amendment", "disclosure", "addendum")
MAX_CELL = 240
STATUTE = re.compile(r"^(?:\d{3,}|\d{1,3}[A-Za-z])(?:\([A-Za-z0-9]+\))*(?:-\d+)?$")     # Section 174, 382, 163(j), 280C, 409A, 45X: a code section, not a section of an agreement
VAGUE = {"agreement", "plan", "contract", "lease", "policy", "schedules", "schedule", "letter", "order", "deed", "instrument", "indenture", "apa", "spa", "mta", "msa"}
AGREEMENT_WORDS = ("agreement", "lease", "license", "licence", "contract", "plan", "policy", "indenture", "deed", "order", "amendment", "mta", "apa", "spa")
RELATED_COLUMN = re.compile(r"(?i)related tab|source tab|source sheet|sheet|tab")

def slug_words(name):
    return [w for w in re.split(r"[^a-z0-9]+", name.lower().rsplit(".", 1)[0]) if w]

def id_tokens(ident):
    """'2.1(a)(i)' -> ('2', '1', 'a', 'i'); '6.08' -> ('6', '8'); 'M-3' -> ('m', '3')."""
    out = []
    for t in re.findall(r"\d+|[a-z]+", ident.lower()):
        out.append(str(int(t)) if t.isdigit() else t)
    return tuple(out)

def key_of(kind, ident):
    return (KINDS[kind.lower()], id_tokens(ident))

def clean_id(ident):
    return ident.rstrip(".,;:-")

def references(text):
    """References in one cell: [(reference text, kind, id, qualifier)] for Section/Schedule/... tokens, and (text, 'document', None, phrase) for a bare agreement."""
    out, seen = [], set()
    for part in re.split(r";|\n", text):
        part = part.strip()
        if not part: continue
        last, found = 0, False
        for m in TOKEN.finditer(part):
            ident = clean_id(m["id"])
            if not ident: continue
            found = True
            prefix = part[last:m.start()]
            near = re.split(r"[,(—–]| - ", prefix)[-1]
            q = QUALIFIER.search(near.rstrip() + " ")
            if not q:      # "Shared Cloud Infrastructure Recharge Agreement — Section 3.1": the title stands before a dash
                q = QUALIFIER.search(prefix.rstrip(" —–-:,") + " ")
            qual = q.group(1).strip() if q else None
            ref = (f"{qual} " if qual else "") + f"{m['kind']} {ident}"
            if (ref, m.start()) not in seen: out.append((ref, m["kind"], ident, qual)); seen.add((ref, m.start()))
            last = m.end()
        if not found:
            d = DOCREF.match(part)
            if d and len(d["doc"].split()) >= 2: out.append((part, "document", None, d["doc"]))
    return out

# ---------- the documents of a deal ----------
class Deal:
    def __init__(self, db, deal):
        self.db, self.deal = db, deal
        self.docs = {i: dict(id=i, path=p, name=n, type=t, words=slug_words(n), folder=os.path.dirname(p)) for i, p, n, t in db.execute("select id, path, name, type from docs where deal=?", (deal,))}
        self.by_folder = collections.defaultdict(list)
        for d in self.docs.values(): self.by_folder[d["folder"]].append(d)
        self._heads = {}
    def lines(self, i):
        row = self.db.execute("select text from docs where id=?", (i,)).fetchone()
        return zlib.decompress(row[0]).decode("utf-8", "replace").replace("*", "").split("\n") if row and row[0] else []
    def headings(self, i):
        """{(kind, tokens): (line number, heading, length of the line after it)} for the headings of a document. A table-of-contents entry loses to the real heading
        because the real one is followed by a longer line."""
        if i not in self._heads:
            lines, best = self.lines(i), {}
            for n, line in enumerate(lines, 1):
                if len(line) > 200: continue
                m = HEADING.match(line)
                if not m or not clean_id(m["id"]): continue
                nxt = next((len(l) for l in lines[n:n + 3] if l.strip()), 0)
                k = key_of(m["kind"], clean_id(m["id"]))
                if k not in best or nxt >= best[k][2]: best[k] = (n, line.strip()[:160], nxt)
            self._heads[i] = best
            if len(self._heads) > 400: self._heads.pop(next(iter(self._heads)))
        return self._heads[i]
    def heading_for(self, i, k):
        """The heading of a section, schedule or exhibit in a document. A sub-item the document does not number on its own (Schedule 2.1(a)(i)) falls back to the item
        above it (Schedule 2.1(a)). Returns (heading entry, tokens used) or (None, None)."""
        heads = self.headings(i)
        for n in range(len(k[1]), 1 if k[0] in ("schedule", "section") and len(k[1]) > 1 else 0, -1):
            h = heads.get((k[0], k[1][:n]))
            if h: return h, k[1][:n]
        return None, None
    def parent_of(self, doc):
        """The agreement a schedule workbook belongs to: a Word file in the same folder whose name starts the way the workbook's name does, up to 'schedule'/'exhibit'."""
        words = doc["words"]
        stem = []
        for w in words:
            if w in ("schedule", "exhibit", "annex", "appendix", "schedules"): break
            stem.append(w)
        marked = len(stem) < len(words)           # a schedule or exhibit workbook: its name says what it belongs to
        if len(stem) < 2: return None
        best, score = None, 0
        for c in self.by_folder[doc["folder"]]:
            if c["type"] != "docx" or c["id"] == doc["id"] or any(x in c["words"][:len(stem) + 2] for x in SKIP_IN_NAME): continue
            if not marked and not any(a in c["words"] for a in AGREEMENT_WORDS): continue        # an unmarked workbook only belongs to something that looks like an agreement
            common = 0
            for a, b in zip(stem, c["words"]):
                if a != b: break
                common += 1
            if common >= (min(3, len(stem)) if marked else 3) and common > score: best, score = c, common
        return best
    def find_agreement(self, phrase, near):
        """The document an agreement name points to: its words all in the file name, Word files first, schedules and amendments only if named."""
        words = []
        for w in re.split(r"[^a-z0-9]+", phrase.lower()):
            if w in ABBREV: words += ABBREV[w]
            elif w and w not in STOP and not w.isdigit(): words.append(w)
        if len(set(words)) < 2: return None, 0
        asked = set(words)
        cands = [d for d in self.docs.values() if asked <= set(d["words"]) and (d["type"] in ("docx", "xlsx", "eml")) and not any(x in d["words"] and x not in asked for x in SKIP_IN_NAME)]
        if not cands: return None, 0
        top = lambda d: d["path"].split("/documents/")[-1].split("/")[0]
        cands.sort(key=lambda d: (d["type"] != "docx", d["folder"] != near["folder"], top(d) != top(near), len(d["words"]), d["id"]))
        return cands[0], len(cands) - 1
    def schedule_file(self, kind, tokens, near):
        """A file named for the schedule or exhibit: 'schedule-2-1-a' for Schedule 2.1(a)(ii) (the longest match of the number wins)."""
        for n in range(len(tokens), 1 if kind == "schedule" else 0, -1):
            want = [kind] + list(tokens[:n])
            for d in self.by_folder[near["folder"]] + [x for x in self.docs.values() if x["folder"] != near["folder"] and x["type"] in ("xlsx", "docx")]:
                w = d["words"]
                for i in range(len(w) - len(want) + 1):
                    if w[i:i + len(want)] == want and (i + len(want) == len(w) or not (w[i + len(want)].isdigit() or (len(w[i + len(want)]) == 1 and w[i + len(want)].isalpha()))):
                        return d, tokens[:n]
        return None, None

def link(deal, doc, ref, kind, ident, qual, sheet_names):
    """(target doc id, target sheet index, target line, heading, method, confidence, note) for one reference."""
    if kind == "document":
        d, more = deal.find_agreement(qual, doc)
        return (d["id"], None, None, None, "agreement named", "document", f"{more} other possible" if more else "") if d else (None, None, None, None, "", "none", "no document with those words in its name")
    k = key_of(kind, ident)
    if kind.lower() in ("section", "sec.", "§") and STATUTE.match(ident):
        return None, None, None, None, "", "statute", "a section of a statute or tax code, not of a document in the data room"
    if qual and len([w for w in re.split(r"[^a-z0-9]+", qual.lower()) if w and w not in STOP and w not in VAGUE]) < 1: qual = None      # "this Agreement Section 3.2"
    if qual:
        d, more = deal.find_agreement(qual, doc)
        if not d: return None, None, None, None, "", "none", f"no document found for “{qual}”"
        h, used = deal.heading_for(d["id"], k)
        note = (f"{more} other possible documents" if more else "") + ("; " if more and used != k[1] and h else "") + (f"matched as {k[0]} {'.'.join(used)}" if h and used != k[1] else "")
        if h: return d["id"], None, h[0], h[1], "agreement named, heading found", "exact", note
        return d["id"], None, None, None, "agreement named", "document", ("heading not found" + (f"; {note}" if note else ""))
    if k[0] in ("schedule", "exhibit", "annex", "appendix"):
        f, used = deal.schedule_file(k[0], k[1], doc)
        if f and f["id"] == doc["id"]:
            return f["id"], None, None, None, "this workbook is that schedule", "self", "" if used == k[1] else f"matched as {k[0]} {'.'.join(used)}"
        if f: return f["id"], None, None, None, "file named for it", "file", "" if used == k[1] else f"matched as {k[0]} {'.'.join(used)}"
    parent = deal.parent_of(doc)
    if parent:
        h, used = deal.heading_for(parent["id"], k)
        if h: return parent["id"], None, h[0], h[1], "parent agreement, heading found", "exact", "" if used == k[1] else f"matched as {k[0]} {'.'.join(used)}"
        if k[0] in ("section", "article"): return parent["id"], None, None, None, "parent agreement", "document", "heading not found"
    if k[0] in ("schedule", "exhibit", "annex", "appendix"):
        for d in deal.by_folder[doc["folder"]]:
            if d["type"] != "docx" or d["id"] == doc["id"] or (parent and d["id"] == parent["id"]): continue
            h, used = deal.heading_for(d["id"], k)
            if h: return d["id"], None, h[0], h[1], "heading in a file of the same folder", "exact", "" if used == k[1] else f"matched as {k[0]} {'.'.join(used)}"
    return None, None, None, None, "", "none", "no parent agreement" if not parent and k[0] in ("section", "article") else "heading not found"

def scan_workbook(wb, deal, doc):
    """Every reference in the workbook's text cells, resolved. Returns rows for the xref table."""
    names = {s.name.lower(): i for i, s in enumerate(wb.sheets)}
    heads = [sheets.headers_of(sh, sheets.header_row(sh)) for sh in wb.sheets]
    rows, seen = [], set()
    for si, sh in enumerate(wb.sheets):
        for (r, c), v in sh.cells.items():
            if not isinstance(v, str) or len(v) > MAX_CELL or v.startswith("="): continue
            cell = f"{sheets.col_name(c)}{r}"
            hit = False
            for ref, kind, ident, qual in references(v):
                if (si, cell, ref) in seen: continue
                seen.add((si, cell, ref)); hit = True
                t = link(deal, doc, ref, kind, ident, qual, names)
                rows.append((doc["id"], si, cell, r, v[:MAX_CELL], ref, kind) + t)
            if not hit and v.strip().lower() in names and names[v.strip().lower()] != si and RELATED_COLUMN.search(heads[si].get(c, "")):
                rows.append((doc["id"], si, cell, r, v[:MAX_CELL], v.strip(), "sheet", doc["id"], names[v.strip().lower()], None, None, "sheet of this workbook", "sheet", ""))
    return rows

SCHEMA = """create table if not exists xref(doc integer, sheet integer, cell text, row integer, cell_text text, ref text, kind text,
  target_doc integer, target_sheet integer, target_line integer, target_heading text, method text, confidence text, note text);
  create index if not exists xref_doc on xref(doc, sheet);
  create index if not exists xref_target on xref(target_doc);"""

def build(only=None):
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    out = sheets.connect()
    out.executescript(SCHEMA)
    out.execute("delete from xref" if only is None else f"delete from xref where doc={int(only)}")
    deals = {}
    todo = db.execute("select id, deal, path from docs where type='xlsx' order by deal, path" if only is None else f"select id, deal, path from docs where id={int(only)}").fetchall()
    t0, n, bad = time.time(), 0, 0
    for k, (doc_id, deal_name, path) in enumerate(todo, 1):
        deal = deals.get(deal_name) or deals.setdefault(deal_name, Deal(db, deal_name))
        try:
            wb = sheets.parse_workbook(os.path.join(SOURCE, path))
            rows = scan_workbook(wb, deal, deal.docs[doc_id])
        except Exception as ex:
            bad += 1; print(f"  skipped {path}: {type(ex).__name__}: {ex}", file=sys.stderr); continue
        out.executemany("insert into xref values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows); n += len(rows)
        if k % 500 == 0: out.commit(); print(f"  {k}/{len(todo)} workbooks, {n} references, {time.time() - t0:.0f}s", flush=True)
    out.commit()
    stats = dict(out.execute("select confidence, count(*) from xref group by confidence").fetchall())
    print(f"{len(todo) - bad} workbooks, {n} references in {time.time() - t0:.0f}s: {stats}", flush=True)
    out.close()

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--doc", type=int)
    a = ap.parse_args()
    build(a.doc)
    if a.doc:
        c = sheets.connect()
        for r in c.execute("select s.name, x.cell, x.ref, x.confidence, x.target_doc, x.target_line, x.target_heading, x.method, x.note from xref x join sheet s on s.doc=x.doc and s.idx=x.sheet where x.doc=? order by x.sheet, x.row, x.cell", (a.doc,)):
            print(r)
