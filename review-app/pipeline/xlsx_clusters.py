#!/usr/bin/env python3
"""Group the workbooks by company and year. No model calls.

  python3 pipeline/xlsx_clusters.py              # writes data/xlsx_clusters.json and prints the biggest groups

Company: the company a workbook is most about. Every company name in its text is counted, and each count is weighted by how
rare the name is among the deal's workbooks (tf-idf), so the target's own name, which is in almost every workbook, does not
win everywhere; a name that also appears in the file name counts 1.5 times. A workbook with no company name in its text
gets one from its file name ("sentinel-cloud-india-private-limited-..."). Names are merged on their first two words, and
where three or more such names in a deal share a first word (Cottonwood Retail Operations, Cottonwood Companies, ...) they
are one company group, named by that word.
Year: the last year from 2015 to 2025 in the file name ("q2-2023", "fy2022"); else the most common such year in the
workbook's dates ("2023-07-31", "FY2022", "March 2023"); else unknown. Other years are dates of expiry, founding or
forecasts, not the year the workbook is about.
A group is one deal, one company (or company group), one year.
"""
import collections, json, math, os, re, sqlite3, sys, time, zlib
from common import DB, DATA
import compare_docs as cd

OUT = os.path.join(DATA, "xlsx_clusters.json")
YEARS = range(2015, 2026)
YEAR_NAME = re.compile(r"(?<!\d)(20[0-3]\d|19\d\d)(?!\d)")
YEAR_TEXT = re.compile(r"(?<![\d.,$])((?:19|20)\d\d)(?![\d,]|\.\d)")
SUFFIX = r"(?:Inc\.?|LLC|Ltd\.?|Limited|Corporation|Corp\.?|GmbH|S\.A\.|K\.K\.|DAC|LP|AG|AB|B\.V\.|Pte\.? Ltd\.?|Private Limited|Pvt\.? Ltd\.?|PLC)"
COMPANY = re.compile(r"\b[A-Z][\w&'’-]*(?: (?:&|[A-Z][\w&'’-]*)){0,4},? " + SUFFIX + r"(?![\w])")
LEAD = re.compile(r"^(?:(?:The|Tenant|Landlord|Plaintiff|Defendant|Licensee|Licensor|Seller|Buyer|After|Before|Between|Lease|Agreement|Amendment|WHEREAS|Dear|Any|And|Of|For|To|In|On|By)\s+)+")
REJECT = re.compile(r"^(German|Swiss|English|Irish|Delaware|Japanese|French|Canadian|British|American|Public|Holding|Parent|Surviving|Acquiring|Target|Operating|Group|Employer|Employee|Subject|Plan|Grant|Other|Directors|Participant|Meeting|Certification|Confidentiality)\b|^[A-Z][A-Z\s]{8,}")
SUFFIX_END = re.compile(r",? " + SUFFIX + r"$")
GENERIC = set("a an the any each such said this that foreign general common parent domestic delaware public private holding operating surviving acquiring target subject other corporation company partnership entity limited".split())

def names_in(text):
    """Company names in a text: capitalised words ending in a legal suffix (Inc, LLC, Ltd, Private Limited, Pte Ltd, ...)."""
    out = []
    for raw in COMPANY.findall(text):
        name = LEAD.sub("", raw).strip()
        words = re.sub(r"[^\w\s&'-]", " ", SUFFIX_END.sub("", name)).lower().split()
        if name and cd.core(name) and not REJECT.search(name) and words and not set(words) <= GENERIC: out.append(name)
    return out

def name_from_file(fname):
    """A company named at the start of a file name: 'sentinel-cloud-india-private-limited-mca-extract' -> Sentinel Cloud India Private Limited."""
    words = re.sub(r"[^a-z0-9&]+", " ", fname.lower().rsplit(".", 1)[0]).split()
    for n in range(1, min(len(words), 7) + 1):
        if re.fullmatch(SUFFIX.lower().replace("\\.", "").replace("?", "?"), " ".join(words[n - 1:n + 1])) or re.fullmatch(r"(?:inc|llc|ltd|limited|corp|corporation|gmbh|plc|pte ltd|private limited|pvt ltd|lp|ag)", " ".join(words[n - 1:n + 1])) or (n < len(words) and words[n] in ("inc", "llc", "ltd", "limited", "corp", "gmbh", "plc", "lp", "ag")):
            stem = " ".join(w.capitalize() for w in words[:n])
            tail = words[n:n + 2]
            suffix = " ".join(tail[:2]) if tail[:2] in (["pte", "ltd"], ["private", "limited"], ["pvt", "ltd"]) else (tail[0] if tail else "")
            return f"{stem} {suffix}".strip().title() if suffix else stem
    return None

