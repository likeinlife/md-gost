"""Bind declarations and number a chapter sequence before generating media."""

from dataclasses import dataclass
from pathlib import Path

from gost_core.markdown import Block, Document
from gost_core.profile import Profile

from gost_builder.errors import BuildError
from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.native.chapters import MANUAL
from gost_builder.native.objects import Counters, Part, legacy, pair
from gost_builder.native.references import Index, assign_refs


@dataclass(frozen=True)
class Plan:
    """Keep the numbering root and references with the parts they describe."""

    parts: list[Part]
    index: Index
    root: int


def _parts(document: Document, index: Index) -> list[Part]:
    parts: list[Part] = []
    for block in document.blocks:
        note = block.meta.get("note")
        if block.kind == "bib_marker":
            index.source(block)
        elif note:
            index.note(note, block)
        elif block.kind != "comment":
            origin = f"{document.rel}:{block.start}"
            parts.append(Part(legacy(block), origin))
    return parts


def _sequence(order: ChapterOrder, documents: dict[Path, Document], index: Index) -> list[Part]:
    parts: list[Part] = []
    for path in order.inputs:
        if isinstance(path, int):
            insert = Block("insert", 0, 0, [], {"index": path})
            parts.append(Part(insert, "book.toml"))
        else:
            parts.extend(_parts(documents[path], index))
    return parts


def _check_numbers(parts: list[Part]) -> None:
    found: list[str] = []
    for part in parts:
        source = part.block.text
        if part.heading and MANUAL.match(source):
            found.append(f"  {part.origin}: {source}")
    if found:
        details = "\n".join(found)
        message = f"number_sections is on, but these headings already carry a number:\n{details}"
        raise BuildError(message)


def analyze(
    manifest: Manifest,
    order: ChapterOrder,
    documents: dict[Path, Document],
) -> Plan:
    """Build an independent label scope for each document, including annotations."""
    index = Index()
    parts = _sequence(order, documents, index)
    if manifest.number_sections:
        _check_numbers(parts)
    root = numbering_root(parts)
    parts = pair(parts, index, Counters(manifest, _single_listing(manifest, parts), root))
    chapters = [documents[path] for path in order.inputs if isinstance(path, Path)]
    assign_refs(chapters, index, parts)
    return Plan(parts, index, root)


def _single_listing(manifest: Manifest, parts: list[Part]) -> bool:
    listings = sum(part.block.kind == "listing" for part in parts)
    return manifest.profile == Profile.DSTU and listings == 1


def numbering_root(parts: list[Part]) -> int:
    """Find the shallowest numbered body heading."""
    levels: list[int] = []
    appendix = False
    for part in parts:
        heading = part.heading
        if heading is None:
            continue
        if heading.level == 1:
            appendix = bool(heading.appendix)
        if not appendix and not heading.unnumbered:
            levels.append(heading.level)
    return min(levels, default=1)
