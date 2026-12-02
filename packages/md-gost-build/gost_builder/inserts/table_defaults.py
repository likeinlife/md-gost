"""Keep document defaults below table and cell formatting in foreign tables."""

from collections.abc import Iterator
from copy import deepcopy

from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL
from gost_builder.inserts.style_defaults import STYLE_ID, STYLE_TYPE

PROPERTY_ORDER = tuple(map(word_tag, ("pPr", "rPr", "tblPr", "trPr", "tcPr", "tblStylePr")))


def apply_table_defaults(styles: list[Element], base: Element) -> None:
    """Fill missing table properties without overriding a source table's inheritance chain."""
    tables = _table_styles(styles)
    # Compare against the source before adding fallback properties to any style.
    original = {sid: deepcopy(style) for sid, style in tables.items()}
    for sid, style in tables.items():
        for properties in base.iterchildren(*PROPERTY_ORDER[:2]):
            _apply_fallback(style, properties, list(_ancestors(sid, original)))


def _ancestors(sid: str, original: dict[str, Element]) -> Iterator[Element]:
    visited = set()
    while sid in original and sid not in visited:
        visited.add(sid)
        style = original[sid]
        yield style
        parent = style.find(word_tag("basedOn"))
        sid = "" if parent is None else parent.get(WORD_VAL, "")


def _apply_fallback(style: Element, properties: Element, chain: list[Element]) -> None:
    fallback = deepcopy(properties)
    for ancestor in chain:
        inherited = ancestor.find(properties.tag)
        if inherited is not None:
            _subtract(fallback, inherited)
    if len(fallback):
        _fill(style, fallback)


def _subtract(fallback: Element, inherited: Element) -> None:
    for original in inherited:
        prop = fallback.find(original.tag)
        if prop is not None:
            for attr in original.attrib:
                prop.attrib.pop(attr, None)
            if not prop.attrib:
                fallback.remove(prop)


def _fill(style: Element, properties: Element) -> None:
    existing = style.find(properties.tag)
    if existing is None:
        later = PROPERTY_ORDER[PROPERTY_ORDER.index(properties.tag) + 1 :]
        following = next(style.iterchildren(*later), None)
        if following is None:
            style.append(properties)
        else:
            following.addprevious(properties)
    else:
        for fallback in properties:
            target = existing.find(fallback.tag)
            if target is None:
                existing.append(deepcopy(fallback))
            else:
                target.attrib.update(fallback.attrib)


def _table_styles(styles: list[Element]) -> dict[str, Element]:
    tables = (style for style in styles if style.get(STYLE_TYPE) == "table")
    return {style.attrib[STYLE_ID]: style for style in tables}
