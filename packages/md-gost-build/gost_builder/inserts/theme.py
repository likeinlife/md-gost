"""Resolve font and colour references against the inserted document's own Office theme."""

from dataclasses import dataclass
from types import MappingProxyType

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL, xml_part

DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
SCHEME = MappingProxyType(
    {
        "dark1": "dk1",
        "light1": "lt1",
        "dark2": "dk2",
        "light2": "lt2",
        "text1": "dk1",
        "background1": "lt1",
        "text2": "dk2",
        "background2": "lt2",
        "tx1": "dk1",
        "bg1": "lt1",
        "tx2": "dk2",
        "bg2": "lt2",
        "hyperlink": "hlink",
        "followedHyperlink": "folHlink",
    },
)
FONT_SLOTS = (
    ("asciiTheme", "ascii"),
    ("hAnsiTheme", "hAnsi"),
    ("eastAsiaTheme", "eastAsia"),
    ("cstheme", "cs"),
    ("csTheme", "cs"),
)


@dataclass
class Theme:
    """Font slots and colours from one source package."""

    fonts: dict[str, str]
    colors: dict[str, str]

    @classmethod
    def read(cls, package: dict[str, bytes]) -> "Theme":
        """Read the source document's theme rather than the host theme."""
        theme = xml_part(package, "theme")
        if theme is None:
            return cls({}, {})
        return cls(_fonts(theme), _colors(theme))

    def apply(self, root: Element) -> None:
        """Pin themed text, borders, shading and drawing colours to their source values."""
        for fonts in root.iter(word_tag("rFonts")):
            self._apply_fonts(fonts)
        for element in root.iter():
            self._color(element, "themeColor", "color")
            self._color(element, "themeFill", "fill")
        for color in root.iter(f"{DRAWING}schemeClr"):
            rgb = self.colors.get(color.get("val", ""))
            if rgb:
                color.tag = f"{DRAWING}srgbClr"
                color.set("val", rgb)

    def _apply_fonts(self, element: Element) -> None:
        for slot, explicit in FONT_SLOTS:
            reference = element.get(word_tag(slot))
            if reference and reference in self.fonts:
                element.set(word_tag(explicit), self.fonts[reference])
                element.attrib.pop(word_tag(slot))

    def _color(self, element: Element, attr: str, literal: str) -> None:
        reference = element.get(word_tag(attr))
        if reference is None:
            return
        key = WORD_VAL if element.tag == word_tag("color") else word_tag(literal)
        # Word writes the final (including tint or shade) RGB in the literal slot.
        rgb = element.get(key)
        if rgb in {None, "auto"}:
            rgb = self.colors.get(reference)
        if rgb:
            element.set(key, rgb)
            element.attrib.pop(word_tag(attr))
            prefix = "theme" if attr == "themeColor" else attr
            for suffix in ("Tint", "Shade"):
                element.attrib.pop(word_tag(prefix + suffix), None)


def _face(scheme: Element, tag: str) -> str:
    node = scheme.find(f"{DRAWING}{tag}")
    return "" if node is None else node.get("typeface", "")


def _fonts(theme: Element) -> dict[str, str]:
    fonts = {}
    for family in ("major", "minor"):
        scheme = theme.find(f".//{DRAWING}{family}Font")
        if scheme is not None:
            fonts.update(_family(scheme, family))
    return fonts


def _family(scheme: Element, family: str) -> dict[str, str]:
    latin = _face(scheme, "latin")
    slots = (
        ("HAnsi", latin),
        ("Ascii", latin),
        ("EastAsia", _face(scheme, "ea") or latin),
        ("Bidi", _face(scheme, "cs") or latin),
    )
    return {family + slot: font for slot, font in slots if font}


def _colors(theme: Element) -> dict[str, str]:
    colors: dict[str, str] = {}
    scheme = theme.find(f".//{DRAWING}clrScheme")
    if scheme is None:
        return colors
    for node in scheme:
        colors[etree.QName(node).localname] = _rgb(node)
    for alias, key in SCHEME.items():
        colors[alias] = colors.get(key, "")
    return colors


def _rgb(node: Element) -> str:
    color = next(iter(node), None)
    if color is None:
        return ""
    return color.get("lastClr") or color.get("val", "")
