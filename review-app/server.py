#!/usr/bin/env python3
"""Local review server: JSON API, document rendering and the built React app. Binds to 127.0.0.1 only."""
import difflib, html, json, os, re, sqlite3, sys, threading, zlib, mimetypes
import collections
from collections import Counter
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, urlencode

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "pipeline"))
import pymupdf as fitz
from common import APP, DB, SOURCE, TYPES, read_eml, xlsx_sheets
import render, pages, profit, search_index, consent_loop, sheets, xlsx_clusters, query_agent
import zipfile

PORT = int(os.environ.get("PORT", 8765))
DIST = os.path.join(APP, "web", "dist")
pdf_lock = threading.Lock()  # PyMuPDF is not thread safe
render_lock = threading.Lock()

def query(sql, args=()):
    db = sqlite3.connect(DB, timeout=30)
    try: return db.execute(sql, args).fetchall()
    finally: db.close()

DOCS = {}
for i, path, t, deal, folder, name, size, feats, err in query("select id, path, type, deal, folder, name, bytes, features, error from docs"):
    DOCS[i] = dict(json.loads(feats), id=i, path=path, type=t, deal=deal, folder=folder, name=name, bytes=size, error=err)

def load_pages():
    if query("select 1 from sqlite_master where name='pages'"):
        for i, n in query("select doc, n from pages"): DOCS[i]["pages"] = n
load_pages()
PROFIT = profit.build()

# ---------- knowledge graph ----------
KG_DIR = os.path.join(APP, "data", "kg")
_kg_cache = {}

def kg_load(deal):
    """A saved graph, kept in memory and reloaded when the file changes."""
    if not re.fullmatch(r"[a-z0-9-]+", deal): raise KeyError(deal)
    path = os.path.join(KG_DIR, deal + ".json")
    stamp = os.path.getmtime(path)
    if _kg_cache.get(deal, (None,))[0] != stamp:
        with open(path) as f: g = json.load(f)
        g["by_id"] = {n["id"]: n for n in g["nodes"]}
        _kg_cache[deal] = (stamp, g)
    return _kg_cache[deal][1]

def kg_deals():
    out = []
    for name in sorted(os.listdir(KG_DIR)) if os.path.isdir(KG_DIR) else []:
        if name.endswith(".json"):
            g = kg_load(name[:-5])
            out.append({"deal": g["deal"], "counts": g["counts"], "edges": g["edge_counts"], "unscheduled": g["unscheduled_consents"],
                    "list_found": g.get("consent_list_found", True), "requested": len(g.get("consent_requested", []))})
    return out

def kg_unaddressed():
    """Per deal: counterparties with a consent clause that are neither on the schedule nor the subject of a consent request,
    each with the clause sentences and documents behind it. Same rule as pipeline/kg.py (only where a consent list was found)."""
    out = []
    for name in sorted(os.listdir(KG_DIR)) if os.path.isdir(KG_DIR) else []:
        if not name.endswith(".json"): continue
        g = kg_load(name[:-5])
        found = g.get("consent_list_found", True)
        by = collections.defaultdict(list)
        for e in g["edges"]:
            if found and e["rel"] == "NEEDS_CONSENT" and not e["scheduled"] and not e["requested"]: by[e["t"]].append(e)
        items = []
        for t, es in by.items():
            node, seen, ev = g["by_id"][t], set(), []
            for e in es:
                d = g["by_id"].get(e["s"], {})
                key = (d.get("doc"), e["evidence"][:80])
                if key in seen or d.get("doc") is None: continue
                seen.add(key)
                ev.append({"doc": d["doc"], "name": d["label"], "kind": d.get("kind", ""), "sentence": e["evidence"]})
            items.append({"company": node["label"], "documents": len({x["doc"] for x in ev}), "named_in": node.get("documents", 0), "evidence": ev[:6], "more": max(0, len(ev) - 6)})
        items.sort(key=lambda i: (-i["documents"], i["company"]))
        out.append({"deal": g["deal"], "list_found": found, "requested": len(g.get("consent_requested", [])), "items": items})
    return out

# ---------- consent cases (pipeline/consent_loop.py) ----------
CONSENT_DIR = os.path.join(APP, "data", "consents")
OVERRIDES = os.path.join(CONSENT_DIR, "overrides.json")
override_lock = threading.Lock()
VERDICTS = {"scheduled", "granted", "not_required", "requested", "conflicting", "withheld", "open"}

def consent_overrides():
    try:
        with open(OVERRIDES) as f: return json.load(f)
    except (FileNotFoundError, ValueError): return {}

def consent_cases(deal=""):
    """Every case with its loop result, minus the evidence detail, plus any manual verdict."""
    over, out = consent_overrides(), []
    for name in sorted(os.listdir(CONSENT_DIR)) if os.path.isdir(CONSENT_DIR) else []:
        if not name.endswith(".json") or name == "overrides.json" or (deal and name[:-5] != deal): continue
        with open(os.path.join(CONSENT_DIR, name)) as f: data = json.load(f)
        for c in data["cases"]:
            o = over.get(f"{data['deal']}|{c['id']}")
            out.append({"deal": data["deal"], "id": c["id"], "company": c["company"], "verdict": c["verdict"], "status": c["status"], "reason": c["reason"],
                        "documents_read": c["documents_read"], "iterations": len(c["iterations"]), "evidence": len(c["evidence"]), "clauses": len(c["clauses"]),
                        "override": o})
    return out

