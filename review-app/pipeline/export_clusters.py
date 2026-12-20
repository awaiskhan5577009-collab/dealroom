#!/usr/bin/env python3
"""Write the Excel groups as JSON files an agent can read: one folder per deal, one JSON file per group (company, year).

  python3 pipeline/export_clusters.py                 # writes /Users/dc/dealroom/cluster/
  python3 pipeline/export_clusters.py --out DIR [--no-merge]

  cluster/README.md                         how to read the folder (for an agent)
  cluster/index.json                        every deal and every group, with the file to open
  cluster/<deal>.json                       the whole deal in one file: a summary, the involved companies (with duplicate counts and the paths of other deals that name them), every group with its workbooks
  cluster/company_index.json                a hashmap of every company name -> the deals it is in, counts, and paths
  cluster/<deal>/index.json                 the groups of one deal
  cluster/<deal>/<company>-<year>.json      one group: its workbooks, their sheets, headers and links

Needs data/xlsx_clusters.json (pipeline/xlsx_clusters.py) and data/sheets.db (pipeline/sheets.py). No model calls.
"""
import argparse, collections, json, os, re, shutil, sqlite3, sys
from common import APP, DB, DATA, SOURCE
import xlsx_clusters, sheets

DEFAULT_OUT = os.path.join(os.path.dirname(APP), "cluster")
HEADERS_SHOWN = 15          # column headers kept per sheet; fewer in big groups so a file stays readable
BIG_GROUP = 40

def slug(text, limit=60):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "no-company").lower()).strip("-")
    return (s or "no-company")[:limit].strip("-")

def file_names(groups):
    """A unique file name per group within a deal: <company>-<year>.json."""
    seen, names = collections.Counter(), []
    for g in groups:
        base = f"{slug(g['company_label'])}-{g['year'] or 'unknown-year'}"
        seen[base] += 1
        names.append(base + (f"-{seen[base]}" if seen[base] > 1 else "") + ".json")
    return names

def workbook_entry(doc, name, path, sheet_rows, edge_rows, headers_shown=HEADERS_SHOWN):
    names = {idx: n for idx, n, *_ in sheet_rows}
    return {
        "doc_id": doc, "file_name": name,
        "path": os.path.join(SOURCE, path),
        "sheet_count": len(sheet_rows), "formulas": sum(r[5] for r in sheet_rows), "formulas_that_differ": sum(r[6] for r in sheet_rows),
        "sheets": [{"index": idx, "name": n, "rows": rows, "columns": cols, "column_headers": [h for h in (headers or "").split(" | ") if h][:headers_shown], "formulas": nf, "formulas_that_differ": nd}
                   for idx, n, rows, cols, headers, nf, nd in sheet_rows],
        "sheet_links": [{"from_sheet": names.get(a), "to_sheet": names.get(b), "via": kind, "references": n} for a, b, kind, n in edge_rows if a in names and b in names],
    }

ABOUT = ("One group of Excel workbooks from one deal's data room: the workbooks about one company (or company group) and one year. "
         "Open a workbook from `path` (an absolute .xlsx path). `sheets` lists each sheet with its row count and column headers, so you can pick the "
         "sheet to read before opening the file. `sheet_links` says which sheet refers to which (by a formula or a Related Tab column); links "
         "stay inside one workbook. Companies and years are heuristics, not facts: check the workbook.")

def write_group(path, head, workbooks):
    """A valid JSON file whose header fields are indented and whose workbooks are one compact line each, so an agent can read
    the summary at the top and then any range of lines."""
    lines = ["{"] + [f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in head.items()] + [' "workbooks": [']
    lines += ["  " + json.dumps(w, ensure_ascii=False, separators=(",", ":")) + ("," if i < len(workbooks) - 1 else "") for i, w in enumerate(workbooks)]
    lines += [" ]", "}"]
    with open(path, "w") as f: f.write("\n".join(lines) + "\n")

