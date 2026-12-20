"""Resolve Word roles after style imports and interpret explicit on/off values."""

import re
from xml.etree import ElementTree as ET

from gost_docx_lint.model import WORD

_PREFIX = re.compile(r"^(?:Import\d+_+|_*TableParagraph_)+")
_VAL_ATTR = f"{WORD}val"


def style_names(styles: ET.Element) -> dict[str, str]:
    """Strip the builder's private import namespaces from display names."""
    return {
        style.get(f"{WORD}styleId", ""): _role(name.get(_VAL_ATTR, ""))
        for style in styles.findall(f"{WORD}style")
        if (name := style.find(f"{WORD}name")) is not None
    }


def _role(name: str) -> str:
    return _PREFIX.sub("", name)


def paragraph_style(paragraph: ET.Element, names: dict[str, str]) -> str:
    """Fall back to the paragraph style ID when the style has no name."""
    style = paragraph.find(f"{WORD}pPr/{WORD}pStyle")
    if style is None:
        return ""
    identifier = style.get(_VAL_ATTR, "")
    return names.get(identifier) or _role(identifier)


def enabled(element: ET.Element | None) -> bool:
    """Read an OOXML on/off property, including the implicit true value."""
    if element is None:
        return False
    return element.get(_VAL_ATTR, "").lower() not in {"0", "false", "off"}


def keeps(paragraph: ET.Element, name: str) -> bool:
    """Read a direct paragraph pagination property."""
    return enabled(paragraph.find(f"{WORD}pPr/{WORD}{name}"))


def is_formula(table: ET.Element, names: dict[str, str]) -> bool:
    """Identify equation tables by the role of the formula paragraph."""
    paragraphs = table.iterfind(f".//{WORD}tc/{WORD}p")
    return any(paragraph_style(para, names) == "GOSTFormula" for para in paragraphs)
