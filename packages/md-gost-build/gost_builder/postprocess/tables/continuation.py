"""Insert DSTU table continuation labels when page-break rows are known.

Default ``md-gost build`` does not call this module: Word only repeats
``tblHeader`` rows, and baking «Продолжение таблицы» into that header would
show on page one. Call ``apply_table_splits`` from an explicit stage once
real split rows are known (manual, CI fixture, or a future pagination probe).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from docx.oxml.ns import qn
from docx.table import Table

from gost_builder.errors import BuildError
from gost_builder.postprocess.tables.continuation_split import split_table
from gost_builder.postprocess.tables.kinds import is_formula_table

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from docx.document import Document as DocxDocument
    from lxml.etree import _Element as Element

TABLE_TAG = qn("w:tbl")


def apply_table_splits(
    doc: DocxDocument,
    splits: Mapping[int, Sequence[int]],
) -> None:
    """Split data tables at known rows and insert continuation labels.

    ``splits`` maps a 0-based data-table index (formula tables skipped) to
    absolute 0-based row indices that start a new page. Those rows must sit
    after the header. An empty mapping leaves the document unchanged; never
    list a single-page table.
    """
    if not splits:
        return
    tables = _data_tables(doc)
    for index, breaks in sorted(splits.items()):
        if index < 0 or index >= len(tables):
            message = f"ERROR: table split index {index} is out of range"
            raise BuildError(message)
        split_table(tables[index], tuple(breaks), doc)


def _data_tables(doc: DocxDocument) -> list[Element]:
    tables: list[Element] = []
    for child in doc.element.body.iterchildren():
        if child.tag != TABLE_TAG:
            continue
        if not is_formula_table(Table(child, doc)):
            tables.append(child)
    return tables
