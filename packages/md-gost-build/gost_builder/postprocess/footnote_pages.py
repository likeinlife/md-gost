"""Restart Word footnote numbering at the start of each page."""

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from lxml.etree import _Element as Element

EACH_PAGE = "eachPage"


def restart_footnotes_each_page(doc: DocxDocument) -> None:
    """Restart footnote numbering at the top of every page in each section."""
    for section in doc.sections:
        properties = _footnote_properties(section._sectPr)
        restart = properties.find(qn("w:numRestart"))
        if restart is None:
            restart = properties.makeelement(qn("w:numRestart"), {})
            properties.append(restart)
        restart.set(qn("w:val"), EACH_PAGE)


def _footnote_properties(sect_pr: Element) -> Element:
    properties = sect_pr.find(qn("w:footnotePr"))
    if properties is not None:
        return properties
    properties = sect_pr.makeelement(qn("w:footnotePr"), {})
    sect_pr.insert(0, properties)
    return properties
