"""Pivot-based exact / near / similar duplicate clustering, per file type.

Longest documents go first. Each distinct text joins the most similar existing
pivot (Jaccard of 5-word shingles >= the level's floor) or becomes a new pivot, so every
member is measured against its cluster's original and clusters cannot chain.
"""
import json, sqlite3
from collections import defaultdict
import numpy as np
from common import *

# strict = duplicates only; similar = revised versions; related = shared template or boilerplate
LEVELS = {"strict": 0.8, "similar": 0.5, "related": 0.2}
NEAR = 0.8
BANDS, ROWS = 63, 2

def jaccard(a, b):
    inter = len(np.intersect1d(a, b, assume_unique=True))
    return inter / (len(a) + len(b) - inter) if inter else 0.0

def cluster(docs, floor, near=NEAR):
    """docs: [(id, texthash, md5, words, path, shingles, sig)] -> [[(id, relation, score)]]"""
    groups = defaultdict(list)
    for d in docs:
        groups[d[1]].append(d)
    reps = sorted((sorted(g, key=lambda d: d[4]) for g in groups.values()), key=lambda g: (-g[0][3], g[0][4]))
    buckets, clusters, pivots = defaultdict(list), [], []
    for g in reps:
        _, _, _, words, _, sh, sig = g[0]
        keys = [(b, sig[b * ROWS:(b + 1) * ROWS].tobytes()) for b in range(BANDS)] if words else []
        cands = {c for k in keys for c in buckets.get(k, ())}
        if len(cands) > 40:  # heavy boilerplate: shortlist by signature agreement
            cands = sorted(cands, key=lambda c: -int((pivots[c][1] == sig).sum()))[:40]
        best, score = None, 0.0
        for c in sorted(cands):
            s = jaccard(sh, pivots[c][0])
            if s > score: best, score = c, s
        if best is None or score < floor:
            best, score = len(clusters), 1.0
            clusters.append([])
            pivots.append((sh, sig))
            for k in keys: buckets[k].append(best)
            relation = "original"
        else:
            relation = "near" if score >= near else "similar" if score >= 0.5 else "related"
        clusters[best].append((g[0][0], relation, score))
        clusters[best].extend((d[0], "exact", score) for d in g[1:])
    return clusters

if __name__ == "__main__":
    db = sqlite3.connect(DB)
    db.executescript("drop table if exists members; create table members(level, doc integer, type, cluster integer, pos integer, relation, score real)")
    for t in TYPES:
        docs = [(i, th, md5, json.loads(f)["words"], p, np.frombuffer(sh, np.uint64), np.frombuffer(sig, np.uint32))
                for i, th, md5, f, p, sh, sig in db.execute("select id, texthash, md5, features, path, shingles, sig from docs where type=?", (t,))]
        for level, floor in LEVELS.items():
            out = cluster(docs, floor)
            out.sort(key=lambda c: (-len(c), c[0][0]))
            for n, c in enumerate(out, 1):
                db.executemany("insert into members values(?,?,?,?,?,?,?)",
                               [(level, d, t, n, pos, rel, s) for pos, (d, rel, s) in enumerate(c)])
            multi = [c for c in out if len(c) > 1]
            rel = defaultdict(int)
            for c in out:
                for _, r, _ in c: rel[r] += 1
            print(f"{level:8} {t}: {len(docs)} docs, {len(multi)} clusters with 2+ ({sum(map(len, multi))} docs), largest {max(map(len, out), default=0)}, {dict(rel)}", flush=True)
    db.execute("create index members_cluster on members(level, type, cluster)")
    db.commit()
