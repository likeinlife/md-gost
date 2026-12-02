"""Import the OPC parts reached from an inserted WordprocessingML subtree."""

import posixpath
from collections.abc import Callable, Iterator
from itertools import count

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.parts import RELATIONSHIP_TAG
from gost_builder.inserts.opc import (
    CONTENT_TYPES,
    ContentTypes,
    available_name,
    member,
    relationships,
    relationships_name,
    xml_bytes,
)
from gost_builder.inserts.verify import locate_part, part_uri
from gost_builder.ooxml import RELATIONSHIPS_NAMESPACE, WORD_TAG_PREFIX

_EDGE_ID = "Id"
_DOCUMENT = "word/document.xml"
_REL_PREFIX = f"{{{RELATIONSHIPS_NAMESPACE}}}"
_VML_REL = "{urn:schemas-microsoft-com:office:office}relid"
_EXTENDED_BINDING = "{http://schemas.microsoft.com/office/word/2012/wordml}dataBinding"
_WORD_STORIES = frozenset(
    (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml",
    ),
)
_UNSUPPORTED = frozenset(
    f"{WORD_TAG_PREFIX}{name}"
    for name in (
        "altChunk",
        "commentRangeEnd",
        "commentRangeStart",
        "commentReference",
        "dataBinding",
    )
)


def _check_story(root: Element) -> None:
    for node in root.iter():
        if node.tag in _UNSUPPORTED or node.tag == _EXTENDED_BINDING:
            name = etree.QName(node).localname
            message = f"Вставка DOCX с элементом {name} не поддерживается."
            raise BuildError(message)


def _references(root: Element) -> Iterator[tuple[Element, str, str]]:
    for node in root.iter():
        for key, identifier in node.attrib.items():
            if key.startswith(_REL_PREFIX) or key == _VML_REL:
                yield node, key, identifier


def _select_edges(root: Element, owner: str, story: Element) -> Iterator[Element]:
    """Look up each used relationship once and flag dangling references."""
    index = {node.attrib[_EDGE_ID]: node for node in root.iter(RELATIONSHIP_TAG)}
    requested = (reference[2] for reference in _references(story))
    for identifier in dict.fromkeys(requested):
        if identifier not in index:
            message = f"В {owner} отсутствует связь {identifier!r}."
            raise BuildError(message)
        yield index[identifier]


def _available_ids(root: Element) -> Iterator[str]:
    """Yield distinct relationship identifiers unused by the existing owner."""
    occupied = {node.attrib[_EDGE_ID] for node in root.iter(RELATIONSHIP_TAG)}
    candidates = (f"rIdInsert{serial}" for serial in count(1))
    return (candidate for candidate in candidates if candidate not in occupied)


class PartImporter:
    """Copy internal relationship graphs once while keeping all external targets."""

    def __init__(
        self,
        host: dict[str, bytes],
        source: dict[str, bytes],
        *,
        adapt: Callable[[Element], None] | None = None,
    ) -> None:
        """Retain the two packages and the formatting adapter for Word stories."""
        self._host = host
        self._source = source
        self._adapt = adapt
        self._types = ContentTypes(host, source)
        self.copied_parts: dict[str, str] = {}

    def import_references(
        self,
        root: Element,
        source_part: str = _DOCUMENT,
        target_part: str = _DOCUMENT,
    ) -> None:
        """Rebind a subtree's references to the host and adapt its formatting."""
        _check_story(root)
        self.copied_parts[source_part] = target_part
        remapped = self._import_edges(root, source_part, target_part)
        for node, attribute, original in _references(root):
            node.set(attribute, remapped[original])
        self._adapt_story(root)

    def _import_edges(
        self,
        root: Element,
        source_part: str,
        target_part: str,
    ) -> dict[str, str]:
        source_rels = relationships(self._source, source_part)
        host_rels = relationships(self._host, target_part)
        available = _available_ids(host_rels)
        remapped: dict[str, str] = {}
        for edge in _select_edges(source_rels, source_part, root):
            self._rebase(edge, source_part, target_part)
            remapped[edge.attrib[_EDGE_ID]] = next(available)
            edge.set(_EDGE_ID, remapped[edge.attrib[_EDGE_ID]])
            host_rels.append(edge)
        if remapped:
            self._host[relationships_name(target_part)] = xml_bytes(host_rels)
            self._host[CONTENT_TYPES] = xml_bytes(self._types.root)
        return remapped

    def _adapt_story(self, root: Element) -> None:
        if self._adapt is not None:
            self._adapt(root)

    def _rebase(self, edge: Element, source_part: str, target_part: str) -> None:
        if edge.get("TargetMode") == "External":
            return
        path, separator, fragment = edge.attrib["Target"].partition("#")
        destination = self._copy_part(locate_part(self._source, source_part, path))
        relative = posixpath.relpath(destination, posixpath.dirname(target_part))
        edge.set("Target", f"{relative}{separator}{fragment}")

    def _copy_part(self, original: str) -> str:
        existing = self.copied_parts.get(original)
        if existing is not None:
            return existing
        payload = member(self._source, original)
        destination = available_name(self._host, part_uri(original))
        self.copied_parts[original] = destination
        self._host[destination] = payload
        mime = self._types.copy_type(original, destination)
        if mime in _WORD_STORIES:
            root = etree.fromstring(payload)
            _check_story(root)
            self._adapt_story(root)
            self._host[destination] = xml_bytes(root)
        if relationships_name(original) in self._source:
            self._copy_edges(original, destination)
        return destination

    def _copy_edges(self, original: str, destination: str) -> None:
        edges = relationships(self._source, original)
        for edge in edges.iter(RELATIONSHIP_TAG):
            self._rebase(edge, original, destination)
        self._host[relationships_name(destination)] = xml_bytes(edges)
