"""OOXML paragraph properties for DSTU heading styles."""

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from gost_builder.reference import constants
from gost_builder.reference.formatting import set_font, set_para


def keep_with_next(style: constants.Style) -> None:
    """Hold a heading on the same page as the following paragraph."""
    style.paragraph_format.keep_with_next = True


def suppress_hyphens(style: constants.Style) -> None:
    """Disable automatic hyphenation inside the heading."""
    properties = style.element.get_or_add_pPr()
    name = qn("w:suppressAutoHyphens")
    if properties.find(name) is None:
        properties.append(properties.makeelement(name, {}))


def format_dstu_heading(style: constants.Style, size: int) -> None:
    """Section and subsection heading look for the DSTU 2026 profile."""
    space = constants.DSTU_HEADING_SPACE_PT
    set_font(style, size, bold=True, color=(0, 0, 0))
    set_para(
        style,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=constants.DSTU_HEADING_LINE_SPACING,
        first_indent=Cm(constants.FIRST_LINE_INDENT_CM),
        space_before=space,
        space_after=space,
    )
    keep_with_next(style)
    suppress_hyphens(style)