def consent_case(deal, cid):
    if not re.fullmatch(r"[a-z0-9-]+", deal): raise KeyError(deal)
    with open(os.path.join(CONSENT_DIR, deal + ".json")) as f: data = json.load(f)
    case = next(c for c in data["cases"] if c["id"] == cid)
    return dict(case, deal=deal, built=data["built"], override=consent_overrides().get(f"{deal}|{cid}"), graph=consent_loop.case_graph(kg_load(deal), case))

def set_override(deal, cid, verdict, note):
    if not re.fullmatch(r"[a-z0-9-]+", deal) or verdict not in VERDICTS | {""}: raise ValueError("bad override")
    with override_lock:
        over = consent_overrides()
        key = f"{deal}|{cid}"
        if verdict: over[key] = {"verdict": verdict, "note": note[:1000], "at": __import__("time").strftime("%Y-%m-%d %H:%M")}
        else: over.pop(key, None)
        os.makedirs(CONSENT_DIR, exist_ok=True)
        tmp = OVERRIDES + ".tmp"
        with open(tmp, "w") as f: json.dump(over, f, indent=1)
        os.replace(tmp, OVERRIDES)
    return over.get(key)

KG_CAP = 320

def kg_saved_view(g, view):
    """The three saved questions. Returns (edges to draw, note, table) or None."""
    by_id, edges = g["by_id"], g["edges"]
    schedule = {n["id"] for n in g["nodes"] if n["type"] == "Document" and n.get("kind") == "schedule"}
    kind = {n["id"]: n.get("kind") for n in g["nodes"] if n["type"] == "Document"}
    mentions, matters = collections.defaultdict(dict), collections.defaultdict(set)
    for e in edges:
        if e["rel"] == "MENTIONS": mentions[e["t"]][e["s"]] = e.get("count", 1)
        elif e["rel"] == "HAS_MATTER": matters[e["t"]].add(e["s"])
    if view == "matters_gap":
        gap = {m: docs for m, docs in matters.items() if not (docs & schedule)}
        ranked = sorted(gap, key=lambda m: -len(gap[m]))
        chosen = []
        for m in ranked[:30]:
            chosen += [{"s": d, "t": m, "rel": "HAS_MATTER"} for d in sorted(gap[m])[:6]]
        rows = [{"id": m, "cells": [by_id[m]["label"], len(gap[m]), by_id[gap[m].copy().pop()]["label"][:70]]} for m in ranked]
        return chosen, (f"{len(gap)} of {len(matters)} case, docket and investigation numbers appear in no schedule or merger-agreement file. "
                        "A number missing there may be an undisclosed matter, or just a number the schedule writes differently."), \
            {"columns": ["Matter", "Documents", "Example document"], "rows": rows}
    if view in ("sheets_links", "sheets_differ"):
        sheets = {n["id"]: n for n in g["nodes"] if n["type"] == "Sheet"}
        book = {e["t"]: e["s"] for e in edges if e["rel"] == "HAS_SHEET"}
        refs = [e for e in edges if e["rel"] == "REFERS_TO"]
        if view == "sheets_links":
            links, linked, differing = collections.Counter(), collections.defaultdict(set), collections.Counter()
            for e in refs:
                links[book[e["s"]]] += e.get("count", 1); linked[book[e["s"]]] |= {e["s"], e["t"]}
            for sid, n in sheets.items():
                if n.get("differs"): differing[book[sid]] += 1
            ranked = [w for w, _ in links.most_common()]
            chosen = []
            for w in ranked[:6]:
                chosen += [{"s": w, "t": sid, "rel": "HAS_SHEET"} for sid in sorted(linked[w])] + [e for e in refs if book[e["s"]] == w]
            rows = [{"id": w, "cells": [by_id[w]["label"][:80], len(linked[w]), links[w], differing[w]]} for w in ranked[:60]]
            return chosen, (f"{len(ranked)} workbooks have sheets that refer to other sheets, by a formula or a Related Tab column. The six with the most references are drawn: "
                            "the workbook, its linked sheets, and which sheet uses which. The table lists more."), \
                {"columns": ["Workbook", "Linked sheets", "References", "Sheets with a differing formula"], "rows": rows}
        bad = sorted((n for n in sheets.values() if n.get("differs")), key=lambda n: (-n["differs"], n["label"]))
        chosen = []
        for n in bad[:20]:
            chosen += [{"s": book[n["id"]], "t": n["id"], "rel": "HAS_SHEET"}] + [e for e in refs if e["s"] == n["id"] or e["t"] == n["id"]]
        rows = [{"id": n["id"], "cells": [n["label"], by_id[book[n["id"]]]["label"][:70], n["differs"], n["formulas"]]} for n in bad[:80]]
        return chosen, (f"{len(bad)} sheets hold a “Formula / Source” formula whose computed result differs from the number beside it. "
                        "Often the formula covers rows the workbook does not contain (a sample), so each is a lead. The 20 with the most are drawn."), \
            {"columns": ["Sheet", "Workbook", "Formulas that differ", "Formulas"], "rows": rows}
    cos = [n for n in g["nodes"] if n["type"] == "Company" and n.get("role") == "counterparty"]
    stats = {}
    for n in cos:
        c = collections.Counter(kind.get(d) for d in mentions[n["id"]])
        stats[n["id"]] = {"dispute": c["dispute"], "contract": c["contract"], "all": len(mentions[n["id"]])}
    if view == "dispute_contract":
        hit = sorted((n for n in cos if stats[n["id"]]["dispute"] >= 2 and stats[n["id"]]["contract"] >= 1), key=lambda n: -stats[n["id"]]["dispute"])[:25]
        chosen = []
        for n in hit:
            for want in ("dispute", "contract"):
                docs = sorted((d for d in mentions[n["id"]] if kind.get(d) == want), key=lambda d: -mentions[n["id"]][d])[:5]
                chosen += [{"s": d, "t": n["id"], "rel": "MENTIONS", "count": mentions[n["id"]][d]} for d in docs]
        rows = [{"id": n["id"], "cells": [n["label"], stats[n["id"]]["dispute"], stats[n["id"]]["contract"], stats[n["id"]]["all"]]} for n in hit]
        return chosen, "Counterparties named in at least 2 dispute documents and at least 1 contract: a dispute with someone the business still depends on.", \
            {"columns": ["Counterparty", "Dispute documents", "Contract documents", "All documents"], "rows": rows}
    top = sorted(cos, key=lambda n: -stats[n["id"]]["all"])[:25]
    ids = {n["id"] for n in top}
    pairs = collections.Counter()
    owners = collections.defaultdict(set)
    for n in top:
        for d in mentions[n["id"]]: owners[d].add(n["id"])
    for members in owners.values():
        if 1 < len(members) <= 12:
            for a in members:
                for b in members:
                    if a < b: pairs[a, b] += 1
    chosen = [{"s": a, "t": b, "rel": "CO_MENTIONED", "count": c} for (a, b), c in pairs.most_common(120) if c >= 3]
    rows = [{"id": n["id"], "cells": [n["label"], stats[n["id"]]["all"], stats[n["id"]]["dispute"], stats[n["id"]]["contract"]]} for n in top]
    return chosen, "The 25 counterparties named in the most documents (the biggest dependencies). A line joins two that appear together in at least 3 documents.", \
        {"columns": ["Counterparty", "Documents", "Dispute documents", "Contract documents"], "rows": rows}

