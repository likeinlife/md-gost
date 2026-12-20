"""Read the table number and build a continuation caption paragraph."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from gost_builder.errors import BuildError
from gost_builder.postprocess.styles import style_name

if TYPE_CHECKING:
    from docx.document import Document as DocxDocument
    from lxml.etree import _Element as Element

TABLE_CAPTION = "GOSTTableCaption"
CAPTION_NUMBER = re.compile(r"^Таблица\s+(\S+)")
PARAGRAPH_TAG = qn("w:p")
TABLE_TAG = qn("w:tbl")
MISSING_CAPTION = "ERROR: table split needs a GOSTTableCaption before the table"


def caption_number(table: Element, doc: DocxDocument) -> str:
    """Return the number from the GOSTTableCaption before ``table``."""
    previous = table.getprevious()
    while previous is not None:
        number = _number_from_sibling(previous, doc)
        if number is not None:
            return number
        if previous.tag == TABLE_TAG:
            break
        previous = previous.getprevious()
    raise BuildError(MISSING_CAPTION)


def _number_from_sibling(previous: Element, doc: DocxDocument) -> str | None:
    if previous.tag != PARAGRAPH_TAG:
        return None
    paragraph = Paragraph(previous, doc)
    text = paragraph.text.strip()
    if style_name(paragraph) == TABLE_CAPTION and text:
        match = CAPTION_NUMBER.match(text)
        if match is not None:
            return match.group(1)
        message = f"ERROR: cannot read table number from «{text}»"
        raise BuildError(message)
    if text:
        raise BuildError(MISSING_CAPTION)
    return None


def caption_paragraph(sibling: Element, text: str) -> Element:
    """Build a GOSTTableCaption paragraph with ``text``."""
    paragraph = sibling.makeelement(PARAGRAPH_TAG, {})
    properties = sibling.makeelement(qn("w:pPr"), {})
    style = sibling.makeelement(qn("w:pStyle"), {})
    style.set(qn("w:val"), TABLE_CAPTION)
    properties.append(style)
    properties.append(sibling.makeelement(qn("w:keepNext"), {}))
    properties.append(sibling.makeelement(qn("w:keepLines"), {}))
    paragraph.append(properties)
    run = sibling.makeelement(qn("w:r"), {})
    node = sibling.makeelement(qn("w:t"), {})
    node.text = text
    run.append(node)
    paragraph.append(run)
    return paragraph
