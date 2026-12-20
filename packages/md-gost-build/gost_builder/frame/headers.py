"""Fill and load the reusable frame header templates."""

import re
from pathlib import Path
from types import MappingProxyType

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.constants import STAMP_NUMBER_ID
from gost_builder.frame.host import clear_host_spacing
from gost_builder.frame.placement import place_frame
from gost_builder.frame.sections import word_tag
from gost_builder.frame.settings import SHEETS, FrameSettings
from gost_builder.ooxml import WORD_NAMESPACE

FRAME = Path(__file__).resolve().parent / "templates"

PLACEHOLDERS = MappingProxyType(
    {
        "{{TITLE}}": "title",
        "{{DESIGNATION}}": "designation",
        "{{AUTHOR}}": "author",
        "{{CHECKER}}": "checker",
        "{{ORG}}": "org",
        "{{SHEETS}}": SHEETS,
        "{{FIRST_SHEET}}": "first_sheet",
    },
)
LEFTOVER = re.compile(r"\{\{[A-Z_]+\}\}")


def substitute(xml_bytes: bytes, frame_settings: FrameSettings) -> bytes:
    """Fill placeholders in a frame template in one pass."""
    tree = etree.fromstring(xml_bytes)
    for node in tree.findall(f".//{{{WORD_NAMESPACE}}}t"):
        if node.text == "{{FIRST_SHEET}}" and "first_sheet" not in frame_settings:
            _insert_page_field(node, "PAGE")
        elif node.text == "{{SHEETS}}" and SHEETS not in frame_settings:
            _insert_page_field(node, "NUMPAGES")
        else:
            node.text = _replace_fields(node.text, frame_settings)
    place_frame(tree)
    clear_host_spacing(tree)
    return etree.tostring(tree, xml_declaration=True, encoding="UTF-8", standalone=True)


def _insert_page_field(node: Element, instruction: str) -> None:
    """Keep the stamp's run formatting and let Word calculate the field after pagination."""
    run = node.getparent()
    if run is None:
        message = "Missing frame page-number run"
        raise BuildError(message)
    # LibreOffice takes the recalculated field's size from the paragraph style.
    style = run.find(f"../{word_tag('pPr')}/{word_tag('pStyle')}")
    if style is not None:
        style.set(word_tag("val"), STAMP_NUMBER_ID)
    node.text = "1"
    field = etree.Element(word_tag("fldSimple"))
    field.set(word_tag("instr"), instruction)
    field.set(word_tag("dirty"), "true")
    run.addprevious(field)
    field.append(run)


def _replace_fields(text: str | None, frame_settings: FrameSettings) -> str | None:
    if not text:
        return text
    if "{{" not in text:
        return text
    for token, key in PLACEHOLDERS.items():
        if token in text:
            text = text.replace(token, str(frame_settings[key]))
    leftover = LEFTOVER.search(text)
    if leftover:
        message = f"add_frame: unknown placeholder {leftover.group(0)} in frame template"
        raise BuildError(message)
    return text


def build_headers(frame_settings: FrameSettings) -> tuple[bytes, bytes]:
    """Build headers."""
    first = substitute((FRAME / "header_first.xml").read_bytes(), frame_settings)
    default = substitute((FRAME / "header_default.xml").read_bytes(), frame_settings)
    return first, default
