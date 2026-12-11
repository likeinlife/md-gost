"""OOXML paragraph properties for DSTU heading styles."""

from docx.document import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from gost_builder.reference import constants
from gost_builder.reference.formatting import set_font, set_para

AUTO_HYPHENATION = qn("w:autoHyphenation")
SUPPRESS_HYPHENS = qn("w:suppressAutoHyphens")


def keep_with_next(style: constants.Style) -> None:
    """Hold a heading on the same page as the following paragraph."""
    style.paragraph_format.keep_with_next = True


def suppress_hyphens(style: constants.Style) -> None:
    """Disable automatic hyphenation inside the heading."""
    properties = style.element.get_or_add_pPr()
    if properties.find(SUPPRESS_HYPHENS) is None:
        properties.append(properties.makeelement(SUPPRESS_HYPHENS, {}))


def enable_auto_hyphenation(doc: DocxDocument) -> None:
    """Turn on document-level hyphenation for body text (DSTU § 5.1)."""
    settings = doc.settings.element
    if settings.find(AUTO_HYPHENATION) is None:
        settings.append(settings.makeelement(AUTO_HYPHENATION, {}))


def format_dstu_heading(style: constants.Style, size: int, *, name: str) -> None:
    """Section or subsection heading look for the DSTU 2026 profile."""
    before, after = _dstu_gaps(name)
    set_font(style, size, bold=True, color=(0, 0, 0))
    set_para(
        style,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=constants.DSTU_HEADING_LINE_SPACING,
        first_indent=Cm(constants.FIRST_LINE_INDENT_CM),
        space_before=before,
        space_after=after,
    )
    keep_with_next(style)
    suppress_hyphens(style)


def _dstu_gaps(name: str) -> tuple[float, float]:
    if name == "Heading 1":
        return constants.DSTU_SECTION_BEFORE_PT, constants.DSTU_SECTION_AFTER_PT
    return constants.DSTU_SUBSECTION_SPACE_PT, constants.DSTU_SUBSECTION_SPACE_PT
