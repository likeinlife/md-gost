"""DSTU quantity signs used without a numeric value, and diameter glyphs."""

import re
from collections.abc import Iterator

from gost_core.markdown import Document

from gost_lint.dstu_text import explanation, header_row, is_dstu, prose_lines
from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]
BARE_PERCENT = re.compile(r"(?<!\d)(?<!\d[ \t\u00a0])%")
BARE_NUMERO = re.compile(r"№(?![ \t\u00a0]*\d)")
BARE_COMPARE = re.compile(r"(?<!\d)(?<!\d[ \t\u00a0])(?:<=|>=|[<>≤≥≠])(?![ \t\u00a0]*\d)")
DIAMETER = re.compile(r"[∅⌀Øø]")
NOTE = "«{0}» — знак {1} без числа"
DIAMETER_NOTE = "«{0}» — используйте слово «диаметр»"
PATTERNS = (
    (BARE_PERCENT, "%"),
    (BARE_NUMERO, "№"),
    (BARE_COMPARE, "сравнения"),
)


@rule("UNIT002", "warning", "знак %, № или сравнения без числового значения")
def bare_quantity_signs(doc: Document) -> FileIssue:
    """Flag %, № and comparison signs that are not tied to a number."""
    if not is_dstu(doc):
        return
    for block, offset, text in prose_lines(doc):
        if header_row(block, offset) or explanation(block):
            continue
        yield from _hits(doc, block.start + offset, text)


@rule("UNIT006", "warning", "знак диаметра вместо слова «диаметр»")
def diameter_sign(doc: Document) -> FileIssue:
    """Flag ∅/⌀/Ø/ø in prose; do not auto-replace (sense may differ)."""
    if not is_dstu(doc):
        return
    for block, offset, text in prose_lines(doc):
        yield from _diameter_hits(doc, block.start + offset, text)


def _hits(doc: Document, line: int, text: str) -> FileIssue:
    for pattern, label in PATTERNS:
        yield from _pattern_hits(doc, line, text, pattern, label)


def _pattern_hits(
    doc: Document,
    line: int,
    text: str,
    pattern: re.Pattern[str],
    label: str,
) -> FileIssue:
    for found in pattern.finditer(text):
        start = found.start()
        end = found.end()
        if not doc.format_scope.editable(line - 1, start, end):
            continue
        note = NOTE.format(found.group(0), label)
        yield line, start + 1, note


def _diameter_hits(doc: Document, line: int, text: str) -> FileIssue:
    for found in DIAMETER.finditer(text):
        start = found.start()
        end = found.end()
        if not doc.format_scope.editable(line - 1, start, end):
            continue
        yield line, start + 1, DIAMETER_NOTE.format(found.group(0))
