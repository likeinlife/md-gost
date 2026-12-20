"""References and Word cells use the same inline nodes and physical source ranges."""

from pathlib import Path

import pytest

from gost_core.markdown import Block, Document

GRID = (
    "+-------------------+-------------------+\n"
    "| Источники         | Данные            |\n"
    "+===================+===================+\n"
    "| *См. [@bib:один;  | [@fig:пример]     |\n"
    "|                   +-------------------+\n"
    "| @bib:два]*        | `[@fig:скрыто]`   |\n"
    "+-------------------+-------------------+"
)
KEY = "fig:пример"


def _document(text: str) -> Document:
    source = f"# Глава\r\n\r\n{text}"
    return Document.from_text(Path("chapter.md"), Path(), source)


def test_escaped_pipes_and_repeated_cells() -> None:
    row = r"| \| `a|b` 📚 | [@fig:пример] | [@fig:пример] |"
    doc = _document(f"| Код | А | Б |\n|---|---|---|\n{row}")
    table = doc.blocks[-1]
    first, second = doc.reference_spans()
    assert first.start == row.index(KEY)
    assert second.start == row.rindex(KEY)
    assert first.line == second.line == table.end - 1
    _check_shared_nodes(table)


def _check_shared_nodes(table: Block) -> None:
    nodes = table.inlines
    assert table.table_cells[1, 1][0] is nodes[-2]
    assert table.table_cells[1, 2][0] is nodes[-1]


@pytest.mark.parametrize("indent", ["", "  "])
def test_nested_keys_in_merged_grid_cell(indent: str) -> None:
    mesh = "\r\n".join(indent + row for row in GRID.splitlines())
    doc = _document(mesh)
    table = doc.blocks[-1]
    assert not table.meta["grid"].errors
    group = table.table_cells[1, 0][0]
    assert group.kind == "emph"
    assert [node.text for node in group.walk("key")] == ["bib:один", "bib:два"]
    _check_ranges(doc)


def _check_ranges(doc: Document) -> None:
    spans = list(doc.reference_spans())
    assert [span.label for span in spans] == ["bib:один", "bib:два", KEY]
    for span in spans:
        line = doc.lines[span.line]
        assert line[span.start : span.end] == span.label


def test_unclosed_math_stays_inside_one_cell() -> None:
    doc = _document("Левая | Правая\n---|---\n$x | [@fig:пример] y$")
    assert [span.label for span in doc.reference_spans()] == [KEY]


def test_missing_divider_preserves_first_data_row() -> None:
    doc = _document("| А | Б |\n| 1 | [@fig:пример] |\n| 2 | 3 |")
    assert [span.label for span in doc.reference_spans()] == [KEY]
    cells = doc.blocks[-1].table_cells
    assert cells[1, 0][0].text == "1"
