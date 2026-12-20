#!/usr/bin/env python3
"""Cluster the files of every data-room folder by the longest phrase their names share, and write a summary JSON for each cluster. No model calls.

  python3 pipeline/folder_clusters.py tables             # read the tables of every Word file into data/summaries.db (once, about 2 minutes)
  python3 pipeline/folder_clusters.py                    # cluster every folder and write /Users/dc/dealroom/summaries/
  python3 pipeline/folder_clusters.py --folder 'aerospace-vertical-integration:1.0 Transaction Documents/1.1 Executed Merger and Carve-Out Agreements'

Clustering: in a folder, file names are split into words ("master-transfer-agreement-schedule-2-1-a-..." -> master transfer agreement schedule 2 1 a).
The word sequence shared by the most files, weighted by how informative its words are ("agreement" alone is not), starts a cluster; the cluster is then
named by the longest word sequence ALL its files share ("master transfer agreement"). Files with nothing in common with another stay unclustered.
A big cluster is split again by longer phrases inside it ("committee minutes" -> "audit committee minutes", "compensation committee minutes").
The phrase all files of a folder share, if any, names the folder summary.

Each cluster gets summary_<phrase>.json: a summary written from the documents themselves (extractive: chosen sentences, headings and numbers, not a model's
paraphrase), what the documents have in common, how they differ, the figures in them, their tables and images, and for workbooks their sheets and formulas,
each with a link (document id, line or table, and a preview address). Written for people and for agents to search: see summaries/README.md.
"""
import argparse, collections, hashlib, json, math, multiprocessing, os, re, sqlite3, sys, time, zipfile, zlib
import xml.etree.ElementTree as ET
from common import APP, DATA, DB, SOURCE, W

OUT = os.path.join(os.path.dirname(APP), "summaries")
SUMDB = os.path.join(DATA, "summaries.db")
SHEETS_DB = os.path.join(DATA, "sheets.db")
APP_URL = "http://localhost:8765"

# ---------------- clustering ----------------
STOP = set("a an and the of to for in on by with from at as or vs v is are be".split())
GENERIC = set("agreement agreements schedule schedules exhibit exhibits form report reports summary notice letter memo memorandum draft executed copy final signed amendment "
              "addendum extract register log list data analysis review support annual quarterly monthly q1 q2 q3 q4 jan january feb february mar march apr april may jun june "
              "jul july aug august sep sept september oct october nov november dec december no".split())

def words(name):
    return [w for w in re.split(r"[^a-z0-9]+", name.lower().rsplit(".", 1)[0]) if w]

def content(w):
    return w.isalpha() and len(w) >= 3 and w not in STOP and w not in GENERIC and not re.fullmatch(r"fy\d*|q\d", w)

def weight(phrase):
    return sum(content(w) for w in phrase) + 0.5 * sum(1 for w in phrase if w in GENERIC)

def ngrams(ws, max_n=10):
    for L in range(1, min(max_n, len(ws)) + 1):
        for i in range(len(ws) - L + 1): yield tuple(ws[i:i + L])

def valid_phrase(ph):
    if not any(content(x) for x in ph): return False
    if len(ph) == 1 and (ph[0] in GENERIC or len(ph[0]) < 4): return False
    return True

def extend(phrase, member_ws):
    """The longest word sequence common to every member that contains the seed phrase."""
    common = set.intersection(*[set(ngrams(w, 14)) for w in member_ws])
    cands = [c for c in common if any(c[i:i + len(phrase)] == phrase for i in range(len(c) - len(phrase) + 1)) and any(content(x) for x in c)]
    return max(cands, key=lambda c: (len(c), sum(map(len, c)))) if cands else phrase

def cluster_files(files, min_files=2, must_contain=None):
    """files: {id: words}. Returns ([(phrase, [ids])], [unclustered ids]). must_contain restricts phrases to ones that contain it and are longer (sub-clusters)."""
    grams = collections.defaultdict(set)
    for i, ws in files.items():
        for ph in ngrams(ws):
            if not valid_phrase(ph): continue
            if must_contain and not (len(ph) > len(must_contain) and any(ph[j:j + len(must_contain)] == must_contain for j in range(len(ph) - len(must_contain) + 1))
                                     and any(content(w) for w in ph if w not in must_contain)): continue      # a sub-cluster adds a content word (not just a month or a number)
            grams[ph].add(i)
    left, out = set(files), []
    while True:
        best = None
        for ph, ids in grams.items():
            ids = ids & left
            if len(ids) < min_files: continue
            key = (len(ids) * weight(ph), len(ph), len(ids))
            if best is None or key > best[0]: best = (key, ph, ids)
        if best is None: break
        _, ph, ids = best
        ph = extend(ph, [files[i] for i in ids])
        out.append((ph, sorted(ids))); left -= ids
    return out, sorted(left)

