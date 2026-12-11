"""Shared fixtures for figure continuation tests."""

from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import parse_xml

from gost_builder.postprocess.figure_legends import IMAGE_CAPTION
from gost_builder.profile import Profile, WorkType

CAPTION_BODY = "Рисунок 1 – Схема"
CAPTION_APPENDIX = "Рисунок А.1 – Модель"
APPENDIX_NUMBER = "А.1"
OUTPUT = "out.docx"
DOCUMENT = "word/document.xml"
PICTURE = (
    '<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
    ' xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
    "<w:r><w:drawing><wp:inline>"
    '<wp:docPr id="1" name="Picture" descr="scheme.png"/>'
    "<pic:pic><pic:nvPicPr>"
    '<pic:cNvPr id="1" name="Picture" descr="scheme.png"/>'
    "</pic:nvPicPr></pic:pic>"
    "</wp:inline></w:drawing></w:r></w:p>"
)


def ensure_caption_style(document: DocxDocument) -> None:
    styles = document.styles
    try:
        styles[IMAGE_CAPTION]
    except KeyError:
        styles.add_style(IMAGE_CAPTION, WD_STYLE_TYPE.PARAGRAPH)


def document_with_caption(text: str = CAPTION_BODY) -> DocxDocument:
    document = Document()
    ensure_caption_style(document)
    document.add_paragraph(text, IMAGE_CAPTION)
    return document


def document_with_picture_caption() -> DocxDocument:
    document = Document()
    ensure_caption_style(document)
    document.element.body.insert(0, parse_xml(PICTURE))
    document.add_paragraph(CAPTION_BODY, IMAGE_CAPTION)
    return document


def dstu_manifest() -> str:
    profile = Profile.DSTU.value
    work_type = WorkType.COURSE_PAPER.value
    lines = (
        'output = "out.docx"',
        'chapters = ["CHAPTER_1.md"]',
        f'profile = "{profile}"',
        f'work_type = "{work_type}"',
        "page_break_before_h1 = false",
        "",
    )
    return "\n".join(lines)
