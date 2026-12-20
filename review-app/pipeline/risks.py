#!/usr/bin/env python3
"""Fraud and profit/expense risk checks over the saved scan, run as a bounded loop.

Adapted from the claims-fraud pattern: cheap code checks produce leads, each tied to
source documents, for a person to confirm. Reads data/docs.db only.

  round 1   broad checks over every document -> leads
  round 2+  follow each open lead: clear it, corroborate it, or leave it for a person
  stop      when no lead is open, or after MAX_ROUNDS

Every round is saved in data/risk_runs/<run id>/. The run id is a fingerprint of the
input documents, the code and the settings.
  python3 pipeline/risks.py            # run (writes data/risks.json for the app)
  python3 pipeline/risks.py --verify   # run again and compare every round
"""
import collections, datetime as dt, hashlib, json, os, re, sqlite3, statistics, sys, zlib
from common import DATA, DB
import profit, compare_docs

MAX_ROUNDS = 4
CONFIG = {"max_rounds": MAX_ROUNDS, "outlier_multiple": 5, "outlier_min_peers": 10, "honorarium_limit": 25_000,
          "reserve_shortfall": 0.2, "cogs_gap": 0.05}

def num(s):
    s = str(s).strip().replace(",", "").replace("$", "")
    try: return float(s)
    except ValueError: return None

def day(s):
    try: return dt.date.fromisoformat(str(s).strip()[:10])
    except ValueError: return None

def money(v):
    return f"${v/1e6:,.2f}M" if abs(v) >= 1e6 else f"${v:,.0f}"

def col(head, pattern, exclude=None):
    return next((h for h in head if re.search(pattern, h, re.I) and not (exclude and re.search(exclude, h, re.I))), None)

def sheets(text):
    """[(sheet index, sheet name, header, rows)]"""
    out = []
    for k, block in enumerate(re.split(r"(?m)^## ", text)[1:]):
        name, *lines = block.rstrip("\n").split("\n")
        if len(lines) > 1:
            head = profit.cells(lines[0])
            out.append((k, name, head, [dict(zip(head, profit.cells(l))) for l in lines[1:]]))
        else:
            out.append((k, name, [], []))
    return out

def flag(check, severity, deal, title, detail, evidence, impact=0, keys=None):
    return {"keys": keys or {}, "check": check, "severity": severity, "deal": deal, "title": title, "detail": detail,
            "evidence": evidence, "impact": round(impact, 2)}

def ev(doc, sheet=None, index=None):
    return {"doc": doc["id"], "name": doc["path"].split("/")[-1], "sheet": sheet, "index": index}

# ---------- payment ledgers ----------
PARTY = (r"vendor|payee|supplier|speaker|hcp|contractor|claimant|recipient", r"\bid\b|code|type|status|invoice|date|amount|tax|system|channel|count|flag|indicator|categor|class|note|treatment")
AMOUNT = (r"amount|total paid|net paid|gross paid", r"tax|variance|open|limit|threshold|reserve|withh|discount|balance|retain|accru|budget|formula|cap\b")
PAYDATE = (r"(payment|invoice|disbursement|paid)[ _]date", r"due|schedul|period")
INVOICE = (r"invoice[ _]?(number|no\b|id|ref)", None)

def payments(head, rows):
    party, amount, date = col(head, *PARTY), col(head, *AMOUNT), col(head, *PAYDATE)
    if not (party and amount and date): return []
    out = []
    for r in rows:
        v, d, who = num(r.get(amount, "")), day(r.get(date, "")), r.get(party, "")
        if v and v > 0 and d and re.search(r"[A-Za-z]", who) and not re.search(r"total|subtotal|multiple|^n/?a$|not applicable", who, re.I):
            out.append({"party": who, "amount": v, "date": d, "row": r, "invoice": r.get(col(head, *INVOICE) or "", "")})
    return out

