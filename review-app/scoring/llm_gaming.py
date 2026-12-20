"""Scorecard for the DeepSeek run on the gaming deal -> ../1deal_results.md. Hand judgments; no model calls.
Also saves the exact prompts, rebuilt from the database and checked against each saved answer."""
import collections, glob, json, os, sys
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(APP, "pipeline"))
import llm_compare as L

DEAL = "gaming-strategic-acquisition"
def c(s): return [f"C-{int(n):03}" for n in s.split()]
# finding number -> (criteria the finding states, criteria on the same issue it does not state)
J = {0: ("585 586 588", "584 589"), 1: ("76 85", ""), 2: ("74 77 78 79", ""), 3: ("75 81", ""), 4: ("73 592 593 594", ""),
     6: ("20 23", ""), 7: ("", "32"), 8: ("6", "1 7"), 9: ("2 3 4", "47"), 11: ("494", "495"), 12: ("15 18 576 577 578", "579"),
     13: ("543 544", "545 546"), 14: ("573 574 575", "572"), 15: ("", "342"), 16: ("590 591", "595"), 17: ("182", "183 184"),
     18: ("536 537", "538"), 19: ("155", "157 158"), 22: ("585 72", "589"), 23: ("23 213", ""), 27: ("64 65", ""), 28: ("39", ""),
     29: ("316", ""), 30: ("", "83 84"), 31: ("", "84"), 32: ("", "589"), 38: ("596 597", ""), 39: ("20 23", ""), 40: ("", "32")}

# the rerun after the 46 cut-off documents: finding number -> (states, same issue)
J2 = {0: ("585 586 588", "584 589"), 1: ("73 593 594", "592"), 2: ("74 77 78 79", ""), 3: ("75 81", ""), 4: ("76 85", "84"),
      8: ("20 23", ""), 9: ("", "32"), 10: ("6", "1 7"), 11: ("2 3 4 55", "47"), 13: ("", "494 495"), 15: ("576 577 578", "579"),
      16: ("572 573 574 575", ""), 17: ("543 544", "545 546"), 19: ("155 156", "157 158"), 20: ("179 180 181", ""),
      21: ("", "589"), 22: ("591 592 593", "595"), 23: ("98", "99"), 24: ("536 537", "538"), 25: ("23 213", ""),
      27: ("76 78 83 84 105", ""), 29: ("146 337", "145 147"), 31: ("71 600", ""), 33: ("3 64 65", ""), 35: ("76", "83"),
      36: ("72 73", ""), 37: ("", "589"), 38: ("20 23", ""), 39: ("", "32"), 41: ("182", ""), 45: ("342", ""), 47: ("316", "")}

def count(judged, known):
    states = {i for s, _ in judged.values() for i in c(s)}
    same = {i for _, p in judged.values() for i in c(p)} - states
    assert states | same <= known, (states | same) - known
    return states, same

def rerun_section(run, crit, first_total):
    path = os.path.join(run, "findings_v2.json")
    if not os.path.exists(path): return []
    v2 = json.load(open(path))
    states, same = count(J2, {x["id"] for x in crit})
    total = states | same
    out = ["## Rerun of the 46 cut-off documents", "",
        f"All {v2['rerun']} answered in full with the limit raised to 32,000 tokens ({v2['still_cut']} still cut off). They added {v2['facts_added']} facts "
        f"({v2['facts']:,} in total). The comparison step was then run again. Rerun cost ${v2['spent_usd']:.2f}.", "",
        "| Run | Findings | Stated | Same issue only | Total of 608 |", "|---|---|---|---|---|"]
    r1 = json.load(open(os.path.join(run, "findings.json")))
    s1, p1 = count(J, {x["id"] for x in crit})
    out += [f"| First (46 documents missing) | {len(r1['findings'])} | {len(s1)} | {len(p1)} | {len(s1 | p1)} ({100 * len(s1 | p1) / len(crit):.1f}%) |",
            f"| Rerun (complete) | {len(v2['findings'])} | {len(states)} | {len(same)} | {len(total)} ({100 * len(total) / len(crit):.1f}%) |",
            f"| Either run | — | — | — | {len(total | s1 | p1)} ({100 * len(total | s1 | p1) / len(crit):.1f}%) |", "",
            f"Matched in the rerun only: {len(total - s1 - p1)}. Matched in the first run only: {len((s1 | p1) - total)}.", "",
            "**Do not credit the whole difference to the 46 documents.** The comparison step is a fresh model answer, and it varies from run to run. "
            "Only 3 of the rerun findings cite any of the 46 documents, so most of the change looks like that variation. "
            "Finding 2 of the rerun also gives $1,182,000 where its other findings and the first run give $1,180,000.", "",
            "### Rerun findings", ""]
    for n, f in enumerate(v2["findings"]):
        s, p = J2.get(n, ("", ""))
        tag = (f"states {', '.join(c(s))}" if s else "") + (("; " if s and p else "") + f"same issue {', '.join(c(p))}" if p else "")
        out += [f"#### {n + 1}. [{f['task']}] {f['title']}", "", f["statement"], "", f"- Criteria: {tag or 'none'}", ""]
    return out

