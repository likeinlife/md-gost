"""Parse each cell once, retaining physical offsets for editor navigation."""

from collections.abc import Iterator
from dataclasses import dataclass, replace
from itertools import accumulate

from gost_core.markdown.grid import Grid, GridCell
from gost_core.markdown.inlines import Inline, parse_inlines
from gost_core.markdown.pipe_rows import valid_divider

CellNodes = tuple[Inline, ...]
CellMap = dict[tuple[int, int], CellNodes]


def _pipe_line(line: str, cells: list[str], offset: int, row: int) -> CellMap:
    # The pipe parser already handled backticks and escapes. Locate only its exact
    # slices, proceeding left to right even when two cells have identical text.
    cursor = 0
    parsed: CellMap = {}
    for column, source in enumerate(cells):
        start = line.index(source, cursor)
        parsed[row, column] = parse_inlines(source, offset + start)
        cursor = start + len(source)
    return parsed


def pipe_inlines(lines: list[str], rows: list[list[str]]) -> CellMap:
    """Index body and heading cells by logical row, skipping the separator."""
    cells: CellMap = {}
    offset = 0
    row = 0
    for index, line in enumerate(lines):
        if index != 1 or not valid_divider(rows):
            cells.update(_pipe_line(line, rows[index], offset, row))
            row += 1
        offset += len(line) + 1
    return cells


def _remap(node: Inline, offsets: list[int]) -> Inline:
    children = tuple(_remap(child, offsets) for child in node.children)
    end = offsets[node.end - 1] + 1
    return replace(node, start=offsets[node.start], end=end, children=children)


@dataclass
class _Mesh:
    """Relate each character of normalized grid text to the source mesh."""

    lines: list[str]
    starts: list[int]
    grid: Grid
    indent: int

    def parse(self, cell: GridCell) -> CellNodes:
        """Map joined rows of a merged cell back to the original source lines."""
        offsets = list(self._positions(cell))
        return tuple(_remap(node, offsets) for node in parse_inlines(cell.text))

    def _positions(self, cell: GridCell) -> Iterator[int]:
        left = self.indent + self.grid.column_edges[cell.column] + 1
        right = self.indent + self.grid.column_edges[cell.column + cell.colspan]
        started = False
        for row in self._rows(cell):
            fragment = self.lines[row][left:right].strip()
            if started:
                # Grid text joins successive slices with a space at the line break.
                yield self.starts[row] - 1
            if fragment:
                started = True
                yield from self._span(row, left, fragment)

    def _rows(self, cell: GridCell) -> range:
        stop = self.grid.row_edges[cell.row + cell.rowspan]
        return range(cell.offset, stop)

    def _span(self, row: int, left: int, fragment: str) -> range:
        column = self.lines[row].index(fragment, left)
        start = self.starts[row] + column
        return range(start, start + len(fragment))


def grid_inlines(lines: list[str], grid: Grid) -> CellMap:
    """Keep the cell's top-left coordinate for merged rows and columns."""
    widths = (len(line) + 1 for line in lines)
    indent = lines[0].index("+")
    mesh = _Mesh(lines, list(accumulate(widths, initial=0)), grid, indent)
    return {(cell.row, cell.column): mesh.parse(cell) for cell in grid.cells}
