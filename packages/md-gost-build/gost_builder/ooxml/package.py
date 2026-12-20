"""Pass Word package members between assembly stages without intermediate disk files."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from docx.document import Document

Members = dict[str, bytes]


@dataclass(frozen=True)
class GeneratedChapter:
    """An already formatted chapter, ready for import like a Word file."""

    name: str
    parts: Members


Source = Path | GeneratedChapter


def read_package(source: Source | BytesIO) -> Members:
    """Read every part including content types, relationships and binary attachments."""
    if isinstance(source, GeneratedChapter):
        return source.parts
    with ZipFile(source) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def document_parts(document: Document) -> Members:
    """Use the Word serializer to finalize OPC metadata before importing foreign parts."""
    with BytesIO() as buffer:
        document.save(buffer)
        return read_package(buffer)


def write_package(destination: Path, members: Members) -> None:
    """Write only to the build's private staging path."""
    with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
