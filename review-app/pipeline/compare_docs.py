"""Checks that compare one document with another, deal by deal.

  consent   a contract requires consent on a change of control; the disclosure schedule never names the other side
  expired   a licence or permit expired before signing and no document shows a later date
  omitted   a case or investigation number in the files is missing from the disclosure schedule
  gap       a document records that a consent, filing, renewal or signature is missing

Designed using only the development deals listed in scoring/split.json.
  python3 pipeline/compare_docs.py --deal <name> ...   # print leads for chosen deals
"""
import collections, datetime as dt, re, sqlite3, sys, zlib
from common import DB

LIMITS = {"consent": 10, "expired": 8, "omitted": 8, "gap": 12}
MONTHS = "January February March April May June July August September October November December".split()
DATE = r"(?:(?:%s) \d{1,2}, 20\d\d|20\d\d-\d\d-\d\d)" % "|".join(MONTHS)
ENTITY = r"[A-Z][\w&'’.-]*(?:,? (?:[A-Z&][\w&'’.-]*|of|and|de)){0,7}?,? (?:Inc\.|LLC|L\.L\.C\.|Ltd\.|Limited|Corporation|Corp\.|LP|L\.P\.|GmbH|B\.V\.|S\.A\.|AG|K\.K\.|PLC|Pte\. Ltd\.|Company|Trust|Bank|N\.A\.)(?![\w])"

def parse_date(s):
    try:
        if s[:2] == "20": return dt.date.fromisoformat(s)
        month, d, year = re.match(r"(\w+) (\d+), (\d+)", s).groups()
        return dt.date(int(year), MONTHS.index(month) + 1, int(d))
    except (ValueError, AttributeError):
        return None

def plain(s):
    return re.sub(r"[*_#`]", "", s)

def sentences(text):
    for line in text.split("\n"):
        for s in re.split(r"(?<=[.;])\s+(?=[A-Z(])", line):
            if 40 <= len(s) <= 600: yield plain(s).strip()

def entities(text):
    """Company names, without the heading words that sometimes run into them."""
    return [re.sub(r"^.*\b(?:Schedules?|Agreement|Amendment|Lease|Plan)\b.*?\b(?:of|between|among|by|with|to)\b\s+", "", m).strip()
            for m in re.findall(ENTITY, text)]

def core(name):
    """Distinctive part of a company name, for matching mentions."""
    name = re.sub(r",? (Inc\.|LLC|L\.L\.C\.|Ltd\.|Limited|Corporation|Corp\.|LP|L\.P\.|GmbH|B\.V\.|S\.A\.|AG|K\.K\.|PLC|Pte\. Ltd\.|Company|N\.A\.)$", "", name)
    return " ".join(name.split()[:2]).lower().rstrip(",.")

def as_of_date(docs):
    """When the data room was assembled: the 98th percentile of the first date in each document."""
    found = sorted(x for d in docs if (m := re.search(DATE, d["text"][:600])) and (x := parse_date(m[0])))
    return found[int(.98 * (len(found) - 1))] if found else dt.date(2024, 12, 31)

def transaction_papers(docs):
    """The deal's own disclosure schedule and merger agreement, not ones for earlier acquisitions."""
    return [d for d in docs if d["type"] == "docx" and re.search(r"disclosure-schedules?\b|agreement-and-plan-of-merger|merger-agreement", d["name"])
            and re.search(r"(?i)transaction", d["path"].split("/documents/")[-1].rsplit("/", 1)[0])
            and not re.search(r"(?i)prior|memo|summary|amendment|letter|notice", d["path"].split("/documents/")[-1])]

HEADING = re.compile(r"^(?:Schedule|Section)\s+\d+\.\d+")

def consent_sections(text):
    """The parts of the schedules that list required consents; the whole text if none can be found."""
    keep, inside = [], False
    for line in text.split("\n"):
        if HEADING.match(line.strip()) and len(line) < 200:
            inside = bool(re.search(r"(?i)consent|no conflict|change of control", line))
        if inside: keep.append(line)
    found = "\n".join(keep)
    return found if len(found) > 1500 else text

def lead(flag, ev, check, deal, title, detail, docs, rank, keys=None):
    out = flag(check, "review", deal, title, detail, [ev(d) for d in docs[:5]], 0, keys)
    out["rank"] = rank
    return out