# columns that, when they differ between two look-alike rows, show they are different charges
DISTINCT = r"purchase order|^po\b|po[ _]number|cost[ _]code|activity code|description|service|product|event|project|work[- _]?order|milestone|entity|facility|period|employee|worker|payee id|matter|account|line|cost type|classification"

def normal_invoice(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def check_duplicates(deal, doc, k, sheet, head, rows):
    """Same payee and amount paid within a day, where nothing shows they are different charges."""
    paid = col(head, r"(payment|disbursement|paid)[ _]date", r"due|schedul|period")
    items = payments(head, rows)
    if not paid or len(items) < 2: return []
    distinct = [h for h in head if re.search(DISTINCT, h, re.I)]
    groups = collections.defaultdict(list)
    for p in items:
        d = day(p["row"].get(paid, ""))
        if d and not re.search(r"(?i)total|control|validation", p["row"].get(head[0], "")):
            groups[p["party"], round(p["amount"], 2)].append((d, p))
    out = []
    for (who, amt), ps in groups.items():
        ps.sort(key=lambda x: (x[0], x[1]["invoice"]))
        for (first, a), (second, b) in zip(ps, ps[1:]):
            if (second - first).days > 1: continue
            # a different invoice number (not just different punctuation) is a different bill
            if normal_invoice(a["invoice"]) != normal_invoice(b["invoice"]): continue
            if any(a["row"].get(h) != b["row"].get(h) for h in distinct): continue
            inv = a["invoice"]
            out.append(flag("duplicate", "high" if inv else "review", deal,
                f"Possible duplicate payment: {who}, {money(amt)}",
                f"Paid {first} and {second}; invoice " + (f"{inv} on both rows" if inv else "number missing on both rows") + ". No descriptive column tells them apart.",
                [ev(doc, sheet, k)], amt, {"party": who, "amount": amt, "invoice": inv}))
    return out

def check_outliers(deal, doc, k, sheet, head, rows):
    items = payments(head, rows)
    category = col(head, r"categor|payment type|service type|expense type", r"tax")
    if not category: return []
    groups = collections.defaultdict(list)
    for p in items: groups[p["row"].get(category, "")].append(p)
    out = []
    for cat, ps in groups.items():
        if len(ps) < CONFIG["outlier_min_peers"]: continue
        med = statistics.median(p["amount"] for p in ps)
        high = [p for p in ps if p["amount"] >= CONFIG["outlier_multiple"] * med]
        if high:
            top = max(high, key=lambda p: p["amount"])
            out.append(flag("outlier", "review", deal, f"Payments far above peers: {cat or sheet}",
                f"{len(high)} of {len(ps)} payments are at least {CONFIG['outlier_multiple']}x the median of {money(med)}. Largest: {money(top['amount'])} to {top['party']} on {top['date']}.",
                [ev(doc, sheet, k)], sum(p["amount"] - med for p in high), {"party": top["party"], "invoice": top["invoice"], "amount": top["amount"]}))
    return out

HONORARIUM_LIMIT = CONFIG["honorarium_limit"]  # far above common speaker-program honoraria

def check_honoraria(deal, doc, k, sheet, head, rows):
    cat, amount = col(head, r"payment[ _]categor"), col(head, r"payment[ _]amount")
    date = col(head, r"payment[ _]date")  # summary sheets have categories and amounts but no payment date
    if not (cat and amount and date): return []
    vals = [v for r in rows if day(r.get(date, "")) and re.search("honorari", r.get(cat, ""), re.I) and (v := num(r.get(amount, "")))]
    big = [v for v in vals if v > HONORARIUM_LIMIT]
    if not big: return []
    return [flag("speaker", "high", deal, "Very large speaker honoraria",
        f"{len(big)} of {len(vals)} honoraria exceed {money(HONORARIUM_LIMIT)}; median {money(statistics.median(vals))}, largest {money(max(vals))}. Confirm units against invoices.",
        [ev(doc, sheet, k)], sum(big))]

# ---------- conflicts between sheets ----------
def check_attendance(deal, doc, book):
    master = next((s for s in book if col(s[2], r"^event[ _]id") and col(s[2], r"total[ _]attendees")), None)
    detail = next((s for s in book if col(s[2], r"^event[ _]id") and col(s[2], r"attendee[ _](type|hcp|npi)") and s is not master), None)
    if not (master and detail): return []
    counts = collections.Counter(r.get(col(detail[2], r"^event[ _]id")) for r in detail[3])
    eid, total = col(master[2], r"^event[ _]id"), col(master[2], r"total[ _]attendees")
    bad = [(r[eid], int(num(r[total])), counts[r[eid]]) for r in master[3] if num(r.get(total, "")) is not None and counts[r.get(eid)] != num(r[total])]
    if not bad: return []
    return [flag("conflict", "high", deal, "Attendee counts disagree between two sheets",
        f"{len(bad)} of {len(master[3])} events: e.g. {bad[0][0]} shows {bad[0][1]} attendees in {master[1]} and {bad[0][2]} rows in {detail[1]}.",
        [ev(doc, master[1], master[0]), ev(doc, detail[1], detail[0])])]

# ---------- exposure vs reserve ----------
def check_reserves(deal, doc, k, sheet, head, rows):
    exposure = col(head, r"exposure.*(usd|\$|amount)", r"share|percent|%|formula|basis|source|note")
    reserve = col(head, r"(total )?(booked |recorded )?(reserve|accrual)\b.*(usd|\$|amount)|booked reserve|accrued amount", r"allocation|share|percent|%|formula|basis|source|note|opening|provision|utili|interest|offset|limit")
    if not (exposure and reserve and exposure != reserve): return []
    label = head[0]
    best = None
    pairs = [(r.get(label, ""), num(r.get(exposure, "")), num(r.get(reserve, ""))) for r in rows]
    pairs = [(n, x, y) for n, x, y in pairs if x and y is not None and x > 0]
    if not pairs: return []
    totals = [p for p in pairs if re.search("total", p[0], re.I)]
    _, x, y = max(totals or pairs, key=lambda p: p[1] - p[2])
    if x - y <= CONFIG["reserve_shortfall"] * x: return []
    unit = 1e6 if re.search(r"usd ?m|\$ ?m|million", exposure, re.I) else 1
    return [flag("reserve", "review", deal, f"Reserve below estimated exposure: {money((x-y)*unit)} short",
        f"{exposure}: {money(x*unit)} against {reserve}: {money(y*unit)}. An estimate of exposure need not all be accrued; check the accounting basis.",
        [ev(doc, sheet, k)], (x - y) * unit)]

# ---------- investigations with nothing accrued ----------
MATTER = re.compile(r"civil investigative demand|grand jury subpoena|warning letter|notice of violation|qui tam|OIG subpoena", re.I)
NO_ACCRUAL = re.compile(r"no (loss contingency|loss|accrual|reserve|liability)[^.]{0,60}(accrued|recorded|established|booked)", re.I)
ID = re.compile(r"\b(?:CID|Case|Civil Action|Matter|NOV|Subpoena)\.?\s*(?:No\.|Number|#)\s*:?\s*([A-Z0-9][A-Z0-9:/-]{5,}\d[A-Z0-9-]*)")

# ---------- forecast vs actuals ----------
def check_forecast(by_path, db_path):
    data, out = profit.build(db_path), []
    for f in data["forecasts"]:
        doc = by_path[f["path"]]
        acts = [a for a in data["actuals"] if a["deal"] == f["deal"]]
        rows, extra = [], 0
        for a in acts:
            years = f["products"].get(a["product"])
            if not years: continue
            y, v = sorted(years.items())[0]
            plan, real = v["production"] / v["revenue"], a["production"] / a["revenue"]
            if real - plan > CONFIG["cogs_gap"]:
                rows.append(f"{a['product']} {plan:.0%} forecast ({y}) vs {real:.0%} actual ({a['year']})")
                extra += v["revenue"] * (real - plan) * 1e6
        if rows:
            out.append(flag("forecast", "high", f["deal"], f"Forecast production costs are well below actual ratios ({money(extra)} a year)",
                "; ".join(rows) + ". The actuals may use a different region or cost definition; reconcile before relying on either.",
                [ev(doc, f["sheet"])] + [ev(by_path[p]) for p in sorted({a["path"] for a in acts})], extra))
    return out

HYPOTHETICAL = re.compile(r"(even when|even if|whether|\bif|where|\bwhen)\b[^.]{0,40}$", re.I)

def read_docs(db_path):
    db = sqlite3.connect(db_path)
    try:
        for i, deal, path, kind, blob in db.execute("select id, deal, path, type, text from docs order by path"):
            yield {"id": i, "path": path, "deal": deal, "type": kind, "text": zlib.decompress(blob).decode()}
    finally:
        db.close()

def fingerprint(db_path):
    db = sqlite3.connect(db_path)
    h = hashlib.sha256()
    for row in db.execute("select path, md5, texthash from docs order by path"):
        h.update("|".join(row).encode() + b"\n")
    db.close()
    code = hashlib.sha256()
    for name in ("risks.py", "profit.py", "compare_docs.py"):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as f:
            code.update(f.read())
    parts = {"inputs": h.hexdigest()[:16], "code": code.hexdigest()[:16],
             "config": hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()[:16]}
    parts["run_id"] = hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:12]
    return parts

