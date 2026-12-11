"""Move marked table footnotes and notes into the preceding data table."""

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import _Element as Element

from gost_builder.ooxml import WORD_TAG_PREFIX
from gost_builder.postprocess.styles import style_name
from gost_builder.postprocess.tables.kinds import is_formula_table

TABLE_NOTE_ORDER = ("GOSTTableFootnote", "GOSTTableNote")


def embed_table_notes(doc: DocxDocument) -> None:
    """Move marked table footnotes/notes into the preceding data table."""
    body = doc.element.body
    for tbl in list(body.iterchildren(f"{WORD_TAG_PREFIX}tbl")):
        table = Table(tbl, doc)
        if is_formula_table(table):
            continue
        for paragraph in _following_table_notes(tbl, doc):
            _append_note_row(table, paragraph)


def _following_table_notes(table: Element, doc: DocxDocument) -> list[Paragraph]:
    notes: list[Paragraph] = []
    sibling = table.getnext()
    while sibling is not None and sibling.tag == qn("w:p"):
        paragraph = Paragraph(sibling, doc)
        if style_name(paragraph) not in TABLE_NOTE_ORDER:
            break
        notes.append(paragraph)
        sibling = sibling.getnext()
    return notes


def _append_note_row(table: Table, paragraph: Paragraph) -> None:
    width = max(len(table.columns), 1)
    row = table.add_row()
    cell = row.cells[0]
    if width > 1:
        cell.merge(row.cells[width - 1])
    target = cell.paragraphs[0]._p
    cell._tc.replace(target, paragraph._p)