# ---------- consent ----------
CONSENT = re.compile(r"(?i)(?=.*(change (of|in) control|by merger|merger or|operation of law))(?=.*(prior written consent|written consent of|requires? [\w ]{0,30}consent|without [\w' ]{0,40}consent))")
CONTRACT = re.compile(r"agreement|lease|license|licence|contract|addendum|amendment|msa|sow")
NOT_CONTRACT = re.compile(r"merger|support-and-voting|escrow|purchase-agreement-for|disclosure|memo|summary|schedule|tracker|log|register|policy|form|template|checklist|report|minutes|certificate-of|employment|indemnification|offer|retention|award|option|rsu")

def check_consent(deal, docs, schedule_text, target, flag, ev):
    found = {}
    for d in docs:
        if d["type"] != "docx" or not CONTRACT.search(d["name"]) or NOT_CONTRACT.search(d["name"]): continue
        head = plain(d["text"][:4000])
        others = [m for m in entities(head) if core(m) and core(m).split()[0] not in target]
        if not others: continue
        clause = next((s for s in sentences(d["text"]) if "consent" in s.lower() and CONSENT.search(s)), None)
        if not clause: continue
        other = collections.Counter(others).most_common(1)[0][0].strip()
        if core(other) in schedule_text: continue
        entry = found.setdefault(core(other), {"other": other, "clause": clause, "docs": []})
        entry["docs"].append(d)
    return [lead(flag, ev, "consent", deal, f"Change-of-control consent not on the disclosure schedule: {x['other']}",
                 f"{x['docs'][0]['name']} says: “{x['clause'][:420]}” The disclosure schedule never names {x['other']}.",
                 x["docs"], len(x["docs"]), {"party": x["other"]}) for x in found.values()]

# ---------- expired licences and permits ----------
PERMIT = re.compile(r"licen[cs]e|permit|registration|certificat|accreditation|authorization|trademark")
EXPIRY = re.compile(r"(?i)(?:expiration|expiry|expires?|valid (?:through|until)|renewal deadline)(?: date)?(?: on)?\s*[:|]?\s*\n?\s*(" + DATE + ")")
NUMBER = re.compile(r"(?i)(?:licen[cs]e|permit|registration|certificate)\s*(?:no\.?|number|#)\s*[:|]?\s*\n?\s*([A-Z0-9][A-Z0-9./-]{4,}\d[A-Z0-9-]*)")

def check_expired(deal, docs, signed, flag, ev):
    latest, holders = {}, collections.defaultdict(list)
    for d in docs:
        number = NUMBER.search(plain(d["text"]))
        dates = [x for m in EXPIRY.finditer(plain(d["text"])) if (x := parse_date(m[1]))]
        if not (number and dates and PERMIT.search(d["name"])): continue
        key = number[1]
        latest[key] = max(latest.get(key, dates[0]), max(dates))
        holders[key].append(d)
    out = []
    for key, expiry in latest.items():
        if expiry < signed and (signed - expiry).days < 1100:
            d = holders[key][0]
            out.append(lead(flag, ev, "expired", deal, f"Licence or permit expired: {key} ({expiry})",
                f"{d['name']} shows expiry {expiry}; the data room runs to about {signed}. No document with this number shows a later date.",
                holders[key], -(signed - expiry).days, {"matter": key}))
    return out

# ---------- disputes missing from the schedule ----------
CASE = re.compile(r"(?:Case|Civil Action|Docket|CID|Charge|Claim|Arbitration|Matter)\s*(?:No\.?|Number)\s*[:|]?\s*\n?\s*([A-Z0-9][A-Za-z0-9:./-]{4,}\d[A-Za-z0-9-]*)")
DISPUTE = re.compile(r"complaint|claim|demand|litigation|arbitration|investigation|inquiry|charge|petition|subpoena|audit|violation|grievance|summons")

def check_omitted(deal, docs, schedule_text, flag, ev):
    seen = collections.defaultdict(list)
    for d in docs:
        if not DISPUTE.search(d["name"]): continue
        for number in set(CASE.findall(plain(d["text"][:5000]))):
            seen[number].append(d)
    return [lead(flag, ev, "omitted", deal, f"Dispute number not on the disclosure schedule: {n}",
                 f"{len(ds)} dispute document(s) use {n}, e.g. {ds[0]['name']}. The number does not appear in the disclosure schedule.",
                 ds, len(ds), {"matter": n}) for n, ds in seen.items() if n.lower() not in schedule_text and len(ds) >= 2]

