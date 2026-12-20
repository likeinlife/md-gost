"""Check the shared math tree and offsets independently of Word."""

import pytest

from gost_core.latex import parser
from gost_core.latex.nodes import Atom, Call, Fenced, Group, Matrix, Scripts, Text
from gost_core.latex.tokens import FormulaError

EXCESSIVE_DEPTH = 2000


def test_indices_attach_to_the_same_base() -> None:
    source = r"\bigcup^n_{i=1} A_i"
    operator, _ = parser.parse(source).children
    assert isinstance(operator, Scripts)
    assert operator.base == Atom(r"\bigcup", 0)
    assert operator.upper == Atom("n", source.index("n"))
    assert isinstance(operator.lower, Group)
    assert operator.lower.children[0] == Atom("i", source.index("i="))


def test_nested_rows_keep_local_separators() -> None:
    source = r"""\begin{cases}
    \begin{pmatrix}a & b \\ c & d\end{pmatrix} & x > 0 \\
    0 & \text{иначе \& всегда} \\
    \end{cases}"""
    outer = parser.parse(source).children[0]
    assert isinstance(outer, Matrix)
    first, second = outer.rows
    inner = first[0].children[0]
    assert isinstance(inner, Matrix)
    assert [len(row) for row in inner.rows] == [2, 2]
    assert second[1].children == (Text(r"\text", "иначе & всегда"),)


def test_root_degree_and_fenced_operand() -> None:
    root = parser.parse(r"\sqrt[3]{\left\langle x \middle| y \right\rangle}").children[0]
    assert isinstance(root, Call)
    assert root.optional == Group((Atom("3", 6),))
    body = root.arguments[0]
    assert isinstance(body, Group)
    fence = body.children[0]
    assert isinstance(fence, Fenced)
    assert (fence.left, fence.separator, fence.right) == (r"\langle", "|", r"\rangle")


@pytest.mark.parametrize(
    ("source", "offset"),
    [
        ("x_1_2", 3),
        ("я+{x", 4),
        (r"x\limits_i", 1),
        (r"\frac{x}", 8),
        (r"\left(x", 7),
        (r"x&y", 1),
        (r"\begin{unknown}x\end{unknown}", 0),
        (r"\begin{matrix}x\end{cases}", 19),
    ],
)
def test_error_offset_in_original_formula(source: str, offset: int) -> None:
    with pytest.raises(FormulaError) as caught:
        parser.parse(source)
    assert caught.value.offset == offset


@pytest.mark.parametrize(
    "source",
    [
        r"\begin{matrix}\end{matrix}",
        r"\begin{array}{l}x&y\end{array}",
        r"\begin{array}{lz}x&y\end{array}",
        r"\begin{cases}x & y",
        r"\left(a\middle|b\middle/c\right)",
        r"\vec",
        r"\sqrt[3]{x",
        r"\frac{a}{x^}",
        r"\text{abc",
        "{" * EXCESSIVE_DEPTH,
    ],
)
def test_invalid_structure_raises_formula_error(source: str) -> None:
    with pytest.raises(FormulaError, match="Ошибка формулы, позиция"):
        parser.parse(source)
