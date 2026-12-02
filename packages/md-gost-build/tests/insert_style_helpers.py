"""Read styles and list properties from the OOXML of an assembled test document."""

from io import BytesIO
from zipfile import ZipFile

from docx.document import Document as WordDocument
from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL, xml_part
from gost_builder.inserts.style_defaults import STYLE_ID
from gost_builder.inserts.styles import import_formatting
from gost_builder.ooxml import WORD_NAMESPACE

Package = dict[str, bytes]


def _xml(tag: str, children: str) -> Element:
    return etree.fromstring(f'<w:{tag} xmlns:w="{WORD_NAMESPACE}">{children}</w:{tag}>')


def get_style(package: Package, name: str) -> Element:
    styles = xml_part(package, "styles")
    assert styles is not None
    return next(node for node in styles if node.get(STYLE_ID) == name)


def attr(root: Element, tag: str, attribute: str = WORD_VAL) -> str:
    return next(root.iter(word_tag(tag))).attrib[attribute]


def imported_list(host: Package, source: Package, occurrence: int) -> str:
    formatting = import_formatting(host, source, occurrence)
    paragraph = _xml("p", '<w:pPr><w:numPr><w:numId w:val="1"/></w:numPr></w:pPr>')
    formatting.apply(paragraph)
    return attr(paragraph, "numId")


def package(document: WordDocument) -> Package:
    stream = BytesIO()
    document.save(stream)
    with ZipFile(stream) as archive:
        return {path: archive.read(path) for path in archive.namelist()}
