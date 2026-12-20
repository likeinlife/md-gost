"""Preserve source delimiters while exposing the inline body of each paragraph."""

import re

from gost_core.markdown.types import Block

CUSTOM = re.compile(r'^:::+\s*\{custom-style="(GOST\w+)"\}\s*$')
FOOTNOTE = re.compile(r"^\[\^([^\]]+)\]:\s+(?=\S)")


def paragraph_block(lines: list[str], start: int, end: int) -> Block:
    """Identify footnote definitions and the boundaries of a styled division."""
    block = Block("paragraph", start + 1, end, lines[start:end])
    note = FOOTNOTE.match(block.lines[0])
    if note:
        block.meta["note"] = note[1]
        block.meta["content_start"] = note.end()
        return block
    opening = CUSTOM.match(block.lines[0])
    if opening:
        block.meta["style"] = opening[1]
        block.meta["content_start"] = len(block.lines[0]) + 1
    if block.lines[-1].strip() == ":::":
        block.meta["close_style"] = True
        closing_width = len(block.lines[-1]) + 1
        block.meta["content_end"] = max(0, len(block.text) - closing_width)
    return block
