"""Letter-space the intro word of DSTU note paragraphs."""

from collections.abc import Iterator
from typing import Any

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import _Element as Element

from gost_builder.postprocess.styles import style_name
from gost_builder.postprocess.tables.kinds import is_formula_table
from gost_builder.reference.notes import NOTE_LABEL_STYLE, NOTE_STYLES


def space_note_intros(doc: DocxDocument) -> None:
    """Letter-space only the intro word of each note paragraph."""
    for paragraph in _note_paragraphs(doc):
        _space_intro(paragraph)


def _note_paragraphs(doc: DocxDocument) -> Iterator[Paragraph]:
    for paragraph in doc.paragraphs:
        if style_name(paragraph) in NOTE_STYLES and paragraph.text.strip():
            yield paragraph
    for table in doc.tables:
        if not is_formula_table(table):
            yield from _cell_notes(table)


def _cell_notes(table: Table) -> Iterator[Paragraph]:
    for cell in _unique_cells(table):
        for paragraph in cell.paragraphs:
            if style_name(paragraph) in NOTE_STYLES and paragraph.text.strip():
                yield paragraph


def _unique_cells(table: Table) -> Iterator[Any]:
    seen: set[int] = set()
    for row in table.rows:
        for cell in row.cells:
            marker = id(cell._tc)
            if marker not in seen:
                seen.add(marker)
                yield cell


def _space_intro(paragraph: Paragraph) -> None:
    text = paragraph.text
    for word in ("Примечания", "Примечание"):
        if text.startswith(word):
            _rebuild_with_label(paragraph, word, text[len(word) :])
            return


def _rebuild_with_label(paragraph: Paragraph, word: str, rest: str) -> None:
    element = paragraph._p
    for child in list(element):
        if child.tag != qn("w:pPr"):
            element.remove(child)
    element.append(_text_run(element, word, style=NOTE_LABEL_STYLE))
    if rest:
        element.append(_text_run(element, rest))


def _text_run(parent: Element, text: str, *, style: str | None = None) -> Element:
    run = parent.makeelement(qn("w:r"), {})
    if style is not None:
        props = parent.makeelement(qn("w:rPr"), {})
        marker = parent.makeelement(qn("w:rStyle"), {})
        marker.set(qn("w:val"), style)
        props.append(marker)
        run.append(props)
    node = parent.makeelement(qn("w:t"), {})
    if text.startswith(" ") or text.endswith(" "):
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    node.text = text
    run.append(node)
    return run
