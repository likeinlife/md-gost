"""A parsed source snapshot, including key ranges and code-point positions."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Self

from gost_core.markdown.index import DocumentIndex
from gost_core.markdown.parser import parse as parse_markdown
from gost_core.markdown.prose import ProseMap
from gost_core.markdown.refs import LabelSpan
from gost_core.markdown.syntax import source_lines
from gost_core.markdown.types import Block
from gost_core.paths import relative_path
from gost_core.profile import Profile, WorkType


@dataclass
class DocumentSource:
    """Represent Document Source."""

    path: Path
    rel: str
    text: str
    lines: list[str]
    blocks: list[Block]
    profile: Profile | None = None
    work_type: WorkType | None = None
    _index: DocumentIndex | None = field(default=None, kw_only=True, repr=False, compare=False)

    @property
    def index(self) -> DocumentIndex:
        """Keep the same source index when only the book profile changes."""
        index = self._index
        if index is None or not index.matches(self.text, self.blocks):
            index = DocumentIndex(self.text, self.blocks)
            self._index = index
        return index

    @classmethod
    def load(cls, path: Path, root: Path) -> Self:
        """Handle load."""
        with path.open(encoding="utf-8", newline="") as stream:
            return cls.from_text(path, root, stream.read())

    @classmethod
    def from_text(cls, path: Path, root: Path, text: str) -> Self:
        """Build from text."""
        rel = relative_path(path, root)
        blocks = parse_markdown(text)
        index = DocumentIndex(text, blocks)
        return cls(path, rel, text, source_lines(text), blocks, _index=index)

    def definition_spans(self) -> Iterator[tuple[LabelSpan, Block]]:
        """Iterate declarations in their original order."""
        return iter(self.index.declarations)

    def reference_spans(self) -> Iterator[LabelSpan]:
        """Iterate visible references, preserving duplicate uses."""
        return iter(self.index.references)

    def is_prose_position(self, line: int, column: int) -> bool:
        """Check the insertion point in zero-based source coordinates."""
        return self.prose.visible(line, column)

    @property
    def prose(self) -> ProseMap:
        """Handle prose."""
        return self.index.prose
