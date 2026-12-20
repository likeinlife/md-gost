"""Index the parsed headings in manifest order for editor navigation."""

from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.markdown.refs import LabelSpan

from gost_lint.lsp.marks import Declaration, Mark


def headings(documents: list[Document]) -> Iterator[Declaration]:
    """Yield visible headings with unique automatic identifiers."""
    used: set[str] = set()
    for document in documents:
        for block in document.of_kind("heading"):
            if document.is_prose_position(block.start - 1, 0):
                yield _heading(document, block, used)


def _heading(document: Document, block: Block, used: set[str]) -> Declaration:
    span = _location(block, used)
    bounds = (0, len(block.lines[0]))
    mark = Mark(span, bounds, section=True, chapter=document.path)
    return document, mark, block.heading.text


def _location(block: Block, used: set[str]) -> LabelSpan:
    source = block.heading
    key = source.identifier(used)
    start = source.anchor_start if source.anchor else source.start
    width = len(source.anchor or source.text)
    return LabelSpan(key, block.start - 1, start, start + width)