def common_phrase(files):
    """The longest word sequence (with a content word) that every file name of a folder contains, or ()."""
    if not files: return ()
    common = set.intersection(*[set(ngrams(w, 14)) for w in files.values()])
    common = [c for c in common if any(content(x) for x in c)]
    return max(common, key=lambda c: (len(c), sum(map(len, c)))) if common else ()

def slug(text, limit=80):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s or "x")[:limit].strip("-")

# ---------------- reading the documents ----------------
MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|thousand|[MBK])\b)?", re.I)
PERCENT = re.compile(r"\b\d+(?:\.\d+)?\s?%")
UNITS = re.compile(r"\b\d[\d,]*(?:\.\d+)?\s+(?:shares|employees|units|days|business days|months|years|sites|stores|customers|patients|barrels|acres|square feet|sq\. ft\.|MW|tons)\b", re.I)
HEAD_NUM = re.compile(r"^(?:Section|Article|Schedule|Exhibit|Annex|Appendix)\s+[\dA-Z][\w.()\-]*|^\d+(?:\.\d+)*[.)]\s+[A-Z]")
SENT = re.compile(r"(?<=[.;])\s+(?=[A-Z(])")
FIGURE = re.compile(r"^\s*(Figure|Chart|Diagram|Graph)\s+\d+[.:)\s-]")
DATE_NAME = re.compile(r"(january|february|march|april|may|june|july|august|september|october|november|december)-(\d{1,2})-(20\d\d)|(20\d\d)-(\d\d)-(\d\d)|(?<!\d)(20\d\d)(?!\d)")
MONTHS = {m: i for i, m in enumerate("january february march april may june july august september october november december".split(), 1)}
TERM_STOP = set("""this that with from have shall will which their there these those such other under upon into than then they them been being were would could should
 also more most each only both between within without after before about above below over where when while whether including include includes included any all not are the and for may
 its our your his her per via section article schedule exhibit agreement company party parties""".split())

def money_value(text):
    m = re.match(r"\$\s?([\d,]+(?:\.\d+)?)\s?(million|billion|thousand|[MBK])?", text, re.I)
    if not m: return None
    v = float(m[1].replace(",", "")) if m[1].replace(",", "").replace(".", "").isdigit() else None
    if v is None: return None
    return v * {"million": 1e6, "m": 1e6, "billion": 1e9, "b": 1e9, "thousand": 1e3, "k": 1e3}.get((m[2] or "").lower(), 1)

def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

def date_of_name(name):
    """An ISO date or year found in a file name, e.g. 'audit-committee-minutes-april-28-2022-q1-review.docx' -> 2022-04-28."""
    m = DATE_NAME.search(name.lower().rsplit(".", 1)[0].replace("_", "-"))
    if not m: return None
    if m[1]: return f"{m[3]}-{MONTHS[m[1]]:02d}-{int(m[2]):02d}"
    if m[4]: return f"{m[4]}-{m[5]}-{m[6]}"
    return m[7]

def features(row, tables):
    """What the summary needs from one document: headings, sentences, numbers, terms, names, tables."""
    doc_id, path, name, typ, blob, feats = row
    f = dict(id=doc_id, name=name, type=typ, path=path, headings=[], sentences={}, numbers=[], terms=collections.Counter(), companies=collections.Counter(),
             figures=[], tables=tables.get(doc_id, []), date=date_of_name(name), lines=0, images=0, size=0)
    info = json.loads(feats) if feats else {}
    f["images"], f["lines"], f["size"] = info.get("images", 0), info.get("lines", 0), info.get("chars", 0)
    if not blob: return f
    text = zlib.decompress(blob).decode("utf-8", "replace").replace("*", "")[:600_000]
    lines = text.split("\n") if typ != "xlsx" else []      # a workbook's rows are not sentences: only its words and company names are read here (its sheets come from data/sheets.db)
    for n, line in enumerate(lines, 1):
        s = line.strip()
        if not s: continue
        nxt = lines[n].strip() if n < len(lines) else ""
        if len(s) <= 100 and (HEAD_NUM.match(s) or (s.isupper() and sum(c.isalpha() for c in s) >= 4) or (len(s) <= 70 and not s.endswith((".", ",", ";", ":")) and len(nxt) > 90 and s[0].isupper())):
            if len(f["headings"]) < 80: f["headings"].append((n, s))
        if FIGURE.match(s) and len(f["figures"]) < 20: f["figures"].append((n, s[:160]))
        if 40 <= len(s) <= 700:
            for part in SENT.split(s):
                if 40 <= len(part) <= 500:
                    k = norm(part)[:160]
                    if k and k not in f["sentences"]: f["sentences"][k] = (part, n)
        if len(f["numbers"]) < 400:
            for kind, rx in (("money", MONEY), ("percent", PERCENT), ("quantity", UNITS)):
                for m in rx.finditer(s):
                    f["numbers"].append(dict(kind=kind, text=re.sub(r"\s+", " ", m[0]).strip(), value=money_value(m[0]) if kind == "money" else None, line=n, context=s[:220]))
    for w in re.findall(r"[a-z]{4,}", text.lower()):
        if w not in TERM_STOP: f["terms"][w] += 1
    import xlsx_clusters
    for c in xlsx_clusters.names_in(text[:300_000]): f["companies"][c] += 1
    return f

