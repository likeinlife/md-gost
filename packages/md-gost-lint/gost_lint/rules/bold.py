"""Check that body prose does not use bold emphasis."""

from collections.abc import Iterator

from gost_core.markdown import Block, Document

from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]
PREVIEW_LENGTH = 30
NON_PROSE = ("code", "diagram", "listing", "heading", "comment", "formula")


@rule("STYLE001", "error", "жирный шрифт в основном тексте")
def bold_in_body(doc: Document) -> FileIssue:
    """Handle bold in body."""
    for block in doc.blocks:
        if block.kind not in NON_PROSE:
            yield from _bold_in_block(block)


def _bold_in_block(block: Block) -> FileIssue:
    for node, line, column in block.inline_locations("strong"):
        if _is_table_header(block, line + 1 - block.start):
            continue
        excerpt = node.text[:PREVIEW_LENGTH]
        message = f"жирный «{excerpt}» — выделение допустимо только в заголовках"
        yield line + 1, column + 1, message


def _is_table_header(block: Block, offset: int) -> bool:
    grid = block.meta.get("grid")
    if block.kind != "table":
        return False
    if grid is None:
        return offset == 0
    return bool(offset < grid.header_offset)
