"""Copy the document defaults that the attached document's unstyled text relied on."""

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL, child_first, xml_part

STYLE_ID = word_tag("styleId")
STYLE_TYPE = word_tag("type")
STYLE_TAG = word_tag("style")
PARAGRAPH = "paragraph"


def default_styles(styles: Element, source: dict[str, bytes]) -> dict[str, str]:
    """Identify the effective paragraph and table styles, including the settings override."""
    defaults = {
        style.attrib[STYLE_TYPE]: style.attrib[STYLE_ID]
        for style in styles.findall(STYLE_TAG)
        if style.get(word_tag("default")) in {"1", "true", "on"}
    }
    existing = {style.attrib[STYLE_ID] for style in styles.findall(STYLE_TAG)}
    table = _default_table(source)
    if table in existing:
        defaults["table"] = table
    for kind, name in ((PARAGRAPH, "Normal"), ("table", "TableNormal")):
        if kind not in defaults:
            if name not in existing:
                etree.SubElement(styles, STYLE_TAG, {STYLE_ID: name, STYLE_TYPE: kind})
            defaults[kind] = name
    return defaults


def _default_table(source: dict[str, bytes]) -> str:
    settings = xml_part(source, "settings")
    if settings is None:
        return ""
    table = settings.find(word_tag("defaultTableStyle"))
    return "" if table is None else table.get(WORD_VAL, "")


def base_defaults(source: Element, host: Element, identifier: str) -> Element:
    """Materialize imported paragraph and run defaults as a private root style."""
    base = etree.SubElement(host, STYLE_TAG, {STYLE_TYPE: PARAGRAPH, STYLE_ID: identifier})
    etree.SubElement(base, word_tag("name"), {WORD_VAL: identifier})
    for props in ("pPr", "rPr"):
        path = "/".join(map(word_tag, ("docDefaults", f"{props}Default", props)))
        properties = source.find(path)
        if properties is None:
            properties = etree.Element(word_tag(props))
        base.append(properties)
        if props == "pPr":
            _default_spacing(properties)
    return base


def _default_spacing(properties: Element) -> None:
    spacing = properties.find(word_tag("spacing"))
    if spacing is None:
        spacing = etree.SubElement(properties, word_tag("spacing"))
    if word_tag("after") not in spacing.attrib:
        spacing.set(word_tag("after"), "0")


def link_base(style: Element, base_id: str) -> None:
    """Link a root paragraph style on the inserted document defaults."""
    if style.get(STYLE_TYPE) != PARAGRAPH:
        return
    if style.find(word_tag("basedOn")) is None:
        edge = etree.Element(word_tag("basedOn"), {WORD_VAL: base_id})
        child_first(style, "name").addnext(edge)
