"""Compare drawing extents with the page height in their own section."""

from collections.abc import Iterator
from xml.etree import ElementTree as ET

from gost_docx_lint.model import DRAWING, WORD, Finding

EMU_PER_TWIP = 635
_TALL_IMAGE_SHARE = 0.65
_A4_HEIGHT_TWIPS = 15840
_DEFAULT_MARGIN_TWIPS = 1440
_PERCENT = 100
_SECTION = f"{WORD}sectPr"
_PARAGRAPH_SECTION = f"{WORD}pPr/{_SECTION}"
Section = tuple[list[ET.Element], ET.Element | None]


def _twips(element: ET.Element | None, attribute: str, default: int) -> int:
    if element is None:
        return default
    raw = element.get(f"{WORD}{attribute}")
    try:
        return default if raw is None else int(raw)
    except ValueError:
        return default


def _page_height_emu(section: ET.Element | None) -> tuple[int, int]:
    """Return printable page height and a conservative page height in EMUs."""
    page = None if section is None else section.find(f"{WORD}pgSz")
    margins = None if section is None else section.find(f"{WORD}pgMar")
    height = _twips(page, "h", _A4_HEIGHT_TWIPS)
    excluded = _twips(margins, "top", _DEFAULT_MARGIN_TWIPS)
    excluded += _twips(margins, "bottom", _DEFAULT_MARGIN_TWIPS)
    return max(height - excluded, 1) * EMU_PER_TWIP, height * EMU_PER_TWIP


def _sections(root: ET.Element) -> Iterator[Section]:
    """Group drawings by the closing sectPr on a paragraph or the body."""
    extents: list[ET.Element] = []
    for block in root.findall(f".//{WORD}body/*"):
        extents.extend(block.iter(f"{DRAWING}extent"))
        section = block if block.tag == _SECTION else block.find(_PARAGRAPH_SECTION)
        if section is not None:
            yield extents, section
            extents = []
    if extents:
        yield extents, None


def image_findings(root: ET.Element) -> Iterator[Finding]:
    """Use each drawing's section dimensions while numbering across sections."""
    index = 0
    for extents, section in _sections(root):
        dimensions = _page_height_emu(section)
        for extent in extents:
            index += 1
            yield from _image_extent(index, extent, *dimensions)


def _image_extent(
    index: int,
    extent: ET.Element,
    printable_height: int,
    page_height: int,
) -> list[Finding]:
    image_height = _extent_height(extent)
    if image_height is None:
        return []
    findings: list[Finding] = []
    if image_height > printable_height * _TALL_IMAGE_SHARE:
        percent = round(image_height / printable_height * _PERCENT)
        message = (
            f"изображение {index} занимает около {percent}% печатной высоты страницы; "
            "проверьте заполненность страницы и масштаб"
        )
        findings.append(Finding("POST002", message))
    if image_height > page_height:
        message = f"изображение {index} выше физической страницы и может вытеснить соседний текст"
        findings.append(Finding("POST003", message))
    return findings


def _extent_height(extent: ET.Element) -> int | None:
    try:
        return int(extent.get("cy", "0"))
    except ValueError:
        return None