def first_round(db_path):
    """Broad checks. Also returns every paid invoice row, for following leads later."""
    flags, by_path, matters, ledger = [], {}, {}, []
    papers = []  # the current deal's text documents, for the document-to-document checks
    def compare():
        if papers: flags.extend(compare_docs.check_deal(papers[0]["deal"], papers, flag, ev))
        papers.clear()
    for doc in read_docs(db_path):
        if papers and papers[0]["deal"] != doc["deal"]: compare()
        if doc["type"] in ("docx", "eml"): papers.append(dict(doc))
        text = doc.pop("text")
        deal = doc["deal"]
        by_path[doc["path"]] = doc
        if doc["type"] == "xlsx":
            book = sheets(text)
            for k, sheet, head, rows in book:
                for check in (check_duplicates, check_outliers, check_honoraria, check_reserves):
                    flags += check(deal, doc, k, sheet, head, rows)
                paid = col(head, r"(payment|disbursement|paid)[ _]date", r"due|schedul|period")
                if paid:
                    ref = col(head, r"(bank|payment|remittance|check|wire)[ _](ref|number|no\b|id)")
                    for p in payments(head, rows):
                        if p["invoice"] and (d := day(p["row"].get(paid, ""))):
                            ledger.append((deal, p["party"], normal_invoice(p["invoice"]), round(p["amount"], 2), str(d),
                                           p["row"].get(ref or "", ""), doc["id"], doc["path"], sheet, k))
            flags += check_attendance(deal, doc, book)
        elif MATTER.search(text):
            for m in NO_ACCRUAL.finditer(text):
                if HYPOTHETICAL.search(text[max(0, m.start() - 60):m.start()]): continue
                matter, number = MATTER.search(text)[0].lower(), ID.search(text)
                key = (deal, matter, number[1] if number else "")
                matters.setdefault(key, []).append((doc, " ".join(text[max(0, m.start() - 100):m.end() + 60].split())))
                break
    compare()
    for (deal, matter, number), hits in matters.items():
        flags.append(flag("accrual", "review", deal, f"Nothing accrued: {matter}" + (f" {number}" if number else ""),
            f"{len(hits)} document(s) mention it and state that nothing is accrued. Example: “…{hits[0][1]}…”",
            [ev(d) for d, _ in hits[:5]], keys={"matter": number}))
    flags += check_forecast(by_path, db_path)
    # the same finding repeated in copies of a workbook is one lead with several sources
    merged = {}
    for f in flags:
        # the same reserve gap is often restated with different column names in sibling workbooks
        key = (f["check"], f["deal"], f["title"], "" if f["check"] == "reserve" else f["detail"])
        if key in merged: merged[key]["evidence"] += [e for e in f["evidence"] if e not in merged[key]["evidence"]]
        else: merged[key] = f
    leads = []
    for key, f in sorted(merged.items()):
        f["id"] = hashlib.sha256("|".join(key).encode()).hexdigest()[:10]
        f["status"], f["trace"] = "open", [{"round": 1, "action": f"{f['check']} check", "result": "lead raised"}]
        leads.append(f)
    return leads, ledger