def kg_view(deal, view, q):
    """A readable slice of the graph (never the whole thing)."""
    g = kg_load(deal)
    by_id, edges = g["by_id"], g["edges"]
    keep, chosen, note, table = set(), [], "", None
    saved = kg_saved_view(g, view) if view in ("matters_gap", "dispute_contract", "concentration", "sheets_links", "sheets_differ") else None
    if saved:
        chosen, note, table = saved
    elif view == "consent":
        chosen = [e for e in edges if e["rel"] == "NEEDS_CONSENT"]
        companies = {e["t"] for e in chosen}
        chosen += [e for e in edges if e["rel"] == "LISTED_IN" and e["s"] in companies]
        note = "Contracts that need a consent, the counterparty, and whether the disclosure schedule lists them."
    elif view == "matters":
        matters = {n["id"] for n in g["nodes"] if n["type"] == "Matter"}
        chosen = [e for e in edges if e["rel"] == "HAS_MATTER"]
        docs = {e["s"] for e in chosen}
        chosen += [e for e in edges if e["rel"] == "MENTIONS" and e["s"] in docs and by_id[e["t"]]["role"] == "counterparty"
                   and by_id[e["t"]].get("documents", 0) < 60]
        note = "Case, docket and investigation numbers, the documents that use them, and the counterparties those documents name."
    elif view == "search" and q:
        ql = q.lower()
        seeds = [n["id"] for n in g["nodes"] if ql in n["label"].lower()][:8]
        near = collections.defaultdict(list)
        for e in edges:
            if e["s"] in seeds or e["t"] in seeds: near[e["s"] if e["s"] in seeds else e["t"]].append(e)
        for sid in seeds: chosen += sorted(near[sid], key=lambda e: -e.get("count", 1))[:40]
        note = f"Everything directly linked to nodes matching “{q}”."
    else:  # overview: counterparties that share documents
        top = sorted((n for n in g["nodes"] if n["type"] == "Company" and n["role"] == "counterparty"), key=lambda n: -n.get("documents", 0))[:70]
        topids = {n["id"] for n in top}
        owners = collections.defaultdict(set)
        for e in edges:
            if e["rel"] == "MENTIONS" and e["t"] in topids: owners[e["s"]].add(e["t"])
        pairs = collections.Counter()
        for members in owners.values():
            if 1 < len(members) <= 12:
                for a in members:
                    for b in members:
                        if a < b: pairs[a, b] += 1
        chosen = [{"s": a, "t": b, "rel": "CO_MENTIONED", "count": n} for (a, b), n in pairs.most_common(220) if n >= 3]
        keep = topids
        note = "The 70 counterparties named in the most documents; a line joins two that appear together in at least 3 documents (derived, not in the schema)."
    if view == "concentration" and table: keep |= {r["id"] for r in table["rows"]}
    for e in chosen: keep |= {e["s"], e["t"]}
    if len(keep) > KG_CAP:  # keep the best connected nodes
        degree = collections.Counter(x for e in chosen for x in (e["s"], e["t"]))
        keep = {k for k, _ in degree.most_common(KG_CAP)}
    nodes = [by_id[i] for i in keep if i in by_id]
    shown = [e for e in chosen if e["s"] in keep and e["t"] in keep]
    return {"deal": deal, "view": view, "note": note, "table": table, "nodes": nodes, "edges": shown, "total": {"nodes": len(g["nodes"]), "edges": len(g["edges"])},
            "trimmed": len(keep) >= KG_CAP}

