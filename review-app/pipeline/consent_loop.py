#!/usr/bin/env python3
"""Resolve each unaddressed consent by searching the data room in a loop (BM25 + knowledge graph, no model calls).

An unaddressed consent is a NEEDS_CONSENT edge in data/kg/<deal>.json that is neither on the schedule nor the subject of
a consent request. For each one the loop:
  1. searches the deal for the counterparty's name next to consent words,
  2. searches for the contract itself (title, file-name words, the counterparty's affiliates, change-of-control wording),
  3. follows the knowledge graph to other documents naming the counterparty,
  4. follows contract and docket references found in what it has read so far,
and stops when it has a verdict, an iteration finds no new documents, or MAX_ITER is reached.

  python3 pipeline/consent_loop.py --deal gaming-strategic-acquisition
  python3 pipeline/consent_loop.py --all          # writes data/consents/<deal>.json

Verdicts: scheduled, granted, not_required, requested, conflicting, open.  "open" means no evidence was found, which
can mean the data room is incomplete; it is a lead for a person, not a finding.
"""
import argparse, collections, json, os, re, sqlite3, sys, time, zlib
from common import APP, DB, DATA
import compare_docs as cd
import kg as kgmod
import search_index

OUT = os.path.join(DATA, "consents")
MAX_ITER = 4
HITS_PER_QUERY = 25
MAX_CANDIDATES = 80
CONSENT_VERBS = ["consent", "waiver", "estoppel", '"no objection"', "approval"]

SUFFIX = re.compile(r",?\s+(?:Inc\.?|LLC|L\.L\.C\.|Ltd\.?|Limited|Corporation|Corp\.?|LP|L\.P\.|LLP|GmbH|B\.V\.|S\.A\.|AG|K\.K\.|PLC|Pte\.? Ltd\.?|Company|Co\.|N\.A\.|S\.p\.A\.)\s*$", re.I)
GENERIC = set("the of and a an first second third amendment agreement license lease contract master services service addendum letter notice no".split())
DEAL_SIDE_WORDS = r"(?:Company|Buyer|Seller|Parent|Borrower|Purchaser|Target|Acquirer|Acquiror|Merger Sub)"

from consent_rules import *   # the sentence rules: classify, NEG, GRANT, REQUEST, ...

def strip_suffix(name):
    prev = None
    while prev != name:
        prev, name = name, SUFFIX.sub("", name).strip(" ,")
    return name

def aliases_of(label):
    """The names to search for, strongest first: the name without its legal suffix, then its first two words."""
    full = strip_suffix(label)
    words = re.findall(r"[\w&'-]+", full)
    out = [full] if len(full) >= 6 else []
    first2 = " ".join(words[:2])
    if len(words) > 2 and first2 not in out and not set(w.lower() for w in words[:2]) <= GENERIC: out.append(first2)
    return out or [label]

def name_rx(names):
    parts = [r"\b" + r"\W+".join(re.escape(w) for w in re.findall(r"\w+", n)) + r"\b" for n in names if re.findall(r"\w+", n)]
    return re.compile("|".join(parts), re.I) if parts else None

def defined_terms(text, names):
    """Short names a document gives a company, e.g.  Ostmark Engine Systems GmbH (the "Licensor")."""
    out = set()
    for n in names:
        for m in re.finditer(re.escape(n), text, re.I):
            tail = text[m.end():m.end() + 160]
            for d in re.finditer(r"\(\s*(?:the\s+|each\s+a\s+|hereinafter\s+)?[“\"']([A-Z][A-Za-z ]{2,25})[”\"']\s*\)", tail):
                out.add(d[1].strip())
    return out

def holder(sentence, counterparty_rx, deal_rx):
    """Who holds the right to consent: 'counterparty', 'other' (the deal's own side) or 'unclear'."""
    m = re.search(r"(?i)consent\s+of\s+(?:the\s+)?([^,.;]{0,80})", sentence)
    if m:
        if counterparty_rx.search(m[1]): return "counterparty"
        if deal_rx.search(m[1]): return "other"
        return "unclear"
    if counterparty_rx and re.search("(?:" + counterparty_rx.pattern + r")['’]s\s+(?:prior\s+)?(?:written\s+)?consent", sentence, re.I): return "counterparty"
    m = re.search(r"(?i)([^,.;]{0,60})['’]s\s+(?:prior\s+)?(?:written\s+)?consent", sentence)
    if m: return "other" if deal_rx.search(m[1]) and not counterparty_rx.search(m[1]) else "unclear"
    return "unclear"