def write_deal_file(path, head, groups, sections=None):
    """One file per deal: an indented header, then each section (involved companies, groups) as an array with ONE compact line of JSON per item."""
    lines = ["{"] + [f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in head.items()]
    arrays = list((sections or {}).items()) + [("groups", groups)]
    for n, (key, items) in enumerate(arrays):
        lines.append(f' {json.dumps(key)}: [')
        lines += ["  " + json.dumps(g, ensure_ascii=False, separators=(",", ":")) + ("," if i < len(items) - 1 else "") for i, g in enumerate(items)]
        lines.append(" ]" + ("," if n < len(arrays) - 1 else ""))
    lines.append("}")
    with open(path, "w") as f: f.write("\n".join(lines) + "\n")

def write_hashmap(path, head, table):
    """The company hashmap as a JSON object: key -> entry, one entry per line."""
    lines = ["{"] + [f" {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}," for k, v in head.items()] + [' "companies": {']
    items = list(table.items())
    lines += ["  " + json.dumps(k, ensure_ascii=False) + ":" + json.dumps(v, ensure_ascii=False, separators=(",", ":")) + ("," if i < len(items) - 1 else "") for i, (k, v) in enumerate(items)]
    lines += [" }", "}"]
    with open(path, "w") as f: f.write("\n".join(lines) + "\n")

def name_key(label):
    """The hashmap key of a company name: lower case, legal suffix and trailing punctuation removed ('Meridian Studios LLC' -> 'meridian studios')."""
    return xlsx_clusters.SUFFIX_END.sub("", label).lower().strip(" ,.") if label else None

def kg_roles(deal):
    """Company role (deal_party or counterparty) per name key in the deal's knowledge graph, if it has been built."""
    path = os.path.join(DATA, "kg", deal + ".json")
    if not os.path.exists(path): return {}
    with open(path) as f: g = json.load(f)
    return {n["id"].split(":", 1)[1]: n.get("role") for n in g["nodes"] if n["type"] == "Company"}

def company_index(books, files, out, roles):
    """The hashmap: name key -> every deal the company is named in, with workbook, group and year counts and the paths to that deal's file and
    group files. files[(deal, doc)] is the group file a workbook is in. Also returns, per deal, the involved-company lists."""
    per = collections.defaultdict(lambda: collections.defaultdict(lambda: {"labels": collections.Counter(), "docs": set(), "years": collections.Counter(), "files": set()}))
    for b in books:
        k = name_key(b.get("label"))
        if not k: continue
        e = per[k][b["deal"]]
        e["labels"][b["label"]] += 1; e["docs"].add(b["doc"]); e["files"].add(files[(b["deal"], b["doc"])])
        if b["year"]: e["years"][b["year"]] += 1
    deal_path = lambda d: os.path.join(out, d + ".json")
    group_path = lambda d, f: os.path.join(out, d, f)
    table, involved = {}, collections.defaultdict(list)
    for k, by_deal in per.items():
        labels = collections.Counter()
        for e in by_deal.values(): labels.update(e["labels"])
        deals = {d: {"workbooks": len(e["docs"]), "groups": len(e["files"]), "years": sorted(e["years"]), "deal_file": deal_path(d),
                     "group_files": [group_path(d, f) for f in sorted(e["files"])], "role_in_knowledge_graph": roles.get(d, {}).get(k)}
                 for d, e in sorted(by_deal.items(), key=lambda kv: -len(kv[1]["docs"]))}
        table[k] = {"name": labels.most_common(1)[0][0], "name_variants": [n for n, _ in labels.most_common()], "total_workbooks": sum(v["workbooks"] for v in deals.values()),
                    "deal_count": len(deals), "duplicates_in_other_deals": len(deals) - 1, "deals": deals}
        for d, v in deals.items():
            others = [{"deal": o, "path": ov["deal_file"], "workbooks": ov["workbooks"], "groups": ov["groups"]} for o, ov in deals.items() if o != d]
            involved[d].append({"name": table[k]["name"], "name_key": k, "workbook_count": v["workbooks"], "group_count": v["groups"], "years": v["years"],
                                "role_in_knowledge_graph": v["role_in_knowledge_graph"], "group_files": v["group_files"],
                                "duplicates": {"groups_in_this_deal": v["groups"], "duplicate_groups_in_this_deal": v["groups"] - 1,
                                               "also_in_other_deals": len(others), "other_deals": others}})
    for d in involved: involved[d].sort(key=lambda c: (-c["workbook_count"], c["name"]))
    return dict(sorted(table.items(), key=lambda kv: (-kv[1]["deal_count"], -kv[1]["total_workbooks"], kv[0]))), involved

