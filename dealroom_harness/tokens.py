"""Deterministic token estimation (mirrors cs329z_hw1/tokens.py: 4 chars per token)."""

from __future__ import annotations

from typing import Mapping, Sequence


def count_tokens(text: str) -> int:
    if not text:
        return 0
    return (len(text) + 3) // 4


def count_message_tokens(messages: Sequence[Mapping[str, str]]) -> int:
    total = 0
    for msg in messages:
        total += 4  # message framing overhead
        total += count_tokens(str(msg.get("role", "")))
        total += count_tokens(str(msg.get("content", "")))
    return total
