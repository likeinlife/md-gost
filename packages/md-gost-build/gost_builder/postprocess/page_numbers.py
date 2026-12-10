"""Give generated pages a continuous page number and keep appendix headers empty."""

from pathlib import Path

from docx import Document, document
from docx.enum.section import WD_HEADER_FOOTER
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import parse_xml
from docx.parts.hdrftr import HeaderPart
from docx.section import Section
from docx.shared import Pt
from docx.text.paragraph import Paragraph

from gost_builder.manifest import PAGE_NUMBER_PLACEHOLDER
from gost_builder.ooxml import APPENDIX_HEADER_ID, WORD_NAMESPACE

DEFAULT = WD_HEADER_FOOTER.PRIMARY


def add_page_numbers(path: Path, *, setting: bool | str, framed: bool) -> None:
    """Use a right-aligned PAGE field on generated pages without a frame."""
    doc = Document(str(path))
    numbered = [section for section in doc.sections if not framed or _is_appendix(section)]
    if not numbered:
        return
    template = setting if isinstance(setting, str) else PAGE_NUMBER_PLACEHOLDER
    _format_numbered_footer(numbered[0].footer.paragraphs[0], template)
    if framed:
        _clear_inherited_numbers_on_framed_pages(doc)
    doc.save(str(path))


def _format_numbered_footer(paragraph: Paragraph, template: str) -> None:
    paragraph.clear()
    paragraph.style = "Normal"
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    prefix, _, suffix = template.partition(PAGE_NUMBER_PLACEHOLDER)
    paragraph.add_run(prefix)
    _append_page_field(paragraph)
    paragraph.add_run(suffix)


def _is_appendix(section: Section) -> bool:
    reference = section._sectPr.get_headerReference(DEFAULT)
    return reference is not None and reference.rId == APPENDIX_HEADER_ID


def _clear_inherited_numbers_on_framed_pages(doc: document.Document) -> None:
    previous_appendix = False
    for section in doc.sections:
        appendix = _is_appendix(section)
        if previous_appendix and not appendix:
            # A missing reference would inherit the preceding appendix footer.
            section.footer.is_linked_to_previous = False
        previous_appendix = appendix


def use_appendix_header(doc: document.Document, section: Section) -> None:
    """Use appendix header."""
    first_section = doc.sections[0]
    if APPENDIX_HEADER_ID not in doc.part.rels:
        package = doc.part.package
        if package is None:
            message = "document package is missing"
            raise RuntimeError(message)
        header = HeaderPart.new(package)
        doc.part.rels.add_relationship(RT.HEADER, header, APPENDIX_HEADER_ID)
        _create_page_footer(first_section.footer.paragraphs[0])
    section._sectPr.add_headerReference(DEFAULT, APPENDIX_HEADER_ID)
    if section._sectPr.get_footerReference(DEFAULT) is None:
        footer_id = doc.part.relate_to(first_section.footer.part, RT.FOOTER)
        section._sectPr.add_footerReference(DEFAULT, footer_id)


def _create_page_footer(paragraph: Paragraph) -> None:
    paragraph.style = "Normal"
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Pt(0)
    _append_page_field(paragraph)


def _append_page_field(paragraph: Paragraph) -> None:
    field = (
        f'<w:fldSimple xmlns:w="{WORD_NAMESPACE}" w:instr="PAGE">'
        "<w:r><w:t>1</w:t></w:r></w:fldSimple>"
    )
    paragraph._p.append(parse_xml(field))
