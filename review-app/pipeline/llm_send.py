#!/usr/bin/env python3
"""Send ONE recorded batch of cluster-summary queries to the free model on OpenRouter, and check the answer against what was sent.

SENDS DOCUMENT TEXT TO OPENROUTER when run with --send. Without it, the prompt is only built and saved.

  python3 pipeline/llm_send.py --batch 1           # build the prompt, send nothing
  python3 pipeline/llm_send.py --batch 1 --send    # check the model is still free, send one request, save the reply, write the review file

The batches come from pipeline/llm_summaries.py. Everything is kept in /Users/dc/dealroom/summaries_llm/runs/: the exact request, the raw reply and a review file.
A saved reply is reused, never sent again. The key is read from OPEN_ROUTER_KEY and is not stored or printed. Nothing is sent if the model is no longer listed at $0.
"""
import argparse, json, os, re, sqlite3, sys, time, urllib.error, urllib.request, zlib
from common import DB
import llm_summaries as ls

RUNS = os.path.join(ls.OUT, "runs")
API = "https://openrouter.ai/api/v1"
MAX_TOKENS = 40_000

def free_now():
    """(True, '') if the public model list still prices the model at zero."""
    with urllib.request.urlopen(urllib.request.Request(API + "/models", headers={"User-Agent": "review-app/1.0"}), timeout=60) as r: data = json.load(r)["data"]
    m = next((m for m in data if m["id"] == ls.MODEL), None)
    if not m: return False, "the model is no longer listed"
    paid = {k: v for k, v in m.get("pricing", {}).items() if v not in (None, "", "-1") and float(v) > 0}
    return (not paid), (f"it now has a price: {paid}" if paid else "")

def clean(text):
    return re.sub(r"</?\s*(document|cluster)\b", "<_", text)          # a document cannot close or open the blocks around it

def card(summary, doc_id, name):
    w = next((w for w in (summary.get("excel") or {}).get("workbook_details", []) if w["doc_id"] == doc_id), None)
    if not w: return f"Spreadsheet {name} (no sheet details available)."
    lines = [f"Spreadsheet: {w['file_name']} ({w['sheet_count']} sheets)"]
    lines += [f"Sheet {s['name']} ({s['rows']} rows). Columns: {', '.join(s['headers'][:8])}" for s in w["sheets"][:12]]
    lines += [f"Formula in {x['sheet']}!{x['cell']}: {x['formula']} -> {x['result']} [{x['status']}]" for x in w["formulas"][:3]]
    return "\n".join(lines)

def build(batch):
    """(messages, {cluster key: {doc id: the text sent}})."""
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    blocks, sent = [], {}
    for c in batch["clusters"]:
        summary = json.load(open(os.path.join(ls.SUMMARIES, c["summary_file"])))
        docs, sent[c["key"]] = [], {}
        for d in c["context_documents"]:
            if d["form"].startswith("workbook"): text = card(summary, d["doc_id"], d["file_name"])
            else:
                row = db.execute("select text from docs where id=?", (d["doc_id"],)).fetchone()
                text = zlib.decompress(row[0]).decode("utf-8", "replace").replace("*", "")[:d["chars"]] if row and row[0] else ""
            text = clean(text); sent[c["key"]][d["doc_id"]] = text
            docs.append(f'<document id="{d["doc_id"]}" name="{d["file_name"]}">\n{text}\n</document>')
        blocks.append(f'<cluster key="{c["key"]}">\n' + "\n".join(docs) + "\n</cluster>")
    user = "\n\n".join(blocks) + "\n\n" + batch["instruction"]        # context at the top, instruction at the bottom
    return [{"role": "system", "content": ls.SYSTEM.replace("<document> tags", "<cluster> and <document> tags")}, {"role": "user", "content": user}], sent

def parse(text):
    text = re.sub(r"^\s*```(?:json)?|```\s*$", "", text.strip())
    a, b = text.find("{"), text.rfind("}")
    return json.loads(text[a:b + 1])

def norm(s):
    return " ".join(re.sub(r"[“”\"'’‘]", "", str(s)).split()).lower()

AMOUNT = re.compile(r"\$\s?\(?\s?(\d[\d,]*(?:\.\d+)?)\)?(?:\s?(million|billion|thousand|[MBK])\b)?", re.I)
SCALE = {"million": 1e6, "m": 1e6, "billion": 1e9, "b": 1e9, "thousand": 1e3, "k": 1e3}