def write_view(run, crit, findings, result, answers, tin, tout, cut, ndocs, nsched, nfacts):
    """The same numbers as 1deal_results.md, as data for the app's results tab."""
    text = {x["id"]: x["match_criteria"] for x in crit}
    def rows(items, judged):
        out = []
        for n, f in enumerate(items):
            s, p = judged.get(n, ("", ""))
            out.append({"n": n + 1, "task": f["task"], "title": f["title"], "statement": f["statement"], "sources": f.get("documents", []),
                        "doc_ids": f.get("doc_ids", []), "states": c(s) if s else [], "same_issue": c(p) if p else []})
        return out
    s1, p1 = count(J, set(text)); s2, p2 = count(J2, set(text))
    v2 = json.load(open(os.path.join(run, "findings_v2.json"))) if os.path.exists(os.path.join(run, "findings_v2.json")) else None
    cited = {i for r in rows(findings, J) + (rows(v2["findings"], J2) if v2 else []) for i in r["states"] + r["same_issue"]}
    view = {"deal": DEAL, "model": result["model"], "criteria_total": len(crit), "documents": ndocs, "schedules": nsched, "facts": nfacts,
            "tokens_in": tin, "tokens_out": tout, "cut_off": cut,
            "baseline": {"name": "Rule checks", "leads": 16, "states": 5, "same_issue": 8},
            "runs": [{"name": "First run (46 documents missing)", "cost": result["spent_usd"], "findings": rows(findings, J), "states": len(s1), "same_issue": len(p1 - s1)}]
                    + ([{"name": "Rerun (all documents; extra cost only)", "cost": v2["spent_usd"], "findings": rows(v2["findings"], J2), "states": len(s2), "same_issue": len(p2 - s2)}] if v2 else []),
            "criteria": {i: text[i] for i in sorted(cited)}}
    json.dump(view, open(os.path.join(run, "results_view.json"), "w"))