def risk_results():
    """Saved results of pipeline/risks.py (re-read each time so a new run shows up)."""
    path = os.path.join(APP, "data", "risks.json")
    if not os.path.exists(path): return {"run": None, "leads": []}
    with open(path) as f: return json.load(f)

def ensure_pdf(doc):
    path = render.pdf_path(doc["id"])
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with render_lock:  # on-demand renders share one LibreOffice profile
            render._local.profile = os.path.join(APP, "cache", "lo-server-profile")
            render.convert([(doc["id"], doc["path"], doc["type"])])
    if os.path.exists(path) and "pages" not in doc:
        with pdf_lock:
            n = pages.count(doc["id"])
        if n: doc["pages"] = n
    return path if os.path.exists(path) else None

# ---------- analytics ----------
def spread(values):
    v = sorted(values)
    if not v: return None
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]
    return {"n": len(v), "min": v[0], "median": q(.5), "p90": q(.9), "max": v[-1], "mean": round(sum(v) / len(v), 1)}

def histogram(values, edges):
    out = []
    for k, lo in enumerate(edges):
        hi = edges[k + 1] - 1 if k + 1 < len(edges) else None
        label = f"{lo:,}+" if hi is None else f"{lo:,}" if hi == lo else f"{lo:,}–{hi:,}"
        out.append({"label": label, "n": sum(1 for x in values if x >= lo and (hi is None or x <= hi))})
    return out

MEASURES = {
    "docx": [("pages", "Pages", [1, 2, 3, 4, 6, 11, 21, 51]), ("words", "Words", [0, 250, 500, 1000, 2000, 4000, 8000, 16000])],
    "pptx": [("slides", "Slides", [0, 3, 6, 9, 12, 16, 21, 31]), ("words", "Words", [0, 250, 500, 1000, 2000, 4000])],
    "xlsx": [("sheets", "Sheets", [1, 2, 3, 4, 6, 9, 13]), ("rows", "Rows", [0, 25, 50, 100, 250, 500, 1000, 5000])],
    "eml": [("words", "Words", [0, 100, 200, 400, 800, 1600, 3200]), ("attachments", "Attachments", [0, 1, 2, 3, 5])],
    "txt": [("words", "Words", [0, 250, 500, 1000, 2000, 4000, 8000]), ("lines", "Lines", [0, 25, 50, 100, 200, 400, 800])],
}

def summary(level):
    out = {}
    for t in TYPES:
        docs = [d for d in DOCS.values() if d["type"] == t]
        sizes = Counter(c for (c,) in query("select cluster from members where level=? and type=?", (level, t)))
        rel = dict(query("select relation, count(*) from members where level=? and type=? group by relation", (level, t)))
        multi = [n for n in sizes.values() if n > 1]
        out[t] = {
            "docs": len(docs), "clusters": len(sizes), "multi": len(multi), "inMulti": sum(multi),
            "exact": rel.get("exact", 0), "near": rel.get("near", 0), "similar": rel.get("similar", 0), "related": rel.get("related", 0),
            "clusterSizes": histogram(list(sizes.values()), [1, 2, 3, 4, 6, 11, 21]),
            "measures": [{"key": k, "label": label,
                          "stats": spread([d[k] for d in docs if k in d]),
                          "bins": histogram([d[k] for d in docs if k in d], edges)} for k, label, edges in MEASURES[t]],
        }
    return out

def cluster_list(level, t, singles):
    groups = {}
    for n, doc, rel in query("select cluster, doc, relation from members where level=? and type=? order by cluster, pos", (level, t)):
        g = groups.setdefault(n, {"n": n, "size": 0, "name": DOCS[doc]["name"], "deals": set(), "rel": Counter()})
        g["size"] += 1
        g["deals"].add(DOCS[doc]["deal"])
        g["rel"][rel] += 1
    return [dict(g, deals=sorted(g["deals"])) for g in groups.values() if singles or g["size"] > 1]

def cluster_detail(level, t, n):
    members = [dict(DOCS[d], relation=r, score=s) for d, r, s in
               query("select doc, relation, score from members where level=? and type=? and cluster=? order by pos", (level, t, n))]
    keys = ["words", "bytes"] + [k for k, _, _ in MEASURES[t] if k != "words"]
    return {"members": members, "stats": {k: spread([m[k] for m in members if k in m]) for k in keys}}

