"""Manipulate the ordered properties of a Word section."""

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.ooxml import word_tag

SECTPR_ORDER = (
    "headerReference",
    "footerReference",
    "footnotePr",
    "endnotePr",
    "type",
    "pgSz",
    "pgMar",
    "paperSrc",
    "pgBorders",
    "lnNumType",
    "pgNumType",
    "cols",
    "formProt",
    "vAlign",
    "noEndnote",
    "titlePg",
    "textDirection",
    "bidi",
    "rtlGutter",
    "docGrid",
    "printerSettings",
    "sectPrChange",
)


def get_or_make(parent: Element, tag: str) -> Element:
    """Return or make."""
    element = parent.find(word_tag(tag))
    if element is None:
        element = etree.SubElement(parent, word_tag(tag))
    return element


def reorder_sectpr(section: Element) -> None:
    """Handle reorder sectpr."""
    children = sorted(
        section,
        key=lambda element: (
            SECTPR_ORDER.index(etree.QName(element).localname)
            if etree.QName(element).localname in SECTPR_ORDER
            else len(SECTPR_ORDER)
        ),
    )
    for child in list(section):
        section.remove(child)
    for child in children:
        section.append(child)
