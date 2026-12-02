"""Resolve Word's per-source inheritance of default, first and even headers and footers."""

from collections.abc import Iterable
from dataclasses import dataclass

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE

REL_ID = f"{{{RELATIONSHIPS_NAMESPACE}}}id"
HEADER_KINDS = ("default", "even", "first")
REFERENCE_TAGS = (word_tag("headerReference"), word_tag("footerReference"))
HeaderSlots = dict[tuple[str, str], str]


@dataclass(frozen=True)
class SectionHeaders:
    """Empty parts used at joins and the original even-page setting of each file."""

    blank_header: str
    blank_footer: str
    host_even_odd: bool = False
    inserts_even_odd: tuple[bool, ...] = ()

    def omit_redundant_blanks(self, sections: Iterable[Element]) -> None:
        """Introduce an empty story only where a join must clear an inherited one.

        Word reserves vertical space for a referenced empty paragraph. A slot
        that was empty from the start can instead remain absent on every page.
        """
        occupied: set[tuple[str, str]] = set()
        blanks = (self.blank_header, self.blank_footer)
        for section in sections:
            for reference in list(section.iterchildren(*REFERENCE_TAGS)):
                slot = (etree.QName(reference).localname, reference.attrib[word_tag("type")])
                if reference.attrib[REL_ID] not in blanks:
                    occupied.add(slot)
                    continue
                if slot in occupied:
                    occupied.remove(slot)
                else:
                    section.remove(reference)


def source_defaults(headers: SectionHeaders) -> HeaderSlots:
    """Start the source with an empty header and footer for each page kind."""
    blanks = {"headerReference": headers.blank_header, "footerReference": headers.blank_footer}
    return {(tag, kind): blank for tag, blank in blanks.items() for kind in HEADER_KINDS}


def _remember_links(section: Element, tag: str, defaults: HeaderSlots) -> None:
    for ref in section.findall(word_tag(tag)):
        kind = ref.get(word_tag("type"))
        identifier = ref.get(REL_ID)
        if kind and identifier:
            defaults[tag, kind] = identifier
        section.remove(ref)


def read_references(section: Element, defaults: HeaderSlots, *, even_odd: bool) -> None:
    """Resolve linked slots before a different document can become their predecessor."""
    for tag in ("headerReference", "footerReference"):
        _remember_links(section, tag, defaults)
        for kind in HEADER_KINDS:
            source_kind = "default" if kind == "even" and not even_odd else kind
            ref = etree.SubElement(section, word_tag(tag))
            ref.set(word_tag("type"), kind)
            ref.set(REL_ID, defaults[tag, source_kind])
