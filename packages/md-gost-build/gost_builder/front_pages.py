"""Hide page numbers on the VKR sheets that precede the framed text."""

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.constants import PART_DEFAULT, PART_FIRST
from gost_builder.front_fields import strip_page_fields, strip_part
from gost_builder.inserts.format_parts import DOCUMENT, DOCUMENT_RELS
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, word_tag
from gost_builder.ooxml.opc import xml_bytes
from gost_builder.ooxml.package import Members

REL_ID = f"{{{RELATIONSHIPS_NAMESPACE}}}id"
FIRST_HEADER = PART_FIRST.rpartition("/")[2]
DEFAULT_HEADER = PART_DEFAULT.rpartition("/")[2]
FRAME_HEADERS = frozenset((FIRST_HEADER, DEFAULT_HEADER))
PARAGRAPH_PROPERTIES = word_tag("pPr")


def hide_front_page_numbers(members: Members) -> None:
    """Drop PAGE fields from sheets before the first framed section."""
    document = etree.fromstring(members[DOCUMENT])
    body = document.find(word_tag("body"))
    targets = _targets(members[DOCUMENT_RELS])
    if body is None:
        return
    for front in _front_blocks(body, targets):
        strip_page_fields(front)
        _stories(_boundary(front), targets, members)
    members[DOCUMENT] = xml_bytes(document)


def _targets(rels_xml: bytes) -> dict[str, str]:
    found: dict[str, str] = {}
    for rel in etree.fromstring(rels_xml):
        rel_id = rel.get("Id")
        target = rel.get("Target")
        if rel_id is not None and target is not None:
            found[rel_id] = target
    return found


def _front_blocks(body: Element, targets: dict[str, str]) -> list[Element]:
    # Properties close a section. Keep every block in the first framed section intact.
    start = 0
    for index, block in enumerate(body):
        boundary = _boundary(block)
        if boundary is None:
            continue
        if _framed(boundary, targets):
            return body[:start]
        start = index + 1
    return []


def _boundary(block: Element) -> Element | None:
    if block.tag == word_tag("sectPr"):
        return block
    props = block.find(PARAGRAPH_PROPERTIES)
    if props is None:
        return None
    return props.find(word_tag("sectPr"))


def _framed(
    section: Element,
    targets: dict[str, str],
) -> bool:
    for reference in section.findall(word_tag("headerReference")):
        target = targets.get(reference.get(REL_ID) or "")
        if target is not None and _frame_name(target):
            return True
    return False


def _frame_name(target: str) -> bool:
    return target.rpartition("/")[2] in FRAME_HEADERS


def _stories(
    boundary: Element | None,
    targets: dict[str, str],
    parts: dict[str, bytes],
) -> None:
    if boundary is None:
        return
    for tag in ("headerReference", "footerReference"):
        for reference in boundary.findall(word_tag(tag)):
            strip_part(reference.get(REL_ID) or "", targets, parts)
