"""Check caption styles and chains of adjacent figure legends."""

from collections.abc import Iterator
from xml.etree import ElementTree as ET

from gost_docx_lint.model import WORD, Finding


def _style_names(styles_root: ET.Element) -> dict[str, str]:
    return {
        style.get(f"{WORD}styleId", ""): name.get(f"{WORD}val", "")
        for style in styles_root.findall(f"{WORD}style")
        if (name := style.find(f"{WORD}name")) is not None
    }


def _paragraph_style(paragraph: ET.Element, style_names: dict[str, str]) -> str:
    style = paragraph.find(f"{WORD}pPr/{WORD}pStyle")
    if style is None:
        return ""
    return style_names.get(style.get(f"{WORD}val", ""), "")


def _has_property(paragraph: ET.Element, name: str) -> bool:
    element = paragraph.find(f"{WORD}pPr/{WORD}{name}")
    if element is None:
        return False
    return element.get(f"{WORD}val") not in {"0", "false", "off"}


def caption_findings(root: ET.Element, styles: ET.Element) -> Iterator[Finding]:
    """Follow keepNext from a picture through any legends to its caption."""
    style_names = _style_names(styles)
    linked = False
    for block in root.findall(f".//{WORD}body/*"):
        if block.tag != f"{WORD}p":
            linked = False
            continue
        style = _paragraph_style(block, style_names)
        yield from _caption_finding(block, style, linked=linked)
        linked = _linked_picture(block, style, linked=linked)


def _linked_picture(block: ET.Element, style: str, *, linked: bool) -> bool:
    if not _has_property(block, "keepNext"):
        return False
    if style == "GOSTFigureLegend":
        return linked
    sources = (f".//{WORD}drawing", f".//{WORD}pict")
    return any(block.find(path) is not None for path in sources)


def _caption_finding(block: ET.Element, style: str, *, linked: bool) -> Iterator[Finding]:
    if style in {"GOSTTableCaption", "GOSTListingCaption"} and not _has_property(block, "keepNext"):
        label = "подпись таблицы" if style == "GOSTTableCaption" else "подпись листинга"
        yield Finding("POST005", f"{label} не удерживается вместе с объектом")
    if style == "GOSTImageCaption" and (not linked or not _has_property(block, "keepLines")):
        yield Finding("POST006", "подпись рисунка не удерживается вместе с изображением")
