"""Apply GOST paragraph formatting to list items."""

from docx.document import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.shared import Pt
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from gost_builder.ooxml import WORD_TAG_PREFIX
from gost_builder.postprocess.bibliography import fix_bibliography
from gost_builder.postprocess.numbering import BODY_FONT_SIZE, FONT, set_marker_indent, set_rfonts
from gost_builder.postprocess.styles import style_name

FILTER_STYLE_PREFIX = "GOST"


def set_run_font(run: Run, size: int = 14, *, italic: bool | None = None) -> None:
    """Set run font."""
    run.font.name = FONT
    run.font.size = Pt(size)
    if italic is not None:
        run.font.italic = italic
    set_rfonts(run._element.get_or_add_rPr())


def fix_paragraphs(doc: DocxDocument) -> None:
    """GOST formatting for list items and bibliography entries.

    Captions arrive already styled from the filter and are skipped. Bibliography
    entries share list numbering, so their hanging indent is applied after body
    lists.
    """
    for paragraph in doc.paragraphs:
        if _is_list_paragraph(paragraph):
            _format_list_paragraph(paragraph)
    fix_bibliography(doc)


def _is_list_paragraph(paragraph: Paragraph) -> bool:
    style = style_name(paragraph)
    if style.startswith(FILTER_STYLE_PREFIX):
        return False
    properties = paragraph._p.find(f"{WORD_TAG_PREFIX}pPr")
    numbered = properties is not None and properties.find(f"{WORD_TAG_PREFIX}numPr") is not None
    return numbered or "List" in style or style == "Compact"


def _format_list_paragraph(paragraph: Paragraph) -> None:
    for run in paragraph.runs:
        set_run_font(run, BODY_FONT_SIZE)
    formatting = paragraph.paragraph_format
    formatting.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    formatting.line_spacing = 1.5
    formatting.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    set_marker_indent(paragraph._p.get_or_add_pPr())
