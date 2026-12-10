"""Hanging indents and page-number tabs for table-of-contents entries."""

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from gost_builder.frame.geometry import PG_MAR, PG_SZ
from gost_builder.reference import constants
from gost_builder.reference.formatting import set_font, set_para


def format_toc_entry(style: constants.Style, level: int) -> None:
    """Shift one contents level and pin its page number to the right margin."""
    left = _place(style, level)
    _tabs(style, left)
    _hyphen(style)


def _place(style: constants.Style, level: int) -> Cm:
    step = (level - 1) * constants.TOC_LEVEL_STEP_CM
    left = Cm(constants.TOC_NUMBER_CM + step)
    set_font(style, constants.BODY_FONT_SIZE, color=(0, 0, 0))
    set_para(
        style,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=constants.TOC_ENTRY_SPACING,
        first_indent=Cm(0),
        space_before=0,
        space_after=0,
    )
    style.paragraph_format.left_indent = left
    hanging = Cm(constants.TOC_NUMBER_CM)
    style.paragraph_format.first_line_indent = -hanging
    return left


def _tabs(style: constants.Style, left: Cm) -> None:
    _reset(style.element.get_or_add_pPr(), left)


def _reset(properties: constants.Element, left: Cm) -> None:
    existing = properties.find(qn("w:tabs"))
    if existing is not None:
        properties.remove(existing)
    tabs = properties.makeelement(qn("w:tabs"), {})
    _left(properties, tabs, left)
    _right(properties, tabs)
    properties.append(tabs)


def _left(properties: constants.Element, tabs: constants.Element, left: Cm) -> None:
    position = str(left.twips)
    attrs = {qn("w:val"): "left", qn("w:pos"): position}
    tabs.append(properties.makeelement(qn("w:tab"), attrs))


def _right(properties: constants.Element, tabs: constants.Element) -> None:
    page = int(PG_SZ["w"])
    margins = int(PG_MAR["left"]) + int(PG_MAR["right"])
    position = str(page - margins)
    attrs = {
        qn("w:val"): "right",
        qn("w:leader"): "dot",
        qn("w:pos"): position,
    }
    tabs.append(properties.makeelement(qn("w:tab"), attrs))


def _hyphen(style: constants.Style) -> None:
    properties = style.element.get_or_add_pPr()
    name = qn("w:suppressAutoHyphens")
    if properties.find(name) is None:
        properties.append(properties.makeelement(name, {}))
