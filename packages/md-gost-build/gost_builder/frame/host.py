"""Normalize the paragraph that hosts a frame drawing."""

from lxml.etree import _Element as Element

from gost_builder.ooxml import WORD_NAMESPACE

_ANCHOR = ".//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}anchor"
_SPACING = ("spacing", "contextualSpacing", "ind")


def clear_host_spacing(tree: Element) -> None:
    """Drop host-paragraph spacing so form 2 and 2a share the same layout box."""
    for properties in _hosts(tree):
        _drop_spacing(properties)


def _hosts(tree: Element) -> list[Element]:
    found: list[Element] = []
    for paragraph in tree.iter(f"{{{WORD_NAMESPACE}}}p"):
        if paragraph.find(_ANCHOR) is None:
            continue
        properties = paragraph.find(f"{{{WORD_NAMESPACE}}}pPr")
        if properties is not None:
            found.append(properties)
    return found


def _drop_spacing(properties: Element) -> None:
    for tag in _SPACING:
        child = properties.find(f"{{{WORD_NAMESPACE}}}{tag}")
        if child is not None:
            properties.remove(child)
