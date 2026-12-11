"""Set borders, alignment, and automatic sizing for Word tables."""

from typing import Any

from docx.table import Table

from gost_builder.frame.geometry import PG_MAR, PG_SZ
from gost_builder.ooxml import WORD_TAG_PREFIX

# Match framed section margins (left 30 mm / right 12.5 mm). Without a frame the
# table is a hair narrower than the text area — preferable to overflowing the
# frame after add_frame rewrites pgMar.
_PAGE = int(PG_SZ["w"])
_LEFT = int(PG_MAR["left"])
_RIGHT = int(PG_MAR["right"])
TEXT_WIDTH_TWIPS = _PAGE - _LEFT - _RIGHT


def table_borders(table: Table) -> None:
    """Handle table borders."""
    borders = table._tbl.tblPr.find(f"{WORD_TAG_PREFIX}tblBorders")
    if borders is None:
        borders = table._tbl.tblPr.makeelement(f"{WORD_TAG_PREFIX}tblBorders", {})
        table._tbl.tblPr.append(borders)
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = borders.find(f"{WORD_TAG_PREFIX}{side}")
        if element is None:
            element = borders.makeelement(f"{WORD_TAG_PREFIX}{side}", {})
            borders.append(element)
        element.set(f"{WORD_TAG_PREFIX}val", "single")
        element.set(f"{WORD_TAG_PREFIX}sz", "4")
        element.set(f"{WORD_TAG_PREFIX}space", "0")
        element.set(f"{WORD_TAG_PREFIX}color", "000000")


def autofit_table(table: Table) -> None:
    """Force the table to the full text width between the page margins.

    Pandoc writes a narrow ``tblGrid``. With ``autofit``, Word then shrinks to
    that preferred width, so the table sits against the leading margin (and the
    GOST frame) instead of spanning the body. Prefer a fixed 100% width and an
    equal column grid that adds up to the text area.
    """
    properties = table._tbl.tblPr
    _set_width_and_layout(properties)
    _equalize_grid(table)
    _clear_cell_widths(table)


def align_table_to_margins(table: Table) -> None:
    """Pin the table to the text margins (same left edge as body and caption)."""
    properties = table._tbl.tblPr
    alignment = properties.find(f"{WORD_TAG_PREFIX}jc")
    if alignment is None:
        alignment = properties.makeelement(f"{WORD_TAG_PREFIX}jc", {})
        properties.append(alignment)
    alignment.set(f"{WORD_TAG_PREFIX}val", "left")
    indent = properties.find(f"{WORD_TAG_PREFIX}tblInd")
    if indent is None:
        indent = properties.makeelement(f"{WORD_TAG_PREFIX}tblInd", {})
        properties.append(indent)
    indent.set(f"{WORD_TAG_PREFIX}w", "0")
    indent.set(f"{WORD_TAG_PREFIX}type", "dxa")


def _set_width_and_layout(properties: Any) -> None:
    width = properties.find(f"{WORD_TAG_PREFIX}tblW")
    if width is None:
        width = properties.makeelement(f"{WORD_TAG_PREFIX}tblW", {})
        properties.append(width)
    width.set(f"{WORD_TAG_PREFIX}w", "5000")
    width.set(f"{WORD_TAG_PREFIX}type", "pct")
    layout = properties.find(f"{WORD_TAG_PREFIX}tblLayout")
    if layout is None:
        layout = properties.makeelement(f"{WORD_TAG_PREFIX}tblLayout", {})
        properties.append(layout)
    layout.set(f"{WORD_TAG_PREFIX}type", "fixed")


def _equalize_grid(table: Table) -> None:
    grid = table._tbl.find(f"{WORD_TAG_PREFIX}tblGrid")
    if grid is None:
        return
    columns = list(grid.findall(f"{WORD_TAG_PREFIX}gridCol"))
    _write_column_widths(columns)


def _write_column_widths(columns: list[Any]) -> None:
    if not columns:
        return
    share, remainder = divmod(TEXT_WIDTH_TWIPS, len(columns))
    for index, column in enumerate(columns):
        extra = remainder if index == 0 else 0
        column.set(f"{WORD_TAG_PREFIX}w", str(share + extra))


def _clear_cell_widths(table: Table) -> None:
    for row in table.rows:
        for cell in row.cells:
            cell_properties = cell._tc.get_or_add_tcPr()
            cell_width = cell_properties.find(f"{WORD_TAG_PREFIX}tcW")
            if cell_width is not None:
                cell_width.set(f"{WORD_TAG_PREFIX}w", "0")
                cell_width.set(f"{WORD_TAG_PREFIX}type", "auto")
