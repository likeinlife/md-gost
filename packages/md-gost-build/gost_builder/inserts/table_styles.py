"""Preserve the precedence of table styles over document defaults in Word cells."""

from copy import deepcopy

from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL, child_first
from gost_builder.inserts.style_defaults import PARAGRAPH, STYLE_ID, STYLE_TAG, STYLE_TYPE
from gost_builder.inserts.table_defaults import apply_table_defaults


def table_paragraphs(root: Element, mapping: dict[str, str]) -> None:
    """Switch cell paragraphs to equivalent styles that inherit document defaults from the table."""
    for cell in root.iter(word_tag("tc")):
        for style in cell.iter(word_tag("pStyle")):
            variant = mapping.get(style.get(WORD_VAL, ""))
            if variant is not None:
                style.set(WORD_VAL, variant)


def table_cascade(host: Element, base: Element, styles: list[Element]) -> dict[str, str]:
    """Place document defaults below table and conditional formatting for all cell paragraphs."""
    prefix = _namespace(host)
    apply_table_defaults(styles, base)
    return _copy_paragraphs(host, styles, prefix)


def _copy_paragraphs(host: Element, styles: list[Element], prefix: str) -> dict[str, str]:
    paragraphs = [style for style in styles if style.get(STYLE_TYPE) == PARAGRAPH]
    identifiers = (style.attrib[STYLE_ID] for style in paragraphs)
    variants = {sid: prefix + sid for sid in identifiers}
    for paragraph in paragraphs:
        host.append(_variant(paragraph, variants, prefix))
    return variants


def _namespace(host: Element) -> str:
    prefix = "TableParagraph_"
    identifiers = [style.attrib[STYLE_ID] for style in host.findall(STYLE_TAG)]
    while any(sid.startswith(prefix) for sid in identifiers):
        prefix = f"_{prefix}"
    return prefix


def _identify(style: Element, prefix: str, name: str) -> None:
    style.set(STYLE_ID, prefix + name)
    child_first(style, "name").set(WORD_VAL, prefix + name)


def _variant(style: Element, mapping: dict[str, str], prefix: str) -> Element:
    variant = deepcopy(style)
    _identify(variant, prefix, style.attrib[STYLE_ID])
    for tag in ("basedOn", "next"):
        edge = variant.find(word_tag(tag))
        if edge is not None:
            reference = mapping.get(edge.get(WORD_VAL, ""))
            if reference is None:
                variant.remove(edge)
            else:
                edge.set(WORD_VAL, reference)
    return variant
