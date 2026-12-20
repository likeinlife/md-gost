"""Attach editable SVG image parts with Office's DrawingML vector extension."""

import re
from pathlib import Path
from types import MappingProxyType

from docx.document import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.part import Part
from docx.oxml.ns import qn
from docx.oxml.shape import CT_Inline
from docx.shared import Emu
from docx.text.run import Run
from lxml import etree

from gost_builder.errors import BuildError

SVG_EXTENSION = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
SVG_DRAWING = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
UNIT = re.compile(r"(\d+(?:\.\d+)?|\.\d+)\s*(px|cm|mm|in|pt|pc)?", re.IGNORECASE)
EMU_PER_PX = 9525
UNITS = MappingProxyType(
    {"px": EMU_PER_PX, "cm": 360000, "mm": 36000, "in": 914400, "pt": 12700, "pc": 152400},
)
VIEWBOX_FIELDS = 4
EMBED = qn("r:embed")
Size = tuple[Emu, Emu]


def dimension(length: str) -> Emu | None:
    """Read a CSS absolute length, defaulting to 96 px per inch."""
    match = UNIT.fullmatch(length.strip())
    if not match:
        return None
    unit = (match[2] or "px").lower()
    size = float(match[1]) * UNITS[unit]
    return Emu(round(size)) if size > 0 else None


def _size(payload: bytes) -> Size:
    root = etree.fromstring(
        payload,
        parser=etree.XMLParser(resolve_entities=False, no_network=True),
    )
    if etree.QName(root).localname != "svg":
        message = "expected an SVG image"
        raise ValueError(message)
    width = dimension(root.get("width", ""))
    height = dimension(root.get("height", ""))
    if width and height:
        return width, height
    return _viewbox(root.get("viewBox", ""), width, height)


def _viewbox(box: str, width: Emu | None, height: Emu | None) -> Size:
    view = re.split(r"[\s,]+", box.strip())
    if len(view) != VIEWBOX_FIELDS:
        message = "SVG needs width and height or a viewBox"
        raise ValueError(message)
    horizontal, vertical = map(float, view[-2:])
    if horizontal <= 0 or vertical <= 0:
        message = "invalid SVG viewBox"
        raise ValueError(message)
    if height:
        return Emu(round(height * horizontal / vertical)), height
    width = width or Emu(round(horizontal * EMU_PER_PX))
    return width, Emu(round(width * vertical / horizontal))


def _relationship(doc: Document, payload: bytes) -> str:
    package = doc.part.package
    if package is None:
        message = "Word document has no package"
        raise ValueError(message)
    name = package.next_partname("/word/media/vector%d.svg")
    part = Part(name, "image/svg+xml", payload, package)
    return doc.part.relate_to(part, RT.IMAGE)


def _vector_reference(inline: CT_Inline, relation: str) -> None:
    picture = inline.graphic.graphicData.pic
    blip = picture.blipFill.blip
    blip.attrib.pop(EMBED)
    extensions = etree.SubElement(blip, qn("a:extLst"))
    extension = etree.SubElement(extensions, qn("a:ext"), {"uri": SVG_EXTENSION})
    etree.SubElement(
        extension,
        f"{{{SVG_DRAWING}}}svgBlip",
        {EMBED: relation},
        nsmap={"asvg": SVG_DRAWING},
    )


def _scaled(payload: bytes, attrs: dict[str, str]) -> Size:
    width, height = _size(payload)
    horizontal = dimension(attrs.get("width", ""))
    vertical = dimension(attrs.get("height", ""))
    if horizontal:
        return horizontal, vertical or Emu(round(height * horizontal / width))
    if vertical:
        return Emu(round(width * vertical / height)), vertical
    return width, height


def insert_svg(doc: Document, run: Run, path: Path, attrs: dict[str, str]) -> None:
    """Preserve the original vector data and adapt the on-page size."""
    payload = path.read_bytes()
    try:
        size = _scaled(payload, attrs)
    except (ValueError, ArithmeticError, etree.XMLSyntaxError) as exc:
        message = f"Invalid SVG {path.name}: {exc}"
        raise BuildError(message) from exc
    relation = _relationship(doc, payload)
    inline = CT_Inline.new_pic_inline(doc.part.next_id, relation, path.name, *size)
    _vector_reference(inline, relation)
    run._r.add_drawing(inline)