def note(lead, rnd, action, result, status=None):
    lead["trace"].append({"round": rnd, "action": action, "result": result})
    if status: lead["status"] = status

def add_sources(lead, items):
    for e in items:
        if len(lead["evidence"]) < 12 and all(e["doc"] != x["doc"] or e["index"] != x["index"] for x in lead["evidence"]):
            lead["evidence"].append(e)

def follow_payment(lead, rnd, ledger):
    """Is the same invoice paid again elsewhere, under another date or bank reference?"""
    k = lead["keys"]
    if not k.get("invoice"):
        return note(lead, rnd, "follow invoice number", "no invoice number to follow", "needs a person")
    hits = [r for r in ledger if r[0] == lead["deal"] and r[1] == k["party"] and r[2] == normal_invoice(k["invoice"])
            and r[3] == round(k["amount"], 2)]
    dates, refs = {r[4] for r in hits}, {r[5] for r in hits if r[5]}
    books = len({r[6] for r in hits})
    add_sources(lead, [{"doc": r[6], "name": r[7].split("/")[-1], "sheet": r[8], "index": r[9]} for r in hits])
    if lead["check"] == "duplicate" and (len(dates) > 1 or len(refs) > 1):
        note(lead, rnd, "follow invoice number", f"{len(dates)} payment date(s) and {len(refs)} bank reference(s) in {books} workbook(s)", "corroborated")
    elif lead["check"] == "duplicate":
        note(lead, rnd, "follow invoice number", "every record shows one date and reference: may be one payment listed twice", "needs a person")
    else:
        found = f"found in {books} workbook(s), {len(dates)} payment date(s)" if hits else "no payment record with this invoice number"
        note(lead, rnd, "follow invoice number", found, "needs a person")

