"""Prose lines scanned by DSTU technical-prose rules."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from gost_lint.markdown.refs import strip_code
from gost_lint.profile import Profile

if TYPE_CHECKING:
    from collections.abc import Iterator

    from gost_lint.markdown import Block, Document
    from gost_lint.markdown.grid import Grid

SKIP = frozenset(
    (
        "code",
        "diagram",
        "listing",
        "comment",
        "bib_marker",
        "formula",
        "eq_marker",
        "eq_unnumbered",
    ),
)
EXPLANATION = re.compile(r"^\s*[Гг]де(?:\s|:)")


def is_dstu(doc: Document) -> bool:
    """Return whether the chapter uses the DSTU 2026 profile."""
    return doc.profile == Profile.DSTU


def prose_lines(doc: Document) -> Iterator[tuple[Block, int, str]]:
    """Yield block, line offset and code-stripped text for DSTU prose checks."""
    for block in doc.blocks:
        if block.kind in SKIP:
            continue
        for offset, line in enumerate(block.lines):
            yield block, offset, strip_code(line)


def header_row(block: Block, offset: int) -> bool:
    """Return whether the table row is a header (units may stand alone there)."""
    if block.kind != "table":
        return False
    grid: Grid | None = block.meta.get("grid")
    if grid is None:
        return offset == 0
    return offset < grid.header_offset


def explanation(block: Block) -> bool:
    """Return whether the paragraph is a formula explication starting with «где»."""
    if block.kind != "paragraph":
        return False
    return EXPLANATION.match(block.lines[0]) is not None
