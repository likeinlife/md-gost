"""GOST borders, sizing, and alignment for data tables."""

from docx.document import Document as DocxDocument
from docx.table import Table

from gost_builder.postprocess.tables.dstu import apply_dstu_table_look
from gost_builder.postprocess.tables.kinds import is_formula_table
from gost_builder.postprocess.tables.properties import (
    align_table_to_margins,
    autofit_table,
    table_borders,
)
from gost_builder.postprocess.tables.rows import format_table_rows
from gost_builder.profile import Profile


def _format_data_table(table: Table, *, profile: Profile | None) -> None:
    table_borders(table)
    align_table_to_margins(table)
    autofit_table(table)
    format_table_rows(table)
    apply_dstu_table_look(table, profile=profile)


def fix_table_borders(doc: DocxDocument, *, profile: Profile | None = None) -> None:
    """Apply the shared GOST appearance to data tables."""
    for table in doc.tables:
        if not is_formula_table(table):
            _format_data_table(table, profile=profile)
