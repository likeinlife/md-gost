"""Attach custom frame parts to a live Word document."""

from docx.document import Document
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import parse_xml

from gost_builder.frame.constants import FIRST_FOOTER, FRAME_PARTS, FRAME_STYLES
from gost_builder.ooxml import word_tag


def attach_parts(doc: Document, headers: tuple[bytes, bytes]) -> dict[str, str]:
    """Let the package writer register content types and relationship IDs."""
    ids: dict[str, str] = {}
    for (name, content_type, kind), payload in zip(
        FRAME_PARTS,
        (*headers, FIRST_FOOTER),
        strict=True,
    ):
        ids[name] = doc.part.relate_to(
            Part(PackURI(f"/{name}"), content_type, payload, doc.part.package),
            kind,
        )
    return ids


def ensure_styles(doc: Document) -> None:
    """Add missing paragraph styles used by the stamp headers."""
    tree = doc.styles.element
    key = word_tag("styleId")
    existing = {style.get(key) for style in tree.findall(word_tag("style"))}
    for xml in FRAME_STYLES:
        style = parse_xml(xml)
        if style.get(key) not in existing:
            tree.append(style)
