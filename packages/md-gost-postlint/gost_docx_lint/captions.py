"""Check caption styles and chains of adjacent figure legends."""

from collections.abc import Iterator
from xml.etree import ElementTree as ET

from gost_docx_lint.model import WORD, Finding
from gost_docx_lint.properties import keeps, paragraph_style


def caption_findings(root: ET.Element, names: dict[str, str]) -> Iterator[Finding]:
    """Follow keepNext from a picture through any legends to its caption."""
    linked = False
    for block in root.findall(f".//{WORD}body/*"):
        if block.tag != f"{WORD}p":
            linked = False
            continue
        style = paragraph_style(block, names)
        yield from _caption_finding(block, style, linked=linked)
        linked = _linked_picture(block, style, linked=linked)


def _linked_picture(block: ET.Element, style: str, *, linked: bool) -> bool:
    if not keeps(block, "keepNext"):
        return False
    if style == "GOSTFigureLegend":
        return linked
    sources = (f".//{WORD}drawing", f".//{WORD}pict")
    return any(block.find(path) is not None for path in sources)


def _caption_finding(block: ET.Element, style: str, *, linked: bool) -> Iterator[Finding]:
    if style in {"GOSTTableCaption", "GOSTListingCaption"} and not keeps(block, "keepNext"):
        label = "подпись таблицы" if style == "GOSTTableCaption" else "подпись листинга"
        yield Finding("POST005", f"{label} не удерживается вместе с объектом")
    if style == "GOSTImageCaption" and (not linked or not keeps(block, "keepLines")):
        yield Finding("POST006", "подпись рисунка не удерживается вместе с изображением")