# ---------- verdict ----------
def verdict(evidence, clauses):
    """(verdict, reason) from the evidence found and the clause holders. Evidence that names only an affiliate
    (not the counterparty itself) is shown but never resolves a case."""
    by = collections.defaultdict(list)
    for e in evidence:
        if not e.get("affiliate"): by[e["verdict"]].append(e)
    if by["scheduled"]:
        return "scheduled", f"Named in the schedule's consent sections ({by['scheduled'][0]['name']}); the knowledge graph spelled it differently."
    granted = by["granted"] + by["waived"]
    if granted and by["denied"]:
        return "conflicting", f"{len(granted)} document(s) grant or waive and {len(by['denied'])} say consent is not given."
    if granted:
        return "granted", f"{granted[0]['name']}: consent {'waived' if granted[0]['verdict'] == 'waived' else 'given'}."
    if by["removed"]:
        return "not_required", f"{by['removed'][0]['name']} deletes or supersedes the consent requirement."
    if clauses and all(c["holder"] == "other" for c in clauses):
        return "not_required", "In every clause the consent right belongs to the deal's own side, not to this counterparty."
    if by["requested"]:
        return "requested", f"A consent is requested in {by['requested'][0]['name']}, but no reply was found."
    if by["denied"]:
        return "withheld", f"{by['denied'][0]['name']} says consent has not been given or is reserved; nothing grants it."
    affiliate = [e for e in evidence if e.get("affiliate")]
    if affiliate: return "open", f"No evidence for this company itself; {len(affiliate)} sentence(s) concern an affiliate with a similar name."
    return "open", "No grant, waiver, request or schedule entry found for this counterparty."

STATUS = {"scheduled": "resolved", "granted": "resolved", "not_required": "resolved", "requested": "requested", "conflicting": "needs a person", "withheld": "open", "open": "open"}

# ---------- the loop ----------
class Context:
    """What the loop reads from: BM25 search, document text and kinds, the knowledge graph. Tests swap this out."""
    def __init__(self, deal, kg, db_path=DB, search_db=None):
        self.deal, self.kg = deal, kg
        self.db = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        self.meta = {i: {"name": p.split("/")[-1], "type": t} for i, p, t in self.db.execute("select id, path, type from docs where deal=?", (deal,))}
        for n in kg["nodes"]:
            if n["type"] == "Document" and n["doc"] in self.meta: self.meta[n["doc"]]["kind"] = n.get("kind", "other")
        self.search_db = sqlite3.connect(search_db or search_index.SEARCH_DB, timeout=60)
        self.cache = {}
    def search(self, q):
        try: rows, _ = search_index.search(q, db=self.search_db)
        except ValueError: return []
        return [(i, s) for i, s in rows if i in self.meta][:HITS_PER_QUERY]
    def text(self, i):
        if i not in self.cache:
            row = self.db.execute("select text from docs where id=?", (i,)).fetchone()
            self.cache[i] = zlib.decompress(row[0]).decode("utf-8", "replace").replace("*", "") if row else ""
        return self.cache[i]
    def name(self, i): return self.meta[i]["name"]
    def kind(self, i): return self.meta[i].get("kind", "other")

def key_words(filename):
    words = [w for w in re.split(r"[^a-z]+", os.path.splitext(filename.lower())[0]) if len(w) >= 4 and w not in GENERIC]
    return words[:3]

def schedule_rx(base):
    """A schedule names a company in full, or by its first two words followed by a legal suffix (so a person who shares
    the first two words does not count)."""
    full = name_rx(base[:1])
    short = name_rx(base[1:2])
    suffix = r"(?:Inc|LLC|L\.L\.C|Ltd|Limited|Corporation|Corp|LP|L\.P|LLP|GmbH|B\.V|S\.A|AG|PLC|Company|Co)\b"
    parts = [full.pattern] if full else []
    if short: parts.append(short.pattern + r"(?:\s+[\w&'-]+){0,2}\s*,?\s*" + suffix)
    return re.compile("|".join(parts), re.I) if parts else None

