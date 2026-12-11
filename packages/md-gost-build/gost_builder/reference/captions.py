"""Define the GOST caption styles."""

from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from gost_builder.profile import Profile
from gost_builder.reference import constants
from gost_builder.reference.formatting import make_para_style

TABLE_LABEL_SPACING_TWIPS = "20"


def apply_caption_styles(
    styles: object,
    normal: object,
    profile: Profile | None = None,
) -> None:
    """Apply caption styles."""
    _image_caption(styles, normal)
    _table_caption(styles, normal)
    _table_label_style(styles)
    _listing_caption(styles, normal, profile)


def _image_caption(styles: object, normal: object) -> None:
    make_para_style(
        styles,
        "GOSTImageCaption",
        normal,
        size=constants.CAPTION_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        spacing=1.0,
        first_indent=Cm(0),
        space_before=6,
        space_after=6,
        italic=False,
    )


def _table_caption(styles: object, normal: object) -> None:
    make_para_style(
        styles,
        "GOSTTableCaption",
        normal,
        size=constants.CAPTION_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=1.0,
        first_indent=Cm(0),
        space_before=6,
        space_after=6,
        italic=False,
    )


def _table_label_style(styles: constants.Style) -> None:
    style = styles.add_style("GOSTTableLabel", WD_STYLE_TYPE.CHARACTER)
    properties = style.element.get_or_add_rPr()
    spacing = properties.makeelement(qn("w:spacing"), {qn("w:val"): TABLE_LABEL_SPACING_TWIPS})
    properties.append(spacing)


def _listing_caption(
    styles: object,
    normal: object,
    profile: Profile | None,
) -> None:
    # DSTU § 9: listing captions match body size (14 pt), not figure/table 12 pt.
    size = constants.BODY_FONT_SIZE if profile is Profile.DSTU else constants.CAPTION_FONT_SIZE
    make_para_style(
        styles,
        "GOSTListingCaption",
        normal,
        size=size,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=1.0,
        first_indent=Cm(0),
        space_before=6,
        space_after=6,
        italic=False,
    )
