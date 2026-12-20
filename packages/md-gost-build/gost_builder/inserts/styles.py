"""Import private Word styles and list definitions for each editable DOCX insertion."""

from dataclasses import dataclass

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.fonts import import_fonts
from gost_builder.inserts.format_parts import WORD_VAL, child_first, xml_part
from gost_builder.inserts.list_styles import Numbering
from gost_builder.inserts.style_defaults import (
    PARAGRAPH,
    STYLE_ID,
    STYLE_TAG,
    base_defaults,
    default_styles,
    link_base,
)
from gost_builder.inserts.style_fields import StyleFields
from gost_builder.inserts.table_styles import table_cascade, table_paragraphs
from gost_builder.inserts.theme import Theme

STYLES = "word/styles.xml"
STYLE_REFS = tuple(
    map(
        word_tag,
        (
            "pStyle",
            "rStyle",
            "tblStyle",
            "basedOn",
            "link",
            "next",
            "numStyleLink",
            "styleLink",
        ),
    ),
)


@dataclass
class ImportedFormatting:
    """References valid for one inserted body and the headers and footers it owns."""

    styles: dict[str, str]
    defaults: dict[str, str]
    numbers: dict[str, str]
    theme: Theme
    fields: StyleFields
    cell_styles: dict[str, str]

    def field_instruction(self, instruction: str) -> str:
        """Resolve Word field operands against this occurrence's styles and counters."""
        return self.fields.rewrite(instruction)

    def apply(self, root: Element) -> None:
        """Replace references and make formerly implicit paragraph/table styles explicit."""
        self.apply_references(root)
        for paragraph in root.iter(word_tag("p")):
            style = child_first(child_first(paragraph, "pPr"), "pStyle")
            if WORD_VAL not in style.attrib:
                style.set(WORD_VAL, self.defaults[PARAGRAPH])
        for table in root.iter(word_tag("tbl")):
            style = child_first(child_first(table, "tblPr"), "tblStyle")
            if WORD_VAL not in style.attrib:
                style.set(WORD_VAL, self.defaults["table"])

        table_paragraphs(root, self.cell_styles)

    def apply_references(self, root: Element) -> None:
        """Translate style and list references without changing host definitions."""
        for reference in root.iter(*STYLE_REFS):
            _remap(reference, self.styles)
        for reference in root.iter(word_tag("numId")):
            _remap(reference, self.numbers)
        # Exclude inserted headings from the TOC field when Word updates it.
        for level in root.iter(word_tag("outlineLvl")):
            level.set(WORD_VAL, "9")
        self.theme.apply(root)


def import_formatting(
    host: dict[str, bytes],
    source: dict[str, bytes],
    insertion: int,
    *,
    target: Element | None = None,
) -> ImportedFormatting:
    """Append private definitions to the stylesheet shared across this import batch."""
    import_fonts(host, source)
    numbering = Numbering.read(source, host)
    tree = etree.fromstring(host[STYLES]) if target is None else target
    formatting = _copy_styles(tree, source, numbering, _prefix(tree, insertion))
    if target is None:
        host[STYLES] = etree.tostring(tree)
    if numbering.definitions is not None:
        formatting.apply_references(numbering.definitions)
    numbering.save(host, source)
    return formatting


def _prefix(host: Element, insertion: int) -> str:
    prefix = f"Import{insertion}_"
    used = [style.attrib[STYLE_ID] for style in host.findall(STYLE_TAG)]
    while any(identifier.startswith(prefix) for identifier in used):
        prefix = f"{prefix}_"
    return prefix


def _copy_styles(
    target: Element,
    source: dict[str, bytes],
    numbering: Numbering,
    prefix: str,
) -> ImportedFormatting:
    foreign = xml_part(source, "styles")
    if foreign is None:
        foreign = etree.Element(word_tag("styles"))
    defaults = default_styles(foreign, source)
    formatting = ImportedFormatting(
        {
            style.attrib[STYLE_ID]: prefix + style.attrib[STYLE_ID]
            for style in foreign.iter(STYLE_TAG)
        },
        {kind: prefix + sid for kind, sid in defaults.items()},
        numbering.identifiers,
        Theme.read(source),
        StyleFields.read(foreign, prefix),
        {},
    )
    _merge_styles(foreign, target, formatting, prefix)
    return formatting


def _remap(reference: Element, mapping: dict[str, str]) -> None:
    replacement = mapping.get(reference.get(WORD_VAL, ""))
    if replacement is not None:
        reference.set(WORD_VAL, replacement)


def _merge_styles(
    foreign: Element,
    host: Element,
    formatting: ImportedFormatting,
    prefix: str,
) -> None:
    # A private, unbased paragraph style replaces the source's document-wide docDefaults.
    base_id = f"{prefix}DocumentDefaults"
    while base_id in formatting.styles.values():
        base_id = f"{base_id}_"
    base = base_defaults(foreign, host, base_id)
    formatting.theme.apply(base)
    styles = foreign.findall(STYLE_TAG)
    for style in styles:
        formatting.apply_references(style)
        _rename_style(style, formatting.styles, prefix)
        link_base(style, base_id)
        host.append(style)
    formatting.cell_styles = table_cascade(host, base, styles)


def _rename_style(style: Element, mapping: dict[str, str], prefix: str) -> None:
    original = style.attrib[STYLE_ID]
    style.set(STYLE_ID, mapping[original])
    style.set(word_tag("customStyle"), "1")
    style.attrib.pop(word_tag("default"), None)
    name = child_first(style, "name")
    name.set(WORD_VAL, prefix + name.get(WORD_VAL, original))
    aliases = style.find(word_tag("aliases"))
    if aliases is not None:
        style.remove(aliases)
