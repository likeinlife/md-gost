"""Merge referenced footnotes and endnotes into their document-wide Word parts."""

from collections.abc import Callable
from dataclasses import dataclass
from itertools import chain, count

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.compatibility import preserve_prefixes
from gost_builder.inserts.format_parts import part_path, register_word_part
from gost_builder.inserts.opc import available_name, member, xml_bytes
from gost_builder.inserts.parts import PartImporter

_ID = word_tag("id")
_TYPE = word_tag("type")
_NORMAL = "normal"


@dataclass
class _NotePart:
    path: str
    root: Element

    @classmethod
    def source(cls, package: dict[str, bytes], kind: str) -> "_NotePart":
        path = part_path(package, kind)
        if path is None:
            message = f"Вставка DOCX ссылается на {kind}, но соответствующая часть отсутствует."
            raise BuildError(message)
        return cls(path, etree.fromstring(member(package, path)))

    @classmethod
    def host(cls, package: dict[str, bytes], kind: str) -> "_NotePart":
        path = part_path(package, kind)
        if path is not None:
            return cls(path, etree.fromstring(member(package, path)))
        path = f"word/{kind}.xml"
        if path in package:
            path = available_name(package, path)
        mime = f"application/vnd.openxmlformats-officedocument.wordprocessingml.{kind}+xml"
        register_word_part(package, kind, path, mime)
        return cls(path, etree.Element(word_tag(kind)))


def _note_ids(source: Element, host: Element, references: list[Element]) -> dict[str, str]:
    separators = (note for note in source if note.get(_TYPE, _NORMAL) != _NORMAL)
    reserved = (note.get(_ID, "0") for note in chain(host, separators))
    largest = max(map(int, reserved), default=0)
    numbers = count(max(0, largest) + 1)
    original = dict.fromkeys(ref.attrib[_ID] for ref in references)
    return {identifier: str(next(numbers)) for identifier in original}


def _select(source: Element, remapped: dict[str, str], *, keep_separators: bool) -> None:
    used: set[str] = set()
    for note in list(source):
        original = note.get(_ID, "")
        normal = note.get(_TYPE, _NORMAL) == _NORMAL
        if normal and original in remapped:
            note.set(_ID, remapped[original])
            used.add(original)
        elif normal or not keep_separators:
            source.remove(note)
    _check_missing(remapped.keys() - used)


def _check_missing(missing: set[str]) -> None:
    if missing:
        identifiers = sorted(missing)
        message = f"Вставка DOCX ссылается на отсутствующие сноски {identifiers}."
        raise BuildError(message)


def _append(
    source: _NotePart,
    host: _NotePart,
    references: list[Element],
    importer: PartImporter,
) -> None:
    remapped = _note_ids(source.root, host.root, references)
    _select(source.root, remapped, keep_separators=not len(host.root))
    importer.import_references(source.root, source.path, host.path)
    preserve_prefixes(host.root, [source.root])
    host.root.extend(list(source.root))
    for ref in references:
        ref.set(_ID, remapped[ref.attrib[_ID]])


def import_notes(
    host: dict[str, bytes],
    source: dict[str, bytes],
    body: Element,
    adapt: Callable[[Element], None],
) -> None:
    """Copy used notes, retaining host separators and allocating unique reference IDs."""
    for kind in ("footnote", "endnote"):
        references = list(body.iter(word_tag(f"{kind}Reference")))
        if references:
            collection = f"{kind}s"
            donor = _NotePart.source(source, collection)
            destination = _NotePart.host(host, collection)
            _append(donor, destination, references, PartImporter(host, source, adapt=adapt))
            host[destination.path] = xml_bytes(destination.root)
