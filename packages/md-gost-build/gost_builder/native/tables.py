"""Emit pipe and grid tables using the same cells the source linter checked."""

from docx.document import Document
from docx.oxml import OxmlElement
from docx.table import Table, _Cell
from gost_core.markdown import Block
from gost_core.markdown.grid import Grid, GridCell
from gost_core.markdown.pipe_rows import valid_divider
from gost_core.markdown.table_inlines import CellMap, CellNodes

from gost_builder.errors import BuildError
from gost_builder.native.inline import TextWriter
from gost_builder.native.objects import Part

CellGrid = list[tuple[_Cell, ...]]


def table(doc: Document, part: Part, text: TextWriter) -> None:
    """Write one labeled data table, keeping the full header on later pages."""
    _caption(doc, part)
    grid = part.block.meta.get("grid")
    if grid is None:
        body = _pipe(doc, part.block, text)
        count = 1
    else:
        body, count = _grid(doc, grid, part.block.table_cells, text)
    for row in body.rows[:count]:
        row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _caption(doc: Document, part: Part) -> None:
    if not part.number:
        message = "table without a caption"
        raise BuildError(message)
    caption = doc.add_paragraph(style="GOSTTableCaption")
    caption.add_run("Таблица", style="GOSTTableLabel")
    caption.add_run(" ")
    label = f"{part.number} – {part.caption}" if part.caption else part.number
    caption.add_run(label)


def _column_count(rows: list[list[str]]) -> int:
    if not valid_divider(rows):
        message = "Invalid pipe table divider"
        raise BuildError(message)
    columns = len(rows[0])
    if any(len(row) != columns for row in rows):
        message = "Invalid pipe table width"
        raise BuildError(message)
    return columns


def _pipe(doc: Document, block: Block, text: TextWriter) -> Table:
    rows = block.meta["rows"]
    columns = _column_count(rows)
    body = doc.add_table(rows=len(rows) - 1, cols=columns)
    _pipe_text(body, block.table_cells, text)
    return body


def _pipe_text(body: Table, nodes: CellMap, text: TextWriter) -> None:
    for index, row in enumerate(body.rows):
        for column, cell in enumerate(row.cells):
            paragraph = cell.paragraphs[0]
            paragraph.style = "Compact"
            text.nodes(paragraph, nodes[index, column])


def _grid(doc: Document, grid: Grid, nodes: CellMap, text: TextWriter) -> tuple[Table, int]:
    if grid.errors:
        raise BuildError(grid.errors[0][2])
    row_count = len(grid.row_edges) - 1
    body = doc.add_table(rows=row_count, cols=grid.columns)
    cells = [row.cells for row in body.rows]
    for cell in grid.cells:
        _fill(cells, cell, nodes[cell.row, cell.column], text)
    return body, grid.row_edges.index(grid.header_offset)


def _fill(cells: CellGrid, cell: GridCell, nodes: CellNodes, text: TextWriter) -> None:
    target = cells[cell.row][cell.column]
    if cell.rowspan > 1 or cell.colspan > 1:
        bottom = cell.row + cell.rowspan - 1
        right = cell.column + cell.colspan - 1
        target = target.merge(cells[bottom][right])
    paragraph = target.paragraphs[0]
    paragraph.style = "Compact"
    text.nodes(paragraph, nodes)
