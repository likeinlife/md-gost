"""DSTU checks for formula explication wording and symbol order."""

from __future__ import annotations

import re
from collections.abc import Iterator
from itertools import pairwise
from typing import TYPE_CHECKING

from gost_lint.dstu_text import is_dstu
from gost_lint.formula_symbols import symbols_out_of_order
from gost_lint.rules.registry import rule

if TYPE_CHECKING:
    from gost_lint.markdown import Block, Document

FileIssue = Iterator[tuple[int, int, str]]
EXPLANATION_START = re.compile(r"^\s*[Гг]де(?:\s|:)")
EXPLANATION_COLON = re.compile(r"^\s*[Гг]де:")
COMMENT_KIND = "comment"
UNNUMBERED_KIND = "eq_unnumbered"
FORMULA_KIND = "formula"
PARAGRAPH_KIND = "paragraph"
NOISE = frozenset((COMMENT_KIND, UNNUMBERED_KIND))
ORDER_NOTE = (
    "обозначения в экспликации идут не в порядке формулы — "
    "сначала объясняют символ, который в формуле встречается раньше"
)


@rule("EQ007", "warning", "лишнее двоеточие после «где» в экспликации")
def explanation_colon_after_gde(doc: Document) -> FileIssue:
    """Flag «где:» under the DSTU profile; the builder strips the colon in Word."""
    if not is_dstu(doc):
        return
    for block in doc.of_kind(PARAGRAPH_KIND):
        if EXPLANATION_COLON.match(block.lines[0]):
            yield (block.start, 1, "после «где» не ставят двоеточие — пишите «где $a$ — …»")


@rule("EQ008", "warning", "порядок обозначений в экспликации не совпадает с формулой")
def explanation_symbol_order(doc: Document) -> FileIssue:
    """Warn when clearly recognized $…$ symbols are explained out of formula order."""
    if not is_dstu(doc):
        return
    blocks = [block for block in doc.blocks if block.kind not in NOISE]
    for previous, block in pairwise(blocks):
        if _wrong_symbol_order(previous, block):
            yield (block.start, 1, ORDER_NOTE)


def _wrong_symbol_order(previous: Block, block: Block) -> bool:
    if previous.kind != FORMULA_KIND or block.kind != PARAGRAPH_KIND:
        return False
    if EXPLANATION_START.match(block.lines[0]) is None:
        return False
    return symbols_out_of_order(previous.text, "\n".join(block.lines))
