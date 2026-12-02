"""Merge Word list instances and abstract list definitions with private identifiers."""

from dataclasses import dataclass
from itertools import count

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL, part_path, register_word_part, xml_part
from gost_builder.inserts.opc import relationships_name
from gost_builder.inserts.parts import PartImporter

KIND = "numbering"
NUMBERING = "word/numbering.xml"
NUMBERING_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"


@dataclass
class Numbering:
    """New definitions and the old-to-new map needed by paragraph and numbering styles."""

    identifiers: dict[str, str]
    definitions: Element | None = None

    @classmethod
    def read(cls, source: dict[str, bytes], host: dict[str, bytes]) -> "Numbering":
        """Reserve identifiers before updating imported paragraph style references."""
        foreign = xml_part(source, KIND)
        if foreign is None:
            return cls({})
        existing = _target(host)
        for tag, key, reference in (
            ("abstractNum", "abstractNumId", "abstractNumId"),
            ("numPicBullet", "numPicBulletId", "lvlPicBulletId"),
        ):
            _remap_id_refs(foreign, reference, _reindex(foreign, existing, tag, key))
        return cls(_reindex(foreign, existing, "num", "numId"), foreign)

    def save(self, host: dict[str, bytes], source: dict[str, bytes]) -> None:
        """Keep all abstract definitions before the first list instance in the host."""
        if self.definitions is None:
            return
        target = _target(host)
        if NUMBERING not in host:
            register_word_part(host, KIND, NUMBERING, NUMBERING_MIME)
        _copy_resources(host, source, self.definitions)
        for tag, following in (
            ("numPicBullet", "abstractNum"),
            ("abstractNum", "num"),
            ("num", "numIdMacAtCleanup"),
        ):
            marker = target.find(word_tag(following))
            for definition in self.definitions.findall(word_tag(tag)):
                if marker is None:
                    target.append(definition)
                else:
                    marker.addprevious(definition)
        host[NUMBERING] = etree.tostring(target)


def _reindex(foreign: Element, existing: Element, tag: str, attribute: str) -> dict[str, str]:
    key = word_tag(attribute)
    sequence = count(_next_id(existing, word_tag(tag), key))
    mapping = {}
    for node in foreign.findall(word_tag(tag)):
        original = node.attrib[key]
        mapping[original] = str(next(sequence))
        node.set(key, mapping[original])
    return mapping


def _remap_id_refs(foreign: Element, tag: str, identifiers: dict[str, str]) -> None:
    for node in foreign.iter(word_tag(tag)):
        node.set(WORD_VAL, identifiers[node.attrib[WORD_VAL]])


def _target(host: dict[str, bytes]) -> Element:
    payload = host.get(NUMBERING)
    return etree.fromstring(payload) if payload else etree.Element(word_tag(KIND))


def _next_id(root: Element, tag: str, key: str) -> int:
    used = (int(node.attrib[key]) for node in root.iter(tag))
    return max(used, default=0) + 1


def _copy_resources(
    host: dict[str, bytes],
    source: dict[str, bytes],
    definitions: Element,
) -> None:
    original = part_path(source, KIND)
    if original and relationships_name(original) in source:
        PartImporter(host, source).import_references(definitions, original, NUMBERING)
