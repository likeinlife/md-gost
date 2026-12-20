"""Write editable inline mathematics and numbered formula tables."""

from collections.abc import Callable, Iterator

from docx.document import Document
from docx.shared import Emu
from docx.table import Table
from docx.text.paragraph import Paragraph
from gost_core.markdown.inlines import Inline, without_prefix

from gost_builder.native.math_nodes import node
from gost_builder.native.math_tex import equation
from gost_builder.native.objects import EXPLANATION
from gost_builder.postprocess.tables.kinds import EXPLANATION_STYLE, FORMULA_STYLE

Inlines = tuple[Inline, ...]
RenderInline = Callable[[Paragraph, Inlines], None]
SIDE_FRACTION = 0.12
COMPACT = "Compact"


def inline_math(paragraph: Paragraph, latex: str) -> None:
    """Append a math island to the current paragraph."""
    paragraph._p.append(equation(latex, display=False))


def _display(paragraph: Paragraph, latex: str) -> None:
    paragraph.style = FORMULA_STYLE
    properties = node("oMathParaPr", node("jc", setting="center"))
    paragraph._p.append(node("oMathPara", properties, equation(latex)))


def _lines(nodes: Inlines) -> Iterator[Inlines]:
    start = 0
    for index, part in enumerate(nodes):
        if part.kind == "break":
            yield nodes[start:index]
            start = index + 1
    if start < len(nodes):
        yield nodes[start:]


def _head(label: Paragraph, line: Inlines, index: int) -> Inlines:
    if index:
        label.style = COMPACT
        return line
    prefix = EXPLANATION.match(line[0].text)
    if not prefix:
        return line
    label.style = EXPLANATION_STYLE
    label.add_run(prefix[1])
    return without_prefix(line, prefix.end())


def _definitions(table: Table, nodes: Inlines, render_inline: RenderInline) -> None:
    for index, line in enumerate(_lines(nodes)):
        cells = table.add_row().cells
        definition = cells[1].merge(cells[2]).paragraphs[0]
        definition.style = EXPLANATION_STYLE
        render_inline(definition, _head(cells[0].paragraphs[0], line, index))


def _table(doc: Document) -> Table:
    table = doc.add_table(rows=0, cols=3)
    table.autofit = False
    width = sum(column.width or 0 for column in table.columns)
    side = round(width * SIDE_FRACTION)
    table.columns[0].width = Emu(side)
    table.columns[1].width = Emu(width - side - side)
    table.columns[2].width = Emu(side)
    return table


def formula(
    doc: Document,
    latex: str,
    number: str | None,
    explanations: Inlines,
    *,
    render_inline: RenderInline,
) -> None:
    """Keep the equation centered between symmetric margins and align its definitions."""
    table = _table(doc)
    left, center, right = table.add_row().cells
    left.paragraphs[0].style = COMPACT
    _display(center.paragraphs[0], latex)
    label = right.paragraphs[0]
    if number:
        label.style = "GOSTFormulaNumber"
        label.add_run(f"({number})")
    else:
        label.style = COMPACT
    _definitions(table, explanations, render_inline)
