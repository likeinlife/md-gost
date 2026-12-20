"""Exercise native Office Math structures for extended LaTeX expressions."""

from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest
from conftest import WorkFactory
from docx.oxml.ns import qn

from gost_builder.errors import BuildError
from gost_builder.native.math_tex import equation

NS = {"m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}


@pytest.mark.parametrize(
    ("source", "symbol", "placement"),
    [
        (r"\bigcap_A B", "\u22c2", "undOvr"),
        (r"\bigcup\nolimits_A B", "\u22c3", "subSup"),
        (r"\iint_D f", "∬", "subSup"),
        (r"\oint\limits_C f", "∮", "undOvr"),
        (r"\prod_A B", "∏", "undOvr"),
        (r"\bigoplus_A B", "⨁", "undOvr"),
    ],
)
def test_large_operator(source: str, symbol: str, placement: str) -> None:
    properties = equation(source).find("m:nary/m:naryPr", NS)
    assert properties is not None
    assert properties.find(f"m:chr[@m:val='{symbol}']", NS) is not None
    assert properties.find(f"m:limLoc[@m:val='{placement}']", NS) is not None
    assert properties.find("m:supHide[@m:val='on']", NS) is not None
    assert properties.find("m:subHide[@m:val='off']", NS) is not None


@pytest.mark.parametrize(
    ("source", "path"),
    [
        (r"\lim_{x\to0}\frac{\sin x}{x}", "m:func/m:fName/m:limLow/m:lim"),
        (r"\sin^2 x", "m:func/m:fName/m:sSup"),
        (r"\binom{n}{k}", "m:d/m:e/m:f/m:fPr/m:type[@m:val='noBar']"),
        (r"\boxed{\vec{x}}", "m:borderBox/m:e/m:acc/m:accPr/m:chr[@m:val='\u20d7']"),
        (r"\overline{x}", "m:bar/m:barPr/m:pos[@m:val='top']"),
        (r"\underbrace{a+b}_{n}", "m:limLow/m:e/m:groupChr"),
        (r"\overset{!}{=}", "m:limUpp/m:lim/m:r"),
        (r"\xrightarrow[k]{n}", "m:limUpp/m:e/m:limLow"),
        (r"\mathbb{R}", "m:r/m:rPr/m:scr[@m:val='double-struck']"),
        (r"\mathbf{x}", "m:r/m:rPr/m:sty[@m:val='b']"),
        (r"\mathrm{H_2O}", "m:sSub/m:e/m:r/m:rPr/m:sty[@m:val='p']"),
        (r"\sum_{\substack{i<n\\i\ne k}} x_i", "m:nary/m:sub/m:eqArr"),
        (r"\left. x \right|", "m:d/m:dPr/m:begChr[@m:val='']"),
        (r"\left\{x\middle|x>0\right\}", "m:d/m:dPr/m:sepChr[@m:val='|']"),
        (r"f''(x)", "m:sSup/m:sup/m:r"),
        (r"\begin{array}{rl}x&y\end{array}", ".//m:mcJc[@m:val='right']"),
    ],
)
def test_editable_constructs(source: str, path: str) -> None:
    assert equation(source).find(path, NS) is not None


def test_symbol_table_and_literal_text() -> None:
    math = equation(r"\forall x\in A\setminus B\Rightarrow x\notin B\quad\text{ при }50\%")
    assert "".join(math.itertext()) == "∀x∈A\u2216B⇒x∉B\u2003 при 50%"
    text = math.find("m:r/m:rPr/m:nor/../../m:t", NS)
    assert text is not None
    assert text.get(qn("xml:space")) == "preserve"


def test_unknown_macro_retains_its_position() -> None:
    with pytest.raises(BuildError, match=r"позиция 7\. Команда \\unknown не поддерживается"):
        equation(r"я = x+\unknown{x}")


@pytest.mark.build
def test_nested_environments_in_docx(
    work: WorkFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PATH", "")
    completed, directory = work(
        r"""# Множества

Пусть $A = \bigcup_{i=1}^n A_i$. Вычислим значение по формуле [@eq:matrix].

<!-- #eq:matrix -->

$$
\begin{aligned}
F(x)&=\begin{cases}
\begin{pmatrix} x & \frac{1}{2} \\ 0 & x^2 \end{pmatrix} & x>0\\
0 & \text{иначе}
\end{cases}\\
B&=\bigcup_{i\in I} \bigcap_{j\in J} A_{ij}
\end{aligned}
$$
""",
    )
    assert completed.returncode == 0, completed.stderr
    with ZipFile(directory / "out.docx") as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    inline = root.find(".//m:oMath/m:nary/m:naryPr/m:limLoc", NS)
    assert inline is not None
    assert inline.get(qn("m:val")) == "subSup"
    rows = root.findall(".//m:oMathPara/m:oMath/m:eqArr/m:e", NS)
    first, second = rows
    assert first.find(".//m:m//m:m//m:f", NS) is not None
    assert "иначе" in first.itertext()
    assert "&" in second.itertext()
    assert second.find("m:nary/m:e/m:nary/m:e/m:sSub", NS) is not None
    assert "по формуле (1)" in "".join(root.itertext())
