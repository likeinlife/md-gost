"""Replace manifest insertion markers with isolated native Word sections."""

from collections.abc import Iterator
from copy import deepcopy

from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.section_headers import SectionHeaders
from gost_builder.inserts.section_layout import (
    Section,
    sections_of,
    set_start_type,
    write_sections,
)

_MARKER_PREFIX = "MDGostInsert"
_STYLE_PATH = f"./{word_tag('pPr')}/{word_tag('pStyle')}"


def _marker_index(block: Element) -> int | None:
    style = block.find(_STYLE_PATH)
    name = "" if style is None else style.get(word_tag("val"), "")
    if name.startswith(_MARKER_PREFIX) and name[len(_MARKER_PREFIX) :].isdecimal():
        return int(name[len(_MARKER_PREFIX) :])
    return None


def _host_fragment(section: Section, blocks: list[Element], *, resumed: bool) -> Section:
    fragment = Section(blocks, deepcopy(section.properties))
    if resumed:
        title_page = fragment.properties.find(word_tag("titlePg"))
        if title_page is not None:
            fragment.properties.remove(title_page)
    return fragment


def _fragments(section: Section) -> Iterator[Section | int]:
    blocks: list[Element] = []
    resumed = False
    for block in section.blocks:
        index = _marker_index(block)
        if index is None:
            blocks.append(block)
            continue
        if blocks:
            yield _host_fragment(section, blocks, resumed=resumed)
            resumed = True
            blocks = []
        yield index
    if blocks:
        yield _host_fragment(section, blocks, resumed=resumed)


def _insert_sections(inserts: list[Element], headers: SectionHeaders) -> dict[int, list[Section]]:
    even_odd = headers.inserts_even_odd or (False,) * len(inserts)
    return {
        index: list(sections_of(body, headers, even_odd=setting))
        for index, (body, setting) in enumerate(zip(inserts, even_odd, strict=True))
    }


def _take_insert(inserts: dict[int, list[Section]], index: int) -> list[Section]:
    insertion = inserts.pop(index, None)
    if insertion is None:
        message = f"unexpected DOCX insertion marker: {index}"
        raise BuildError(message)
    set_start_type(insertion[0])
    return insertion


def _join(
    fragments: Iterator[Section | int],
    inserts: dict[int, list[Section]],
) -> list[Section]:
    assembled: list[Section] = []
    after_insert = False
    for fragment in fragments:
        if isinstance(fragment, Section):
            if after_insert:
                set_start_type(fragment)
            after_insert = False
            assembled.append(fragment)
            continue
        assembled.extend(_take_insert(inserts, fragment))
        after_insert = True
    return assembled


def assemble(
    host_body: Element,
    inserts: list[Element],
    headers: SectionHeaders,
    *,
    page_start: int | None,
) -> None:
    """Resolve manifest markers and write sections with continuous page numbers."""
    host = sections_of(host_body, headers, even_odd=headers.host_even_odd)
    fragments = (piece for section in host for piece in _fragments(section))
    pending = _insert_sections(inserts, headers)
    assembled = _join(fragments, pending)
    if pending:
        message = f"missing DOCX insertion markers: {sorted(pending)}"
        raise BuildError(message)
    headers.omit_redundant_blanks(section.properties for section in assembled)
    write_sections(host_body, assembled, page_start)
