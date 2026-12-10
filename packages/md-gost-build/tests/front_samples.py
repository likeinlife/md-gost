"""Small DOCX chapters for the VKR front-matter build."""

from pathlib import Path

from docx import Document
from docx.document import Document as WordDocument
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def make_sheet(
    directory: Path,
    name: str,
    paragraphs: tuple[str, ...],
    *,
    numbered: bool = False,
) -> None:
    """Write a chapter whose paragraphs each start on their own page."""
    document = Document()
    for index, text in enumerate(paragraphs):
        if index:
            document.add_page_break()
        document.add_paragraph(text)
    if numbered:
        _page_field(document)
    document.save(str(directory / name))


def _page_field(document: WordDocument) -> None:
    section = document.sections[0]
    paragraph = section.header.paragraphs[0]
    paragraph.add_run("Кафедра ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), " PAGE ")
    shown = OxmlElement("w:r")
    shown_text = OxmlElement("w:t")
    shown_text.text = "1"
    shown.append(shown_text)
    field.append(shown)
    paragraph._p.append(field)
