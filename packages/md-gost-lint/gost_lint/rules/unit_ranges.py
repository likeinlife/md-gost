"""DSTU numeric ranges and unit products in prose."""

import re
from collections.abc import Iterator

from gost_core.markdown import Document

from gost_lint.dstu_text import is_dstu, prose_lines
from gost_lint.rules.registry import rule
from gost_lint.unit_names import NUMBER, UNIT_RE

FileIssue = Iterator[tuple[int, int, str]]
RANGE = re.compile(
    rf"от[ \t]+(?P<a>{NUMBER})[ \t]*(?P<u>{UNIT_RE})[ \t]+до[ \t]+"
    rf"(?P<b>{NUMBER})[ \t]*(?P=u)",
)
PRODUCT = re.compile(
    rf"(?<![\wа-яёА-ЯЁ])(?P<a>{UNIT_RE})[ \t]*[xх][ \t]*(?P<b>{UNIT_RE})"
    rf"(?![\wа-яёА-ЯЁ])",
)
RANGE_NOTE = "«{0}» — укажите единицу один раз: «{1}»"
RANGE_TIP = "от {0} до {1} {2}"
PRODUCT_NOTE = "«{0}» — нужна средняя точка: «{1}»"
PRODUCT_TIP = "{0}·{1}"


@rule("UNIT004", "warning", "единица повторяется в диапазоне «от … до …»")
def repeated_range_unit(doc: Document) -> FileIssue:
    """Suggest writing the unit once after the final value of a range."""
    if not is_dstu(doc):
        return
    for block, offset, text in prose_lines(doc):
        yield from _range_hits(doc, block.start + offset, text)


@rule("UNIT005", "warning", "произведение единиц через «х» вместо средней точки")
def product_times_sign(doc: Document) -> FileIssue:
    """Flag unambiguous unit products written with x/х instead of ·."""
    if not is_dstu(doc):
        return
    for block, offset, text in prose_lines(doc):
        yield from _product_hits(doc, block.start + offset, text)


def _range_hits(doc: Document, line: int, text: str) -> FileIssue:
    for found in RANGE.finditer(text):
        if doc.format_scope.editable(line - 1, found.start(), found.end()):
            tip = RANGE_TIP.format(found["a"], found["b"], found["u"])
            note = RANGE_NOTE.format(found.group(0), tip)
            yield line, found.start() + 1, note


def _product_hits(doc: Document, line: int, text: str) -> FileIssue:
    for found in PRODUCT.finditer(text):
        if doc.format_scope.editable(line - 1, found.start(), found.end()):
            tip = PRODUCT_TIP.format(found["a"], found["b"])
            note = PRODUCT_NOTE.format(found.group(0), tip)
            yield line, found.start() + 1, note
