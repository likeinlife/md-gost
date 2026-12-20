"""Book-wide lookups for a particular sequence of source chapters."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from types import MappingProxyType

from gost_core.markdown import Block, Document

Position = tuple[int, int]
Definitions = tuple[Document, Mapping[str, Block]]


def _chapter_definitions(document: Document) -> Definitions:
    return document, MappingProxyType(dict(document.definitions()))


@dataclass(frozen=True)
class WorkIndex:
    """Keep chapter order separate from the file's reusable syntax index."""

    documents: tuple[Document, ...]

    def matches(self, chapters: list[Document]) -> bool:
        """Detect reordered, appended or replaced chapters without comparing trees."""
        return len(chapters) == len(self.documents) and all(
            old is current for old, current in zip(self.documents, chapters, strict=True)
        )

    @cached_property
    def definitions(self) -> tuple[Definitions, ...]:
        """Preserve the last definition within each file for compatibility."""
        return tuple(map(_chapter_definitions, self.documents))

    @cached_property
    def labels(self) -> frozenset[str]:
        """Collect declared labels for cross-file lookup."""
        return frozenset(label for _, labels in self.definitions for label in labels)

    @cached_property
    def first_use(self) -> Mapping[str, Position]:
        """Map a label to a zero-based chapter index and one-based source line."""
        positions: dict[str, Position] = {}
        for index, doc in enumerate(self.documents):
            for span in doc.index.references:
                positions.setdefault(span.label, (index, span.line + 1))
        return MappingProxyType(positions)