def read_doc(ctx, i, rx, base_rx, sched_rx, case_sentences, via, it, score):
    """Evidence in one document: the sentences around the counterparty's name that grant, deny, request or restate a consent."""
    text = cd.plain(ctx.text(i))
    kind, name = ctx.kind(i), ctx.name(i)
    is_letter = letterish(kind, ctx.meta[i]["type"], name)
    unsigned = bool(re.search(r"(?i)proposed\s+form|not\s+been\s+(?:executed|signed)|form\s+of\s+(?:consent|waiver)|for\s+countersignature|\bdraft\b", text[:3000])) or bool(re.search(r"(?i)draft|form-of|request", name))
    amends = bool(re.search(r"(?i)amend|addendum|waiver", name))
    found = []
    if kind == "schedule":
        listed = cd.plain(kgmod.consent_text(ctx.text(i)))
        if sched_rx and sched_rx.search(listed):
            hit = sched_rx.search(listed)
            sent = next((x for x in re.split(r"(?<=[.;])\s+|\n", listed) if sched_rx.search(x)), hit[0])
            found.append({"doc": i, "name": name, "kind": kind, "verdict": "scheduled", "sentence": sent[:400], "via": via, "iteration": it, "score": round(score, 2)})
        return found
    sents = list(cd.sentences(text))
    head = bool(rx.search(text[:1500]))
    seen = set()
    for j, s in enumerate(sents):
        window = " ".join(sents[max(0, j - 1):j + 2])
        if not (rx.search(window) or (head and is_letter)): continue
        if s[:80] in case_sentences: continue
        v = classify(s, is_letter, amends, rx)
        if unsigned and v in ("granted", "waived"): v = "requested"   # a proposed or unsigned form is a request, not a grant
        if v in (None, "clause") or (v, s[:60]) in seen: continue
        seen.add((v, s[:60]))
        found.append({"doc": i, "name": name, "kind": kind, "verdict": v, "sentence": s[:400], "via": via, "iteration": it, "score": round(score, 2),
                      "affiliate": not (base_rx.search(window) or (head and base_rx.search(text[:1500])))})
    return found[:4]

def graph_neighbours(kg, company, limit=15):
    """Documents the graph links to the company, most mentions first."""
    docs = [(e["count"] if "count" in e else 1, kg["by_id"][e["s"]]) for e in kg["edges"] if e["rel"] == "MENTIONS" and e["t"] == company]
    return [d["doc"] for _, d in sorted(docs, key=lambda x: -x[0]) if d.get("doc") and re.search(r"(?i)consent|waiver|amend|estoppel|notice|letter|assign|change-of-control|side", d["label"])][:limit]

