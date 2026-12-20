"""Table shape checks for pipe and grid tables."""

from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.markdown.grid import Grid
from gost_core.markdown.pipe_rows import valid_divider

from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]


@rule("STYLE005", "error", "рассогласованная таблица")
def table_shape(doc: Document) -> FileIssue:
    """Handle table shape."""
    for block in doc.of_kind("table"):
        grid: Grid | None = block.meta.get("grid")
        if grid is not None:
            yield from _grid_shape_issues(block, grid)
            continue
        yield from _pipe_shape_issues(block)


def _grid_shape_issues(block: Block, grid: Grid) -> FileIssue:
    for offset, column, message in grid.errors:
        yield (block.start + offset, column, message)


def _pipe_shape_issues(block: Block) -> FileIssue:
    rows = block.meta["rows"]
    if not valid_divider(rows):
        offset = 1 if len(rows) > 1 else 0
        yield (block.start + offset, 1, "после заголовка нужен разделитель для каждой колонки")
    for offset, row in enumerate(rows[2:], start=2):
        yield from _row_shape_issues(block, row, offset)


def _row_shape_issues(block: Block, row: list[str], offset: int) -> FileIssue:
    width = len(block.meta["rows"][0])
    if len(row) != width:
        message = f"в строке {len(row)} ячеек, в заголовке {width}"
        yield (block.start + offset, 1, message)
    elif offset and not any(cell.strip() for cell in row):
        yield (block.start + offset, 1, "полностью пустая строка таблицы")