# ---------- recorded gaps ----------
SUBJECT = r"(consent|waiver|approval|assignment|renewal|notice|filing|registration|licen[cs]e|permit|release|estoppel|signature|countersignature|amendment|certificate)"
GAP = re.compile(r"(?i)(\bno (executed|written|signed|fully executed)?\s*[\w -]{0,30}" + SUBJECT + r"\b[^.]{0,80}\b(has been|have been|was|were|is|had been)\b[^.]{0,30}(obtained|received|delivered|executed|filed|sent|located|provided|present|included)"
                 r"|\b" + SUBJECT + r"\b[^.]{0,80}\b(has|have|had) not (yet )?(been )?(obtained|received|delivered|executed|filed|sent|renewed|signed|granted)"
                 r"|\b(has|have|had) not (yet )?(obtained|received|delivered|executed|filed|renewed|signed|granted)\b[^.]{0,80}\b" + SUBJECT + ")")
CONDITIONAL = re.compile(r"(?i)\b(if|unless|until|provided that|in the event|to the extent|shall|may not|will not be deemed|whether)\b")
# estoppel certificates and releases recite absences that are routine, not gaps
BOILERPLATE = re.compile(r"(?i)participant|employee (represents|states)|uncured|notice of (monetary )?default|notice (terminating|of termination)|oral argument|except as set forth|has not (filed|received) any")

LIST_ITEM = re.compile(r"^\(?[a-z0-9]{1,3}[.)]\s|;\s*$")  # clauses in a list of contract terms, not statements of fact

def check_gap(deal, docs, flag, ev):
    found = {}
    for d in docs:
        for s in sentences(d["text"]):
            low = s.lower()
            if not (("no " in low or " not " in low) and GAP.search(s)) or CONDITIONAL.search(s) or BOILERPLATE.search(s) or LIST_ITEM.search(s): continue
            # specific statements first: names, dates and figures
            rank = 6 * bool(re.search(r"(?i)consent|waiver|approval|renewal|assignment", s)) + 3 * len(re.findall(DATE, s)) + 2 * len(re.findall(ENTITY, s)) + len(re.findall(r"\$[\d,]+|\b[A-Z]{2,}-?\d{2,}", s))
            key = re.sub(r"\W+|\d+", "", s.lower())[:90]
            entry = found.setdefault(key, {"s": s, "rank": rank, "docs": []})
            if d not in entry["docs"]: entry["docs"].append(d)
    best = sorted(found.values(), key=lambda x: (-x["rank"] - min(len(x["docs"]), 4), x["s"]))
    out, used = [], collections.Counter()
    for x in best:  # at most two statements from any one document
        if used[x["docs"][0]["id"]] >= 2: continue
        used[x["docs"][0]["id"]] += 1
        out.append(lead(flag, ev, "gap", deal, "Recorded gap: " + x["s"][:110],
            f"“{x['s']}” ({len(x['docs'])} document(s), e.g. {x['docs'][0]['name']})", x["docs"], x["rank"] + min(len(x["docs"]), 4)))
        if len(out) >= LIMITS["gap"]: break
    return out

def check_deal(deal, docs, flag, ev):
    """docs: [{id, path, type, text, name}] for one deal."""
    docs = [dict(d, name=d["path"].split("/")[-1].lower()) for d in docs if d["type"] in ("docx", "eml")]
    schedules = transaction_papers(docs)
    schedule_text = plain("\n".join(d["text"] for d in schedules)).lower()
    found = check_expired(deal, docs, as_of_date(docs), flag, ev) + check_gap(deal, docs, flag, ev)
    if schedules:  # without a schedule there is nothing to compare against
        # the parties to the deal itself are not third parties whose consent is missing
        parties = {core(m).split()[0] for d in schedules for m in entities(plain(d["text"][:2500])) if core(m)}
        consents = plain("\n".join(consent_sections(d["text"]) for d in schedules)).lower()
        found += check_consent(deal, docs, consents, parties, flag, ev) + check_omitted(deal, docs, schedule_text, flag, ev)
    out = []
    for check, limit in LIMITS.items():
        out += sorted((f for f in found if f["check"] == check), key=lambda f: (-f["rank"], f["title"]))[:limit]
    return out

if __name__ == "__main__":
    from risks import flag, ev
    wanted = [a for a in sys.argv[1:] if not a.startswith("--")]
    db = sqlite3.connect(DB)
    for deal in wanted:
        docs = [{"id": i, "path": p, "type": t, "text": zlib.decompress(b).decode()}
                for i, p, t, b in db.execute("select id, path, type, text from docs where deal=? and type in ('docx','eml') order by path", (deal,))]
        leads = check_deal(deal, docs, flag, ev)
        print(f"== {deal}: {dict(collections.Counter(l['check'] for l in leads))}")
        for l in leads: print(f"  [{l['check']}] {l['title'][:100]} :: {l['detail'][:200]}")
