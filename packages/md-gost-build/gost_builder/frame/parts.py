"""Update relationships, styles, and content types in a docx package."""

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.constants import CT, FRAME_PARTS, FRAME_STYLES, PR
from gost_builder.frame.sections import word_tag

OVERRIDE_TAG = f"{{{CT}}}Override"
RELATIONSHIP_TAG = f"{{{PR}}}Relationship"


def add_content_types(xml_bytes: bytes) -> bytes:
    """Add content types."""
    tree = etree.fromstring(xml_bytes)
    existing = {override.get("PartName") for override in tree.findall(OVERRIDE_TAG)}
    for part, content_type, _ in FRAME_PARTS:
        name = f"/{part}"
        if name not in existing:
            etree.SubElement(tree, OVERRIDE_TAG, PartName=name, ContentType=content_type)
    return etree.tostring(tree, xml_declaration=True, encoding="UTF-8", standalone=True)


def add_relationships(xml_bytes: bytes) -> tuple[bytes, dict[str, str]]:
    """Register the frame headers and footer and index their IDs by part name."""
    tree = etree.fromstring(xml_bytes)
    ids: dict[str, str] = {}
    for number, (part, _, kind) in enumerate(FRAME_PARTS, start=_next_number(tree)):
        ids[part] = f"rId{number}"
        _append_relationship(tree, ids[part], part, kind)
    return etree.tostring(tree, xml_declaration=True, encoding="UTF-8", standalone=True), ids


def _next_number(tree: Element) -> int:
    identifiers = (node.get("Id", "") for node in tree.findall(RELATIONSHIP_TAG))
    return max(map(_relationship_number, identifiers), default=0) + 1


def _relationship_number(identifier: str) -> int:
    if not identifier.startswith("rId") or not identifier[3:].isdigit():
        return 0
    return int(identifier[3:])


def _append_relationship(tree: Element, identifier: str, part: str, kind: str) -> None:
    relationship = etree.SubElement(tree, RELATIONSHIP_TAG)
    relationship.set("Id", identifier)
    relationship.set("Type", kind)
    relationship.set("Target", part.split("/", 1)[1])


def ensure_styles(xml_bytes: bytes) -> bytes:
    """Add missing paragraph styles used by the stamp headers."""
    tree = etree.fromstring(xml_bytes)
    have = set()
    for style_id in tree.findall(word_tag("style")):
        have.add(style_id.get(word_tag("styleId")))
    for xml in FRAME_STYLES:
        style = etree.fromstring(xml)
        if style.get(word_tag("styleId")) not in have:
            tree.append(style)
    return etree.tostring(tree, xml_declaration=True, encoding="UTF-8", standalone=True)
