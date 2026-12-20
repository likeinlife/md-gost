"""Translate TeX environments to native Word matrices and equation arrays."""

from collections.abc import Callable
from types import MappingProxyType

from gost_core.latex.arrays import ALIGNED, GATHERED
from gost_core.latex.nodes import Expression, Group, Matrix
from lxml.etree import _Element as Element

from gost_builder.native.math_nodes import delimiters, node, run

Render = Callable[[Expression], list[Element]]
BRACKETS = MappingProxyType(
    {
        "pmatrix": ("(", ")"),
        "bmatrix": ("[", "]"),
        "Bmatrix": ("{", "}"),
        "vmatrix": ("|", "|"),
        "Vmatrix": ("‖", "‖"),
        "cases": ("{", ""),
        "dcases": ("{", ""),
        "rcases": ("", "}"),
    },
)
JUSTIFY = MappingProxyType({"l": "left", "r": "right", "c": "center"})


def _aligned(cells: tuple[Group, ...], render: Render) -> Element:
    row = node("e")
    for index, cell in enumerate(cells):
        if index:
            # Word interprets an ampersand in an equation array as an alignment mark.
            row.append(run("&"))
        row.extend(render(cell))
    return row


def _columns(alignment: str) -> Element:
    columns = node("mcs")
    for letter in alignment:
        justify = node("mcJc", setting=JUSTIFY[letter])
        properties = node("mcPr", node("count", setting="1"), justify)
        columns.append(node("mc", properties))
    return node("mPr", node("plcHide", setting="on"), columns)


def _alignment(grid: Matrix) -> str:
    default = "l" if grid.name.endswith("cases") else "c"
    return grid.alignment or default * max(map(len, grid.rows))


def _matrix(grid: Matrix, render: Render) -> Element:
    alignment = _alignment(grid)
    matrix = node("m", _columns(alignment))
    for cells in grid.rows:
        row = node("mr")
        for cell in cells:
            row.append(node("e", *render(cell)))
        for _ in range(len(alignment) - len(cells)):
            row.append(node("e"))
        matrix.append(row)
    return matrix


def array(grid: Matrix, render: Render) -> Element:
    """Keep alignment marks inside each row and wrap matrices in growing fences."""
    if grid.name in ALIGNED or grid.name in GATHERED:
        return node("eqArr", *(_aligned(row, render) for row in grid.rows))
    matrix = _matrix(grid, render)
    if grid.name not in BRACKETS:
        return matrix
    left, right = BRACKETS[grid.name]
    return delimiters(left, right, [matrix])
