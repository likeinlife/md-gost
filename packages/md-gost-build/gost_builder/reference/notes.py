"""Paragraph and character styles for DSTU notes and footnotes."""

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from gost_builder.profile import Profile
from gost_builder.reference import constants
from gost_builder.reference.formatting import find_style, make_para_style, set_font, set_para

NOTE_STYLES = (
    "GOSTNote",
    "GOSTNotes",
    "GOSTTableNote",
    "GOSTTableFootnote",
)
NOTE_LABEL_STYLE = "GOSTNoteLabel"
FOOTNOTE_TEXT = "Footnote Text"
FOOTNOTE_REFERENCE = "Footnote Reference"


def apply_note_styles(styles: object, normal: object, profile: Profile | None) -> None:
    """Define note styles; tighten footnote look under the DSTU profile."""
    for name in NOTE_STYLES:
        _note_paragraph(styles, normal, name)
    _note_label(styles)
    if profile is Profile.DSTU:
        _dstu_footnote_text(styles)
        _ensure_superscript(styles)


def _note_paragraph(styles: object, normal: object, name: str) -> None:
    make_para_style(
        styles,
        name,
        normal,
        size=constants.NOTE_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        spacing=constants.NOTE_LINE_SPACING,
        first_indent=Cm(constants.FIRST_LINE_INDENT_CM),
        space_before=0,
        space_after=0,
        italic=False,
    )


def _note_label(styles: constants.Style) -> None:
    style = find_style(styles, NOTE_LABEL_STYLE)
    if style is None:
        style = styles.add_style(NOTE_LABEL_STYLE, WD_STYLE_TYPE.CHARACTER)
    properties = style.element.get_or_add_rPr()
    spacing = properties.find(qn("w:spacing"))
    if spacing is None:
        spacing = properties.makeelement(
            qn("w:spacing"),
            {qn("w:val"): constants.NOTE_LABEL_SPACING_TWIPS},
        )
        properties.append(spacing)
    else:
        spacing.set(qn("w:val"), constants.NOTE_LABEL_SPACING_TWIPS)


def _dstu_footnote_text(styles: constants.Style) -> None:
    style = find_style(styles, FOOTNOTE_TEXT)
    if style is None:
        return
    set_font(style, constants.NOTE_FONT_SIZE)
    set_para(
        style,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        spacing=constants.NOTE_LINE_SPACING,
        first_indent=Cm(constants.FIRST_LINE_INDENT_CM),
        space_before=0,
        space_after=0,
    )


def _ensure_superscript(styles: constants.Style) -> None:
    style = find_style(styles, FOOTNOTE_REFERENCE)
    if style is None:
        return
    properties = style.element.get_or_add_rPr()
    align = properties.find(qn("w:vertAlign"))
    if align is None:
        align = properties.makeelement(qn("w:vertAlign"), {})
        properties.append(align)
    align.set(qn("w:val"), "superscript")
