"""Check that font binaries and their relationship bindings survive a package merge."""

import pytest
from docx import Document
from insert_style_helpers import attr, package
from lxml import etree

from gost_builder.errors import BuildError
from gost_builder.frame.constants import CT, PR
from gost_builder.frame.parts import RELATIONSHIP_TAG
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.fonts import FONT_ID, FONT_PART, import_fonts
from gost_builder.inserts.opc import CONTENT_TYPES, internal_part, relationships, relationships_name
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE

Package = dict[str, bytes]
FONT_FILE = "word/fonts/f1.odttf"
FACE = "EmbeddedFace"
RID = "rIdFont1"


def _embedded(payload: bytes) -> Package:
    source = package(Document())
    types = etree.fromstring(source[CONTENT_TYPES])
    etree.SubElement(types, f"{{{CT}}}Default", Extension="odttf", ContentType="font/ttf")
    source[CONTENT_TYPES] = etree.tostring(types)
    root = etree.fromstring(source[FONT_PART])
    face = etree.SubElement(root, word_tag("font"), {word_tag("name"): FACE})
    etree.SubElement(face, word_tag("embedRegular"), {FONT_ID: RID})
    source[FONT_PART] = etree.tostring(root)
    rels = etree.Element(f"{{{PR}}}Relationships")
    etree.SubElement(
        rels,
        RELATIONSHIP_TAG,
        Id=RID,
        Type=f"{RELATIONSHIPS_NAMESPACE}/font",
        Target="fonts/f1.odttf",
    )
    source[relationships_name(FONT_PART)] = etree.tostring(rels)
    source[FONT_FILE] = payload
    return source


def test_embedded_face_keeps_its_binary() -> None:
    host = package(Document())
    source = _embedded(b"foreign font")
    import_fonts(host, source)
    import_fonts(host, source)
    table = etree.fromstring(host[FONT_PART])
    edges = relationships(host, FONT_PART)
    assert len(edges) == 1
    assert edges[0].get("Id") == attr(table, "embedRegular", FONT_ID)
    embedded = internal_part(FONT_PART, edges[0].attrib["Target"])
    assert host[embedded] == source[FONT_FILE]


def test_conflicting_embedded_faces_fail() -> None:
    host = _embedded(b"first font")
    with pytest.raises(BuildError, match=FACE):
        import_fonts(host, _embedded(b"second font"))
