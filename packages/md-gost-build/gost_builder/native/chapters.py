"""Resolve heading attributes and page transitions while preserving inline markup."""

import re
from dataclasses import dataclass, field
from itertools import repeat

from docx.document import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from gost_lint.markdown import Block
from gost_lint.markdown.inlines import Inline, without_prefix
from gost_lint.structural import RESOURCES_TITLE

from gost_builder.manifest import Manifest
from gost_builder.profile import Profile

MANUAL = re.compile(r"^#{1,6}\s+(?:Глава\s+)?\d+(?:\.\d+)*\.?\s+\S")
APPENDIX = re.compile(r"^(Приложение\s+([А-ЯЁ]))\.\s+(.+)$", re.IGNORECASE)
CHAPTER = re.compile(r"^Глава\s+(?=\d+\.)")
BODY = "Body"


@dataclass(frozen=True)
class Heading:
    """Separate displayed heading text from metadata and comparison keys."""

    block: Block

    @property
    def level(self) -> int:
        """Return the original ATX level."""
        return self.block.level

    @property
    def text(self) -> str:
        """Preserve explicit chapter numbering in the source title."""
        return self.block.heading.text

    @property
    def unnumbered(self) -> bool:
        """Check explicitly unnumbered and references headings."""
        skipped = {"-", ".unnumbered"}.intersection(self.block.heading.attrs)
        return self.text == RESOURCES_TITLE or bool(skipped)

    @property
    def appendix(self) -> str:
        """Return the section's appendix letter."""
        found = APPENDIX.match(self.text)
        return found[2].upper() if found and self.level == 1 else ""

    @property
    def page(self) -> str:
        """Describe an appendix page format or the normal body."""
        if not self.appendix:
            return BODY
        paper = "A3" if 'paper="a3"' in self.block.heading.attrs else "A4"
        orientation = "Landscape" if ".landscape" in self.block.heading.attrs else "Portrait"
        return paper + orientation

    def title(self, paragraph: Paragraph) -> tuple[Inline, ...]:
        """Separate the appendix designation without parsing the title again."""
        nodes = self.block.inlines
        if self.level != 1 or not nodes:
            return nodes
        appendix = APPENDIX.match(self.text)
        if appendix:
            paragraph.add_run(appendix[1]).add_break()
            return without_prefix(nodes, appendix.start(3))
        chapter = CHAPTER.match(self.text)
        return without_prefix(nodes, chapter.end()) if chapter else nodes

    def demoted(self, manifest: Manifest) -> bool:
        """Unnumbered diagram introductions stay out of the table of contents."""
        if self.appendix or (manifest.number_sections and not self.unnumbered):
            return False
        return not self.text[:1].isdigit() and bool(
            re.search("Диаграмма|[Мм]одель данных", self.text),
        )


def marker(doc: Document, name: str) -> None:
    """Emit an internal layout marker consumed by section or insert processing."""
    style = OxmlElement("w:pStyle")
    style.set(qn("w:val"), name)
    doc.add_paragraph()._p.get_or_add_pPr().append(style)


@dataclass
class Sections:
    """Track heading numbers and page layout independently."""

    root: int
    page: str = BODY
    appendix: str = ""
    body: list[int] = field(default_factory=list)
    local: list[int] = field(default_factory=list)

    def begin(self, doc: Document, heading: Heading) -> Paragraph:
        """Open a section only when the paper or orientation actually changes."""
        if heading.level == 1:
            self.appendix = heading.appendix
            self.local.clear()
            if self.page != heading.page:
                self.page = heading.page
                marker(doc, f"GOSTSection{self.page}")
        paragraph = doc.add_heading(level=heading.level)
        if ".page" in heading.block.heading.attrs:
            paragraph.paragraph_format.page_break_before = True
        return paragraph

    def prefix(self, heading: Heading, manifest: Manifest) -> str:
        """Advance the appropriate counter and skip unnumbered titles."""
        if not manifest.number_sections or heading.unnumbered:
            return ""
        if self.appendix:
            if manifest.profile != Profile.DSTU or heading.level == 1:
                return ""
            number = _bump(self.local, heading.level - 1)
            return f"{self.appendix}.{number}"
        return _bump(self.body, heading.level - self.root + 1)


def _bump(counters: list[int], depth: int) -> str:
    while len(counters) > depth:
        counters.pop()
    counters.extend(repeat(0, depth - len(counters)))
    counters[-1] += 1
    number = ".".join(map(str, counters))
    return f"{number} "
