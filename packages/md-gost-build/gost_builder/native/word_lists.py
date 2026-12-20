"""Allocate Word list definitions separately for each Markdown list and bibliography."""

from docx.document import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.text.paragraph import Paragraph

from gost_builder.postprocess.bibliography import BIB_STYLE
from gost_builder.postprocess.dashes import EN_DASH


def _format(marker: str) -> str:
    initial = marker[0]
    if initial.isdigit():
        return "decimal"
    if initial.isascii():
        return "upperLetter" if initial.isupper() else "lowerLetter"
    return "russianUpper" if initial.isupper() else "russianLower"


def _label(marker: str) -> str:
    if marker:
        return "%1)" if marker.endswith(")") else "%1."
    return EN_DASH


def _new_list(doc: Document, marker: str) -> int:
    root = doc.part.numbering_part.element
    numbers = [int(number) for number in root.xpath("./w:abstractNum/@w:abstractNumId")]
    key = max(numbers, default=-1) + 1
    kind = _format(marker) if marker else "bullet"
    label = _label(marker)
    root.insert(
        len(numbers),
        parse_xml(
            f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{key}">'
            '<w:multiLevelType w:val="singleLevel"/>'
            '<w:lvl w:ilvl="0"><w:start w:val="1"/>'
            f'<w:numFmt w:val="{kind}"/><w:lvlText w:val="{label}"/>'
            '<w:lvlJc w:val="left"/><w:pPr/></w:lvl></w:abstractNum>',
        ),
    )
    return root.add_num(key).numId


def list_item(
    doc: Document,
    *,
    ordered: bool,
    start: bool,
    bibliography: bool = False,
    marker: str = "1.",
) -> Paragraph:
    """Append a list paragraph, allocating a fresh number sequence at each start."""
    paragraph = doc.add_paragraph(style=BIB_STYLE if bibliography else "Compact")
    if start:
        number = _new_list(doc, marker if ordered else "")
    else:
        number = int(doc.part.numbering_part.element.xpath("./w:num[last()]/@w:numId")[0])
    numbering = paragraph._p.get_or_add_pPr().get_or_add_numPr()
    numbering.get_or_add_ilvl().val = 0
    numbering.get_or_add_numId().val = number
    return paragraph