def resolve(ctx, company_id, edges):
    """Run the loop for one counterparty. `edges` are its unaddressed NEEDS_CONSENT edges."""
    kg = ctx.kg
    node = kg["by_id"][company_id]
    base = aliases_of(node["label"])
    names = list(base)
    clauses_raw = {}
    for e in edges:
        d = kg["by_id"].get(e["s"], {})
        if d.get("doc") is not None: clauses_raw.setdefault((d["doc"], e["evidence"][:80]), (d, e))
    terms = set()
    for d, _ in clauses_raw.values(): terms |= defined_terms(ctx.text(d["doc"]), names)
    cp_rx = name_rx(names + sorted(terms))
    party_words = [strip_suffix(n["label"]) for n in kg["nodes"] if n["type"] == "Company" and n.get("role") == "deal_party"]
    deal_rx = re.compile(DEAL_SIDE_WORDS + (r"|" + name_rx(party_words).pattern if party_words else ""), re.I)
    clauses = [{"doc": d["doc"], "name": d["label"], "kind": d.get("kind", ""), "sentence": e["evidence"], "holder": holder(e["evidence"], cp_rx, deal_rx)} for d, e in clauses_raw.values()]
    case_sentences = {e["evidence"][:80] for _, e in clauses_raw.values()}
    clause_docs = {d["doc"] for d, _ in clauses_raw.values()}

    rx = base_rx = name_rx(names)
    sched = schedule_rx(base)
    candidates, evidence, log = {}, [], []
    plan = {1: "name + consent words", 2: "the contract and its affiliates", 3: "graph neighbours", 4: "references found so far"}
    verdict_now = ("open", "")
    for it in range(1, MAX_ITER + 1):
        queries = []
        if it == 1:
            for a in names: queries += [f'"{a}" {v}' for v in CONSENT_VERBS]
        elif it == 2:
            fam = node and next(iter(clause_docs), None)
            if fam is not None:
                first = next((l.strip(" *#") for l in ctx.text(fam).split("\n") if 8 <= len(l.strip(" *#")) <= 100), "")
                if 3 <= len(first.split()) <= 12: queries += [f'"{first}" amendment', f'"{first}" consent', f'"{first}" waiver']
                kw = key_words(ctx.name(fam))
                if len(kw) >= 2: queries.append(" ".join(kw + ["amendment"]))
            for other in kg["nodes"]:   # affiliates: a company sharing the first word of this one
                if other["type"] == "Company" and other["id"] != company_id and other["role"] == "counterparty":
                    w1, w2 = strip_suffix(other["label"]).split()[:1], strip_suffix(node["label"]).split()[:1]
                    if w1 and w1 == w2 and len(w1[0]) >= 5 and other["label"] not in names:
                        names.append(strip_suffix(other["label"]))
            for a in names[len(base):]: queries += [f'"{a}" consent', f'"{a}" waiver']
            for a in base: queries += [f'"{a}" "change of control"', f'"{a}" assignment']
        elif it == 4:
            refs = set()
            for ev in evidence + [{"doc": d} for d in clause_docs]:
                refs |= set(REFERENCE.findall(ctx.text(ev["doc"])[:20000]))
            for r in sorted(refs)[:6]: queries += [f'"{r}" consent', f'"{r}" waiver']
        entry = {"iteration": it, "plan": plan[it], "queries": [], "new_documents": 0, "evidence_added": 0}
        fresh = {}
        if it == 3:
            for i in graph_neighbours(kg, company_id):
                if i not in candidates and i not in clause_docs: fresh[i] = (0.0, "graph")
            entry["queries"].append({"q": "documents the graph links to this company with a consent-like name", "hits": len(fresh)})
        for q in queries:
            hits = ctx.search(q)
            new = 0
            for i, s in hits:
                if i not in candidates and i not in fresh and i not in clause_docs:
                    fresh[i] = (s, q); new += 1
            entry["queries"].append({"q": q, "hits": len(hits), "new": new})
        rx = name_rx(names)
        for i, (s, via) in sorted(fresh.items(), key=lambda x: -x[1][0])[:max(0, MAX_CANDIDATES - len(candidates))]:
            candidates[i] = via
            found = read_doc(ctx, i, rx, base_rx, sched, case_sentences, via, it, s)
            evidence += found
            entry["evidence_added"] += len(found)
        for i in clause_docs:   # the contract's own other sentences, e.g. an amendment that removes the clause
            if it == 1:
                found = read_doc(ctx, i, rx, base_rx, sched, case_sentences, "the contract itself", it, 0.0)
                evidence += [f for f in found if f["verdict"] != "scheduled"]
                entry["evidence_added"] += len([f for f in found if f["verdict"] != "scheduled"])
        entry["new_documents"] = len(fresh)
        verdict_now = verdict(evidence, clauses)
        entry["verdict_after"] = verdict_now[0]
        log.append(entry)
        if verdict_now[0] in ("scheduled", "granted", "not_required"): entry["stop"] = "resolved"; break
        if it > 2 and not fresh: entry["stop"] = "no new documents"; break
    else:
        log[-1]["stop"] = f"reached {MAX_ITER} iterations"
    evidence.sort(key=lambda e: (["scheduled", "granted", "waived", "removed", "denied", "requested"].index(e["verdict"]), -e["score"]))
    v, reason = verdict_now
    return {"id": company_id, "company": node["label"], "aliases": names, "defined_terms": sorted(terms), "clauses": clauses,
            "verdict": v, "status": STATUS[v], "reason": reason, "holder": sorted({c["holder"] for c in clauses}),
            "documents_read": len(candidates), "iterations": log, "evidence": evidence[:40]}

