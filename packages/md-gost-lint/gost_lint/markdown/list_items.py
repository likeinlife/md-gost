"""Preserve list markers and wrapped item bodies in source coordinates."""

from collections.abc import Iterator

from gost_lint.markdown.inlines import Inline, parse_inlines
from gost_lint.markdown.syntax import LIST_ITEM


def list_items(lines: list[str]) -> Iterator[Inline]:
    """Group continuation lines with their item before recognizing inline syntax."""
    start = 0
    position = 0
    for index, line in enumerate(lines):
        if index and LIST_ITEM.match(line):
            source = "\n".join(lines[start:index])
            yield _entry(source.rstrip(), position)
            position += len(source) + 1
            start = index
    yield _entry("\n".join(lines[start:]).rstrip(), position)


def _entry(source: str, position: int) -> Inline:
    marker, body = source.split(maxsplit=1)
    end = position + len(source)
    nodes = parse_inlines(body, end - len(body))
    return Inline("item", body, position, end, nodes, marker)