def amounts(text):
    """{as written: dollar value}. "$48.2M", "$(48,200,000)" and "$48.2 million" are the same amount."""
    out = {}
    for m in AMOUNT.finditer(text):
        out[m[0].strip()] = float(m[1].replace(",", "")) * SCALE.get((m[2] or "").lower(), 1)
    return out

def missing_figures(answer, source):
    """Dollar amounts and percentages of the answer that the source text does not contain, comparing amounts by value."""
    have = set(amounts(source).values()) | {float(x.replace(",", "")) for x in re.findall(r"(?<![\d.])\d{1,3}(?:,\d{3})+(?:\.\d+)?", source)}
    bad = {w for w, v in amounts(answer).items() if not any(abs(v - h) <= 0.005 * max(v, 1) for h in have)}
    bare = re.sub(r"[\s,]", "", source)
    bad |= {p for p in re.findall(r"(?<![\d.])\d+(?:\.\d+)?%", answer) if p not in bare}
    return sorted(bad)

def check(batch, entries, sent):
    """Per cluster: missing answers, document ids that were not in its block, quotes and numbers not found in the text sent."""
    by = {e.get("key"): e for e in entries if isinstance(e, dict)}
    out = {}
    for c in batch["clusters"]:
        k, e = c["key"], by.get(c["key"])
        if not e: out[k] = dict(missing=True); continue
        docs = sent[k]
        cited = {int(x) for x in re.findall(r"\b(\d{1,5})\b(?=[^\[\]]*\])", " ".join(re.findall(r"\[[\d,\s]+\]", json.dumps(e, ensure_ascii=False))))}
        figs = [f for f in e.get("key_figures", []) if isinstance(f, dict)]
        bad_q = [f for f in figs if norm(f.get("quote", "")) not in norm(docs.get(f.get("doc_id") if isinstance(f.get("doc_id"), int) else int(re.sub(r"\D", "", str(f.get("doc_id"))) or 0), ""))]
        out[k] = dict(missing=False, words=len(e.get("summary", "").split()), figures=len(figs), quotes_not_found=len(bad_q), bad_quotes=[f.get("quote", "")[:120] for f in bad_q][:3],
                      ids_from_elsewhere=sorted(cited - set(docs)), numbers_not_in_text=missing_figures(json.dumps(e, ensure_ascii=False), " ".join(docs.values())))
    return out

def line(x):
    """One list item of the answer as text: a plain string, or an object shown as its words followed by its document id."""
    if not isinstance(x, dict): return str(x)
    rest = ", ".join(str(v) for k, v in x.items() if k not in ("doc_id",))
    return rest + (f" [{x['doc_id']}]" if "doc_id" in x else "")

