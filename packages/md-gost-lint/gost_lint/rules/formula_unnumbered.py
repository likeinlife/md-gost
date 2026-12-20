"""Unnumbered display-computation markers."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import pairwise
from typing import TYPE_CHECKING

from gost_core.markdown.adjacent_blocks import with_next

from gost_lint.rules.registry import ERROR_LEVEL, rule

if TYPE_CHECKING:
    from gost_core.markdown import Block, Document

FileIssue = Iterator[tuple[int, int, str]]
COMMENT_KIND = "comment"
UNNUMBERED_KIND = "eq_unnumbered"
MARKER_KIND = "eq_marker"
FORMULA_KIND = "formula"
PAIR = frozenset((MARKER_KIND, UNNUMBERED_KIND))


@rule("EQ005", ERROR_LEVEL, "ненумеруемая формула совмещена с меткой #eq:")
def unnumbered_with_label(doc: Document) -> FileIssue:
    """Reject <!-- {.unnumbered} --> next to a citable #eq: marker."""
    blocks = [block for block in doc.blocks if block.kind != COMMENT_KIND]
    for previous, block in pairwise(blocks):
        if {previous.kind, block.kind} != PAIR:
            continue
        yield (_pair_line(previous, block), 1, _pair_message())


def _pair_line(previous: Block, block: Block) -> int:
    if block.kind == UNNUMBERED_KIND:
        return block.start
    return previous.start


def _pair_message() -> str:
    return (
        "<!-- {.unnumbered} --> нельзя сочетать с меткой #eq: — "
        "ненумеруемое вычисление не получает ссылочный номер"
    )


@rule("EQ006", ERROR_LEVEL, "маркер {.unnumbered} оторван от формулы")
def unnumbered_not_before_formula(doc: Document) -> FileIssue:
    """Require <!-- {.unnumbered} --> to sit immediately before $$...$$."""
    blocks = [block for block in doc.blocks if block.kind != COMMENT_KIND]
    for block, next_block in with_next(blocks):
        if block.kind != UNNUMBERED_KIND:
            continue
        if next_block is not None and next_block.kind == FORMULA_KIND:
            continue
        yield (
            block.start,
            1,
            (
                "после <!-- {.unnumbered} --> нет формулы $$…$$ — "
                "признак ненумеруемого вычисления должен стоять непосредственно перед ней"
            ),
        )
