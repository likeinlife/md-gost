"""Complete the python-docx starter document before styling the GOST paragraphs."""

from pathlib import Path
from typing import TYPE_CHECKING, cast

from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.style import WD_STYLE_TYPE
from docx.shared import Twips
from gost_core.profile import Profile

from gost_builder.reference import constants
from gost_builder.reference.formatting import set_font
from gost_builder.reference.notes import FOOTNOTE_REFERENCE, FOOTNOTE_TEXT
from gost_builder.reference.styles import apply_styles

if TYPE_CHECKING:
    from docx.styles.style import CharacterStyle, ParagraphStyle

_COMPACT_GAP_TWIPS = 36
_PARAGRAPH_STYLES = ("First Paragraph", "Image Caption", "Table Caption", FOOTNOTE_TEXT)


def _paragraph_style(doc: DocxDocument, name: str, base: str) -> "ParagraphStyle":
    style = cast("ParagraphStyle", doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH))
    style.base_style = cast("ParagraphStyle", doc.styles[base])
    return style


def new_document(profile: Profile | None) -> DocxDocument:
    """Load a fresh, independently editable copy of a packaged template."""
    return Document(str(template_path(profile)))


def template_path(profile: Profile | None) -> Path:
    """Use a different starter for each set of layout rules."""
    name = profile.value if profile else "default"
    return Path(__file__).with_name("templates") / f"{name}.docx"


def create_template(profile: Profile | None) -> DocxDocument:
    """Supply the paragraph and character styles consumed by the GOST passes."""
    doc = Document()
    styles = doc.styles
    for name in _PARAGRAPH_STYLES:
        _paragraph_style(doc, name, "Normal")
    compact = _paragraph_style(doc, "Compact", "Body Text")
    compact.paragraph_format.space_before = Twips(_COMPACT_GAP_TWIPS)
    compact.paragraph_format.space_after = Twips(_COMPACT_GAP_TWIPS)
    for name in ("Hyperlink", FOOTNOTE_REFERENCE, "Verbatim Char"):
        styles.add_style(name, WD_STYLE_TYPE.CHARACTER)
    cast("CharacterStyle", styles[FOOTNOTE_REFERENCE]).font.superscript = True
    set_font(styles[FOOTNOTE_TEXT], constants.NOTE_FONT_SIZE)
    apply_styles(doc, profile=profile)
    return doc