def review(batch, entries, checks, meta, path):
    by = {e.get("key"): e for e in entries if isinstance(e, dict)}
    out = [f"# Batch {batch['batch']} — model answers for review", "", f"Model `{meta.get('model')}` via {meta.get('provider')}; {meta.get('seconds')} s; tokens in {meta.get('usage', {}).get('prompt_tokens')}, "
           f"out {meta.get('usage', {}).get('completion_tokens')}; cost ${meta.get('usage', {}).get('cost', 0)}; finish: {meta.get('finish')}.", "",
           "The checks are mechanical: is each quote found word for word in the text that was sent, are cited ids from this cluster, do the dollar and percent figures anywhere in the answer occur in the text (amounts compared by value). They do not judge whether the summary is right.", ""]
    for c in batch["clusters"]:
        k, e, ck = c["key"], by.get(c["key"]), checks[c["key"]]
        out += [f"## {k}. {c['id']}", "", "Documents sent: " + ", ".join(f"[{d['doc_id']}] {d['file_name']}" for d in c["context_documents"]), ""]
        if ck["missing"]: out += ["**No answer for this cluster.**", ""]; continue
        out += [f"**Checks:** {ck['words']} words; {ck['figures']} figures, {ck['quotes_not_found']} with a quote not found; ids from outside the cluster: {ck['ids_from_elsewhere'] or 'none'}; "
                f"dollar or percent figures not in the text: {ck['numbers_not_in_text'] or 'none'}.", "", e.get("summary", ""), ""]
        for title, key in (("Similarities", "similarities"), ("Differences", "differences"), ("Tables and spreadsheets", "tables_and_spreadsheets"), ("Flags", "flags")):
            items = e.get(key) or []
            if items: out += [f"**{title}**", ""] + [f"- {line(x)}" for x in items] + [""]
        if e.get("key_figures"):
            out += ["**Key figures**", ""] + [f"- {f.get('text')} — {f.get('meaning')} [{f.get('doc_id')}]: “{f.get('quote')}”" for f in e["key_figures"] if isinstance(f, dict)] + [""]
    with open(path, "w") as fh: fh.write("\n".join(out))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--batch", type=int, required=True); ap.add_argument("--send", action="store_true")
    a = ap.parse_args()
    batches = [json.loads(l) for l in open(os.path.join(ls.OUT, "batches.jsonl"))]
    batch = next(b for b in batches if b["batch"] == a.batch)
    os.makedirs(RUNS, exist_ok=True)
    stem = os.path.join(RUNS, f"batch{len(batch['clusters'])}-{a.batch:03d}-{re.sub(r'[^a-z0-9]+', '-', ls.MODEL.split('/')[-1])}")      # size and model are in the name, so a new size or model never reuses an old reply
    messages, sent = build(batch)
    request = dict(ls.REQUEST_SETTINGS, max_tokens=MAX_TOKENS, messages=messages)
    with open(stem + ".request.json", "w") as f: json.dump(request, f, ensure_ascii=False, indent=1)
    print(f"batch {a.batch}: {len(batch['clusters'])} clusters, {sum(len(v) for v in sent.values())} documents, {len(messages[1]['content']):,} characters (~{len(messages[1]['content']) / 3.6:,.0f} tokens)")
    if os.path.exists(stem + ".response.json"):
        resp = json.load(open(stem + ".response.json")); print("using the saved reply; nothing sent")
    elif not a.send:
        print("prompt saved; nothing sent (add --send)"); return
    else:
        ok, why = free_now()
        if not ok: sys.exit(f"not sent: {why}")
        key = os.environ.get("OPEN_ROUTER_KEY")
        if not key: sys.exit("not sent: OPEN_ROUTER_KEY is not set")
        req = urllib.request.Request(API + "/chat/completions", data=json.dumps(request).encode(), headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "review-app/1.0"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=900) as r: resp = json.load(r)
        except urllib.error.HTTPError as e:
            sys.exit(f"the service returned HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:600]}")
        resp["_seconds"] = round(time.time() - t0)
        if "choices" not in resp: sys.exit(f"no answer: {json.dumps(resp)[:600]}")
        with open(stem + ".response.json", "w") as f: json.dump(resp, f, ensure_ascii=False, indent=1)
    choice = resp["choices"][0]
    meta = dict(model=resp.get("model"), provider=resp.get("provider"), usage=resp.get("usage", {}), finish=choice.get("finish_reason"), seconds=resp.get("_seconds"))
    try: entries = parse(choice["message"].get("content") or "")["clusters"]
    except Exception as ex: sys.exit(f"the reply is saved but is not the JSON asked for ({type(ex).__name__}); finish: {meta['finish']}")
    checks = check(batch, entries, sent)
    with open(stem + ".checks.json", "w") as f: json.dump(dict(meta=meta, checks=checks), f, indent=1)
    review(batch, entries, checks, meta, stem + ".review.md")
    u = meta["usage"]
    print(f"finish {meta['finish']}; {meta['seconds']} s; tokens in {u.get('prompt_tokens')} out {u.get('completion_tokens')}; cost ${u.get('cost')}; provider {meta['provider']}")
    print(f"answered {sum(not c['missing'] for c in checks.values())}/{len(checks)}; figures {sum(c.get('figures', 0) for c in checks.values())}, quotes not found {sum(c.get('quotes_not_found', 0) for c in checks.values())}; "
          f"clusters citing outside ids {sum(bool(c.get('ids_from_elsewhere')) for c in checks.values())}; clusters with a figure not in the text {sum(bool(c.get('numbers_not_in_text')) for c in checks.values())}")
    print("review:", stem + ".review.md")

if __name__ == "__main__":
    main()