def deal_summary(deal, books, involved, totals):
    """Counts and a plain sentence about one deal."""
    mine = [b for b in books if b["deal"] == deal]
    years = collections.Counter(b["year"] for b in mine if b["year"])
    parties = [c for c in involved if c["role_in_knowledge_graph"] == "deal_party"][:8]
    shared = [c for c in involved if c["duplicates"]["also_in_other_deals"]]
    top = involved[:10]
    main = top[0]["name"] if top else None
    span = f"{min(years)}-{max(years)}" if years else "no years"
    busiest = " and ".join(str(y) for y, _ in years.most_common(2))
    text = (f"{deal}: {len(mine):,} Excel workbooks in {totals['groups']} company-year groups, {totals['sheets']:,} sheets and {totals['formulas']:,} formulas (written as text). "
            f"{len(involved):,} distinct company names were found in the folder names"
            + (f"; the one named most is {main} ({top[0]['workbook_count']} workbooks). " if top else ". ")
            + f"Workbooks run {span}, mostly {busiest}. "
            + (f"{len(parties)} of the companies are deal parties in the knowledge graph (e.g. {', '.join(c['name'] for c in parties[:3])}). " if parties else "")
            + (f"{len(shared)} company name{'s' if len(shared) != 1 else ''} also appear in other deals ({', '.join(c['name'] for c in shared[:3])}). " if shared else "No company name appears in another deal. ")
            + f"{sum(1 for b in mine if not b.get('label'))} workbooks have no company name.")
    return {"workbooks": len(mine), "groups": totals["groups"], "sheets": totals["sheets"], "rows": totals["rows"], "formulas": totals["formulas"],
            "distinct_companies": len(involved), "workbooks_without_company": sum(1 for b in mine if not b.get("label")),
            "workbooks_by_year": {str(y): n for y, n in sorted(years.items())}, "main_company": main,
            "top_companies": [{"name": c["name"], "workbooks": c["workbook_count"], "groups": c["group_count"]} for c in top],
            "deal_parties_in_knowledge_graph": [{"name": c["name"], "workbooks": c["workbook_count"]} for c in parties],
            "companies_also_in_other_deals": len(shared), "summary_text": text}

def summary(wbs):
    names = collections.Counter(sh["name"] for w in wbs for sh in w["sheets"])
    return {"workbooks": len(wbs), "sheets": sum(w["sheet_count"] for w in wbs), "rows": sum(sh["rows"] for w in wbs for sh in w["sheets"]),
            "formulas": sum(w["formulas"] for w in wbs), "formulas_that_differ": sum(w["formulas_that_differ"] for w in wbs),
            "workbooks_with_linked_sheets": sum(1 for w in wbs if w["sheet_links"]), "most_common_sheet_names": [[n, c] for n, c in names.most_common(15)]}

