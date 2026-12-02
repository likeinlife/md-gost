"""Locate the styles, numbering and theme that belong to one Word document."""

import posixpath

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.parts import OVERRIDE_TAG, RELATIONSHIP_TAG
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.opc import (
    CONTENT_TYPES,
    internal_part,
    member,
    relationships,
)
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE

DOCUMENT = "word/document.xml"
DOCUMENT_RELS = "word/_rels/document.xml.rels"
WORD_VAL = word_tag("val")


def xml_part(package: dict[str, bytes], kind: str) -> Element | None:
    """Read the root element of a document's related XML part."""
    path = part_path(package, kind)
    return None if path is None else etree.fromstring(member(package, path))


def part_path(package: dict[str, bytes], kind: str) -> str | None:
    """Read a document part identified by its relationship type."""
    for rel in relationships(package, DOCUMENT):
        if rel.get("Type") == f"{RELATIONSHIPS_NAMESPACE}/{kind}":
            return internal_part(DOCUMENT, rel.attrib["Target"])
    return None


def register_word_part(package: dict[str, bytes], kind: str, part_name: str, mime: str) -> None:
    """Register an implicit document part such as a numbering or footnote collection."""
    rels = relationships(package, DOCUMENT)
    existing = {edge.get("Id") for edge in rels}
    rid = f"rIdImported{kind}"
    while rid in existing:
        rid = f"{rid}_"
    etree.SubElement(
        rels,
        RELATIONSHIP_TAG,
        {
            "Id": rid,
            "Target": posixpath.relpath(part_name, "word"),
            "Type": f"{RELATIONSHIPS_NAMESPACE}/{kind}",
        },
    )
    types = etree.fromstring(package[CONTENT_TYPES])
    etree.SubElement(
        types,
        OVERRIDE_TAG,
        {
            "PartName": f"/{part_name}",
            "ContentType": mime,
        },
    )
    package[DOCUMENT_RELS] = etree.tostring(rels)
    package[CONTENT_TYPES] = etree.tostring(types)


def child_first(parent: Element, tag: str) -> Element:
    """Get or create a first child such as pPr, pStyle, tblPr or tblStyle."""
    child = parent.find(word_tag(tag))
    if child is None:
        child = etree.Element(word_tag(tag))
        parent.insert(0, child)
    return child
