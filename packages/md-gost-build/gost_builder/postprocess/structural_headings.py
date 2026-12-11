"""Centre DSTU structural headings and open numbered sections on a new page."""

from docx.document import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

from gost_builder.postprocess.styles import style_name
from gost_builder.profile import Profile, WorkType
from gost_builder.reference import constants
from gost_builder.structural import PAGE_BREAK_WORK_TYPES, is_dstu_structural_title

HEADING_ONE = "Heading1"


def format_dstu_headings(
    doc: DocxDocument,
    *,
    profile: Profile | None,
    work_type: WorkType | None,
    page_break: bool,
) -> None:
    """Apply DSTU structural look and section page breaks when the profile is set."""
    if profile is not Profile.DSTU:
        return
    for paragraph in doc.paragraphs:
        _format_heading(paragraph, work_type=work_type, page_break=page_break)


def _format_heading(
    paragraph: Paragraph,
    *,
    work_type: WorkType | None,
    page_break: bool,
) -> None:
    if style_name(paragraph).replace(" ", "") != HEADING_ONE:
        return
    if is_dstu_structural_title(paragraph.text):
        _structural_look(paragraph)
        return
    if work_type in PAGE_BREAK_WORK_TYPES or page_break:
        _start_section_page(paragraph)


def _structural_look(paragraph: Paragraph) -> None:
    formatting = paragraph.paragraph_format
    formatting.alignment = WD_ALIGN_PARAGRAPH.CENTER
    formatting.first_line_indent = Cm(0)
    formatting.keep_with_next = True
    _start_section_page(paragraph)
    formatting.space_after = Pt(constants.DSTU_HEADING_SPACE_PT)
    for run in paragraph.runs:
        run.font.bold = True
        run.font.size = Pt(constants.HEADING_FONT_SIZE)


def _start_section_page(paragraph: Paragraph) -> None:
    """Open the heading on a new page without a top-of-page space_before gap.

    Word keeps ``space_before`` after a page break, so the DSTU two-line отбивка
    would otherwise sit between the frame and the heading. Keep the after-gap.
    """
    formatting = paragraph.paragraph_format
    formatting.page_break_before = True
    formatting.space_before = Pt(0)
