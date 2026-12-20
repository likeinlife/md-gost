"""Source coordinates and opaque spans in the shared Markdown tree."""

from pathlib import Path

from gost_lint.markdown import Document
from gost_lint.markdown.inlines import Inline

KEY = "key"


def _document(text: str) -> Document:
    return Document.from_text(Path("doc/chapter.md"), Path("doc"), text)


def test_nested_citation_ranges_with_crlf() -> None:
    doc = _document(
        "# Глава\r\n\r\n📕 **См. *рисунки [@fig:схема;\r\n@fig:итог]* ниже**.\r\n",
    )
    paragraph = doc.blocks[-1]
    bold = paragraph.inlines[1]
    italic = bold.children[1]
    assert (bold.kind, italic.kind) == ("strong", "emph")
    assert list(bold.walk(KEY)) == list(italic.walk(KEY))
    _check_ranges(doc, bold)


def _check_ranges(doc: Document, bold: Inline) -> None:
    spans = list(doc.reference_spans())
    assert [span.label for span in spans] == ["fig:схема", "fig:итог"]
    assert [span.line for span in spans] == [2, 3]
    for key, span in zip(bold.walk(KEY), spans, strict=True):
        block = doc.blocks[-1]
        line = doc.lines[span.line]
        assert block.text[key.start : key.end] == key.text
        assert line[span.start : span.end] == key.text


def test_literals_hide_references_from_the_tree() -> None:
    source = "Формула $x_{[@fig:abc]}$ и `[@fig:код]`. <!-- [@fig:секрет] --> См. [@fig:да].\n"
    doc = _document(source)
    nodes = doc.blocks[0].inlines
    keys = [key.text for node in nodes for key in node.walk(KEY)]
    assert keys == ["fig:да"]
    column = source.index("fig:да") + 1
    assert doc.references() == [("fig:да", 1, column)]


def test_wrapped_list_preserves_key_positions() -> None:
    doc = _document(
        "- См. [@fig:один;\n  @fig:два].\n\n- Ещё *пример [@eq:три]*.\n",
    )
    entries = doc.blocks[0].inlines
    assert [entry.target for entry in entries] == ["-", "-"]
    assert doc.references() == [
        ("fig:один", 1, 9),
        ("fig:два", 2, 4),
        ("eq:три", 4, 17),
    ]


def test_invalid_key_retains_the_suffix() -> None:
    doc = _document("См. [@fig:abc.def].\n")
    assert doc.references() == [("fig:abc.def", 1, 7)]
