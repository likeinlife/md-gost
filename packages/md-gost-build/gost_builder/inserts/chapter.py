"""Read one native Word chapter and connect its stories to the host."""

import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.frame.archive import read_package
from gost_builder.frame.sections import word_tag
from gost_builder.inserts import format_parts, notes, opc
from gost_builder.inserts.identifiers import ChapterIds, DocumentIds
from gost_builder.inserts.parts import PartImporter
from gost_builder.inserts.styles import STYLES, ImportedFormatting, import_formatting

SOURCE_ERRORS = (
    OSError,
    zipfile.BadZipFile,
    etree.XMLSyntaxError,
    KeyError,
    ValueError,
    BuildError,
)
ImportedBodies = tuple[list[Element], tuple[bool, ...]]


def document_body(document: Element) -> Element:
    """Return the body of a transitional WordprocessingML document."""
    body = document.find(word_tag("body"))
    if body is None:
        message = "DOCX does not contain a WordprocessingML document body"
        raise BuildError(message)
    return body


def _even_pages(source: dict[str, bytes]) -> bool:
    settings = format_parts.xml_part(source, "settings")
    if settings is None:
        return False
    node = settings.find(word_tag("evenAndOddHeaders"))
    if node is None:
        return False
    return node.get(word_tag("val")) not in {"false", "0", "off"}


@dataclass
class ChapterImporter:
    """Import each source into the same output package and identifier namespace."""

    host: dict[str, bytes]
    identifiers: DocumentIds

    styles: Element = field(init=False)

    def __post_init__(self) -> None:
        """Keep the growing host stylesheet parsed until the final chapter."""
        self.styles = etree.fromstring(self.host[STYLES])

    def load(self, sources: list[Path]) -> ImportedBodies:
        """Load the native stories in manifest order with their original header settings."""
        chapters = [self.chapter(*entry) for entry in enumerate(sources)]
        self.host[STYLES] = etree.tostring(self.styles)
        bodies = [body for body, _ in chapters]
        return bodies, tuple(even for _, even in chapters)

    def chapter(self, index: int, path: Path) -> tuple[Element, bool]:
        """Identify a faulty input by its manifest path and preserve the last good build."""
        try:
            return self._read(path, index)
        except SOURCE_ERRORS as exc:
            message = f"Cannot insert {path.name}: {exc}"
            raise BuildError(message) from exc

    def _read(self, path: Path, index: int) -> tuple[Element, bool]:
        source = read_package(path)
        body = document_body(etree.fromstring(opc.member(source, format_parts.DOCUMENT)))
        self._import(source, index, body)
        return body, _even_pages(source)

    def _import(self, source: dict[str, bytes], index: int, body: Element) -> None:
        formatting = import_formatting(self.host, source, index, target=self.styles)
        identifiers = ChapterIds(self.identifiers, formatting.field_instruction)
        identifiers.reserve(body)
        adapter = _StoryAdapter(formatting, identifiers)
        notes.import_notes(self.host, source, body, adapter.apply)
        PartImporter(self.host, source, adapt=adapter.apply).import_references(body)


@dataclass
class _StoryAdapter:
    formatting: ImportedFormatting
    identifiers: ChapterIds

    def apply(self, story: Element) -> None:
        self.formatting.apply(story)
        self.identifiers.apply(story)
