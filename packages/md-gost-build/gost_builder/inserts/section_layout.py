"""Read and write the two Word representations of section boundaries."""

from collections.abc import Iterator
from dataclasses import dataclass

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.section_xml import reorder_sectpr
from gost_builder.frame.sections import get_or_make, word_tag
from gost_builder.inserts.section_headers import SectionHeaders, read_references, source_defaults

PARAGRAPH_PROPERTIES = word_tag("pPr")
CARRIER_SPACING = (
    ("line", "1"),
    ("lineRule", "exact"),
    ("before", "0"),
    ("after", "0"),
)


@dataclass
class Section:
    """Blocks in one section and the properties stored at its end."""

    blocks: list[Element]
    properties: Element


def _read_sections(body: Element) -> Iterator[Section]:
    blocks: list[Element] = []
    for block in list(body):
        if block.tag == word_tag("sectPr"):
            yield Section(blocks, block)
            return
        blocks.append(block)
        props = block.find(PARAGRAPH_PROPERTIES)
        if props is None:
            continue
        properties = props.find(word_tag("sectPr"))
        if properties is not None:
            props.remove(properties)
            yield Section(blocks, properties)
            blocks = []
    yield Section(blocks, etree.Element(word_tag("sectPr")))


def sections_of(body: Element, headers: SectionHeaders, *, even_odd: bool) -> Iterator[Section]:
    """Resolve inherited header and footer references within the source document."""
    defaults = source_defaults(headers)
    for section in _read_sections(body):
        read_references(section.properties, defaults, even_odd=even_odd)
        yield section


def _break_paragraph(body: Element) -> Element:
    if len(body) and body[-1].tag == word_tag("p"):
        return body[-1]
    # A section ending in a table needs a carrier paragraph. Keep its line at one twip.
    paragraph = etree.SubElement(body, word_tag("p"))
    props = etree.SubElement(paragraph, PARAGRAPH_PROPERTIES)
    spacing = etree.SubElement(props, word_tag("spacing"))
    for key, setting in CARRIER_SPACING:
        spacing.set(word_tag(key), setting)
    return paragraph


def _attach_boundary(body: Element, section: Element) -> None:
    paragraph = _break_paragraph(body)
    props = paragraph.find(PARAGRAPH_PROPERTIES)
    if props is None:
        props = etree.Element(PARAGRAPH_PROPERTIES)
        paragraph.insert(0, props)
    change = props.find(word_tag("pPrChange"))
    if change is None:
        props.append(section)
    else:
        change.addprevious(section)


def set_start_type(section: Section) -> None:
    """Start a joined document on a fresh page regardless of its original neighbours."""
    get_or_make(section.properties, "type").set(word_tag("val"), "nextPage")


def write_sections(body: Element, sections: list[Section], page_start: int | None) -> None:
    """Use paragraph boundaries for intermediate sections and one final body sectPr."""
    for child in list(body):
        body.remove(child)
    for index, section in enumerate(sections):
        body.extend(section.blocks or [etree.Element(word_tag("p"))])
        props = section.properties
        numbering = props.find(word_tag("pgNumType"))
        if numbering is not None:
            numbering.attrib.pop(word_tag("start"), None)
        if index == 0 and page_start is not None:
            get_or_make(props, "pgNumType").set(word_tag("start"), str(page_start))
        reorder_sectpr(props)
        if index == len(sections) - 1:
            body.append(props)
        else:
            _attach_boundary(body, props)