# ---------- document views ----------
CSS = """<!doctype html><meta charset="utf-8"><style>
:root{--z:1}body{margin:0;padding:12px;background:#e9e9e6;color:#0b0b0b;font:14px/1.5 system-ui,sans-serif}
.z{zoom:var(--z)}.sheet{background:#fff;padding:24px;box-shadow:0 1px 4px #0002;max-width:820px;margin:auto}
.page{display:block;margin:0 auto 12px;box-shadow:0 1px 4px #0003;background:#fff;width:calc((100vw - 24px)*var(--z));height:auto}
pre{white-space:pre-wrap;word-wrap:break-word;font:13px/1.5 ui-monospace,monospace;margin:0}
table{border-collapse:collapse;background:#fff;margin:0 0 20px;font-size:12px}td{border:1px solid #c9c8c2;padding:3px 7px;max-width:340px;vertical-align:top;white-space:pre-wrap}
h3{font-size:13px;margin:8px 0}dl{display:grid;grid-template-columns:max-content 1fr;gap:2px 12px;border-bottom:1px solid #ddd;padding-bottom:12px}dt{color:#52514e}dd{margin:0}
.del{background:#ffd9d6;text-decoration:line-through}.ins{background:#cdeccd}p{margin:0 0 6px}.gap{color:#77766f;text-align:center;font-size:12px;margin:10px 0}
nav a{margin-right:10px}mark{background:#ffe066;color:inherit;border-radius:2px}.hl{position:sticky;top:0;z-index:2;background:#fff8d6;border:1px solid #e6d27a;border-radius:6px;padding:4px 10px;margin:0 0 10px;font-size:13px}.hl a{margin-right:8px}</style>"""
e = lambda s: html.escape(str(s))

def hl_regex(q):
    """Compiled regex for the words of a search query, or None."""
    _, hl = search_index.parse(q or "")
    return re.compile("|".join(f"(?:{h})" for h in hl), re.I) if hl else None

def mark_html(body, rx):
    """Wrap matches in <mark> in text only (never inside tags or entities). Returns (html, count)."""
    n = 0
    def sub(m):
        nonlocal n
        n += 1
        return f'<mark id="m{n}">{m.group(0)}</mark>' if n == 1 else f"<mark>{m.group(0)}</mark>"
    parts = re.split(r"(<[^>]*>|&#?\w+;)", body)
    return "".join(x if i % 2 else rx.sub(sub, x) for i, x in enumerate(parts)), n

def banner(q, count, links):
    if not count: return f'<div class="hl">No matches for “{e(q)}” in this file’s text.</div>'
    return f'<div class="hl">{count} match{"es" if count != 1 else ""} for “{e(q)}” · {links}</div>'

def page_png(doc_id, n, q):
    rx = hl_regex(q)
    with pdf_lock, fitz.open(render.pdf_path(doc_id)) as f:
        page = f[n]
        if rx:
            found = {re.sub(r"\s+", " ", m.group(0)).strip() for m in rx.finditer(page.get_text())}
            for w in sorted(found, key=len, reverse=True)[:60]:
                for r in page.search_for(w): page.add_highlight_annot(r)
        return page.get_pixmap(dpi=144).tobytes("png")

def view(doc, q=""):
    out = _view(doc, q)
    rx = hl_regex(q)
    if not rx or isinstance(out, tuple): return out[0] if isinstance(out, tuple) else out
    head, body = out[:len(CSS)], out[len(CSS):]
    body, n = mark_html(body, rx)
    return head + banner(q, n, '<a href="#m1">jump to first</a>' if n else "") + body

def _view(doc, q):
    path, t = os.path.join(SOURCE, doc["path"]), doc["type"]
    if t in ("docx", "pptx"):
        pdf = ensure_pdf(doc)
        if not pdf: return CSS + "<p>LibreOffice could not render this file.</p>"
        rx = hl_regex(q)
        with pdf_lock, fitz.open(pdf) as f:
            sizes = [(p.rect.width, p.rect.height) for p in f]
            hits = [(k, len(rx.findall(p.get_text()))) for k, p in enumerate(f)] if rx else []
        hits = [(k, c) for k, c in hits if c]
        qs = "?" + urlencode({"q": q}) if rx else ""
        imgs = "".join(f'<img class="page" id="p{k}" loading="lazy" alt="page {k+1}" width="{int(w)}" height="{int(h)}" src="/page/{doc["id"]}/{k}.png{qs}">'
                       for k, (w, h) in enumerate(sizes))
        if not rx: return CSS + imgs
        links = "pages " + " ".join(f'<a href="#p{k}">{k+1}</a>' for k, _ in hits[:40]) if hits else ""
        return (CSS + banner(q, sum(c for _, c in hits), links) + imgs,)
    if t == "xlsx":
        with zipfile.ZipFile(path) as z:
            sheets = xlsx_sheets(z)
        nav = "<nav>" + "".join(f'<a href="#s{k}">{e(n)}</a>' for k, (n, _) in enumerate(sheets)) + "</nav>"
        body = ""
        for k, (name, rows) in enumerate(sheets):
            width = max((len(r) for r in rows), default=0)
            body += f'<h3 id="s{k}">{e(name)}</h3><table>' + "".join(
                "<tr>" + "".join(f"<td>{e(c)}</td>" for c in r + [""] * (width - len(r))) + "</tr>" for r in rows) + "</table>"
        return CSS + f'<div class="z">{nav}{body}</div>'
    if t == "eml":
        headers, text, att = read_eml(path)
        head = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in headers.items())
        if att: head += f"<dt>Attachments</dt><dd>{e(', '.join(att))}</dd>"
        return CSS + f'<div class="z"><div class="sheet"><dl>{head}</dl><pre>{e(text)}</pre></div></div>'
    with open(path, encoding="utf-8", errors="replace") as f:
        return CSS + f'<div class="z"><div class="sheet"><pre>{e(f.read())}</pre></div></div>'

