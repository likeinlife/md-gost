"""Set the Word footnote restart scope in each generated section."""

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from lxml.etree import _Element as Element


def restart_footnotes(doc: DocxDocument, *, per_page: bool) -> None:
    """Restart at section boundaries by default, on every page for DSTU."""
    mode = "eachPage" if per_page else "eachSect"
    for section in doc.sections:
        properties = _footnote_properties(section._sectPr)
        restart = properties.find(qn("w:numRestart"))
        if restart is None:
            restart = properties.makeelement(qn("w:numRestart"), {})
            properties.append(restart)
        restart.set(qn("w:val"), mode)


def _footnote_properties(sect_pr: Element) -> Element:
    properties = sect_pr.find(qn("w:footnotePr"))
    if properties is not None:
        return properties
    properties = sect_pr.makeelement(qn("w:footnotePr"), {})
    sect_pr.insert(0, properties)
    return properties
