"""Exact Okapi BM25 inverted index (k1=1.5, b=0.75, Lucene IDF)."""

from __future__ import annotations

import heapq
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from dealroom_harness.tokenizer import tokenize

K1 = 1.5
B = 0.75


@dataclass
class BM25Index:
    n_docs: int
    avgdl: float
    doc_norm: List[float]
    postings: Dict[str, List[Tuple[int, int]]]
    idf: Dict[str, float]


def build_bm25(docs: List[str]) -> BM25Index:
    """Build an Okapi BM25 inverted index over `docs`.

    Empty documents are counted in `n_docs` and `avgdl` (contributing length 0).
    """
    n_docs = len(docs)
    postings: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
    doc_lengths: List[int] = [0] * n_docs
    total_len = 0

    for doc_id, text in enumerate(docs):
        if not text:
            continue
        tokens = tokenize(text)
        dl = len(tokens)
        doc_lengths[doc_id] = dl
        total_len += dl
        if dl:
            for term, tf in Counter(tokens).items():
                postings[term].append((doc_id, tf))

    avgdl = (total_len / n_docs) if n_docs > 0 else 0.0
    if avgdl > 0.0:
        inv_avgdl = B / avgdl
        base = 1.0 - B
        doc_norm = [K1 * (base + inv_avgdl * dl) for dl in doc_lengths]
    else:
        doc_norm = [0.0] * n_docs

    idf = {
        term: math.log(1.0 + (n_docs - len(plist) + 0.5) / (len(plist) + 0.5))
        for term, plist in postings.items()
    }
    return BM25Index(
        n_docs=n_docs,
        avgdl=avgdl,
        doc_norm=doc_norm,
        postings=dict(postings),
        idf=idf,
    )


def search_bm25(index: Any, query: str, k: int = 8) -> List[Tuple[int, float]]:
    """Return top-`k` `(doc_id, score)` pairs using distinct query terms.

    Ties are broken deterministically by lower `doc_id`.
    """
    if k <= 0 or index.n_docs == 0 or index.avgdl == 0.0 or not query:
        return []
    terms = set(tokenize(query))
    if not terms:
        return []

    scores: Dict[int, float] = defaultdict(float)
    k1_plus_1 = K1 + 1.0
    doc_norm = index.doc_norm
    postings = index.postings
    idf = index.idf

    for term in terms:
        plist = postings.get(term)
        if not plist:
            continue
        term_idf = idf[term]
        for doc_id, tf in plist:
            scores[doc_id] += term_idf * (tf * k1_plus_1) / (tf + doc_norm[doc_id])

    if not scores:
        return []

    top = heapq.nsmallest(k, scores.items(), key=lambda pair: (-pair[1], pair[0]))
    return [(doc_id, float(score)) for doc_id, score in top]