def year_of(name, text):
    ys = [int(y) for y in YEAR_NAME.findall(name) if int(y) in YEARS]
    if ys: return max(ys), "file name"
    c = collections.Counter(int(y) for y in YEAR_TEXT.findall(text) if int(y) in YEARS)
    if c: return c.most_common(1)[0][0], "dates in the workbook"
    return None, ""

def families(keys, labels, min_names=3):
    """Names in one deal that share a first word and number at least min_names are one company group, named by that word."""
    by_first = collections.defaultdict(set)
    for k in keys: by_first[k.split()[0]].add(k)
    return {k: (first if len(ks) >= min_names else None) for first, ks in by_first.items() for k in ks}

def group_books(books, merge=True, deal=None):
    """Groups of (deal, company, year). With merge, names that share a first word (see families) are one company group;
    without it every company name is its own group."""
    groups = collections.defaultdict(list)
    for b in books:
        if deal and b["deal"] != deal: continue
        key = b["company"] if merge else b["key"]
        groups[(b["deal"], key, b["year"])].append(b)
    out = []
    for (d, key, year), g in groups.items():
        members = collections.Counter(b["label"] for b in g if b["label"])
        out.append(dict(deal=d, company=key, company_label=(g[0]["company_label"] if merge else g[0]["label"]), year=year, workbooks=len(g), members=[m for m, _ in members.most_common(6)],
                        docs=[b["doc"] for b in g], from_file_name=sum(b["company_source"] == "file name" for b in g)))
    out.sort(key=lambda g: (-g["workbooks"], g["deal"], str(g["company_label"])))
    return out

def build():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = db.execute("select id, deal, path, text from docs where type='xlsx' order by deal, path").fetchall()
    per, df, sizes = {}, collections.defaultdict(collections.Counter), collections.Counter()
    t0 = time.time()
    for i, deal, path, blob in rows:
        text = cd.plain(zlib.decompress(blob).decode("utf-8", "replace")) if blob else ""
        c, label = collections.Counter(), collections.defaultdict(collections.Counter)
        for n in names_in(text):
            k = cd.core(n); c[k] += 1; label[k][n] += 1
        per[i] = (deal, path.split("/")[-1], text, c, label)
        sizes[deal] += 1
        for k in c: df[deal][k] += 1
    print(f"read {len(rows)} workbooks in {time.time() - t0:.0f}s", flush=True)
    books, names_per_deal = [], collections.defaultdict(dict)
    for i, (deal, fname, text, c, label) in per.items():
        stem = re.sub(r"[^a-z0-9]+", " ", fname.lower())
        best, score, source = None, 0.0, "names in the workbook"
        for k, n in c.items():
            s = n * math.log(1 + sizes[deal] / df[deal][k])
            if k.split()[0] in stem.split(): s *= 1.5
            if s > score: best, score = k, s
        shown = label[best].most_common(1)[0][0] if best else None
        if best is None and (n := name_from_file(fname)):
            best, shown, source = cd.core(n), n, "file name"
        if best: names_per_deal[deal].setdefault(best, shown)
        year, ysrc = year_of(fname, text)
        books.append(dict(doc=i, deal=deal, name=fname, key=best, label=shown, company_source=source if best else "", year=year, year_source=ysrc))
    fam = {deal: families(list(ks), ks) for deal, ks in names_per_deal.items()}
    for b in books:
        f = fam.get(b["deal"], {}).get(b["key"]) if b["key"] else None
        b["family"] = f
        b["company"] = f"{f}|group" if f else b["key"]
        b["company_label"] = f"{f.title()} (group)" if f else b["label"]
    clusters = group_books(books, merge=True)
    data = dict(built=time.strftime("%Y-%m-%d %H:%M"), workbooks=len(books), clusters=clusters, books=books)
    json.dump(data, open(OUT, "w"))
    return data

if __name__ == "__main__":
    d = build()
    cl, bk = d["clusters"], d["books"]
    print(f"{d['workbooks']} workbooks -> {len(cl)} groups (company, year)")
    print("no company:", sum(b["company"] is None for b in bk), " company from file name:", sum(b["company_source"] == "file name" for b in bk), " no year:", sum(b["year"] is None for b in bk), " year from file name:", sum(b["year_source"] == "file name" for b in bk))
    for g in cl[:20]: print(f"{g['workbooks']:4}  {g['deal'][:24]:24} {str(g['company_label'])[:38]:38} {g['year']}")
