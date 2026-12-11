"""Define the GOST caption styles."""

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from gost_builder.profile import Profile
from gost_builder.reference import constants
from gost_builder.reference.formatting import find_style, make_para_style
from gost_builder.reference.heading_props import suppress_hyphens

FIGURE_LEGEND = "GOSTFigureLegend"


def apply_caption_styles(
    styles: object,
    normal: object,
    profile: Profile | None = None,
) -> None:
    """Apply caption styles."""
    _image_caption(styles, normal)
    _figure_legend(styles, normal)
    _table_caption(styles, normal)
    _table_label_style(styles)
    _listing_caption(styles, normal, profile)


def _image_caption(styles: object, normal: object) -> None:
    style = make_para_style(
        styles,
        "GOSTImageCaption",
        normal,
        size=constants.CAPTION_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        spacing=constants.NOTE_LINE_SPACING,
        first_indent=Cm(0),
        space_before=6,
        space_after=6,
        italic=False,
    )
    suppress_hyphens(style)


def _figure_legend(styles: object, normal: object) -> None:
    style = make_para_style(
        styles,
        FIGURE_LEGEND,
        normal,
        size=constants.CAPTION_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        spacing=constants.NOTE_LINE_SPACING,
        first_indent=Cm(0),
        space_before=0,
        space_after=0,
        italic=False,
    )
    suppress_hyphens(style)


def _table_caption(styles: object, normal: object) -> None:
    # DSTU § 5.6.5: left, no first-line indent, directly above the table.
    # space_after=0 — a 6 pt gap looked like a stray blank line; letter-spacing
    # stays only on the «Таблица» run (GOSTTableLabel), not via jc=both.
    style = make_para_style(
        styles,
        "GOSTTableCaption",
        normal,
        size=constants.CAPTION_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=constants.NOTE_LINE_SPACING,
        first_indent=Cm(0),
        space_before=6,
        space_after=0,
        italic=False,
    )
    style.paragraph_format.left_indent = Cm(0)
    suppress_hyphens(style)


def _table_label_style(styles: constants.Style) -> None:
    style = find_style(styles, "GOSTTableLabel")
    if style is None:
        style = styles.add_style("GOSTTableLabel", WD_STYLE_TYPE.CHARACTER)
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


def _listing_caption(
    styles: object,
    normal: object,
    profile: Profile | None,
) -> None:
    # DSTU § 9: listing captions match body size (14 pt), not figure/table 12 pt.
    size = constants.BODY_FONT_SIZE if profile is Profile.DSTU else constants.CAPTION_FONT_SIZE
    style = make_para_style(
        styles,
        "GOSTListingCaption",
        normal,
        size=size,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=constants.NOTE_LINE_SPACING,
        first_indent=Cm(0),
        space_before=6,
        space_after=6,
        italic=False,
    )
    suppress_hyphens(style)
