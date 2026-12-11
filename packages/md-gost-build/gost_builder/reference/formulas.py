"""Define formula and bibliography paragraph styles."""

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Twips

from gost_builder.reference import constants
from gost_builder.reference.formatting import make_para_style


def apply_formula_styles(styles: object, normal: object) -> None:
    """Apply formula styles."""
    _formula(styles, normal)
    _formula_number(styles, normal)
    _explanation(styles, normal)
    _bibliography(styles, normal)


def _formula(styles: object, normal: object) -> None:
    make_para_style(
        styles,
        "GOSTFormula",
        normal,
        size=constants.BODY_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        spacing=1.0,
        first_indent=Cm(0),
        space_before=0,
        space_after=0,
        italic=False,
    )


def _formula_number(styles: object, normal: object) -> None:
    make_para_style(
        styles,
        "GOSTFormulaNumber",
        normal,
        size=constants.BODY_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.RIGHT,
        spacing=1.0,
        first_indent=Cm(0),
        space_before=0,
        space_after=0,
        italic=False,
    )


def _explanation(styles: object, normal: object) -> None:
    make_para_style(
        styles,
        "GOSTExplanation",
        normal,
        size=constants.BODY_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        spacing=constants.BODY_LINE_SPACING,
        first_indent=Cm(0),
        space_before=0,
        space_after=0,
        italic=False,
    )


def _bibliography(styles: object, normal: object) -> None:
    # Hanging wrap under the entry text (same gap as body lists). Justify is
    # avoided: a section break on the last entry stretches the final line.
    style = make_para_style(
        styles,
        "GOSTBibliography",
        normal,
        size=constants.BODY_FONT_SIZE,
        align=WD_ALIGN_PARAGRAPH.LEFT,
        spacing=constants.BODY_LINE_SPACING,
        first_indent=Cm(0),
        space_before=0,
        space_after=0,
        italic=False,
    )
    _hanging_bib_indent(style)


def _hanging_bib_indent(style: constants.Style) -> None:
    text_left = constants.INDENT_TWIPS + constants.MARKER_GAP_TWIPS
    formatting = style.paragraph_format
    formatting.left_indent = Twips(text_left)
    formatting.first_line_indent = Twips(-constants.MARKER_GAP_TWIPS)
