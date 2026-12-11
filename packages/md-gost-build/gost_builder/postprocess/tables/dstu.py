"""DSTU table row height and double border under the header."""

from typing import Any

from docx.table import Table

from gost_builder.frame.geometry import TWIPS_PER_CM
from gost_builder.ooxml import WORD_TAG_PREFIX
from gost_builder.postprocess.tables.row_constraints import find_last_header_index
from gost_builder.profile import Profile

ROW_MIN_HEIGHT_MM = 8
ROW_MIN_HEIGHT_TWIPS = str(round(ROW_MIN_HEIGHT_MM * TWIPS_PER_CM / 10))
DOUBLE_BORDER_SIZE = "4"
BOTTOM = "bottom"


def apply_dstu_table_look(table: Table, *, profile: Profile | None) -> None:
    """Set the 8 mm floor and the double line under a multi-level header."""
    if profile is not Profile.DSTU:
        return
    last_header = find_last_header_index(table)
    for index, row in enumerate(table.rows):
        _set_min_row_height(row)
        if index == last_header:
            _double_bottom_border(row)


def _set_min_row_height(row: Any) -> None:
    properties = row._tr.get_or_add_trPr()
    height = properties.find(f"{WORD_TAG_PREFIX}trHeight")
    if height is None:
        height = properties.makeelement(f"{WORD_TAG_PREFIX}trHeight", {})
        properties.append(height)
    height.set(f"{WORD_TAG_PREFIX}val", ROW_MIN_HEIGHT_TWIPS)
    height.set(f"{WORD_TAG_PREFIX}hRule", "atLeast")


def _double_bottom_border(row: Any) -> None:
    seen: set[int] = set()
    for cell in row.cells:
        identity = id(cell._tc)
        if identity in seen:
            continue
        seen.add(identity)
        _set_cell_bottom_double(cell)


def _set_cell_bottom_double(cell: Any) -> None:
    properties = cell._tc.get_or_add_tcPr()
    borders = properties.find(f"{WORD_TAG_PREFIX}tcBorders")
    if borders is None:
        borders = properties.makeelement(f"{WORD_TAG_PREFIX}tcBorders", {})
        properties.append(borders)
    element = borders.find(f"{WORD_TAG_PREFIX}{BOTTOM}")
    if element is None:
        element = borders.makeelement(f"{WORD_TAG_PREFIX}{BOTTOM}", {})
        borders.append(element)
    element.set(f"{WORD_TAG_PREFIX}val", "double")
    element.set(f"{WORD_TAG_PREFIX}sz", DOUBLE_BORDER_SIZE)
    element.set(f"{WORD_TAG_PREFIX}space", "0")
    element.set(f"{WORD_TAG_PREFIX}color", "000000")