def build_deal(deal, kg_dir=None, **kw):
    kg_dir = kg_dir or kgmod.OUT
    kg = json.load(open(os.path.join(kg_dir, deal + ".json")))
    kg["by_id"] = {n["id"]: n for n in kg["nodes"]}
    out = {"deal": deal, "built": time.strftime("%Y-%m-%d %H:%M"), "list_found": kg.get("consent_list_found", True), "cases": []}
    if not out["list_found"]: return out
    by = collections.defaultdict(list)
    for e in kg["edges"]:
        if e["rel"] == "NEEDS_CONSENT" and not e["scheduled"] and not e["requested"]: by[e["t"]].append(e)
    ctx = Context(deal, kg, **kw)
    for company, edges in sorted(by.items(), key=lambda x: -len(x[1])):
        out["cases"].append(resolve(ctx, company, edges))
    return out

def case_graph(kg, case, limit_docs=10):
    """The graph around one case: the company, its clause and evidence documents, the documents naming it, and
    the other counterparties those documents name."""
    company = case["id"]
    nodes, edges = {}, []
    def add(nid, **extra):
        n = kg["by_id"].get(nid)
        if n and nid not in nodes: nodes[nid] = {k: v for k, v in n.items() if k != "text"} | extra
        return nid in nodes
    add(company)
    clause_docs = {c["doc"] for c in case["clauses"]}
    for e in kg["edges"]:
        if e["rel"] == "NEEDS_CONSENT" and e["t"] == company and add(e["s"], role_in_case="clause"):
            edges.append(dict(e, evidence=e["evidence"][:200]))
    ev_docs = {}
    for e in case["evidence"]: ev_docs.setdefault(e["doc"], e["verdict"])
    for d, v in ev_docs.items():
        nid = f"Document:{d}"
        if add(nid, role_in_case="evidence"): edges.append({"s": nid, "t": company, "rel": "EVIDENCE", "verdict": v})
    mentions = sorted(((e.get("count", 1), e["s"]) for e in kg["edges"] if e["rel"] == "MENTIONS" and e["t"] == company), reverse=True)
    for _, s in mentions[:limit_docs]:
        if add(s): edges.append({"s": s, "t": company, "rel": "MENTIONS", "count": next(e.get("count", 1) for e in kg["edges"] if e["rel"] == "MENTIONS" and e["s"] == s and e["t"] == company)})
    shown_docs = {n["id"] for n in nodes.values() if n["type"] == "Document"}
    co = collections.Counter()
    for e in kg["edges"]:
        if e["rel"] == "MENTIONS" and e["s"] in shown_docs and e["t"] != company: co[e["t"]] += 1
    for t, _ in co.most_common(5):
        if add(t):
            edges += [{"s": e["s"], "t": t, "rel": "MENTIONS", "count": e.get("count", 1)} for e in kg["edges"] if e["rel"] == "MENTIONS" and e["t"] == t and e["s"] in shown_docs]
    for e in kg["edges"]:
        if e["rel"] == "HAS_MATTER" and e["s"] in clause_docs and add(e["t"]): edges.append(e)
    return {"nodes": list(nodes.values()), "edges": edges}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--deal"); ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    deals = sorted(f[:-5] for f in os.listdir(kgmod.OUT) if f.endswith(".json")) if a.all else [a.deal]
    if not deals or not deals[0]: sys.exit("give --deal or --all")
    if not os.path.exists(search_index.SEARCH_DB): sys.exit("No search index. Run: python3 pipeline/search_index.py")
    os.makedirs(OUT, exist_ok=True)
    for deal in deals:
        t = time.time()
        data = build_deal(deal)
        json.dump(data, open(os.path.join(OUT, deal + ".json"), "w"))
        c = collections.Counter(x["verdict"] for x in data["cases"])
        print(f"{deal}: {len(data['cases'])} cases {dict(c)} ({time.time() - t:.1f}s)" if data["list_found"] else f"{deal}: no consent list", flush=True)

if __name__ == "__main__":
    main()
