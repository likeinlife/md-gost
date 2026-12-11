"""Recognize $…$ symbols and their order relative to a display formula body."""

from __future__ import annotations

import re

from gost_lint.markdown.syntax import MATH_DELIM

SYMBOL = re.compile(r"\$([^$]+)\$")
ORDER_MIN = 2


def symbols_out_of_order(formula: str, explanation: str) -> bool:
    """Return whether clearly shared $…$ symbols appear out of formula order."""
    explained = unique_symbols(explanation)
    if len(explained) < ORDER_MIN:
        return False
    hits = first_hits(formula.replace(MATH_DELIM, ""), explained)
    known = [symbol for symbol in explained if symbol in hits]
    return len(known) >= ORDER_MIN and not _is_nondecreasing(known, hits)


def unique_symbols(text: str) -> list[str]:
    """Return first-seen $…$ bodies in document order."""
    seen: set[str] = set()
    ordered: list[str] = []
    for found in SYMBOL.finditer(text):
        symbol = found.group(1).strip()
        if not symbol or symbol in seen:
            continue
        seen.add(symbol)
        ordered.append(symbol)
    return ordered


def first_hits(body: str, symbols: list[str]) -> dict[str, int]:
    """Map each symbol to its first index in the formula body, if present."""
    hits: dict[str, int] = {}
    for symbol in symbols:
        index = body.find(symbol)
        if index >= 0:
            hits[symbol] = index
    return hits


def _is_nondecreasing(known: list[str], hits: dict[str, int]) -> bool:
    last = -1
    for symbol in known:
        position = hits[symbol]
        if position < last:
            return False
        last = position
    return True
