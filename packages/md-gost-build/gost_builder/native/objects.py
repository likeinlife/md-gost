"""Match object markers and explanations without touching the syntax tree."""

import re
from collections import Counter
from dataclasses import dataclass, field
from functools import cached_property
from types import MappingProxyType

from gost_core.markdown import Block
from gost_core.markdown.inlines import Inline
from gost_core.profile import Profile

from gost_builder.errors import BuildError
from gost_builder.manifest import Manifest, ObjectNumbering
from gost_builder.native.chapters import Heading
from gost_builder.native.references import Index

TABLE = "table"
KINDS = MappingProxyType(
    {TABLE: "tbl", "image": "fig", "diagram": "fig", "listing": "lst", "formula": "eq"},
)
MARKERS = frozenset(("table_marker", "eq_marker", "eq_unnumbered"))
LEGACY_TABLE = re.compile(r"^Таблица\s*[\d.]*\s*[–—]?\s*")
LEGACY_LEVEL = 3
EXPLANATION = re.compile(r"^(где)\b:?\s*", re.IGNORECASE)


@dataclass
class Part:
    """Attach book-level information without changing source nodes."""

    block: Block
    origin: str
    number: str = ""
    caption: str = ""
    explanation: tuple[Inline, ...] = ()

    @property
    def is_figure(self) -> bool:
        """Select picture slots consistently for rendering and insertion."""
        return self.block.kind in {"image", "diagram"}

    @cached_property
    def heading(self) -> Heading | None:
        """Read a heading if present."""
        return Heading(self.block) if self.block.kind == "heading" else None


@dataclass
class Counters:
    """Maintain independent counters per section, appendix and object type."""

    manifest: Manifest
    single_listing: bool
    root: int
    appendix: str = ""
    section: int = 0
    prefix: str = ""
    counts: Counter[tuple[str, str]] = field(default_factory=Counter)

    def heading(self, title: Heading) -> None:
        """Update the active counter scope."""
        if title.level == 1:
            self.appendix = title.appendix
            self.prefix = self.appendix if self.manifest.profile == Profile.DSTU else ""
        if self.appendix or title.level != self.root:
            return
        if title.unnumbered:
            self.prefix = ""
            return
        if self.manifest.object_numbering == ObjectNumbering.SECTION:
            self.section += 1
            self.prefix = str(self.section)

    def number(self, part: Part, previous: Block | None, index: Index) -> None:
        """Bind a label at the active section or appendix position."""
        if part.heading:
            self.heading(part.heading)
        if part.block.kind in KINDS:
            _marked(part, previous, index, self)

    def allocate(self, kind: str) -> str:
        """Return a printable object number."""
        if kind == "lst" and self.single_listing:
            return "1"
        key = self.prefix, kind
        self.counts[key] += 1
        number = str(self.counts[key])
        return f"{self.prefix}.{number}" if self.prefix else number


def _marked(part: Part, previous: Block | None, index: Index, counters: Counters) -> None:
    block = part.block
    if block.kind == TABLE and previous is None:
        message = "table without a caption"
        raise BuildError(message)
    if previous and previous.kind == "eq_unnumbered":
        return
    part.number = counters.allocate(KINDS[block.kind])
    source = previous or block
    label = source.meta.get("label")
    part.caption = source.meta.get("caption", "")
    if label:
        index.define(label, part.number)


def _check_marker(block: Block, following: Block | None) -> None:
    expected = TABLE if block.kind == "table_marker" else "formula"
    if following is None or following.kind != expected:
        description = TABLE if expected == TABLE else "$$...$$ formula"
        message = f"{block.text} is not immediately followed by a {description}"
        raise BuildError(message)
    extra = block.meta.get("extra", "")
    if extra:
        message = "a formula has a number, not a caption"
        if ".unnumbered" in extra:
            message = "unnumbered computation cannot carry a reference label"
        raise BuildError(message)


def legacy(block: Block) -> Block:
    """Recognize the old third-level table caption syntax."""
    if block.kind == "heading" and block.level >= LEGACY_LEVEL:
        heading = Heading(block)
        if LEGACY_TABLE.match(heading.text):
            meta = {"caption": LEGACY_TABLE.sub("", heading.text), "label": block.heading.anchor}
            return Block("table_marker", block.start, block.end, block.lines, meta)
    return block


def _explanation(parts: list[Part], block: Block) -> bool:
    if not parts or block.kind != "paragraph":
        return False
    previous = parts[-1]
    if previous.block.kind != "formula" or previous.explanation:
        return False
    return bool(EXPLANATION.match(block.text))


def pair(parts: list[Part], index: Index, counters: Counters) -> list[Part]:
    """Bind each marker to its following object exactly once."""
    bound: list[Part] = []
    previous: Block | None = None
    for part in parts:
        block = part.block
        if previous:
            _check_marker(previous, block)
        if block.kind in MARKERS:
            previous = block
            continue
        counters.number(part, previous, index)
        previous = None
        if _explanation(bound, block):
            bound[-1].explanation = block.inlines
        else:
            bound.append(part)
    if previous:
        _check_marker(previous, None)
    return bound