# ---------------- tables of Word files ----------------
def docx_tables(path):
    """[(index, rows, columns, header cells, two sample rows, the paragraph before it)] for the top-level tables of a Word file."""
    root = ET.fromstring(zipfile.ZipFile(os.path.join(SOURCE, path)).read("word/document.xml"))
    body = root.find(W + "body")
    out, last, idx = [], "", 0
    cells = lambda tr: [" ".join("".join(t.text or "" for t in c.iter(W + "t")).split()) for c in tr.findall(W + "tc")]
    for el in body:
        if el.tag == W + "p":
            t = "".join(x.text or "" for x in el.iter(W + "t")).strip()
            if t: last = t
        elif el.tag == W + "tbl":
            rows = el.findall(W + "tr")
            if not rows: continue
            header = cells(rows[0])
            out.append((idx, len(rows), max(len(header), 1), [h[:60] for h in header[:10]], [[c[:50] for c in cells(r)[:8]] for r in rows[1:3]], last[:140]))
            idx += 1
    return out

def _tables_worker(item):
    doc_id, path = item
    try: return doc_id, docx_tables(path)
    except Exception: return doc_id, None

def build_tables():
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    db = sqlite3.connect(SUMDB, timeout=60)
    db.executescript("""create table if not exists docx_tables(doc integer, idx integer, rows integer, cols integer, header text, sample text, context text);
                        create index if not exists docx_tables_doc on docx_tables(doc);
                        create table if not exists tables_built(doc integer primary key, bytes integer);""")
    have = dict(db.execute("select doc, bytes from tables_built"))
    todo = [(i, p) for i, p, b in src.execute("select id, path, bytes from docs where type='docx' and json_extract(features,'$.tables')>0") if have.get(i) != b]
    sizes = dict(src.execute("select id, bytes from docs where type='docx'"))
    t0 = time.time()
    with multiprocessing.Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        for n, (doc, tbls) in enumerate(pool.imap_unordered(_tables_worker, todo, chunksize=40), 1):
            db.execute("delete from docx_tables where doc=?", (doc,))
            for t in tbls or []: db.execute("insert into docx_tables values (?,?,?,?,?,?,?)", (doc, t[0], t[1], t[2], json.dumps(t[3]), json.dumps(t[4]), t[5]))
            db.execute("insert or replace into tables_built values (?,?)", (doc, sizes.get(doc)))
            if n % 3000 == 0: db.commit(); print(f"  tables {n}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
    db.commit()
    print(f"read the tables of {len(todo)} Word files in {time.time() - t0:.0f}s: {db.execute('select count(*) from docx_tables').fetchone()[0]} tables", flush=True)

def tables_of(db, ids):
    out = collections.defaultdict(list)
    if not ids or not os.path.exists(SUMDB): return out
    for q in range(0, len(ids), 500):
        part = ids[q:q + 500]
        for doc, idx, rows, cols, header, sample, ctx in db.execute(f"select doc, idx, rows, cols, header, sample, context from docx_tables where doc in ({','.join('?' * len(part))}) order by doc, idx", part):
            out[doc].append(dict(index=idx, rows=rows, columns=cols, header=json.loads(header), sample=json.loads(sample), context=ctx))
    return out

# ---------------- workbooks ----------------
def workbook_info(sdb, ids):
    """Sheets, formulas and the documents a workbook cites, from data/sheets.db."""
    out = {}
    if sdb is None: return out
    has_x = sdb.execute("select 1 from sqlite_master where name='xref'").fetchone()
    for i in ids:
        sh = [dict(index=idx, name=n, rows=r, columns=c, headers=[h for h in (hd or "").split(" | ") if h][:8], formulas=nf, differs=nd)
              for idx, n, r, c, hd, nf, nd in sdb.execute("select idx, name, rows, cols, headers, formulas, differs from sheet where doc=? order by idx", (i,))]
        fm = sdb.execute("select idx, cell, text, status, result from formula where doc=? order by case status when 'differs' then 0 when 'ok' then 1 else 2 end, idx, row limit 6", (i,)).fetchall()
        st = dict(sdb.execute("select status, count(*) from formula where doc=? group by status", (i,)).fetchall())
        cited = sdb.execute("select target_doc, count(*) from xref where doc=? and target_doc is not null and confidence in ('exact','file','document') group by target_doc order by 2 desc limit 5", (i,)).fetchall() if has_x else []
        out[i] = dict(sheets=sh, formula_status=st, formulas=[dict(sheet=next((s["name"] for s in sh if s["index"] == idx), None), sheet_index=idx, cell=c, formula=t[:200], status=s, result=r) for idx, c, t, s, r in fm], cited=cited)
    return out

# ---------------- the summary of a cluster ----------------
def link(doc_id, line=None, q=None, sheet=None):
    d = {"doc_id": doc_id, "preview": f"{APP_URL}/view/{doc_id}" + (f"?q={q}" if q else "")}
    if line: d["line"] = line
    if sheet is not None: d["sheet_api"] = f"{APP_URL}/api/sheets/sheet?doc={doc_id}&idx={sheet}"
    return d

def quote(s):
    return '%22' + re.sub(r"[^\w.()\- ]", "", s).strip().replace(" ", "+")[:60] + '%22'

def money_fmt(v):
    return f"${v / 1e9:.1f}B" if v >= 1e9 else f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v:,.0f}"

