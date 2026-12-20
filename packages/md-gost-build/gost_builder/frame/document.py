"""Apply the configured GOST frame to the main-text sections of a Word document."""

from docx.document import Document

from gost_builder.frame.headers import build_headers
from gost_builder.frame.parts import attach_parts, ensure_styles
from gost_builder.frame.section_xml import edit_document
from gost_builder.frame.settings import FrameSettings


def add_frame(doc: Document, settings: FrameSettings) -> None:
    """Attach the frame before footer numbering and chapter insertion."""
    ids = attach_parts(doc, build_headers(settings))
    ensure_styles(doc)
    edit_document(doc.element, ids, int(settings["page_start"]))
