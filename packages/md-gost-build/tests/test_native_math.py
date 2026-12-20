"""Exercise Office Math output without a converter installed."""

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest
from conftest import WorkFactory
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from gost_core.markdown.inlines import Inline, parse_inlines

from gost_builder.errors import BuildError
from gost_builder.native.inline import TextWriter
from gost_builder.native.math_tex import equation
from gost_builder.native.maths import formula, inline_math
from gost_builder.native.references import Index
from gost_builder.postprocess.document import postprocess
from gost_builder.reference.styles import apply_styles

EXPRESSIONS = r"K_{з}=\frac{\sum_{i=1}^n w_i x_i}{\sum_{i=1}^n w_i}"
NS = {"m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}


def test_nested_sums_and_cyrillic_index(tmp_path: Path) -> None:
    doc = Document()
    doc.styles.add_style("Compact", WD_STYLE_TYPE.PARAGRAPH)
    apply_styles(doc)
    nodes = parse_inlines("Где: $w_i$ — вес;\n$x_i$ — оценка.")
    formula(doc, EXPRESSIONS, "Б.2", nodes, render_inline=TextWriter(Index()).nodes)
    output = tmp_path / "formula.docx"
    doc.save(str(output))
    postprocess(output)
    with ZipFile(output) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    math = root.find(".//m:oMathPara/m:oMath", NS)
    assert math is not None
    assert math.findtext("m:sSub/m:sub/m:r/m:t", namespaces=NS) == "з"
    for part in ("num", "den"):
        operator = math.find(f"m:f/m:{part}/m:nary", NS)
        assert operator is not None
        symbol = operator.find("m:naryPr/m:chr", NS)
        assert symbol is not None
        assert symbol.get(qn("m:val")) == "∑"
        assert operator.findtext("m:sup/m:r/m:t", namespaces=NS) == "n"
        assert operator.find("m:e/m:sSub", NS) is not None
    restored = Document(str(output)).tables[0]
    assert restored.cell(0, 2).text == "(Б.2)"
    assert restored.cell(1, 0).text == "Где"
    assert restored.cell(2, 0).text == ""
    assert restored.cell(2, 1).text.strip() == "– оценка."


def test_bigcup_with_limits_and_indexed_operand() -> None:
    math = equation(r"A = \bigcup_{i=1}^{n} A_i")
    operator = math.find("m:nary", NS)
    assert operator is not None
    assert operator.find("m:naryPr/m:chr[@m:val='\N{N-ARY UNION}']", NS) is not None
    assert operator.find("m:naryPr/m:limLoc[@m:val='undOvr']", NS) is not None
    assert [part.text for part in operator.findall("m:sub/m:r/m:t", NS)] == ["i", "=", "1"]
    assert operator.findtext("m:sup/m:r/m:t", namespaces=NS) == "n"
    assert operator.findtext("m:e/m:sSub/m:e/m:r/m:t", namespaces=NS) == "A"
    assert operator.findtext("m:e/m:sSub/m:sub/m:r/m:t", namespaces=NS) == "i"


def test_explanations_keep_source_offsets_and_styled_references() -> None:
    doc = Document()
    doc.styles.add_style("Compact", WD_STYLE_TYPE.PARAGRAPH)
    apply_styles(doc)
    source = "где  вес — **коэффициент**;  \n  значение — по [@eq:x]."
    nodes = parse_inlines(source)
    lines: list[tuple[Inline, ...]] = []
    writer = TextWriter(Index(labels={"eq:x": "1"}))

    def render(paragraph: Paragraph, line: tuple[Inline, ...]) -> None:
        lines.append(line)
        writer.nodes(paragraph, line)

    formula(doc, "x", None, nodes, render_inline=render)
    first, second = lines
    assert first[0].start == source.index("вес")
    assert first[0].end == nodes[0].end
    assert first[1] is nodes[1]
    assert second[-2] is nodes[-2]
    assert nodes[0].text.startswith("где")
    table = doc.tables[0]
    assert table.cell(1, 1).text == "вес — коэффициент;"
    assert any(run.bold for run in table.cell(1, 1).paragraphs[0].runs)
    assert table.cell(2, 1).text == "значение — по (1)."


def test_inline_degree_and_both_indices() -> None:
    doc = Document()
    paragraph = doc.add_paragraph("По формуле ")
    inline_math(paragraph, r"\sqrt[3]{x^2_i}+\text{длина пути}")
    assert paragraph.text == "По формуле "
    root = doc.element
    assert root.find(".//m:oMathPara", NS) is None
    assert root.findtext(".//m:rad/m:deg/m:r/m:t", namespaces=NS) == "3"
    assert root.findtext(".//m:sSubSup/m:sup/m:r/m:t", namespaces=NS) == "2"
    assert root.findtext(".//m:sSubSup/m:sub/m:r/m:t", namespaces=NS) == "i"
    assert "длина пути" in root.itertext()


@pytest.mark.parametrize(
    "source",
    ["", "x_", "x_1_2", r"\frac{a}", "a}", r"\sqrt[3{x}", r"\unknown{x}", r"\sum_{k"],
)
def test_unsupported_or_broken_input_fails(source: str) -> None:
    with pytest.raises(BuildError, match="Ошибка формулы, позиция"):
        equation(source)


@pytest.mark.build
def test_standard_deviation_without_external_programs(
    work: WorkFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PATH", "")
    completed, directory = work(
        r"""# Оценка

Значение $S$ рассчитано по формуле [@eq:error].

<!-- #eq:error -->

$$
S = \sqrt{\frac{\sum_{i=1}^{n}\left(x_i-\mu\right)^2}{n-1}}
$$

где $x_i$ — измерение;
$\mu$ — среднее значение;
$n$ — количество измерений.
""",
    )
    assert completed.returncode == 0, completed.stderr
    with ZipFile(directory / "out.docx") as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    assert root.find(".//m:rad/m:e/m:f/m:num/m:nary/m:e/m:sSup/m:e/m:d", NS) is not None
    assert "рассчитано по формуле (1)" in "".join(root.itertext())
    assert "μ" in root.itertext()
    expected_equations = 5  # one display, one inline in the text, three in the explanation
    assert len(root.findall(".//m:oMath", NS)) == expected_equations
