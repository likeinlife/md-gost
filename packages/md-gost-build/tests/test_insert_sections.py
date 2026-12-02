"""Cover joins that Word represents through section properties on paragraphs."""

import pytest
from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.sections import SectionHeaders, assemble
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, WORD_NAMESPACE

HEADERS = SectionHeaders("emptyHeader", "emptyFooter", inserts_even_odd=(True,))
MARKER = '<w:pStyle w:val="MDGostInsert0"/>'
SECTION = "sectPr"
FIRST = "titlePg"


def _body(blocks: str) -> Element:
    namespaces = f'xmlns:w="{WORD_NAMESPACE}" xmlns:r="{RELATIONSHIPS_NAMESPACE}"'
    xml = f"<w:body {namespaces}>{blocks}</w:body>"
    return etree.fromstring(xml.encode())


def _header_ids(section: Element) -> dict[str | None, str | None]:
    return {
        ref.get(word_tag("type")): ref.get(f"{{{RELATIONSHIPS_NAMESPACE}}}id")
        for ref in section.findall(word_tag("headerReference"))
    }


def test_split_frame_and_numbering() -> None:
    host = _body(
        f"<w:p/><w:p><w:pPr>{MARKER}</w:pPr></w:p><w:p/><w:sectPr>"
        '<w:headerReference w:type="first" r:id="large"/>'
        '<w:headerReference w:type="default" r:id="small"/><w:titlePg/></w:sectPr>',
    )
    imported = _body(
        "<w:p><w:pPr><w:sectPr>"
        '<w:headerReference w:type="even" r:id="evenHeader"/>'
        '<w:pgNumType w:start="23"/></w:sectPr></w:pPr></w:p>'
        '<w:p/><w:sectPr><w:type w:val="continuous"/><w:pgNumType w:start="15"/></w:sectPr>',
    )
    assemble(host, [imported], HEADERS, page_start=4)
    _check_headers(list(host.iter(word_tag(SECTION))))
    assert host.xpath(".//w:pgNumType/@w:start", namespaces={"w": WORD_NAMESPACE}) == ["4"]
    assert host.xpath(".//w:type/@w:val", namespaces={"w": WORD_NAMESPACE}) == [
        "nextPage",
        "continuous",
        "nextPage",
    ]


def _check_headers(sections: list[Element]) -> None:
    first, imported_first, imported_last, resumed = sections
    expected = {"default": "small", "first": "large", "even": "small"}
    assert _header_ids(first) == _header_ids(resumed) == expected
    assert first.find(word_tag(FIRST)) is not None
    assert resumed.find(word_tag(FIRST)) is None
    assert _header_ids(imported_first) == {
        "default": "emptyHeader",
        "first": "emptyHeader",
        "even": "evenHeader",
    }
    assert _header_ids(imported_last) == {"even": "evenHeader"}


def test_marker_at_appendix_boundary() -> None:
    host = _body(
        f"<w:p><w:pPr>{MARKER}<w:sectPr/></w:pPr></w:p><w:p/>"
        '<w:sectPr><w:pgSz w:orient="landscape"/></w:sectPr>',
    )
    imported = _body("<w:tbl/><w:sectPr/>")
    assemble(host, [imported], HEADERS, page_start=None)
    assert [element.tag for element in host] == [
        word_tag("tbl"),
        word_tag("p"),
        word_tag("p"),
        word_tag(SECTION),
    ]
    first, last = host.iter(word_tag(SECTION))
    assert first.find(word_tag("pgSz")) is None
    assert last.find(word_tag("pgSz")) is not None
    # An empty footer paragraph would consume space within the page margins.
    assert list(host.iter(word_tag("footerReference"))) == []


def test_docx_only_has_one_terminal_section() -> None:
    host = _body(f"<w:p><w:pPr>{MARKER}</w:pPr></w:p><w:sectPr/>")
    imported = _body("<w:p/><w:sectPr><w:titlePg/></w:sectPr>")
    assemble(host, [imported], HEADERS, page_start=None)
    assert [element.tag for element in host] == [word_tag("p"), word_tag(SECTION)]
    assert host[-1].find(word_tag(FIRST)) is not None


def test_missing_insert_is_an_error() -> None:
    with pytest.raises(BuildError, match="missing DOCX insertion markers"):
        assemble(_body("<w:sectPr/>"), [_body("<w:sectPr/>")], HEADERS, page_start=None)