def export(out=DEFAULT_OUT, merge=True):
    clusters_path = os.path.join(DATA, "xlsx_clusters.json")
    if not os.path.exists(clusters_path): sys.exit("No groups yet. Run: python3 pipeline/xlsx_clusters.py")
    if not os.path.exists(sheets.SHEETS_DB): sys.exit("No spreadsheet index. Run: python3 pipeline/sheets.py")
    books = json.load(open(clusters_path))["books"]
    docs = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    info = {i: (p, n) for i, p, n in docs.execute("select id, path, name from docs where type='xlsx'")}
    sdb = sqlite3.connect(f"file:{sheets.SHEETS_DB}?mode=ro", uri=True)
    sheet_rows, edge_rows = collections.defaultdict(list), collections.defaultdict(list)
    for doc, idx, name, rows, cols, headers, nf, nd in sdb.execute("select doc, idx, name, rows, cols, headers, formulas, differs from sheet order by doc, idx"):
        sheet_rows[doc].append((idx, name, rows, cols, headers, nf, nd))
    for doc, a, b, kind, n in sdb.execute("select doc, src, dst, kind, n from edge"): edge_rows[doc].append((a, b, kind, n))
    if os.path.isdir(out):
        for entry in os.listdir(out):          # replace what an earlier export wrote, nothing else
            p = os.path.join(out, entry)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, "index.json")): shutil.rmtree(p)
    os.makedirs(out, exist_ok=True)
    top = {"about": "Excel workbooks of the data room, grouped by deal, company and year. Open <deal>/index.json for the groups of one deal.", "grouping": "company names sharing a first word are one group" if merge else "every company name is its own group",
           "deals": []}
    by_deal = collections.defaultdict(list)
    for g in xlsx_clusters.group_books(books, merge): by_deal[g["deal"]].append(g)
    order = sorted(by_deal, key=lambda d: -sum(g["workbooks"] for g in by_deal[d]))
    names = {d: file_names(by_deal[d]) for d in by_deal}
    files = {(d, i): fname for d in by_deal for g, fname in zip(by_deal[d], names[d]) for i in g["docs"]}      # the group file of every workbook
    table, involved = company_index(books, files, out, {d: kg_roles(d) for d in by_deal})
    for deal in order:
        groups = by_deal[deal]
        folder = os.path.join(out, deal); os.makedirs(folder, exist_ok=True)
        entries, deal_groups, totals = [], [], {"groups": len(groups), "sheets": 0, "rows": 0, "formulas": 0}
        for g, fname in zip(groups, names[deal]):
            shown = HEADERS_SHOWN if g["workbooks"] <= BIG_GROUP else 8
            wbs = [workbook_entry(i, info[i][1], info[i][0], sheet_rows.get(i, []), edge_rows.get(i, []), shown) for i in g["docs"] if i in info]
            head = {"about": ABOUT, "deal": deal, "company": g["company_label"], "company_names_in_group": g["members"], "year": g["year"],
                    "workbook_count": len(wbs), "summary": summary(wbs),
                    "reading_this_file": "The header above is indented; below it each workbook is ONE line of JSON. In a large group read the summary, then use grep/jq/python "
                                         "to pick workbooks by file_name or sheet name instead of loading every line."}
            write_group(os.path.join(folder, fname), head, wbs)
            totals["sheets"] += head["summary"]["sheets"]; totals["rows"] += head["summary"]["rows"]; totals["formulas"] += head["summary"]["formulas"]
            deal_groups.append({"company": g["company_label"], "company_names_in_group": g["members"], "year": g["year"], "workbook_count": len(wbs), "detail_file": f"{deal}/{fname}",
                                "workbooks": [{"doc_id": w["doc_id"], "file_name": w["file_name"], "path": w["path"], "sheet_names": [sh["name"] for sh in w["sheets"]]} for w in wbs]})
            entries.append({"file": fname, "company": g["company_label"], "company_names_in_group": g["members"], "year": g["year"], "workbook_count": len(wbs)})
        summ = deal_summary(deal, books, involved[deal], totals)
        write_deal_file(os.path.join(out, deal + ".json"), {
            "about": (f"The whole {deal} deal in one file: a summary, the involved companies, and every Excel group (one company or company group in one year), largest first, with its "
                      "workbooks' file names, absolute paths and sheet names. `detail_file` is the group's own file with row counts, column headers and sheet links."),
            "deal": deal, "workbook_count": sum(e["workbook_count"] for e in entries), "group_count": len(entries),
            "summary": summ,
            "involved_companies_note": ("A first pass: the company names found in this deal's folder names, one per line in `involved_companies`, largest first. A company is listed "
                                        "if it was the company a workbook is most about, so a company named only in passing is missing, and a few names are not companies "
                                        "(a state or a regulator). `duplicates` gives how many groups (years) the name is in within this deal and which other deals' files it is also in "
                                        "(path and workbook count); the same list for every company is in company_index.json beside this file. `role_in_knowledge_graph` is deal_party or counterparty where the deal's knowledge graph has the same name."),
            "reading_this_file": "The header is indented; below it each company and each group is ONE line of JSON. Read the lines you need by range, or search with grep/jq/python.",
            "grouping": "company names sharing a first word are one group" if merge else "every company name is its own group"}, deal_groups, {"involved_companies": involved[deal]})
        with open(os.path.join(folder, "index.json"), "w") as f:
            json.dump({"about": f"The Excel groups of the {deal} deal, largest first. Each file lists the workbooks of one company (or company group) in one year.", "deal": deal,
                       "workbook_count": sum(e["workbook_count"] for e in entries), "group_count": len(entries), "groups": entries}, f, indent=1, ensure_ascii=False)
        top["deals"].append({"deal": deal, "deal_file": f"{deal}.json", "folder": deal, "index": f"{deal}/index.json", "workbook_count": sum(e["workbook_count"] for e in entries), "group_count": len(entries),
                             "largest_groups": [{"file": f"{deal}/{e['file']}", "company": e["company"], "year": e["year"], "workbook_count": e["workbook_count"]} for e in entries[:5]]})
    write_hashmap(os.path.join(out, "company_index.json"), {
        "about": ("A hashmap of every company name found in the folder names. Key: the name in lower case without its legal suffix. Value: the name and its variants, total workbooks, "
                  "how many deals it is in, `duplicates_in_other_deals` (deals minus one), and for each deal the workbook and group counts, years, the path of that deal's file and of the group files. "
                  "Look a company up with jq '.companies[\"meridian studios\"]'. A name found in more than one deal is first in the map. The matching is by exact name, so "
                  "'Kestrel Petroleum Corporation' in two deals is one company, and a different spelling is not."),
        "key_rule": "lower case, legal suffix and trailing punctuation removed", "company_count": len(table),
        "companies_in_more_than_one_deal": sum(1 for v in table.values() if v["deal_count"] > 1)}, table)
    with open(os.path.join(out, "index.json"), "w") as f: json.dump(top, f, indent=1, ensure_ascii=False)
    with open(os.path.join(out, "README.md"), "w") as f: f.write(README)
    return top

