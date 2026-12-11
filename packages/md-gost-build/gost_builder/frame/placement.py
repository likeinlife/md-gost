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
Z_INDEX = re.compile(r"z-index:\d+")


def place_frame(tree: Element) -> None:
    """Put both form drawings on the physical A4 edge insets from geometry.py."""
    for group in tree.iter(f"{{{VML}}}group"):
        style = group.get("style")
        if style is not None and "margin-left" in style:
            group.set("style", _vml_style(style))
    for anchor in tree.iter(f"{{{DRAWING}}}anchor"):
        _drawing_box(anchor)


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
    horizontal.set("relativeFrom", "page")
    vertical.set("relativeFrom", "page")
    _set_offset(horizontal, FRAME_LEFT_EMU)
    _set_offset(vertical, FRAME_TOP_EMU)
    extent.set("cx", str(FRAME_WIDTH_EMU))
    extent.set("cy", str(FRAME_HEIGHT_EMU))


def _set_offset(position: Element, emus: int) -> None:
    offset = position.find(f"{{{DRAWING}}}posOffset")
    if offset is None:
        offset = etree.SubElement(position, f"{{{DRAWING}}}posOffset")
    offset.text = str(emus)
    for child in list(position):
        if child is not offset:
            position.remove(child)
