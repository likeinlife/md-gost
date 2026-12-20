"""Split one OOXML table at known page-break rows and insert labels."""

from __future__ import annotations

from copy import deepcopy
from itertools import pairwise
from typing import TYPE_CHECKING

from docx.oxml.ns import qn

from gost_builder.errors import BuildError
from gost_builder.postprocess.tables import row_constraints
from gost_builder.postprocess.tables.continuation_caption import (
    caption_number,
    caption_paragraph,
)
from gost_builder.postprocess.tables.continuation_labels import continuation_label

if TYPE_CHECKING:
    from collections.abc import Sequence

    from docx.document import Document as DocxDocument
    from lxml.etree import _Element as Element

ROW_TAG = qn("w:tr")
TABLE_TAG = qn("w:tbl")
TBL_PR = qn("w:tblPr")
TBL_GRID = qn("w:tblGrid")
HEADER_MARK = f"{qn('w:trPr')}/{qn('w:tblHeader')}"
MERGE_PATH = "/".join(map(qn, ("w:tc", "w:tcPr", "w:vMerge")))
MERGE_VALUE = qn("w:val")
EMPTY_BREAKS = "ERROR: table split list must not be empty"


def split_table(table: Element, breaks: Sequence[int], doc: DocxDocument) -> None:
    """Cut ``table`` at ``breaks`` and label each continuation fragment."""
    if not breaks:
        raise BuildError(EMPTY_BREAKS)
    rows = table.findall(ROW_TAG)
    ordered = sorted(set(breaks))
    _ensure_breaks(ordered, _header_end(rows), rows)
    _detach_and_emit(table, rows, ordered, caption_number(table, doc))


def _header_end(rows: Sequence[Element]) -> int:
    count = 0
    for index, row in enumerate(rows):
        if index and row.find(HEADER_MARK) is None:
            break
        count = index + 1
    return max(count, 1)


def _ensure_breaks(breaks: Sequence[int], header_end: int, rows: Sequence[Element]) -> None:
    if breaks[0] < header_end:
        message = f"ERROR: table split row {breaks[0]} falls inside the header"
        raise BuildError(message)
    last = breaks[-1]
    if last >= len(rows):
        message = f"ERROR: table split row {last} is past the last row"
        raise BuildError(message)
    for row_index in breaks:
        if _continues_merge(rows[row_index]):
            message = f"ERROR: table split row {row_index} crosses a vertical merge"
            raise BuildError(message)


def _continues_merge(row: Element) -> bool:
    merges = row.findall(MERGE_PATH)
    return any(merge.get(MERGE_VALUE) != "restart" for merge in merges)


def _detach_and_emit(
    table: Element,
    rows: Sequence[Element],
    ordered: Sequence[int],
    number: str,
) -> None:
    header_end = _header_end(rows)
    bounds = [0, *ordered, len(rows)]
    parts = [rows[start:stop] for start, stop in pairwise(bounds)]
    for row in rows[ordered[0] :]:
        table.remove(row)
    _emit_continuations(table, rows[:header_end], parts, number)


def _emit_continuations(
    table: Element,
    headers: Sequence[Element],
    parts: Sequence[Sequence[Element]],
    number: str,
) -> None:
    anchor = table
    for part_index, part in enumerate(parts[1:], start=1):
        label = continuation_label(number, part_index=part_index, part_count=len(parts))
        paragraph = caption_paragraph(table, label)
        continuation = _make_table(table, headers, part)
        anchor.addnext(paragraph)
        paragraph.addnext(continuation)
        anchor = continuation


def _make_table(
    source: Element,
    headers: Sequence[Element],
    data_rows: Sequence[Element],
) -> Element:
    table = source.makeelement(TABLE_TAG, {})
    for child in source:
        if child.tag in {TBL_PR, TBL_GRID}:
            table.append(deepcopy(child))
    for header in headers:
        table.append(deepcopy(header))
    row_count = len(headers) + len(data_rows)
    for index, row in enumerate(data_rows, start=len(headers)):
        if row_constraints.is_in_table_start_block(index, len(headers) - 1, row_count):
            row_constraints.keep_xml_row_together(row)
        table.append(row)
    return table