def follow_documents(leads, rnd, db_path):
    """One pass over all text for the invoice and matter numbers of the leads."""
    wanted = {}
    for lead in leads:
        token = lead["keys"].get("invoice") or lead["keys"].get("matter")
        if token and len(token) >= 8 and re.search(r"\d", token):
            wanted.setdefault(token, []).append(lead)
    found = collections.defaultdict(list)
    if wanted:
        for doc in read_docs(db_path):
            if doc["type"] == "xlsx": continue
            for token, group in wanted.items():
                if doc["deal"] == group[0]["deal"] and token in doc["text"]:
                    near = [doc["text"][max(0, m.start() - 200):m.end() + 200] for m in re.finditer(re.escape(token), doc["text"])]
                    reversal = any(re.search(r"(?i)credit memo|reversed|voided|reversal of", t) for t in near)
                    found[token].append((doc["id"], doc["path"], reversal))
    for token, group in wanted.items():
        docs = found.get(token, [])
        for lead in group:
            add_sources(lead, [{"doc": i, "name": p.split("/")[-1], "sheet": None, "index": None} for i, p, _ in docs[:6]])
            reversals = sum(r for *_, r in docs)
            result = f"{token}: {len(docs)} other document(s)" + (f", {reversals} mention a reversal, void or credit memo nearby" if reversals else "")
            note(lead, rnd, "search documents for the number", result)

