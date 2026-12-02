"""Resolve names and metadata in Open Packaging Conventions packages."""

import posixpath
from itertools import count
from urllib.parse import unquote

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.constants import CT, PR
from gost_builder.frame.parts import OVERRIDE_TAG

CONTENT_TYPES = "[Content_Types].xml"
DEFAULT_TAG = f"{{{CT}}}Default"


def xml_bytes(root: Element) -> bytes:
    """Serialize an XML package member with its namespaces and declaration."""
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def member(package: dict[str, bytes], name: str) -> bytes:
    """Read a required member and identify broken source packages."""
    try:
        return package[name]
    except KeyError as exc:
        message = f"В DOCX отсутствует обязательная часть {name}."
        raise BuildError(message) from exc


def relationships_name(owner: str) -> str:
    """Return the relationships member belonging to an OPC part."""
    directory, name = posixpath.split(owner)
    return posixpath.join(directory, "_rels", f"{name}.rels")


def relationships(package: dict[str, bytes], owner: str) -> Element:
    """Read an owner's relationships, including an owner with no relationships."""
    payload = package.get(relationships_name(owner))
    if payload is None:
        return etree.Element(f"{{{PR}}}Relationships", nsmap={None: PR})
    return etree.fromstring(payload)


def internal_part(owner: str, target: str) -> str:
    """Resolve an internal OPC target to its ZIP member name."""
    location = target.partition("#")[0]
    if not location:
        return owner
    joined = posixpath.join(posixpath.dirname(owner), location)
    normalized = posixpath.normpath(joined).lstrip("/")
    if normalized == ".." or normalized.startswith("../"):
        message = f"Недопустимая внутренняя ссылка {target!r} в {owner}."
        raise BuildError(message)
    return normalized


def available_name(package: dict[str, bytes], name: str) -> str:
    """Allocate a new part and reserve space for its relationships sidecar."""
    stem, extension = posixpath.splitext(name)
    occupied = {existing.lower() for existing in package}
    candidates = (f"{stem}-insert{serial}{extension}" for serial in count(1))
    return next(
        candidate
        for candidate in candidates
        if occupied.isdisjoint((candidate.lower(), relationships_name(candidate).lower()))
    )


class ContentTypes:
    """Copy each part's effective MIME type even when the host defaults differ."""

    def __init__(self, host: dict[str, bytes], source: dict[str, bytes]) -> None:
        """Index source types and keep existing host declarations."""
        self.root = etree.fromstring(member(host, CONTENT_TYPES))
        source_types = etree.fromstring(member(source, CONTENT_TYPES))
        self._defaults = {
            node.attrib["Extension"].lower(): node.attrib["ContentType"]
            for node in source_types.iter(DEFAULT_TAG)
        }
        self._overrides = {
            unquote(node.attrib["PartName"]).lower(): node.attrib["ContentType"]
            for node in source_types.iter(OVERRIDE_TAG)
        }

    def copy_type(self, original: str, destination: str) -> str:
        """Record the new part's content type and return it to the importer."""
        extension = posixpath.splitext(original)[1].lstrip(".").lower()
        fallback = self._defaults.get(extension)
        name = unquote(original).lower()
        mime = self._overrides.get(f"/{name}", fallback)
        if mime is None:
            message = f"В {CONTENT_TYPES} отсутствует тип части {original}."
            raise BuildError(message)
        etree.SubElement(self.root, OVERRIDE_TAG, PartName=f"/{destination}", ContentType=mime)
        return mime
