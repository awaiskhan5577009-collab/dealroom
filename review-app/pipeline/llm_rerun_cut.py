#!/usr/bin/env python3
"""Rerun the first-pass answers that hit the length limit, then redo the comparison with every fact.

SENDS DOCUMENT TEXT (same provider as llm_compare.py) when run with --run.
  python3 pipeline/llm_rerun_cut.py --deal <name>                    # estimate only
  python3 pipeline/llm_rerun_cut.py --deal <name> --run --max-usd 2
The first run's findings.json is left as it was; results go to findings_v2.json.
"""
import argparse, json, os, sys
import llm_compare as L
from common import DATA

HIGHER = 32_000

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--deal", required=True)
    ap.add_argument("--run", action="store_true"); ap.add_argument("--max-usd", type=float, default=0)
    a = ap.parse_args()
    folder = os.path.join(DATA, "llm_runs", a.deal)
    load = lambda p: json.load(open(os.path.join(folder, "responses", L.digest(p) + ".json")))
    schedules, docs = L.load(a.deal)
    first = L.extract_requests(docs)
    old = {k: load(p) for k, p in first.items()}
    cut = {k: dict(first[k], max_tokens=HIGHER) for k, r in old.items() if r["stop_reason"] == "length"}
    tin = L.estimate(cut, 0)[0]
    worst = tin / 1e6 * L.PRICE_IN + len(cut) * HIGHER / 1e6 * L.PRICE_OUT
    likely = tin / 1e6 * L.PRICE_IN + len(cut) * 12_000 / 1e6 * L.PRICE_OUT
    print(f"{len(cut)} cut-off documents, about {tin/1e3:.0f}k tokens in; rerun likely ${likely:.2f}, at most ${worst:.2f}; comparison step about $0.10", flush=True)
    if not a.run: return print("nothing was sent")
    if worst + 0.30 > a.max_usd: sys.exit("over --max-usd; nothing was sent")
    again = L.run_batch(folder, cut)
    spent = sum(L.cost(r["usage"]) for r in again.values())
    still = sum(r["stop_reason"] != "stop" for r in again.values())
    print(f"rerun: {len(again)}/{len(cut)} answered, {still} still unfinished, ${spent:.2f}", flush=True)
    names = {f"doc-{d['id']}": d["name"] for d in docs}
    facts = [(names[k], f) for k in sorted(old) for f in L.parsed(again.get(k, old[k]), "facts")]
    added = sum(len(L.parsed(r, "facts")) for r in again.values())
    done = L.run_batch(folder, L.compare_requests(schedules, facts))
    spent += sum(L.cost(r["usage"]) for r in done.values())
    by_name = {d["name"]: d["id"] for d in docs + schedules}
    findings = [{"task": k.split("-", 1)[1], **f, "doc_ids": [by_name[n.lower()] for n in f.get("documents", []) if n.lower() in by_name]}
                for k, r in sorted(done.items()) for f in L.parsed(r, "findings")]
    json.dump({"deal": a.deal, "model": L.MODEL, "rerun": len(cut), "still_cut": still, "facts": len(facts), "facts_added": added,
               "spent_usd": round(spent, 2), "findings": findings, "unfinished": [k for k, r in done.items() if r["stop_reason"] != "stop"]},
              open(os.path.join(folder, "findings_v2.json"), "w"), indent=1)
    print(f"{added} facts added ({len(facts)} total); {len(findings)} findings; this rerun cost ${spent:.2f}")

if __name__ == "__main__":
    main()
