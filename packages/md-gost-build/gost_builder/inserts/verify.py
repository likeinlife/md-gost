"""Verify internal OPC relationship targets before publishing the merged file."""

import posixpath
from pathlib import Path
from urllib.parse import quote, unquote

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.parts import RELATIONSHIP_TAG
from gost_builder.front_pages import hide_front_page_numbers as hide_pages
from gost_builder.inserts.opc import internal_part


def part_uri(name: str) -> str:
    """Escape spaces and Unicode while preserving existing OPC percent escapes."""
    return quote(name, safe="/!$&'()*+,;=:@%")


def locate_part(package: dict[str, bytes], owner: str, target: str) -> str:
    """Find a target stored as either an OPC part URI or a literal ZIP name."""
    path = internal_part(owner, target)
    if path in package:
        return path
    decoded = unquote(path)
    if decoded in package and decoded.split("/") == [
        unquote(segment) for segment in path.split("/")
    ]:
        return decoded
    message = f"В DOCX отсутствует часть {path!r}, указанная в связи {owner!r}."
    raise BuildError(message)


def _check_edges(package: dict[str, bytes], owner: str, edges: Element) -> None:
    identifiers: set[str] = set()
    for edge in edges.iter(RELATIONSHIP_TAG):
        identifier = edge.attrib["Id"]
        if identifier in identifiers:
            message = f"Повторяющийся идентификатор связи {identifier!r} в {owner!r}."
            raise BuildError(message)
        identifiers.add(identifier)
        if edge.get("TargetMode") != "External":
            locate_part(package, owner, edge.attrib["Target"])


def verify_relationships(package: dict[str, bytes]) -> None:
    """Check targets in package-level and part-level relationship files."""
    for name, payload in package.items():
        directory, filename = posixpath.split(name)
        if posixpath.basename(directory) == "_rels" and filename.endswith(".rels"):
            owner = posixpath.join(posixpath.dirname(directory), filename.removesuffix(".rels"))
            _check_edges(package, owner, etree.fromstring(payload))


def hide_front_page_numbers(path: Path) -> None:
    """Drop PAGE fields on the sheets that precede the framed text."""
    hide_pages(path)
