"""DSTU standard indexes used without a registration number."""

import re
from collections.abc import Iterator

from gost_core.markdown import Document

from gost_lint.dstu_text import is_dstu, prose_lines
from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]
STANDARD = re.compile(
    r"(?<![А-Яа-яA-Za-z])(?P<name>ГОСТ|ОСТ|СТО|ТУ)(?![А-Яа-яA-Za-z])"
    r"(?![ \t]*(?:Р[ \t]+)?(?:ИСО[ \t]+)?\d)",
)
NOTE = "«{0}» без регистрационного номера"


@rule("UNIT003", "warning", "индекс стандарта без регистрационного номера")
def bare_standard_index(doc: Document) -> FileIssue:
    """Flag ГОСТ/ОСТ/СТО/ТУ used without a registration number."""
    if not is_dstu(doc):
        return
    for block, offset, text in prose_lines(doc):
        yield from _hits(doc, block.start + offset, text)


def _hits(doc: Document, line: int, text: str) -> FileIssue:
    for found in STANDARD.finditer(text):
        start = found.start()
        end = found.end()
        if not doc.format_scope.editable(line - 1, start, end):
            continue
        note = NOTE.format(found["name"])
        yield line, start + 1, note
