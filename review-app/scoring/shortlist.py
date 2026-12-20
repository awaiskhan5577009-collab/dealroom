"""Shortlist grading criteria that might match each comparison lead (for hand judging)."""
import collections, glob, json, math, os, re, sys
H = json.load(open("scoring/split.json"))["held_out"]
L = json.load(open("data/risks.json"))["leads"]
leads = sorted((l for l in L if l["deal"] in H and l["check"] in ("consent", "expired", "omitted", "gap")),
               key=lambda l: (l["deal"], l["check"], l["title"], l["detail"]))
crit = {d: json.load(open(glob.glob(f"../dealroom_data/harvey-labs/tasks/*/{d}/task.json")[0]))["criteria"] for d in H}
STOP = set("the a an of to and or in on for that states report memo pass if is was were be has have had not no with by from at as this its it any are does did concludes identifies fail".split())
words = lambda s: {w for w in re.findall(r"[a-z0-9][a-z0-9.,/-]*[a-z0-9]", s.lower()) if w not in STOP}
idf = {}
for d, cs in crit.items():
    df = collections.Counter(w for c in cs for w in words(c["match_criteria"]))
    idf[d] = {w: math.log(len(cs) / n) for w, n in df.items()}
for n, l in enumerate(leads):
    text = l["title"] + " " + l["detail"].split(" says: ")[-1] + " " + l["keys"].get("party", "") + " " + l["keys"].get("matter", "")
    w = words(text)
    scored = sorted(((sum(idf[l["deal"]].get(x, 0) for x in w & words(c["match_criteria"])), c["id"], c["match_criteria"]) for c in crit[l["deal"]]), key=lambda s: (-s[0], s[1]))
    short = l["detail"]
    if l["check"] == "consent": short = l["keys"]["party"] + " | " + l["evidence"][0]["name"][:60]
    elif l["check"] != "gap": short = l["title"].split(": ", 1)[1] + " | " + l["evidence"][0]["name"][:60]
    print(f"#{n} {l['deal'][:6]} {l['check']}: {short[:230]}")
    for s, i, m in scored[:3]:
        if s >= 9: print(f"    {i} {m.replace('PASS if the ', '').replace('report states that ', '').replace('memo states that ', '')[:150]}")
