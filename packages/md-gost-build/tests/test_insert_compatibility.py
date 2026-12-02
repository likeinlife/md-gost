"""Markup compatibility and OPC URI regressions in native Word inserts."""

import pytest
from lxml import etree

from gost_builder.errors import BuildError
from gost_builder.inserts.compatibility import preserve_prefixes
from gost_builder.inserts.opc import relationships_name
from gost_builder.inserts.verify import locate_part, verify_relationships

_MCE = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
_SPACE_URI = "word/media/logo%20new.png"
_STORY = "word/header1.xml"


def test_qname_survives_a_prefix_collision() -> None:
    host = etree.fromstring('<host xmlns:d="urn:conflict" xmlns:alias="urn:source"/>')
    donor = etree.fromstring(
        f'<document xmlns:d="urn:source" xmlns:mc="{_MCE}" mc:Ignorable="d">'
        '<body><p mc:PreserveElements="d:figure"><mc:Choice Requires="d"><d:figure/>'
        "</mc:Choice></p></body></document>",
    )
    preserve_prefixes(host, [donor[0]])
    host.append(donor[0][0])
    paragraph = etree.fromstring(etree.tostring(host))[0]
    choice = paragraph[0]
    assert choice.nsmap[choice.attrib["Requires"]] == "urn:source"
    ignorable = paragraph.attrib[f"{{{_MCE}}}Ignorable"]
    assert paragraph.nsmap[ignorable] == "urn:source"
    assert paragraph.attrib[f"{{{_MCE}}}PreserveElements"] == f"{ignorable}:figure"


@pytest.mark.parametrize("name", [_SPACE_URI, "word/media/logo new.png"])
def test_internal_uri_finds_the_zip_member(name: str) -> None:
    package = {
        relationships_name(_STORY): (
            f'<Relationships xmlns="{_REL}"><Relationship Id="rId1" Type="urn:image" '
            'Target="media/logo%20new.png"/></Relationships>'
        ).encode(),
        name: b"image",
    }
    verify_relationships(package)
    assert locate_part(package, _STORY, "/word/media/logo%20new.png#x") == name


def test_broken_root_relationship_is_reported() -> None:
    root = (
        f'<Relationships xmlns="{_REL}"><Relationship Id="rId1" Target="missing.png"/>'
        "</Relationships>"
    )
    with pytest.raises(BuildError, match=r"missing\.png"):
        verify_relationships({"_rels/.rels": root.encode()})