def search_docs(q, deal="", typ="", any_word=False, page=0, size=20):
    if not os.path.exists(search_index.SEARCH_DB): return dict(error="No index yet. Run: python3 pipeline/search_index.py")
    try: rows, hl = search_index.search(q, any_word)
    except ValueError as ex: return dict(error=f"Could not read that query: {ex}")
    rows = [(i, s) for i, s in rows if i in DOCS]
    facets = lambda key, skip: Counter(DOCS[i][key] for i, _ in rows if (skip == "deal" or not deal or DOCS[i]["deal"] == deal) and (skip == "type" or not typ or DOCS[i]["type"] == typ))
    out = dict(total=len(rows), deals=facets("deal", "deal"), types=facets("type", "type"))
    keep = [(i, s) for i, s in rows if (not deal or DOCS[i]["deal"] == deal) and (not typ or DOCS[i]["type"] == typ)]
    out["matching"] = len(keep)
    hits = []
    for i, s in keep[page * size:(page + 1) * size]:
        text = zlib.decompress(query("select text from docs where id=?", (i,))[0][0]).decode("utf-8", "replace")
        d = DOCS[i]
        hits.append(dict(id=i, name=d["name"], deal=d["deal"], type=d["type"], score=round(s, 2), count=search_index.count_hits(text, hl),
                         snippet=search_index.snippet(text, hl)))
    out["hits"] = hits
    return out

_groups_cache = {}

def sheet_groups(deal, merge=True):
    """Workbooks grouped by company and year (pipeline/xlsx_clusters.py): a summary of every deal and the groups of one.
    With merge, company names that share a first word are one group; without it each name is its own."""
    path = os.path.join(APP, "data", "xlsx_clusters.json")
    if not os.path.exists(path): return {"error": "No groups yet. Run: python3 pipeline/xlsx_clusters.py"}
    stamp = os.path.getmtime(path)
    if _groups_cache.get("stamp") != stamp:
        with open(path) as f: _groups_cache.clear(); _groups_cache.update(stamp=stamp, data=json.load(f))
    data = _groups_cache["data"]
    if deal and not re.fullmatch(r"[a-z0-9-]+", deal): raise KeyError(deal)
    mode = "merged" if merge else "alone"
    if mode not in _groups_cache:
        _groups_cache[mode] = xlsx_clusters.group_books(data["books"], merge)
    clusters = _groups_cache[mode]
    summary = {}
    for b in data["books"]:
        d = summary.setdefault(b["deal"], dict(deal=b["deal"], workbooks=0, groups=0, no_company=0, no_year=0, years=Counter()))
        d["workbooks"] += 1; d["no_company"] += b["company"] is None; d["no_year"] += b["year"] is None
        if b["year"]: d["years"][b["year"]] += 1
    for c in clusters: summary[c["deal"]]["groups"] += 1
    deals = sorted((dict(d, years=sorted(d["years"].items())) for d in summary.values()), key=lambda d: -d["workbooks"])
    groups = [dict(company=c["company_label"], year=c["year"], workbooks=c["workbooks"], members=c["members"], from_file_name=c["from_file_name"],
                   docs=[dict(doc=i, name=DOCS[i]["name"]) for i in c["docs"] if i in DOCS]) for c in clusters if c["deal"] == deal]
    return {"built": data["built"], "deals": deals, "deal": deal, "merge": merge, "groups": groups}

def sheets_xrefs(doc, idx):
    """The cross-references of a sheet with the documents they point to (names, places and what to highlight when previewing)."""
    d = sheet_doc(doc)
    out = []
    for x in sheets.xrefs_for(d["id"], idx):
        t = DOCS.get(x["target_doc"]) if x["target_doc"] is not None else None
        h = x["target_heading"] or ""
        words = re.sub(r"^\s*\d+[.)]\s+", "", h).split()[:6]
        out.append(dict(x, target_name=t["name"] if t else None, target_type=t["type"] if t else None,
                        target_deal_path=t["path"].split("/documents/")[-1] if t else None, preview_q=('"' + " ".join(words) + '"') if words else ""))
    return out

SUMMARIES = os.path.join(os.path.dirname(APP), "summaries")
_sum_cache = {}

def summaries_index():
    """The index of cluster summaries (pipeline/folder_clusters.py), reloaded when the file changes."""
    path = os.path.join(SUMMARIES, "index.json")
    if not os.path.exists(path): return {"error": "No summaries yet. Run: python3 pipeline/folder_clusters.py"}
    stamp = os.path.getmtime(path)
    if _sum_cache.get("stamp") != stamp:
        with open(path) as f: _sum_cache.clear(); _sum_cache.update(stamp=stamp, data=json.load(f))
    return _sum_cache["data"]

def summary_file(rel):
    """One summary JSON by its path under the summaries folder; refuses anything else."""
    root = os.path.realpath(SUMMARIES)
    path = os.path.realpath(os.path.join(root, rel))
    if not path.startswith(root + os.sep) or not re.fullmatch(r"summary(_[a-z0-9-]+)?\.json", os.path.basename(path)) or not os.path.isfile(path): raise KeyError(rel)
    with open(path) as f: return json.load(f)

