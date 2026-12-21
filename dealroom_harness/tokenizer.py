"""Tokenizer shared by BM25 and snippet matching (preserves legal/permit IDs + sub-parts)."""

from __future__ import annotations

import re
from typing import List

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.:/_-][a-z0-9]+)*")


def tokenize(text: str) -> List[str]:
    """Lowercase alphanumeric tokenizer preserving compound IDs (UTH-0441, DE-EM-0005523,
    2:24-cv-00187, 4.5(a)) while also emitting split sub-tokens for high lexical recall."""
    if not text:
        return []
    raw = TOKEN_RE.findall(text.lower())
    out: List[str] = []
    for tok in raw:
        out.append(tok)
        if any(sep in tok for sep in ("-", ".", "_", "/", ":")):
            parts = [p for p in re.split(r"[-._/:]+", tok) if p]
            if len(parts) > 1:
                out.extend(parts)
    return out
