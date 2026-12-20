"""Write scan.md (for people) and scan/manifest.csv.gz (portable results) from data/docs.db."""
import csv, gzip, io, json, os, sqlite3, datetime
from collections import Counter, defaultdict
from common import APP, DB, SOURCE, TYPES

LEVEL_NAMES = ("strict", "similar", "related")
NAMES = {"docx": "Word", "xlsx": "Excel", "pptx": "PowerPoint", "txt": "Text", "eml": "Email"}

def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])

def stats(values):
    v = sorted(values)
    if not v: return ["—"] * 5
    return [f"{len(v):,}", v[0], v[len(v) // 2], v[min(len(v) - 1, int(.9 * len(v)))], v[-1]]

def main():
    db = sqlite3.connect(DB)
    pages = dict(db.execute("select doc, n from pages")) if db.execute("select 1 from sqlite_master where name='pages'").fetchone() else {}
    docs = {}
    for i, path, t, deal, size, md5, th, feats, err in db.execute("select id, path, type, deal, bytes, md5, texthash, features, error from docs"):
        docs[i] = dict(json.loads(feats), path=path, type=t, deal=deal, bytes=size, md5=md5, texthash=th, error=err)
        if i in pages: docs[i]["pages"] = pages[i]
    member = defaultdict(dict)
    clusters = defaultdict(list)
    for level, d, t, n, pos, rel, score in db.execute("select * from members order by level, type, cluster, pos"):
        member[d][level] = (n, rel, round(score, 3))
        clusters[level, t, n].append((d, rel, score))

    os.makedirs(os.path.join(APP, "scan"), exist_ok=True)
    feature_cols = ["words", "chars", "lines", "pages", "slides", "sheets", "rows", "cells", "tables", "images", "attachments"]
    with gzip.open(os.path.join(APP, "scan", "manifest.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "path", "type", "deal", "bytes", "md5", "texthash", *feature_cols, "error"] +
                   [f"{l}_{k}" for l in LEVEL_NAMES for k in ("cluster", "match", "score")])
        for i in sorted(docs):
            d = docs[i]
            w.writerow([i, d["path"], d["type"], d["deal"], d["bytes"], d["md5"], d["texthash"],
                        *[d.get(c, "") for c in feature_cols], d["error"] or ""] +
                       [x for l in LEVEL_NAMES for x in member[i].get(l, ("", "", ""))])

    out = ["# Data room scan results", "",
           f"Written {datetime.date.today()} from `data/docs.db`. Source: `{SOURCE}`.", "",
           "**Do not rescan to answer questions about these documents.** Use this file, `scan/manifest.csv.gz` or `data/docs.db`.", "",
           "## Reuse and reproduce", "",
           "| File | Contents |", "|---|---|",
           "| `data/docs.db` | SQLite: `docs` (path, size, mtime, hashes, features, compressed full text, shingles, MinHash signature), `members` (cluster of each document at each level), `pages` |",
           "| `scan/manifest.csv.gz` | One row per document: path, hashes, features, page count, cluster and similarity at all three levels. No document text |",
           "| `cache/pdf/<id>.pdf` | Rendered Word and PowerPoint files |", "",
           "- `python3 pipeline/scan.py` reuses the saved results and reads only new or changed files (by size and modification time).",
           "- `python3 pipeline/cluster.py` rebuilds clusters from the saved signatures without opening any source file.",
           "- `python3 pipeline/report.py` rewrites this file and the manifest.",
           "- `python3 pipeline/scan.py --rescan` forces a full scan.", "",
           "Method: text is lowercased and whitespace-collapsed. Identical text = exact duplicate. Otherwise similarity is the Jaccard overlap of 5-word phrases with the cluster's original (its longest document); candidates come from MinHash LSH, then the overlap is computed exactly. Clustering is per file type, across all deals. Levels: strict ≥80%, similar ≥50%, related ≥20%. Candidate search is approximate, so a few pairs near the 20% floor can be missed. Images and formatting are not compared.", ""]

    out += ["## Inventory", "", table(["Type", "Files", "MB", "Unreadable"], [[NAMES[t], f"{sum(d['type'] == t for d in docs.values()):,}",
            f"{sum(d['bytes'] for d in docs.values() if d['type'] == t) / 1e6:,.0f}", sum(d['type'] == t and bool(d['error']) for d in docs.values())] for t in TYPES]), ""]
    per_deal = Counter((d["deal"], d["type"]) for d in docs.values())
    out += [table(["Deal", *[NAMES[t] for t in TYPES], "Total"], [[deal, *[f"{per_deal[deal, t]:,}" for t in TYPES], f"{sum(per_deal[deal, t] for t in TYPES):,}"]
            for deal in sorted({d["deal"] for d in docs.values()})]), ""]

    out += ["## Length", ""]
    rows = []
    for t in TYPES:
        for key in ("pages", "slides", "sheets", "rows", "words", "lines"):
            vals = [d[key] for d in docs.values() if d["type"] == t and key in d]
            if vals and not (t == "pptx" and key == "pages") and not (t in ("docx", "pptx", "eml") and key == "lines") and not (t == "xlsx" and key == "lines"):
                rows.append([NAMES[t], key, *stats(vals)])
    out += [table(["Type", "Measure", "Files", "Min", "Median", "90th pct", "Max"], rows), ""]

    out += ["## Clusters", ""]
    rows = []
    for level in LEVEL_NAMES:
        for t in TYPES:
            cs = [c for (l, tt, _), c in clusters.items() if l == level and tt == t]
            multi = [c for c in cs if len(c) > 1]
            rel = Counter(r for c in cs for _, r, _ in c)
            rows.append([level, NAMES[t], f"{len(cs):,}", len(multi), sum(map(len, multi)), max(map(len, cs), default=0),
                         rel["exact"], rel["near"], rel["similar"], rel["related"]])
    out += [table(["Level", "Type", "Clusters", "With 2+", "Docs in those", "Largest", "Exact", "Near", "Similar", "Related"], rows), ""]

    for title, level, limit in (("All duplicate and similar clusters (similar level)", "similar", None), ("25 largest related clusters per type", "related", 25)):
        out += [f"## {title}", ""]
        for t in TYPES:
            multi = sorted((n, c) for (l, tt, n), c in clusters.items() if l == level and tt == t and len(c) > 1)
            if not multi: continue
            out += [f"### {NAMES[t]}", ""]
            for n, c in multi[:limit]:
                out.append(f"- **#{n}** ({len(c)} docs)")
                out += [f"  - `{docs[d]['path']}`" + ("" if r == "original" else f" — {r}, {round(s * 100)}%") for d, r, s in c]
            out.append("")
    with open(os.path.join(APP, "scan.md"), "w") as f:
        f.write("\n".join(out))
    print("wrote scan.md and scan/manifest.csv.gz")

if __name__ == "__main__":
    main()
