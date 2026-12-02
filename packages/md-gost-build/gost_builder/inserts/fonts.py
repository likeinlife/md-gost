"""Carry the font table and embedded font binaries used by attached Word documents."""

from operator import xor
from uuid import UUID

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import part_path, register_word_part
from gost_builder.inserts.opc import internal_part, member, relationships, xml_bytes
from gost_builder.inserts.parts import PartImporter
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE

FONT_TABLE = "fontTable"
FONT_PART = "word/fontTable.xml"
FONT_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"
FONT_NAME = word_tag("name")
FONT_ID = f"{{{RELATIONSHIPS_NAMESPACE}}}id"
EMBED = tuple(map(word_tag, ("embedRegular", "embedBold", "embedItalic", "embedBoldItalic")))


def import_fonts(host: dict[str, bytes], source: dict[str, bytes]) -> None:
    """Merge fallback metadata and embedded faces, retaining their original obfuscation key."""
    original = part_path(source, FONT_TABLE)
    if original is None:
        return
    font_table = etree.fromstring(member(source, original))
    destination = part_path(host, FONT_TABLE)
    if destination is None:
        destination = FONT_PART
        register_word_part(host, FONT_TABLE, destination, FONT_MIME)
        host[destination] = xml_bytes(etree.Element(word_tag("fonts")))
    target = etree.fromstring(member(host, destination))
    _keep_new_fonts(target, font_table, _payloads(host, destination), _payloads(source, original))
    PartImporter(host, source).import_references(font_table, original, destination)
    _append_fonts(target, font_table)
    host[destination] = xml_bytes(target)


def _payloads(package: dict[str, bytes], owner: str) -> dict[str, bytes]:
    binaries = {}
    for edge in relationships(package, owner):
        if edge.get("Type") == f"{RELATIONSHIPS_NAMESPACE}/font":
            path = internal_part(owner, edge.attrib["Target"])
            binaries[edge.attrib["Id"]] = member(package, path)
    return binaries


def _keep_new_fonts(
    target: Element,
    incoming: Element,
    existing: dict[str, bytes],
    source: dict[str, bytes],
) -> None:
    known = {font.get(FONT_NAME): font for font in target}
    for font in incoming:
        prior = known.get(font.get(FONT_NAME))
        if prior is None:
            continue
        for child in list(font):
            if _already_defined(prior, child, existing, source):
                font.remove(child)


def _already_defined(
    font: Element,
    incoming: Element,
    existing: dict[str, bytes],
    source: dict[str, bytes],
) -> bool:
    if incoming.tag not in EMBED:
        return True
    previous = font.find(incoming.tag)
    if previous is None:
        return False
    if _font_bytes(previous, existing) != _font_bytes(incoming, source):
        name = font.get(FONT_NAME)
        message = f"В DOCX вложены несовместимые версии шрифта {name!r}."
        raise BuildError(message)
    return True


def _append_fonts(target: Element, incoming: Element) -> None:
    existing = {font.get(FONT_NAME): font for font in target}
    for font in incoming:
        previous = existing.get(font.get(FONT_NAME))
        if previous is None:
            target.append(font)
        else:
            for node in font:
                _append_face(previous, node)


def _append_face(font: Element, node: Element) -> None:
    later = EMBED[EMBED.index(node.tag) + 1 :]
    anchor = next(font.iterchildren(*later), None) if later else None
    if anchor is None:
        font.append(node)
    else:
        anchor.addprevious(node)


def _font_bytes(face: Element, binaries: dict[str, bytes]) -> bytes:
    payload = binaries[face.attrib[FONT_ID]]
    key = face.get(word_tag("fontKey"))
    if key is None:
        return payload
    # ECMA-376 font obfuscation XORs two blocks with the reversed 16-byte GUID.
    mask = bytes(reversed(UUID(key).bytes)) * 2
    clear = bytes(map(xor, payload, mask))
    return clear + payload[len(mask) :]
