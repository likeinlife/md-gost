"""Place form 2 / 2a drawings on the physical A4 edge insets."""

import re

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.geometry import (
    FRAME_HEIGHT_EMU,
    FRAME_LEFT_EMU,
    FRAME_STYLE,
    FRAME_TOP_EMU,
    FRAME_WIDTH_EMU,
)

VML = "urn:schemas-microsoft-com:vml"
DRAWING = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
DRAWING_MAIN = "http://schemas.openxmlformats.org/drawingml/2006/main"
WORD_GROUP = "http://schemas.microsoft.com/office/word/2010/wordprocessingGroup"
Z_INDEX = re.compile(r"z-index:\d+")
# Nested stamp cells stay in local coords; the outer frame is page-sized EMUs.
_OUTER_EXTENT_FLOOR = FRAME_WIDTH_EMU // 2


def place_frame(tree: Element) -> None:
    """Put both form drawings on the physical A4 edge insets from geometry.py."""
    for group in tree.iter(f"{{{VML}}}group"):
        style = group.get("style")
        if style is not None and "margin-left" in style:
            group.set("style", _vml_style(style))
    for anchor in tree.iter(f"{{{DRAWING}}}anchor"):
        _drawing_box(anchor)
        for properties in anchor.iter(f"{{{WORD_GROUP}}}grpSpPr"):
            _resize_outer_transform(properties)


def _vml_style(previous: str) -> str:
    found = Z_INDEX.search(previous)
    if found is None:
        return FRAME_STYLE
    return f"{FRAME_STYLE};{found.group(0)}"


def _drawing_box(anchor: Element) -> None:
    horizontal = anchor.find(f"{{{DRAWING}}}positionH")
    vertical = anchor.find(f"{{{DRAWING}}}positionV")
    extent = anchor.find(f"{{{DRAWING}}}extent")
    if horizontal is None or vertical is None or extent is None:
        message = "Missing frame drawing anchor geometry"
        raise BuildError(message)
    # Both anchors start at the sheet edge. Form 2 uses leftMargin/topMargin
    # because LibreOffice drops page offsets on first-page grouped text boxes.
    _set_offset(horizontal, FRAME_LEFT_EMU)
    _set_offset(vertical, FRAME_TOP_EMU)
    extent.set("cx", str(FRAME_WIDTH_EMU))
    extent.set("cy", str(FRAME_HEIGHT_EMU))


def _resize_outer_transform(properties: Element) -> None:
    """Match the outer wgp xfrm to wp:extent; leave stamp-cell subgroups alone.

    Form 2 / 2a templates ship with different native group sizes. Word then
    scales each stamp differently, so the visible frame edge drifts between the
    title page and the following pages.
    """
    transform = properties.find(f"{{{DRAWING_MAIN}}}xfrm")
    extent = _outer_extent(transform)
    if extent is None or transform is None:
        return
    extent.set("cx", str(FRAME_WIDTH_EMU))
    extent.set("cy", str(FRAME_HEIGHT_EMU))
    offset = transform.find(f"{{{DRAWING_MAIN}}}off")
    if offset is not None:
        offset.set("x", "0")
        offset.set("y", "0")


def _outer_extent(transform: Element | None) -> Element | None:
    if transform is None:
        return None
    extent = transform.find(f"{{{DRAWING_MAIN}}}ext")
    child_extent = transform.find(f"{{{DRAWING_MAIN}}}chExt")
    if extent is None or child_extent is None:
        return None
    if int(extent.get("cx", "0")) < _OUTER_EXTENT_FLOOR:
        return None
    return extent


def _set_offset(position: Element, emus: int) -> None:
    offset = position.find(f"{{{DRAWING}}}posOffset")
    if offset is None:
        offset = etree.SubElement(position, f"{{{DRAWING}}}posOffset")
    offset.text = str(emus)
    for child in list(position):
        if child is not offset:
            position.remove(child)