def follow_links(leads, rnd):
    """Connect leads in the same deal that share a payee, matter or source workbook."""
    index = collections.defaultdict(set)
    for lead in leads:
        keys = [("payee", lead["keys"].get("party")), ("matter", lead["keys"].get("matter"))]
        for key in keys + [("source", e["doc"]) for e in lead["evidence"]]:
            if key[1] not in (None, ""): index[(lead["deal"], *key)].add(lead["id"])
    by_id = {l["id"]: l for l in leads}
    linked = collections.defaultdict(set)
    for ids in index.values():
        for i in ids: linked[i] |= ids - {i}
    for lead in leads:
        lead["linked"] = sorted(linked[lead["id"]])[:20]
        other = sorted({by_id[i]["check"] for i in linked[lead["id"]]} - {lead["check"]})
        if other:
            note(lead, rnd, "link related leads", f"shares a payee, matter or source with: {', '.join(other)}")

def run(db_path=DB):
    """-> (leads, [snapshot of every round])"""
    leads, ledger = first_round(db_path)
    snap = lambda: json.loads(json.dumps(leads))
    rounds = [snap()]
    for rnd in range(2, MAX_ROUNDS + 1):
        if not any(l["status"] == "open" for l in leads): break
        if rnd == 2:  # follow invoice and matter numbers
            for lead in leads:
                if lead["check"] in ("duplicate", "outlier"): follow_payment(lead, rnd, ledger)
            follow_documents(leads, rnd, db_path)
        else:  # link what is known, then hand the rest to a person
            follow_links(leads, rnd)
            for lead in leads:
                if lead["status"] == "open": note(lead, rnd, "nothing further to follow", "left for review", "needs a person")
        rounds.append(snap())
    order = {"corroborated": 0, "needs a person": 1, "cleared": 2, "open": 3}
    leads.sort(key=lambda f: (f["severity"] != "high", order[f["status"]], -f["impact"], f["id"]))
    return leads, rounds

def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False)

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()

def main(db_path=DB, data_dir=DATA):
    info = fingerprint(db_path)
    leads, rounds = run(db_path)
    folder = os.path.join(data_dir, "risk_runs", info["run_id"])
    os.makedirs(folder, exist_ok=True)
    listing = []
    for n, state in enumerate(rounds, 1):
        body = dump(state)
        with open(os.path.join(folder, f"round-{n}.json"), "w") as f: f.write(body)
        listing.append({"round": n, "sha256": digest(body), "leads": len(state), "open_after": sum(l["status"] == "open" for l in state)})
    manifest = dict(info, settings=CONFIG, rounds=listing)
    with open(os.path.join(folder, "manifest.json"), "w") as f: f.write(dump(manifest))
    with open(os.path.join(data_dir, "risks.json"), "w") as f: f.write(dump({"run": manifest, "leads": leads}))
    return manifest, leads

def verify(db_path=DB, data_dir=DATA):
    """Re-run and compare with the saved rounds of the same run id."""
    info = fingerprint(db_path)
    path = os.path.join(data_dir, "risk_runs", info["run_id"], "manifest.json")
    if not os.path.exists(path):
        return False, f"no saved run {info['run_id']}: the documents, code or settings have changed"
    with open(path) as f: saved = [r["sha256"] for r in json.load(f)["rounds"]]
    now = [digest(dump(state)) for state in run(db_path)[1]]
    bad = [n for n, (a, b) in enumerate(zip(saved, now), 1) if a != b]
    ok = not bad and len(saved) == len(now)
    return ok, f"run {info['run_id']}: " + (f"all {len(now)} rounds identical" if ok else f"rounds differ: {bad or 'count'}")

if __name__ == "__main__":
    if "--verify" in sys.argv:
        ok, message = verify()
        print(message); sys.exit(0 if ok else 1)
    manifest, leads = main()
    print(f"run {manifest['run_id']}: {len(leads)} leads; still open after each round: {[r['open_after'] for r in manifest['rounds']]}")
    for k, n in sorted(collections.Counter((l["check"], l["status"]) for l in leads).items()): print("  ", *k, n)
