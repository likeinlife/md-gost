"""Non-breaking spaces between a number and a recognized unit."""

import re
from collections.abc import Iterator

from gost_core.markdown import Document
from gost_core.profile import Profile

from gost_lint.repairs import Repair
from gost_lint.unit_names import NBSP, NUMBER, UNIT_RE

UNIT_SPACE = "UNIT001"
MESSAGE = "между числом и единицей нужен неразрывный пробел"
GAP = "gap"
PAIR = re.compile(
    rf"(?P<num>{NUMBER})(?P<{GAP}>[ \t{NBSP}]*)(?P<unit>%|°[CС]|{UNIT_RE})"
    rf"(?![\wа-яёА-ЯЁ°])",
)


def unit_repairs(doc: Document) -> Iterator[Repair]:
    """Yield safe NBSP repairs for number–unit pairs under the DSTU profile."""
    if doc.profile != Profile.DSTU:
        return
    scope = doc.format_scope
    for number, line in enumerate(doc.lines):
        if number not in scope.verbatim and number not in scope.blocked:
            yield from _line_repairs(doc, number, line)


def _gap_span(match: re.Match[str]) -> tuple[int, int] | None:
    gap = match[GAP]
    if gap == NBSP:
        return None
    if gap:
        return match.start(GAP), match.end(GAP)
    at = match.start("unit")
    return at, at


def _line_repairs(doc: Document, number: int, line: str) -> Iterator[Repair]:
    for match in PAIR.finditer(line):
        span = _gap_span(match)
        if span is None:
            continue
        start, end = span
        probe = end if end > start else start + 1
        if doc.format_scope.editable(number, start, probe):
            yield Repair(UNIT_SPACE, number, start, end, NBSP, MESSAGE)