def summaries_search(q, deal="", page=0, size=20):
    """BM25 over the cluster summaries (phrase x10, folder x3, text x1)."""
    db_path = os.path.join(APP, "data", "summaries.db")
    if not os.path.exists(db_path): return {"error": "No summary index yet. Run: python3 pipeline/folder_clusters.py"}
    expr, hl = search_index.parse(q)
    if not expr: return {"total": 0, "hits": []}
    db = sqlite3.connect(db_path, timeout=30)
    try:
        rows = db.execute("select f.rowid, -bm25(cluster_fts, 10.0, 3.0, 1.0) s from cluster_fts f where cluster_fts match ? order by s desc", (expr,)).fetchall()
        meta = {r: db.execute("select id, deal, folder, phrase, parent, members, file, headline from cluster_meta where rowid=?", (r,)).fetchone() for r, _ in rows[:2000]}
        keep = [(r, sc) for r, sc in rows if r in meta and (not deal or meta[r][1] == deal)]
        hits = [dict(zip(("id", "deal", "folder", "phrase", "parent", "members", "file", "headline"), meta[r]), score=round(sc, 2)) for r, sc in keep[page * size:(page + 1) * size]]
        return {"total": len(rows), "matching": len(keep), "deals": dict(Counter(m[1] for m in meta.values())), "hits": hits}
    except sqlite3.OperationalError as ex:
        return {"error": f"Could not read that query: {ex}"}
    finally:
        db.close()

_tasks = {}

def query_list(deal):
    """The queries of a deal's task (id and title only) with the state of each."""
    if deal not in _tasks: _tasks[deal] = query_agent.load_task(deal)
    t, done = _tasks[deal], query_agent.statuses(deal)
    return dict(t, queries=[dict(q, **done.get(q["id"], {"status": "not run"})) for q in t["queries"]], runner=query_agent.status())

def sheet_doc(doc):
    d = DOCS[int(doc)]
    if d["type"] != "xlsx": raise KeyError(doc)
    return d

def sheets_search(q, deal, page):
    res, err = sheets.search(q, deal, max(0, page))
    if err: return {"error": err}
    for h in res["hits"]: h["workbook"] = DOCS[h["doc"]]["name"] if h["doc"] in DOCS else str(h["doc"])
    return res

def sheets_related(doc, idx, row):
    """Other documents in the same deal that contain the reference numbers, large numbers or company names in one row."""
    d = sheet_doc(doc)
    sh = sheets.load(d["id"], d["path"]).sheets[idx]
    tokens = sheets.row_tokens([sh.get(row, c) for c in range(1, sh.maxc + 1)])
    out = []
    for t in tokens:
        try: rows, hl = search_index.search(f'"{t}"')
        except ValueError: continue
        docs = [(i, s) for i, s in rows if i in DOCS and DOCS[i]["deal"] == d["deal"] and i != d["id"]]
        if not docs: continue
        found = []
        for i, _ in docs[:4]:
            text = zlib.decompress(query("select text from docs where id=?", (i,))[0][0]).decode("utf-8", "replace")
            found.append(dict(id=i, name=DOCS[i]["name"], type=DOCS[i]["type"], snippet=search_index.snippet(text, hl, width=200, count=1)))
        out.append(dict(token=t, documents=len(docs), found=found))
    return out

def text_of(i):
    return zlib.decompress(query("select text from docs where id=?", (i,))[0][0]).decode().split("\n")

def words_diff(a, b):
    x, y = re.findall(r"\S+\s*", a), re.findall(r"\S+\s*", b)
    out = ""
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if op == "equal": out += e("".join(x[i1:i2]))
        else:
            if i2 > i1: out += f'<span class="del">{e("".join(x[i1:i2]))}</span> '
            if j2 > j1: out += f'<span class="ins">{e("".join(y[j1:j2]))}</span> '
    return out

def diff(a, b):
    x, y = text_of(a), text_of(b)
    out, changed = [], 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if op == "equal":
            block = x[i1:i2]
            if len(block) > 6:
                block = block[:2] + [None] + block[-2:]
            out += [f'<div class="gap">⋯ {i2-i1-4} unchanged lines ⋯</div>' if l is None else f"<p>{e(l)}</p>" for l in block]
            continue
        changed += 1
        old, new = x[i1:i2], y[j1:j2]
        for k in range(max(len(old), len(new))):
            l, r = old[k] if k < len(old) else "", new[k] if k < len(new) else ""
            out.append(f"<p>{words_diff(l, r)}</p>")
    note = f'{changed} changed block(s). <span class="del">Only in original</span> <span class="ins">Only in this document</span>' if changed else "No text differences. (Formatting and images are not compared.)"
    return CSS + f'<div class="z"><div class="sheet"><p><b>{note}</b></p>{"".join(out)}</div></div>'

