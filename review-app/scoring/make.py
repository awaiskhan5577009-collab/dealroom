"""Build scoring.md from hand judgments of risk leads against each task.json.

judgments.json is keyed by lead id and records the run it was judged on, so this
table can be rebuilt and a changed run is detected. Run: python3 scoring/make.py
"""
import collections, glob, json, os

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS = os.path.join(APP, "..", "dealroom_data", "harvey-labs", "tasks")

# lead number (sorted by deal, check, title) -> (criteria the lead states, criteria on the same issue it does not state)
def ids(*n): return [f"C-{i:03}" for i in n]
JUDGED = {
    1: ([], ids(344, 490)), 11: ([], ids(398, 399)), 30: ([], ids(518, 519)), 31: (ids(380), ids(481, 482, 483, 486, 487)),
    32: ([], ids(484)), 33: ([], ids(53, 54)), 36: ([], ids(512, 513)), 37: ([], ids(511, 513, 486)),
    38: ([], ids(485, 486)), 39: ([], ids(485, 486)), 40: ([], ids(485, 486)), 41: ([], ids(486)),
    42: ([], ids(814, 815)), 43: ([], ids(814, 815, 820, 822)), 44: ([], ids(124, 129)), 45: ([], ids(814, 815, 818, 820)),
    46: ([], ids(815)), 49: ([], ids(318, 319)), 50: ([], ids(374, 383, 386)), 51: (ids(378), ids(374, 377, 381, 383, 386)),
    53: ([], ids(204, 210)), 54: ([], ids(124, 129)), 55: ([], ids(1039, 1045)), 58: ([], ids(67, 73)),
    59: ([], ids(215, 220, 222, 225)), 61: ([], ids(564, 565, 566)), 64: ([], ids(313, 314)),
}

def load():
    with open(os.path.join(APP, "data", "risks.json")) as f: data = json.load(f)
    return data["run"]["run_id"], sorted(data["leads"], key=lambda l: (l["deal"], l["check"], l["title"]))

def main():
    saved = os.path.join(APP, "scoring", "judgments.json")
    run_id, leads = load()
    if not os.path.exists(saved):
        with open(saved, "w") as f:
            json.dump({"run_id": run_id, "judge": "Claude, by hand, shortlist by shared figures, IDs and names",
                       "leads": {l["id"]: {"deal": l["deal"], "check": l["check"], "title": l["title"],
                                           "states": JUDGED.get(n, ([], []))[0], "same_issue": JUDGED.get(n, ([], []))[1]}
                                 for n, l in enumerate(leads)}}, f, indent=1, sort_keys=True)
    with open(saved) as f: j = json.load(f)
    if j["run_id"] != run_id:
        print(f"warning: judged on run {j['run_id']}, current run is {run_id}")

    deals = {p.split(os.sep)[-2]: json.load(open(p))["criteria"] for p in glob.glob(os.path.join(TASKS, "*", "*", "task.json"))}
    states, same, nleads = collections.defaultdict(set), collections.defaultdict(set), collections.Counter()
    checks = collections.defaultdict(lambda: [0, 0])
    for x in j["leads"].values():
        deal = x["deal"] if x["deal"] in deals else next(d for d in deals if d.startswith("review-"))
        states[deal] |= set(x["states"]); same[deal] |= set(x["same_issue"]); nleads[deal] += 1
        checks[x["check"]][0] += 1; checks[x["check"]][1] += bool(x["states"] or x["same_issue"])
    rows, tot = [], collections.Counter()
    for d, crit in sorted(deals.items()):
        known = {c["id"] for c in crit}
        assert (states[d] | same[d]) <= known, (d, (states[d] | same[d]) - known)
        v = (len(crit), nleads[d], len(states[d]), len(same[d] - states[d]))
        tot.update(dict(zip("clsp", v)))
        rows.append(f"| {d} | {v[0]} | {v[1]} | {v[2]} | {v[3]} | {100 * (v[2] + v[3]) / v[0]:.1f}% |")
    out = ["# Risk leads scored against the grading criteria", "", f"Run `{j['run_id']}`. Judge: {j['judge']}.", "",
           "- **States**: the lead's own text would satisfy the criterion.",
           "- **Same issue**: following the lead would reach the fact, but the lead does not state it.", "",
           "| Deal | Criteria | Leads | States | Same issue | Coverage, both |", "|---|---|---|---|---|---|", *rows,
           f"| **Total** | {tot['c']} | {tot['l']} | {tot['s']} | {tot['p']} | {100 * (tot['s'] + tot['p']) / tot['c']:.1f}% |", "",
           "## By check", "", "| Check | Leads | Leads matching any criterion |", "|---|---|---|",
           *[f"| {k} | {n} | {m} |" for k, (n, m) in sorted(checks.items())], "",
           "## Caveats", "",
           "- The builder of the checks also judged them. No independent or model grader was used.",
           "- Candidates were shortlisted by shared figures, IDs and names, so a match worded differently can be missed.",
           "- A criterion is one fact a written report must contain, so a list of leads scores low by construction.",
           "- The criteria have now been read. Tuning the checks against them would make this score meaningless unless some deals are held out.", ""]
    with open(os.path.join(APP, "scoring", "scoring.md"), "w") as f: f.write("\n".join(out))
    print("\n".join(out))

if __name__ == "__main__":
    main()
