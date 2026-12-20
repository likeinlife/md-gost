"""Turn inline syntax nodes into styled runs, links and editable equations."""

from dataclasses import dataclass

from docx.text.paragraph import Paragraph
from gost_lint.markdown.inlines import Inline

from gost_builder.errors import BuildError
from gost_builder.native import maths, word
from gost_builder.native.references import Index
from gost_builder.native.word_notes import footnote


@dataclass
class TextWriter:
    """Render references from the previously resolved book index."""

    index: Index

    def nodes(self, paragraph: Paragraph, nodes: tuple[Inline, ...], *, prefix: str = "") -> None:
        """Keep adjacent text and generated numbers together in one run."""
        pending = prefix
        for node in nodes:
            if node.kind in {"text", "escape"}:
                pending += node.text
            elif node.kind == "cite":
                pending += self._citation(node)
            elif node.kind != "comment":
                _text(paragraph, pending)
                pending = ""
                self._styled(paragraph, node)
        _text(paragraph, pending)

    def _citation(self, node: Inline) -> str:
        keys = [child.text for child in node.children]
        numbers = [self.index.resolve(key) for key in keys]
        if keys and all(key.startswith("bib:") for key in keys):
            joined = ", ".join(numbers)
            return f"[{joined}]"
        return "".join(numbers)

    def _styled(self, paragraph: Paragraph, node: Inline) -> None:
        if node.kind in {"emph", "strong"}:
            self._emphasis(paragraph, node)
        elif node.kind == "link":
            word.link(paragraph, node.text, node.target)
        elif node.kind == "note":
            body = self._note(node)
            self.nodes(footnote(paragraph), body, prefix=" ")
        else:
            _literal(paragraph, node)

    def _note(self, node: Inline) -> tuple[Inline, ...]:
        if node.children:
            return node.children
        key = node.text[2:-1]
        if key not in self.index.notes:
            message = f"Undefined footnote: {node.text}"
            raise BuildError(message)
        return self.index.notes[key]

    def _emphasis(self, paragraph: Paragraph, node: Inline) -> None:
        start = len(paragraph.runs)
        self.nodes(paragraph, node.children)
        for run in paragraph.runs[start:]:
            if node.kind == "strong":
                run.bold = True
            else:
                run.italic = True


def _text(paragraph: Paragraph, text: str) -> None:
    if not text:
        return
    if text.startswith(" ") and len(text) > 1:
        paragraph.add_run(" ")
        text = text[1:]
    if text.endswith(" ") and len(text) > 1:
        paragraph.add_run(text[:-1])
        paragraph.add_run(" ")
    else:
        paragraph.add_run(text)


def _literal(paragraph: Paragraph, node: Inline) -> None:
    if node.kind == "math":
        maths.inline_math(paragraph, node.text)
    elif node.kind == "code":
        paragraph.add_run(node.text, style="Verbatim Char")
    else:
        paragraph.add_run(" " if node.text.startswith("\n") else "\n")
