"""Dispatch resolved objects to independent Word emitters."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from gost_core.structural import RESOURCES_TITLE, bare_title

from gost_builder.errors import BuildError
from gost_builder.manifest import Manifest
from gost_builder.native import figures, listings, maths, media, tables, word, word_lists
from gost_builder.native.body import Body
from gost_builder.native.chapters import Heading, Sections, marker
from gost_builder.native.objects import Part


@dataclass
class Writer:
    """Render a single book, inserting the bibliography before appendices."""

    manifest: Manifest
    body: Body
    src: Path
    pictures: Iterator[figures.Prepared]
    sections: Sections
    title: str = ""
    references_heading: bool = False
    references_done: bool = False
    anchors: set[str] = field(default_factory=set)

    def write(self, parts: list[Part]) -> None:
        """Visit the plan in source order and finish any outstanding bibliography."""
        for part in parts:
            self.emit(part)
        self.bibliography()

    def emit(self, part: Part) -> None:
        """Apply one block and annotate failures with the input location."""
        try:
            self._write(part)
        except (OSError, ValueError, BuildError) as exc:
            message = f"{part.origin}: {exc}"
            raise BuildError(message) from exc

    def bibliography(self) -> None:
        """Append entries once, preserving the first-citation order."""
        index = self.body.text.index
        if self.references_done or not index.cited:
            return
        if not self.references_heading:
            self.body.doc.add_heading(RESOURCES_TITLE, level=1)
        for position, key in enumerate(index.cited):
            paragraph = word_lists.list_item(
                self.body.doc,
                ordered=True,
                start=position == 0,
                bibliography=True,
            )
            paragraph.add_run(index.definitions[key])
        self.references_done = True

    def _write(self, part: Part) -> None:
        block = part.block
        if part.heading:
            self._heading(part.heading)
            return
        if block.kind == "paragraph":
            self.body.paragraph(block)
            nodes = block.inlines
            if len(nodes) == 1 and nodes[0].kind == "strong":
                self.title = bare_title(nodes[0].text)
            return
        self.body.first = block.kind in {"list", "listing", "code"}
        if block.kind == "list":
            self.body.sequence(block)
        elif block.kind in {"code", "listing"}:
            listings.listing(self.body.doc, self.src, part, self.title)
        elif block.kind == "insert":
            marker(self.body.doc, f"MDGostInsert{block.meta['index']}")
        else:
            self._object(part)

    def _object(self, part: Part) -> None:
        kind = part.block.kind
        if part.is_figure:
            media.insert_picture(self.body.doc, next(self.pictures), self.title)
        elif kind == "table":
            tables.table(self.body.doc, part, self.body.text)
        elif kind == "formula":
            self._formula(part)
        else:
            message = f"Unsupported block: {kind}"
            raise BuildError(message)

    def _formula(self, part: Part) -> None:
        source = part.block.text.strip()
        if source == "$$" or not source.endswith("$$"):
            message = "Unclosed display equation"
            raise BuildError(message)
        maths.formula(
            self.body.doc,
            source[2:-2].strip(),
            part.number or None,
            part.explanation,
            render_inline=self.body.text.nodes,
        )

    def _heading(self, heading: Heading) -> None:
        if heading.level == 1 and (self.references_heading or heading.appendix):
            self.bibliography()
        if heading.text == RESOURCES_TITLE:
            self.references_heading = True
        self.title = bare_title(heading.text)
        identifier = heading.block.heading.identifier(self.anchors)
        if heading.demoted(self.manifest):
            paragraph = self.body.doc.add_paragraph(style="First Paragraph")
            paragraph.add_run(self.title).bold = True
        else:
            paragraph = self.sections.begin(self.body.doc, heading)
            prefix = self.sections.prefix(heading, self.manifest)
            self.body.text.nodes(paragraph, heading.title(paragraph), prefix=prefix)
            self.body.first = True
        word.bookmark(paragraph, identifier)