def distinct_terms(f, terms_df, n_docs, k=8):
    scored = [(c * math.log(1 + n_docs / terms_df[w]), w) for w, c in f["terms"].items() if c >= 3 and terms_df[w] < n_docs]
    return [w for _, w in sorted(scored, reverse=True)[:k]]

def summarize(deal, folder, phrase, members, feats, wb, parent=None, subclusters=()):
    """The summary JSON of one cluster."""
    F = [feats[i] for i in members]
    n = len(F)
    types = collections.Counter(f["type"] for f in F)
    # similarities
    sent_docs = collections.defaultdict(set); sent_text = {}
    head_docs = collections.defaultdict(set); head_text = {}
    comp_docs = collections.defaultdict(set); terms_df = collections.Counter(); num_docs = collections.defaultdict(set); num_first = {}
    for f in F:
        for k, (s, line) in f["sentences"].items(): sent_docs[k].add(f["id"]); sent_text.setdefault(k, (s, f["id"], line))
        for line, h in f["headings"]:
            k = norm(re.sub(r"^\d+(?:\.\d+)*[.)]?\s*", "", h))
            if k: head_docs[k].add(f["id"]); head_text.setdefault(k, (h, f["id"], line))
        for c in f["companies"]: comp_docs[c].add(f["id"])
        for w in f["terms"]: terms_df[w] += 1
        for x in f["numbers"]:
            key = (x["kind"], norm(x["text"]))
            num_docs[key].add(f["id"]); num_first.setdefault(key, (x, f["id"]))
    need = max(2, math.ceil(0.25 * n))
    shared_sent = sorted(((len(d), k) for k, d in sent_docs.items() if len(d) >= need), reverse=True)[:12]
    shared_head = sorted(((len(d), k) for k, d in head_docs.items() if len(d) >= need), reverse=True)[:15]
    shared_comp = sorted(((len(d), c) for c, d in comp_docs.items() if len(d) >= need), reverse=True)[:10]
    shared_num = sorted(((len(d), k) for k, d in num_docs.items() if len(d) >= max(2, math.ceil(0.2 * n))), reverse=True)[:15]
    similarities = {
        "shared_in_at_least_documents": need,
        "headings": [dict(heading=head_text[k][0], documents=c, link=link(head_text[k][1], head_text[k][2], quote(head_text[k][0]))) for c, k in shared_head],
        "sentences": [dict(text=sent_text[k][0][:300], documents=c, link=link(sent_text[k][1], sent_text[k][2], quote(" ".join(sent_text[k][0].split()[:8])))) for c, k in shared_sent],
        "companies": [dict(name=c, documents=n_) for n_, c in shared_comp],
        "numbers": [dict(text=num_first[k][0]["text"], kind=k[0], documents=c, context=num_first[k][0]["context"][:160], link=link(num_first[k][1], num_first[k][0]["line"], quote(num_first[k][0]["text"]))) for c, k in shared_num],
    }
    sheet_docs = collections.defaultdict(set); header_docs = collections.defaultdict(set); sheet_label = {}
    for f in F:
        for sh in (wb.get(f["id"]) or {}).get("sheets", []):
            sheet_docs[norm(sh["name"])].add(f["id"]); sheet_label.setdefault(norm(sh["name"]), sh["name"])
            for h in sh["headers"]: header_docs[norm(h)].add(f["id"]); sheet_label.setdefault("h:" + norm(h), h)
    shared_sheets = sorted(((len(d), k) for k, d in sheet_docs.items() if len(d) >= need), reverse=True)[:12]
    shared_cols = sorted(((len(d), k) for k, d in header_docs.items() if len(d) >= need and k), reverse=True)[:12]
    similarities["sheet_names"] = [dict(name=sheet_label[k], workbooks=c) for c, k in shared_sheets]
    similarities["column_headers"] = [dict(name=sheet_label["h:" + k], workbooks=c) for c, k in shared_cols]
    # differences
    per_doc = []
    for f in F[:60] if n > 60 else F:
        uniq_h = [h for line, h in f["headings"] if len(head_docs.get(norm(re.sub(r"^\d+(?:\.\d+)*[.)]?\s*", "", h)), ())) == 1][:4]
        uniq_n = [x["text"] for x in f["numbers"] if len(num_docs[(x["kind"], norm(x["text"]))]) == 1 and x["kind"] != "quantity"][:4]
        uniq_s = [sh["name"] for sh in (wb.get(f["id"]) or {}).get("sheets", []) if len(sheet_docs[norm(sh["name"])]) == 1][:4]
        per_doc.append(dict(doc_id=f["id"], file_name=f["name"], date=f["date"], distinct_terms=distinct_terms(f, terms_df, n), only_in_this_document=dict(headings=uniq_h, numbers=uniq_n,
                            companies=[c for c in f["companies"] if len(comp_docs[c]) == 1][:3], sheets=uniq_s)))
    dates = sorted(f["date"] for f in F if f["date"])
    sizes = [f["size"] for f in F if f["size"]]
    differences = {"documents_listed": len(per_doc), "date_range": [dates[0], dates[-1]] if dates else None,
                   "size_chars": {"smallest": min(sizes), "largest": max(sizes)} if sizes else None, "per_document": per_doc}
    # figures: numbers, tables, images
    allnums = [(x, f["id"]) for f in F for x in f["numbers"]]
    money = sorted([(x, i) for x, i in allnums if x["kind"] == "money" and x["value"]], key=lambda t: -t[0]["value"])
    seen, notable = set(), []
    for x, i in money:
        k = (x["text"], x["context"][:60])
        if k in seen: continue
        seen.add(k); notable.append(dict(kind="money", text=x["text"], context=x["context"], link=link(i, x["line"], quote(x["text"]))))
        if len(notable) >= 12: break
    pct = collections.Counter(x["text"] for x, _ in allnums if x["kind"] == "percent")
    numbers = {"counts": dict(collections.Counter(x["kind"] for x, _ in allnums)), "largest_dollar_amounts": notable,
               "common_percentages": [dict(text=t, occurrences=c) for t, c in pct.most_common(8)], "dollar_range": [money_fmt(money[-1][0]["value"]), money_fmt(money[0][0]["value"])] if money else None}
    tab_all = [(t, f) for f in F for t in f["tables"]]
    sig = collections.defaultdict(set)
    for t, f in tab_all: sig[tuple(norm(h) for h in t["header"][:4])].add(f["id"])
    repeat = sorted(((len(d), s) for s, d in sig.items() if len(d) >= 2 and any(s)), reverse=True)[:6]
    biggest = sorted(tab_all, key=lambda tf: -(tf[0]["rows"] * tf[0]["columns"]))[:8]
    tables = {"count": len(tab_all), "documents_with_tables": len({f["id"] for _, f in tab_all}),
              "largest": [dict(doc_id=f["id"], file_name=f["name"], table_index=t["index"], rows=t["rows"], columns=t["columns"], header=t["header"], first_rows=t["sample"], introduced_by=t["context"],
                               summary=f"{t['rows']} rows x {t['columns']} columns: " + ", ".join(t["header"][:6]), link=link(f["id"], q=quote(next((h for h in t["header"] if len(h) > 3), "")))) for t, f in biggest],
              "layouts_repeated_across_documents": [dict(header=list(s), documents=c) for c, s in repeat]}
    figs = [(c, f) for f in F for c in f["figures"]]
    figures = {"images_in_documents": sum(f["images"] for f in F), "documents_with_images": sum(1 for f in F if f["images"]),
               "captions": [dict(caption=c[1], file_name=f["name"], link=link(f["id"], c[0], quote(c[1][:40]))) for c, f in figs[:10]]}
    excel = None
    xl = [f for f in F if f["type"] == "xlsx" and f["id"] in wb]
    if xl:
        fs = collections.Counter(); books = []; cited = collections.Counter()
        for f in xl:
            w = wb[f["id"]]; fs.update(w["formula_status"]); cited.update(dict(w["cited"]))
            books.append(dict(doc_id=f["id"], file_name=f["name"], sheet_count=len(w["sheets"]), sheets=[dict(name=s["name"], rows=s["rows"], columns=s["columns"], headers=s["headers"], link=link(f["id"], sheet=s["index"])) for s in w["sheets"][:12]],
                              formula_status=w["formula_status"], formulas=[dict(x, link=link(f["id"], sheet=x["sheet_index"])) for x in w["formulas"]]))
        excel = {"workbooks": len(xl), "formulas": sum(fs.values()), "formula_status": dict(fs),
                 "documents_cited_by_cells": [dict(doc_id=d, refs=c, link=link(d)) for d, c in cited.most_common(8)], "workbook_details": books[:25],
                 "note": "Formulas are text in the cells; status ok means the computed value agrees with the number beside it, differs that it does not (often a sampled sheet)."}
    # the narrative
    top_terms = [w for w, _ in collections.Counter({w: terms_df[w] for w in terms_df if terms_df[w] >= max(2, n // 2)}).most_common(40)]
    top_terms = [w for w in top_terms if w not in set(sum([list(c) for c in [phrase]], []))][:10]
    parts = [f"{n} document{'s' if n != 1 else ''} ({', '.join(f'{c} {t}' for t, c in types.most_common())}) in “{folder}” share the phrase “{' '.join(phrase)}”."]
    if differences["date_range"] and differences["date_range"][0] != differences["date_range"][1]: parts.append(f"They run from {differences['date_range'][0]} to {differences['date_range'][1]}.")
    if shared_comp: parts.append("Companies named in many of them: " + ", ".join(c for _, c in shared_comp[:4]).rstrip(".") + ".")
    if shared_head: parts.append("Common headings: " + "; ".join(head_text[k][0][:60] for _, k in shared_head[:4]) + ".")
    if shared_sent: parts.append("Wording they share: “" + sent_text[shared_sent[0][1]][0][:200] + "”")
    if numbers["dollar_range"]: parts.append(f"They contain {numbers['counts'].get('money', 0)} dollar amounts, from {numbers['dollar_range'][0]} to {numbers['dollar_range'][1]}, and {numbers['counts'].get('percent', 0)} percentages.")
    if tables["count"]: parts.append(f"{tables['count']} table{'s' if tables['count'] != 1 else ''} in {tables['documents_with_tables']} document{'s' if tables['documents_with_tables'] != 1 else ''}" + (f"; a layout with columns {', '.join(repeat[0][1][:3])} repeats in {repeat[0][0]} documents." if repeat else "."))
    if figures["images_in_documents"]: parts.append(f"{figures['images_in_documents']} image{'s' if figures['images_in_documents'] != 1 else ''} in {figures['documents_with_images']} document{'s' if figures['documents_with_images'] != 1 else ''}.")
    if similarities["sheet_names"]: parts.append("Sheets they share: " + ", ".join(x["name"] for x in similarities["sheet_names"][:5]) + ".")
    if excel: parts.append(f"{excel['workbooks']} workbooks with {excel['formulas']:,} formulas ({excel['formula_status'].get('ok', 0):,} agree with the number beside them, {excel['formula_status'].get('differs', 0):,} differ).")
    if n > 1 and per_doc:
        d0 = max(per_doc, key=lambda d: len(d["distinct_terms"]))
        if d0["distinct_terms"]: parts.append(f"They differ in their subject matter: for example {d0['file_name'][:60]} stands out for " + ", ".join(d0["distinct_terms"][:4]) + ".")
    cid = f"{deal}/{slug(folder)}/{slug(' '.join(phrase))}"
    summary_text = " ".join(parts)
    return {
        "schema": "cluster-summary/1", "id": cid, "deal": deal, "folder": folder, "cluster_phrase": " ".join(phrase), "cluster_slug": slug(" ".join(phrase)),
        "parent_cluster": parent, "subclusters": list(subclusters), "member_count": n, "document_types": dict(types),
        "summary": {"text": summary_text, "method": "extractive: sentences, headings and figures taken from the documents; no model wrote it", "top_terms": top_terms},
        "similarities": similarities, "differences": differences, "numbers": numbers, "tables": tables, "figures": figures, "excel": excel,
        "members": [dict(doc_id=f["id"], file_name=f["name"], type=f["type"], date=f["date"], path=os.path.join(SOURCE, f["path"]), preview=f"{APP_URL}/view/{f['id']}") for f in F],
        "search_text": " ".join([" ".join(phrase), deal, folder, summary_text] + top_terms + [c for _, c in shared_comp] + [head_text[k][0] for _, k in shared_head[:8]]),
    }

# ---------------- one folder ----------------
def folder_of(path):
    """The folder a document is in, below 'documents/' (a file directly in documents/ is in the folder named after its path)."""
    return os.path.dirname(path).split("/documents/")[-1]

def process_folder(args):
    deal, folder, out_root = args
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ids = [i for i, p in src.execute("select id, path from docs where deal=? order by path", (deal,)) if folder_of(p) == folder]
    rows = [r for q in range(0, len(ids), 500) for r in src.execute(f"select id, path, name, type, text, features from docs where id in ({','.join('?' * len(ids[q:q + 500]))}) order by path", ids[q:q + 500])]
    sdb = sqlite3.connect(f"file:{SUMDB}?mode=ro", uri=True) if os.path.exists(SUMDB) else None
    shdb = sqlite3.connect(f"file:{SHEETS_DB}?mode=ro", uri=True) if os.path.exists(SHEETS_DB) else None
    tabs = tables_of(sdb, [r[0] for r in rows if r[3] == "docx"]) if sdb else {}
    feats = {r[0]: features((r[0], r[1], r[2], r[3], r[4], r[5]), tabs) for r in rows}
    wb = workbook_info(shdb, [i for i, f in feats.items() if f["type"] == "xlsx"])
    ws = {i: words(f["name"]) for i, f in feats.items()}
    clusters, left = cluster_files(ws)
    folder_dir = os.path.join(out_root, deal, "/".join(slug(p) for p in folder.split("/")))
    os.makedirs(folder_dir, exist_ok=True)
    entries, unclustered = [], [dict(doc_id=i, file_name=feats[i]["name"], type=feats[i]["type"]) for i in left]
    for phrase, ids in sorted(clusters, key=lambda c: (-len(c[1]), c[0])):
        subs = []
        if len(ids) >= 8:
            sub, _ = cluster_files({i: ws[i] for i in ids}, min_files=3, must_contain=phrase)
            subs = [(p, s) for p, s in sub if len(s) < len(ids)]
        sj = summarize(deal, folder, phrase, ids, feats, wb, None, [" ".join(p) for p, _ in subs])
        fname = f"summary_{sj['cluster_slug']}.json"
        write_json(os.path.join(folder_dir, fname), sj)
        entries.append(dict(id=sj["id"], phrase=sj["cluster_phrase"], members=len(ids), types=sj["document_types"], file=os.path.relpath(os.path.join(folder_dir, fname), out_root), parent=None, headline=sj["summary"]["text"][:300]))
        for p, s in subs:
            ss = summarize(deal, folder, p, s, feats, wb, " ".join(phrase), [])
            sname = f"summary_{ss['cluster_slug']}.json"
            write_json(os.path.join(folder_dir, sname), ss)
            entries.append(dict(id=ss["id"], phrase=ss["cluster_phrase"], members=len(s), types=ss["document_types"], file=os.path.relpath(os.path.join(folder_dir, sname), out_root), parent=" ".join(phrase), headline=ss["summary"]["text"][:300]))
    fphrase = common_phrase(ws)
    types = collections.Counter(f["type"] for f in feats.values())
    roots = [e for e in entries if e["parent"] is None]
    listed = ", ".join(f"{e['phrase']} ({e['members']})" for e in roots[:6])
    folder_summary = {
        "schema": "folder-summary/1", "id": f"{deal}/{slug(folder)}", "deal": deal, "folder": folder, "file_count": len(feats), "document_types": dict(types),
        "phrase_common_to_all_files": " ".join(fphrase) or None,
        "summary": {"text": (f"{len(feats)} files ({', '.join(f'{c} {t}' for t, c in types.most_common())}) in “{folder}”. "
                             + (f"Every file name contains “{' '.join(fphrase)}”. " if fphrase else "No word sequence is shared by all the file names. ")
                             + f"They fall into {len(roots)} clusters by shared name phrase" + (f": {listed}" if roots else "") + f"; {len(unclustered)} files stand alone."),
                    "method": "extractive; clusters by the longest word sequence their file names share"},
        "clusters": entries, "unclustered_files": unclustered,
        "search_text": " ".join([deal, folder] + [e["phrase"] for e in entries] + [e["headline"] for e in entries[:6]])}
    write_json(os.path.join(folder_dir, "summary.json"), folder_summary)
    return dict(deal=deal, folder=folder, dir=os.path.relpath(folder_dir, out_root), files=len(feats), clusters=entries, unclustered=len(unclustered), phrase=" ".join(fphrase) or None,
                summary_file=os.path.relpath(os.path.join(folder_dir, "summary.json"), out_root), headline=folder_summary["summary"]["text"][:300])

def write_json(path, obj):
    with open(path, "w") as f: json.dump(obj, f, ensure_ascii=False, indent=1)

# ---------------- everything ----------------
README = """# Folder cluster summaries, for an agent

Every folder of the data room (628 of them) is clustered by the longest phrase its file names share; each cluster has a summary JSON.

    index.json                                         every deal, folder and cluster with the file to open
    clusters.jsonl                                     one line per cluster: id, deal, folder, phrase, size, headline, keywords (grep this first)
    <deal>/<folder>/summary.json                       the folder: its clusters, files that belong to none, the phrase all its files share
    <deal>/<folder>/summary_<phrase>.json              one cluster, e.g. summary_master-transfer-agreement.json

A cluster file has: `summary` (text written from the documents, not by a model), `similarities` (headings, sentences, companies and numbers in many of its
documents), `differences` (per document: what is only in it), `numbers` (dollar amounts, percentages, quantities, each with a link), `tables` (counts, the
largest tables with header, first rows and a link, layouts that repeat), `figures` (images, captions), `excel` (workbooks, sheets, formulas with status and a link,
documents the cells cite) and `members` (every file with its path). A `link` has `doc_id`, `line` or table index, a `preview` address (open it in the review app,
which highlights the phrase) and, for a sheet, `sheet_api`. A cluster with more than 8 files is also split into sub-clusters ("committee minutes" ->
"audit committee minutes", "compensation committee minutes"); the sub-cluster files name their `parent_cluster`.
How to search: grep `clusters.jsonl`, or use the review app: Summaries tab, or GET /api/summaries/search?q=... Regenerate: python3 pipeline/folder_clusters.py (in review-app).
Cautions: the clusters come from file names only; the numbers are the ones written as $, % or with a unit; tables are Word tables (workbook sheets are listed under `excel`).
"""

def build(out=OUT, only=None):
    src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    folders = sorted({(d, folder_of(p)) for d, p in src.execute("select deal, path from docs")})
    if only: folders = [f for f in folders if f == only]
    if not only and os.path.isdir(out):
        for e in os.listdir(out):
            p = os.path.join(out, e)
            if os.path.isdir(p) and os.path.exists(os.path.join(out, e, ".written")):
                import shutil; shutil.rmtree(p)
    os.makedirs(out, exist_ok=True)
    t0 = time.time(); results = []
    work = [(d, f, out) for d, f in folders]
    with multiprocessing.Pool(max(1, (os.cpu_count() or 2) - 2)) as pool:
        for n, r in enumerate(pool.imap_unordered(process_folder, work), 1):
            results.append(r)
            if n % 50 == 0: print(f"  {n}/{len(work)} folders  {time.time() - t0:.0f}s", flush=True)
    if only: return results
    for d in {r["deal"] for r in results}: open(os.path.join(out, d, ".written"), "w").close()
    results.sort(key=lambda r: (r["deal"], r["dir"]))
    deals = collections.defaultdict(list)
    for r in results: deals[r["deal"]].append(r)
    index = {"about": "Every deal, folder and cluster. Open summary_file for a folder and each cluster's file for its summary.", "deals": [
        {"deal": d, "folders": [dict(folder=r["folder"], dir=r["dir"], files=r["files"], summary_file=r["summary_file"], phrase_common_to_all_files=r["phrase"], unclustered=r["unclustered"], headline=r["headline"],
                                     clusters=r["clusters"]) for r in rs]} for d, rs in sorted(deals.items())]}
    write_json(os.path.join(out, "index.json"), index)
    with open(os.path.join(out, "clusters.jsonl"), "w") as f:
        for r in results:
            for c in r["clusters"]:
                json.dump(dict(id=c["id"], deal=r["deal"], folder=r["folder"], phrase=c["phrase"], parent=c["parent"], members=c["members"], types=c["types"], file=c["file"], headline=c["headline"]), f, ensure_ascii=False); f.write("\n")
    with open(os.path.join(out, "README.md"), "w") as f: f.write(README)
    build_search(out, results)
    n_clusters = sum(len(r["clusters"]) for r in results)
    print(f"{len(results)} folders, {n_clusters} cluster summaries written to {out} in {time.time() - t0:.0f}s", flush=True)
    return results

def build_search(out, results):
    """A BM25 index over the cluster summaries, in data/summaries.db, for the UI and for an agent."""
    db = sqlite3.connect(SUMDB, timeout=60)
    db.execute("drop table if exists cluster_fts"); db.execute("drop table if exists cluster_meta")
    db.execute("create virtual table cluster_fts using fts5(phrase, folder, body, tokenize='porter unicode61 remove_diacritics 2')")
    db.execute("create table cluster_meta(rowid integer primary key, id text, deal text, folder text, phrase text, parent text, members integer, file text, headline text)")
    n = 0
    for r in results:
        for c in r["clusters"]:
            path = os.path.join(out, c["file"])
            with open(path) as f: body = json.load(f)["search_text"]
            n += 1
            db.execute("insert into cluster_fts(rowid, phrase, folder, body) values (?,?,?,?)", (n, c["phrase"], r["folder"], body))
            db.execute("insert into cluster_meta values (?,?,?,?,?,?,?,?,?)", (n, c["id"], r["deal"], r["folder"], c["phrase"], c["parent"], c["members"], c["file"], c["headline"]))
    db.commit(); db.close()

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", nargs="?", default="all"); ap.add_argument("--out", default=OUT); ap.add_argument("--folder")
    a = ap.parse_args()
    if a.what == "tables": build_tables()
    else:
        only = tuple(a.folder.split(":", 1)) if a.folder else None
        r = build(a.out, only)
        if only:
            for x in r:
                print(x["dir"], x["files"], "files", len(x["clusters"]), "cluster summaries"); [print("  ", c["members"], c["phrase"], "(sub of " + c["parent"] + ")" if c["parent"] else "") for c in x["clusters"][:30]]