# ---------- HTTP ----------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, body, ctype="text/html; charset=utf-8", code=200, cache=False):
        if isinstance(body, str): body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "max-age=3600" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Refuse foreign Host headers so another website cannot reach the documents via DNS rebinding.
        if self.headers.get("Host", "").split(":")[0] not in ("localhost", "127.0.0.1"):
            return self.send("forbidden", code=403)
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            level = q.get("level", "related")
            if u.path == "/api/search": return self.json(search_docs(q.get("q", "").strip(), q.get("deal", ""), q.get("type", ""), q.get("any") == "1", max(0, int(q.get("page", 0)))))
            if u.path == "/api/queries": return self.json(query_list(q["deal"]))
            if u.path == "/api/queries/trace": return self.json(query_agent.trace(q["deal"], q["id"]) or {"status": "not run", "hops": []})
            if u.path == "/api/queries/folder": return self.json(query_agent.folder_tree(q["deal"]))
            if u.path == "/api/queries/summary": return self.json(query_agent.read_summary(q["deal"], q["name"]))
            if u.path == "/api/queries/criterion": return self.json(query_agent.criterion(q["deal"], q["id"]))
            if u.path == "/api/summaries/index": return self.json(summaries_index())
            if u.path == "/api/summaries/file": return self.json(summary_file(q["path"]))
            if u.path == "/api/summaries/search": return self.json(summaries_search(q.get("q", "").strip(), q.get("deal", ""), max(0, int(q.get("page", 0)))))
            if u.path == "/api/sheets/groups": return self.json(sheet_groups(q.get("deal", ""), q.get("merge", "1") != "0"))
            if u.path == "/api/sheets/stats" and q.get("deal") and not re.fullmatch(r"[a-z0-9-]+", q["deal"]): raise KeyError("deal")
            if u.path == "/api/sheets/stats": return self.json(sheets.stats(q.get("deal", "")) or {"error": "No spreadsheet index yet. Run: python3 pipeline/sheets.py"})
            if u.path == "/api/sheets/search": return self.json(sheets_search(q.get("q", "").strip(), q.get("deal", ""), int(q.get("page", 0))))
            if u.path == "/api/sheets/sheet":
                d = sheet_doc(q["doc"]); return self.json(sheets.sheet_view(d["id"], d["path"], int(q["idx"]), q.get("q", "")[:300]))
            if u.path == "/api/sheets/xrefs": return self.json(sheets_xrefs(q["doc"], int(q["idx"])))
            if u.path == "/api/sheets/related": return self.json(sheets_related(q["doc"], int(q["idx"]), int(q["row"])))
            if u.path == "/api/consents": return self.json(consent_cases(q.get("deal", "")))
            if u.path == "/api/consents/case": return self.json(consent_case(q["deal"], q["id"]))
            if u.path == "/api/kg/unaddressed": return self.json(kg_unaddressed())
            if u.path == "/api/kg/deals": return self.json(kg_deals())
            if u.path == "/api/kg/graph": return self.json(kg_view(q["deal"], q.get("view", "overview"), q.get("q", "").strip()))
            if u.path == "/api/results/1deal":
                with open(os.path.join(APP, "data", "llm_runs", "gaming-strategic-acquisition", "results_view.json")) as f: return self.json(json.load(f))
            if u.path == "/api/risks": return self.json(risk_results())
            if u.path == "/api/profit": return self.json(PROFIT)
            if u.path == "/api/summary": return self.json(summary(level))
            if u.path == "/api/clusters": return self.json(cluster_list(level, q["type"], q.get("singles") == "1"))
            if u.path == "/api/cluster": return self.json(cluster_detail(level, q["type"], int(q["n"])))
            if u.path == "/diff": return self.send(diff(int(q["a"]), int(q["b"])))
            if m := re.fullmatch(r"/view/(\d+)", u.path): return self.send(view(DOCS[int(m[1])], q.get("q", "")[:300]))
            if m := re.fullmatch(r"/page/(\d+)/(\d+)\.png", u.path):
                return self.send(page_png(int(m[1]), int(m[2]), q.get("q", "")[:300]), "image/png", cache=True)
            path = os.path.realpath(os.path.join(DIST, u.path.lstrip("/") or "index.html"))
            if path.startswith(os.path.realpath(DIST) + os.sep) and os.path.isfile(path):
                with open(path, "rb") as f:
                    return self.send(f.read(), mimetypes.guess_type(path)[0] or "application/octet-stream")
            self.send("not found", code=404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (KeyError, ValueError, IndexError):
            self.send("not found", code=404)
        except Exception as ex:
            print(f"{self.path}: {type(ex).__name__}: {ex}", file=sys.stderr, flush=True)
            self.send("server error", code=500)

    def do_POST(self):
        """The only writes: a person's verdict on a consent case, and starting or stopping queries. Same Host check as GET, JSON body capped at 4 KB."""
        path = urlparse(self.path).path
        if self.headers.get("Host", "").split(":")[0] not in ("localhost", "127.0.0.1") or path not in ("/api/consents/override", "/api/queries/run", "/api/queries/stop"):
            return self.send("forbidden", code=403)
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).hostname not in ("localhost", "127.0.0.1"): return self.send("forbidden", code=403)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 4096 or self.headers.get("Content-Type", "").split(";")[0] != "application/json": return self.send("bad request", code=400)
            body = json.loads(self.rfile.read(n))
            if path == "/api/queries/stop": query_agent.stop(); return self.json({})
            if path == "/api/queries/run":
                try: return self.json({"queued": query_agent.start(str(body["deal"]), [str(i) for i in body["ids"]], str(body["brain"]))})
                except ValueError as ex: return self.json({"error": str(ex)})
            self.json(set_override(str(body["deal"]), str(body["id"]), str(body.get("verdict", "")), str(body.get("note", ""))) or {})
        except (KeyError, ValueError, TypeError):
            self.send("bad request", code=400)

    def json(self, data):
        self.send(json.dumps(data), "application/json")

if __name__ == "__main__":
    print(f"Review app: http://localhost:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