README = """# Excel groups, for an agent

The data room's Excel workbooks (8,795) grouped by deal, company and year.

    index.json                     every deal, its file, its folder and its largest groups
    <deal>.json                    the whole deal in one file: `summary`, `involved_companies` (one line each, with `duplicates`), then every group with its workbooks' names, paths and sheet names
    company_index.json             a hashmap: company name (lower case, no legal suffix) -> the deals it is in, workbook and group counts, years, and the paths of that deal's file and group files
    <deal>/index.json              the groups of one deal (company, year, number of workbooks, file name)
    <deal>/<company>-<year>.json   one group: the workbooks in it

How to use it:
1. Read `index.json`, pick a deal. `<deal>.json` has all of its groups (one line each) with their workbooks; `<deal>/index.json` lists the groups, and each group's own file in `<deal>/` adds row counts, column headers and sheet links.
2. Open the group's JSON for detail. Each workbook has `path` (the .xlsx file), its `sheets` (name, rows, columns, column headers) and `sheet_links`
   (which sheet refers to which, by a formula or a Related Tab column; always inside the same workbook).
3. Choose the sheet from its name and headers, then open the .xlsx at `path` and read that sheet.

Duplicates: `duplicates.groups_in_this_deal` is how many groups (years) a company name is in within this deal; `duplicates.other_deals` lists the other deals that name it, with the path of each deal file. Look a company up in `company_index.json` with `jq '.companies["meridian studios"]'`. Names match exactly (after removing the legal suffix), so a different spelling is a different company, and a few names are not companies (a state, a regulator).

Cautions: the company is the one a workbook is most about, chosen by counting company names (weighted by rarity in the deal) or from the file
name; the year is the last 2015-2025 year in the file name, else the most common one in its dates. Both are heuristics. A group named
"Kestrel (group)" holds several companies that share a first word; `company_names_in_group` lists them. The review-data-room deal has only 2 workbooks.
Formulas are text inside cells (they are not live), and `formulas_that_differ` marks sheets whose written formula does not reproduce the number beside it,
often because the sheet holds only a sample of the rows. Regenerate with `python3 pipeline/export_clusters.py` in the review-app folder.
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=DEFAULT_OUT); ap.add_argument("--no-merge", action="store_true")
    a = ap.parse_args()
    top = export(a.out, merge=not a.no_merge)
    n = sum(d["group_count"] for d in top["deals"])
    print(f"wrote {n} group files for {len(top['deals'])} deals to {a.out}")
