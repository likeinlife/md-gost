"""A parsed source snapshot, including key ranges and code-point positions."""

from collections.abc import Iterator
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Self

from gost_core.markdown.parser import parse as parse_markdown
from gost_core.markdown.prose import ProseMap
from gost_core.markdown.refs import LabelSpan, declaration, reference_keys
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

    @classmethod
    def load(cls, path: Path, root: Path) -> Self:
        """Handle load."""
        with path.open(encoding="utf-8", newline="") as stream:
            return cls.from_text(path, root, stream.read())

    @classmethod
    def from_text(cls, path: Path, root: Path, text: str) -> Self:
        """Build from text."""
        rel = relative_path(path, root)
        return cls(path, rel, text, source_lines(text), parse_markdown(text))

    def definition_spans(self) -> Iterator[tuple[LabelSpan, Block]]:
        """Handle definition spans."""
        for block in self.blocks:
            if self.is_prose_position(block.start - 1, 0):
                span = declaration(block)
                if span is not None:
                    yield span, block

    def reference_spans(self) -> Iterator[LabelSpan]:
        """Handle reference spans."""
        for block in self.blocks:
            for span in reference_keys(block):
                if self.is_prose_position(span.line, span.start):
                    yield span

    def is_prose_position(self, line: int, column: int) -> bool:
        """Check the insertion point in zero-based source coordinates."""
        return self.prose.visible(line, column)

    @cached_property
    def prose(self) -> ProseMap:
        """Handle prose."""
        return ProseMap(self.text, self.blocks)
