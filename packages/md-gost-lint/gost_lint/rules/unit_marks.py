"""DSTU quantity signs used without a numeric value."""

import re
from collections.abc import Iterator

from gost_lint.dstu_text import explanation, header_row, is_dstu, prose_lines
from gost_lint.markdown import Document
from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]
BARE_PERCENT = re.compile(r"(?<!\d)(?<!\d[ \t\u00a0])%")
BARE_NUMERO = re.compile(r"№(?![ \t\u00a0]*\d)")
BARE_COMPARE = re.compile(r"(?<!\d)(?<!\d[ \t\u00a0])(?:<=|>=|[<>≤≥≠])(?![ \t\u00a0]*\d)")
NOTE = "«{0}» — знак {1} без числа"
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