def main():
    run = os.path.join(APP, "data", "llm_runs", DEAL)
    result = json.load(open(os.path.join(run, "findings.json")))
    crit = json.load(open(glob.glob(os.path.join(APP, "..", "dealroom_data", "harvey-labs", "tasks", "*", DEAL, "task.json"))[0]))["criteria"]
    findings = result["findings"]
    states = {i for n, (s, _) in J.items() for i in c(s)}
    same = {i for n, (_, p) in J.items() for i in c(p)} - states
    assert states | same <= {x["id"] for x in crit}

    # exact prompts
    schedules, docs = L.load(DEAL)
    first = L.extract_requests(docs)
    saved = {k: os.path.join(run, "responses", L.digest(v) + ".json") for k, v in first.items()}
    assert all(os.path.exists(p) for p in saved.values()), "stage 1 prompts do not match the saved answers"
    answers = {k: json.load(open(p)) for k, p in saved.items()}
    names = {f"doc-{d['id']}": d["name"] for d in docs}
    facts = [(names[k], f) for k, r in sorted(answers.items()) for f in L.parsed(r, "facts")]
    second = L.compare_requests(schedules, facts)
    assert all(os.path.exists(os.path.join(run, "responses", L.digest(v) + ".json")) for v in second.values()), "stage 2 mismatch"
    for name, reqs in (("prompts_stage1.jsonl", first), ("prompts_stage2.jsonl", second)):
        with open(os.path.join(run, name), "w") as f:
            f.writelines(json.dumps({"custom_id": k, "request": v}) + "\n" for k, v in sorted(reqs.items()))
    cut = sum(r["stop_reason"] == "length" for r in answers.values())
    tin = sum(r["usage"].get("prompt_tokens", 0) for r in map(lambda p: json.load(open(p)), glob.glob(os.path.join(run, "responses", "*.json"))))
    tout = sum(r["usage"].get("completion_tokens", 0) for r in map(lambda p: json.load(open(p)), glob.glob(os.path.join(run, "responses", "*.json"))))

    hit = sum(bool(J.get(n)) for n in range(len(findings)))
    out = ["# One-deal result: DeepSeek V4.1 Flash on the gaming deal", "",
        f"Deal `{DEAL}` (Northwind / Palisade). Model `{result['model']}` through Nous Research, 2026-12-14.", "",
        "## Score", "", "| Method | Findings | Criteria stated | Same issue only | Total of 608 | Cost |", "|---|---|---|---|---|---|",
        "| Rule checks (earlier) | 16 leads | 5 | 8 | 13 (2.1%) | free |",
        f"| DeepSeek V4.1 Flash | {len(findings)} | {len(states)} | {len(same)} | {len(states) + len(same)} ({100 * (len(states) + len(same)) / len(crit):.1f}%) | ${result['spent_usd']:.2f} |", "",
        f"{hit} of {len(findings)} findings match at least one criterion; {len(findings) - hit} match none.", "",
        "## Run", "", f"- Documents read: {len(docs)}. Schedules and agreement files compared against: {len(schedules)}.",
        f"- Tokens: {tin:,} in, {tout:,} out. Estimate before running was $1.00; actual ${result['spent_usd']:.2f}.",
        f"- **{cut} of {len(docs)} first-pass answers were cut off** at the length limit and contributed nothing. Rerunning them would need a higher limit.",
        f"- Facts extracted: {len(facts):,}.", "",
        "## How to read the score", "",
        "- Judged by hand by the author of the prompts. Not independent.",
        "- This time I read all 608 criteria against each finding; the rule checks were judged from a shortlist, so the comparison favours this run somewhat.",
        "- Some gaming criteria had appeared in earlier shortlists before the prompts were written. The prompts name no deal facts.",
        "- Findings were not checked against source documents. Several about missing closing papers (officer certificates, FIRPTA, proxy statement) look like documents that simply are not in the data room.",
        "- 'Criteria stated' means the finding text says the fact, not that the fact was verified.", "",
        "## Findings (first run)", ""]
    for n, f in enumerate(findings):
        s, p = J.get(n, ("", ""))
        tag = (f"states {', '.join(c(s))}" if s else "") + (("; " if s and p else "") + f"same issue {', '.join(c(p))}" if p else "")
        out += [f"### {n + 1}. [{f['task']}] {f['title']}", "", f["statement"], "",
                f"- Sources: {', '.join(f['documents']) or 'none given'}", f"- Criteria: {tag or 'none'}", ""]
    out += ["## Files", "", f"- Findings: `review-app/data/llm_runs/{DEAL}/findings.json`",
        f"- Exact prompts: `review-app/data/llm_runs/{DEAL}/prompts_stage1.jsonl` and `prompts_stage2.jsonl`",
        f"- Saved answers (rerun costs nothing): `review-app/data/llm_runs/{DEAL}/responses/`",
        "- Scorecard source: `review-app/scoring/llm_gaming.py`", ""]
    at = out.index("## Findings (first run)")
    out[at:at] = rerun_section(run, crit, len(states | same))
    open(os.path.join(APP, "..", "1deal_results.md"), "w").write("\n".join(out))
    write_view(run, crit, findings, result, answers, tin, tout, cut, len(docs), len(schedules), len(facts))
    print("\n".join(out[:14])); a = out.index("## Rerun of the 46 cut-off documents"); print("\n".join(out[a:a + 14]))

if __name__ == "__main__":
    main()
