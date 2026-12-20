"""Held-out score for the document-comparison checks. Judgments made by hand after the code was frozen."""
import collections, glob, hashlib, json, os

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def c(*n): return [f"C-{i:03}" for i in n]
# lead number (held-out comparison leads sorted by deal, check, title, detail) -> (states, same issue)
JUDGED = {7: (c(267), c(269)), 9: ([], c(309, 311)), 12: (c(604), c(605)), 13: ([], c(541, 543)), 20: ([], c(634)), 21: ([], c(634)),
    22: (c(244), c(243, 265)), 23: ([], c(260)), 27: (c(2), c(45, 46)), 28: (c(103), []), 29: (c(526), c(528)), 31: (c(79), c(74, 77)),
    32: ([], c(590, 591)), 33: (c(211), c(212)), 37: (c(526), c(528)), 43: ([], c(24)), 50: (c(18), c(15, 17)), 57: ([], c(4)),
    64: ([], c(290, 492)), 70: ([], c(203)), 77: ([], c(290)), 80: (c(223), c(202, 222)), 83: (c(157), []), 85: ([], c(430)),
    88: ([], c(430)), 94: ([], c(427)), 95: (c(147), c(145)), 105: ([], c(68, 69)), 117: (c(628), c(632)), 119: (c(609), []),
    120: (c(776), []), 123: ([], c(204, 205)), 128: (c(165, 163), c(164)), 129: ([], c(776)), 131: ([], c(776))}

def main():
    split = json.load(open(os.path.join(APP, "scoring", "split.json")))
    data = json.load(open(os.path.join(APP, "data", "risks.json")))
    path = os.path.join(APP, "scoring", "heldout_judgments.json")
    held = split["held_out"]
    if not os.path.exists(path):
        leads = sorted((l for l in data["leads"] if l["deal"] in held and l["check"] in ("consent", "expired", "omitted", "gap")),
                       key=lambda l: (l["deal"], l["check"], l["title"], l["detail"]))
        json.dump({"run_id": data["run"]["run_id"], "leads": {l["id"]: {"deal": l["deal"], "check": l["check"], "title": l["title"],
                   "states": JUDGED.get(n, ([], []))[0], "same_issue": JUDGED.get(n, ([], []))[1]} for n, l in enumerate(leads)}},
                  open(path, "w"), indent=1, sort_keys=True)
    j = json.load(open(path))
    frozen = open(os.path.join(APP, "scoring", "frozen.sha256")).read()
    unchanged = all(hashlib.sha256(open(os.path.join(APP, p), "rb").read()).hexdigest() in frozen for p in ("pipeline/compare_docs.py", "pipeline/risks.py"))
    deals = {d: json.load(open(glob.glob(os.path.join(APP, "..", "dealroom_data", "harvey-labs", "tasks", "*", d, "task.json"))[0]))["criteria"] for d in held}
    rows, tot = [], collections.Counter()
    checks = collections.defaultdict(lambda: [0, 0])
    for d, crit in sorted(deals.items()):
        mine = [x for x in j["leads"].values() if x["deal"] == d]
        states = {i for x in mine for i in x["states"]}
        same = {i for x in mine for i in x["same_issue"]} - states
        assert states | same <= {x["id"] for x in crit}, (d, (states | same) - {x["id"] for x in crit})
        hit = sum(bool(x["states"] or x["same_issue"]) for x in mine)
        tot.update(c=len(crit), l=len(mine), h=hit, s=len(states), p=len(same))
        rows.append(f"| {d} | {len(crit)} | {len(mine)} | {hit} | {len(states)} | {len(same)} | {100 * (len(states) + len(same)) / len(crit):.1f}% |")
        for x in mine:
            checks[x["check"]][0] += 1; checks[x["check"]][1] += bool(x["states"] or x["same_issue"])
    out = ["# Held-out score: document-comparison checks", "",
           f"Run `{j['run_id']}`. Code {'unchanged since' if unchanged else 'CHANGED since'} it was frozen (scoring/frozen.sha256), before the held-out criteria were opened for scoring.",
           "Split and rule: scoring/split.json. The earlier checks matched no criteria on these six deals.", "",
           "| Deal | Criteria | New leads | Leads matching | States | Same issue | Coverage |", "|---|---|---|---|---|---|---|", *rows,
           f"| **Total** | {tot['c']} | {tot['l']} | {tot['h']} | {tot['s']} | {tot['p']} | {100 * (tot['s'] + tot['p']) / tot['c']:.1f}% |", "",
           "| Check | Leads | Matching |", "|---|---|---|", *[f"| {k} | {n} | {m} |" for k, (n, m) in sorted(checks.items())], "",
           "## Caveats", "",
           "- Judged by hand by the author of the checks, from a keyword shortlist and searches by name.",
           "- A few oil-gas and sports criteria had appeared in earlier shortlists, so those two deals are not perfectly unseen.",
           "- Several counterparty names are extracted badly (for example 'Landlord, and Cottonwood Retail Operations, LLC').",
           "- Do not tune the checks against these six deals and reuse this score.", ""]
    open(os.path.join(APP, "scoring", "heldout.md"), "w").write("\n".join(out))
    print("\n".join(out))

if __name__ == "__main__":
    main()
