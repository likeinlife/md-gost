"""Shared row views for pipe and grid tables used by STYLE006."""

import re
from dataclasses import dataclass

from gost_core.markdown import Block
from gost_core.markdown.grid import Grid

from gost_lint.rules.table_shape import SEPARATOR_ROW

CELL_NUMBER = re.compile(r"^(?P<num>\d+)[.)]\s+\S.*$")
RowPosition = tuple[int, list[str]]
NumberedCell = tuple[int, re.Match[str]]
PREVIEW_LENGTH = 40
MINIMUM_NUMBERED = 2


@dataclass
class TableRows:
    """Body rows and header labels of a Markdown table."""

    rows: list[RowPosition]
    width: int
    headers: list[str]

    @classmethod
    def from_block(cls, block: Block) -> "TableRows":
        """Build from block."""
        grid: Grid | None = block.meta.get("grid")
        if grid is not None:
            return _grid_rows(grid)
        return _pipe_rows(block)

    def issue_for_column(self, block: Block, column: int) -> tuple[int, int, str] | None:
        """Return the legacy in-cell numbering issue for one column."""
        numbered_start = _numbered_column_start(self.rows, column)
        if numbered_start is None:
            return None
        offset, match = numbered_start
        excerpt = match.group(0)[:PREVIEW_LENGTH]
        message = f"«{excerpt}» — номер строки набран внутри ячейки; "
        return (
            block.start + offset,
            1,
            f"{message}под нумерацию заводят отдельную колонку «№»",
        )


def _pipe_rows(block: Block) -> TableRows:
    source = block.meta["rows"]
    if not source:
        return TableRows([], 0, [])
    body = [
        (offset, row)
        for offset, (row, line) in enumerate(zip(source, block.lines, strict=True))
        if offset and not SEPARATOR_ROW.match(line.strip())
    ]
    return TableRows(body, len(source[0]), list(source[0]))


def _grid_rows(grid: Grid) -> TableRows:
    if grid.errors:
        return TableRows([], grid.columns, [])
    return TableRows(_grid_body(grid), grid.columns, _grid_headers(grid))


def _grid_headers(grid: Grid) -> list[str]:
    headers = ["" for _ in range(grid.columns)]
    for cell in grid.cells:
        if cell.offset <= grid.header_offset and cell.row == 0:
            headers[cell.column] = cell.text
    return headers


def _grid_body(grid: Grid) -> list[RowPosition]:
    grouped: dict[int, RowPosition] = {}
    for cell in grid.cells:
        if cell.offset <= grid.header_offset:
            continue
        if cell.row not in grouped:
            empty = ["" for _ in range(grid.columns)]
            grouped[cell.row] = (cell.offset, empty)
        grouped[cell.row][1][cell.column] = cell.text
    return list(grouped.values())


def _numbered_column_start(rows: list[RowPosition], column: int) -> NumberedCell | None:
    numbered = [
        numbered_cell for row in rows if (numbered_cell := _numbered_cell(row, column)) is not None
    ]
    if len(numbered) < MINIMUM_NUMBERED:
        return None
    if len(numbered) * 2 <= len(rows):
        return None
    found_numbers = [int(match.group("num")) for _, match in numbered]
    if found_numbers != list(range(1, len(numbered) + 1)):
        return None
    return numbered[0]


def _numbered_cell(row: RowPosition, column: int) -> NumberedCell | None:
    offset, cells = row
    if column >= len(cells):
        return None
    match = CELL_NUMBER.match(cells[column])
    if match:
        return (offset, match)
    return None
