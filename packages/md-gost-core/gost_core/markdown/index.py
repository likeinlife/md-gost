"""Reusable, profile-independent facts about one parsed Markdown source."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from types import MappingProxyType

from gost_core.markdown.prose import ProseMap
from gost_core.markdown.refs import LabelSpan, declaration, reference_keys
from gost_core.markdown.types import Block


@dataclass(frozen=True, eq=False)
class DocumentIndex:
    """Share syntax and source positions across views of the same chapter."""

    text: str
    blocks: list[Block]

    def matches(self, text: str, blocks: list[Block]) -> bool:
        """Check snapshot identity independently of the active book."""
        return self.blocks is blocks and self.text == text

    @cached_property
    def prose(self) -> ProseMap:
        """Compute literal ranges once for the original lines."""
        return ProseMap(self.text, self.blocks)

    @cached_property
    def positions(self) -> Mapping[str, tuple[int, ...]]:
        """Keep source order, including repeated headings."""
        groups: dict[str, list[int]] = defaultdict(list)
        for index, block in enumerate(self.blocks):
            groups[block.kind].append(index)
        return MappingProxyType({kind: tuple(indices) for kind, indices in groups.items()})

    @cached_property
    def declarations(self) -> tuple[tuple[LabelSpan, Block], ...]:
        """Retain every occurrence so duplicate labels remain detectable."""
        found: list[tuple[LabelSpan, Block]] = []
        for block in self.blocks:
            if not self.prose.visible(block.start - 1, 0):
                continue
            span = declaration(block)
            if span is not None:
                found.append((span, block))
        return tuple(found)

    @cached_property
    def references(self) -> tuple[LabelSpan, ...]:
        """Keep original zero-based editor coordinates."""
        return tuple(
            span
            for block in self.blocks
            for span in reference_keys(block)
            if self.prose.visible(span.line, span.start)
        )
