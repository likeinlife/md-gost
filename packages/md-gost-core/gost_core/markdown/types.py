"""Common block and section types for the Markdown document model."""

from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import cached_property
from itertools import accumulate
from typing import Any

from gost_core.markdown.headings import HeadingSource
from gost_core.markdown.inlines import Inline, parse_inlines
from gost_core.markdown.list_items import list_items
from gost_core.markdown.syntax import APPENDIX_HEADING
from gost_core.markdown.table_inlines import CellMap, grid_inlines, pipe_inlines


def _line_starts(lines: list[str]) -> list[int]:
    widths = (len(line) + 1 for line in lines)
    return list(accumulate(widths, initial=0))


@dataclass
class Block:
    """Represent Block."""

    kind: str
    start: int
    end: int
    lines: list[str]
    meta: dict[str, Any] = field(default_factory=dict)
    _starts: list[int] | None = field(default=None, init=False, repr=False, compare=False)

    @property
    def text(self) -> str:
        """Handle text."""
        return "\n".join(self.lines)

    @cached_property
    def table_cells(self) -> CellMap:
        """Map logical table addresses to the shared cell syntax nodes."""
        if self.kind != "table":
            return {}
        grid = self.meta.get("grid")
        if grid is not None:
            return grid_inlines(self.lines, grid)
        return pipe_inlines(self.lines, self.meta["rows"])

    @property
    def heading(self) -> HeadingSource:
        """Return the parsed ATX title and attributes of a heading block."""
        return self.meta["heading"]

    @cached_property
    def inlines(self) -> tuple[Inline, ...]:
        """Share the exact same syntax nodes across consumers of a source snapshot."""
        if self.kind == "heading":
            return parse_inlines(self.heading.text, self.heading.start)
        if self.kind == "list":
            return tuple(list_items(self.lines))
        if self.kind == "table":
            return tuple(node for cell in self.table_cells.values() for node in cell)
        if self.kind != "paragraph":
            return ()
        start = self.meta.get("content_start", 0)
        end = self.meta.get("content_end")
        return parse_inlines(self.text[start:end], start)

    @property
    def level(self) -> int:
        """Handle level."""
        return self.meta.get("level", 0)

    @property
    def is_appendix(self) -> bool:
        """Return whether appendix."""
        title = self.meta.get("title", "")
        return self.level == 1 and APPENDIX_HEADING.match(title) is not None

    def inline_locations(self, kind: str) -> Iterator[tuple[Inline, int, int]]:
        """Locate the first character of a nested node in zero-based source coordinates."""
        if not self.inlines:
            return
        if self._starts is None:
            self._starts = _line_starts(self.lines)
        starts = self._starts
        for root in self.inlines:
            for node in root.walk(kind):
                row = bisect_right(starts, node.start) - 1
                column = node.start - starts[row]
                yield node, self.start - 1 + row, column


Section = tuple[Block, list[Block]]
