"""Paragraphs, named notes and list bodies from the shared Markdown blocks."""

from dataclasses import dataclass

from docx.document import Document
from gost_lint.markdown import Block

from gost_builder.errors import BuildError
from gost_builder.native.inline import TextWriter
from gost_builder.native.word_lists import list_item

FIRST = "First Paragraph"
BODY = "Body Text"


@dataclass
class Body:
    """Maintain the current named style across a multi-paragraph Div."""

    doc: Document
    text: TextWriter
    custom: str = ""
    first: bool = True

    def paragraph(self, block: Block) -> None:
        """Use the block's already parsed inline nodes for ordinary paragraphs."""
        style = FIRST if self.first else BODY
        self.first = False
        if self.custom or block.text.startswith(":::"):
            self._named(block)
            return
        self.text.nodes(self.doc.add_paragraph(style=style), block.inlines)

    def sequence(self, block: Block) -> None:
        """Keep wrapped list entries in the same Word paragraph."""
        for index, entry in enumerate(block.inlines):
            mark = entry.target
            paragraph = list_item(
                self.doc,
                ordered=mark not in {"-", "*", "+"},
                start=index == 0,
                marker=mark,
            )
            self.text.nodes(paragraph, entry.children)

    def _named(self, block: Block) -> None:
        self.custom = block.meta.get("style", self.custom)
        if self.custom not in self.doc.styles:
            _unknown_style(self.custom or block.lines[0])
        if block.inlines:
            paragraph = self.doc.add_paragraph(style=self.custom)
            self.text.nodes(paragraph, block.inlines)
        if block.meta.get("close_style"):
            self.custom = ""


def _unknown_style(style: str) -> None:
    message = f"Unknown paragraph style: {style}"
    raise BuildError(message)
