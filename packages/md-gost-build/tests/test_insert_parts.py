"""Regression checks for relationships scoped to each copied Word part."""

import pytest
from lxml import etree

from gost_builder.errors import BuildError
from gost_builder.frame.constants import CT, HEADER_CT, PR
from gost_builder.inserts.opc import CONTENT_TYPES, relationships, relationships_name
from gost_builder.inserts.parts import PartImporter
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, WORD_NAMESPACE

_DOCUMENT = "word/document.xml"
_HEADER = "word/header1.xml"
_IMAGE = "word/media/logo.png"
_WEBSITE = "https://example.org/manual#page"
_R_ID = f"{{{RELATIONSHIPS_NAMESPACE}}}id"
_TYPES = (
    f'<Types xmlns="{CT}"><Default Extension="png" ContentType="image/png"/>'
    f'<Override PartName="/{_HEADER}" ContentType="{HEADER_CT}"/></Types>'
).encode()


def _edges(*targets: tuple[str, str]) -> bytes:
    edges = etree.Element(f"{{{PR}}}Relationships", nsmap={None: PR})
    for number, (kind, target) in enumerate(targets, start=1):
        edge = etree.SubElement(
            edges,
            f"{{{PR}}}Relationship",
            Id=f"rId{number}",
            Target=target,
            Type=f"{RELATIONSHIPS_NAMESPACE}/{kind}",
        )
        if target == _WEBSITE:
            edge.set("TargetMode", "External")
    return etree.tostring(edges)


def _source() -> dict[str, bytes]:
    return {
        CONTENT_TYPES: _TYPES,
        relationships_name(_DOCUMENT): _edges(
            ("header", "header1.xml"),
            ("image", "media/logo.png"),
        ),
        _HEADER: (
            f'<w:hdr xmlns:w="{WORD_NAMESPACE}" xmlns:r="{RELATIONSHIPS_NAMESPACE}">'
            '<w:hyperlink r:id="rId2"/></w:hdr>'
        ).encode(),
        relationships_name(_HEADER): _edges(
            ("image", "/word/media/logo.png"),
            ("hyperlink", _WEBSITE),
        ),
        _IMAGE: b"source image",
    }


def test_shared_header_image_and_external_links() -> None:
    source = _source()
    host = {CONTENT_TYPES: _TYPES.replace(b"image/png", b"image/jpeg"), _IMAGE: b"existing image"}
    root = etree.fromstring(
        f'<w:body xmlns:w="{WORD_NAMESPACE}" xmlns:r="{RELATIONSHIPS_NAMESPACE}">'
        '<w:headerReference r:id="rId1"/><w:drawing r:id="rId2"/></w:body>',
    )
    importer = PartImporter(host, source)
    importer.import_references(root)
    assert host[_IMAGE] == b"existing image"
    assert host[importer.copied_parts[_IMAGE]] == source[_IMAGE]
    assert source == _source()
    assert [node.get(_R_ID) for node in root] == ["rIdInsert1", "rIdInsert2"]
    _assert_header_edges(host, importer.copied_parts[_HEADER])
    assert b"image/png" in host[CONTENT_TYPES]


def _assert_header_edges(host: dict[str, bytes], header: str) -> None:
    header_edges = relationships(host, header)
    assert header_edges[0].get("Target") == "media/logo-insert1.png"
    assert header_edges[1].get("Target") == _WEBSITE
    assert header_edges[1].get("TargetMode") == "External"


@pytest.mark.parametrize("element", ["altChunk", "commentReference", "dataBinding"])
def test_implicit_reference_reports_a_build_error(element: str) -> None:
    root = etree.Element(f"{{{WORD_NAMESPACE}}}{element}")
    with pytest.raises(BuildError, match=element):
        PartImporter({CONTENT_TYPES: _TYPES}, _source()).import_references(root)


def test_missing_relationship_names_the_owner() -> None:
    root = etree.Element(f"{{{WORD_NAMESPACE}}}hyperlink", {_R_ID: "missing"})
    with pytest.raises(BuildError, match=r"document\.xml.*missing"):
        PartImporter({CONTENT_TYPES: _TYPES}, _source()).import_references(root)
