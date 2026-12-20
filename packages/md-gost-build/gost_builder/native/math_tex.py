"""Render the shared LaTeX syntax tree as editable Office Math."""

from collections import deque
from dataclasses import dataclass, replace

from gost_core.latex import commands as cmd
from gost_core.latex import parser
from gost_core.latex.nodes import Atom, Call, Expression, Fenced, Group, Matrix, Scripts, Text
from gost_core.latex.tokens import FormulaError
from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.native import math_nodes as omml
from gost_builder.native.math_arrays import Render, array
from gost_builder.native.math_layout import layout, stack
from gost_builder.native.math_symbols import delimiter, glyph, leaf

STACKED = frozenset((r"\overbrace", r"\underbrace", r"\mathop", r"\operatorname*"))
DISPLAY_LIMITS = cmd.LIMITS | (cmd.OPERATORS - cmd.INTEGRALS)
BOUNDARIES = frozenset("()[]|,;.:=<>+") | cmd.STYLES


def _function(base: Expression) -> bool:
    if isinstance(base, Text):
        return base.command in {r"\operatorname", r"\operatorname*"}
    return isinstance(base, Atom) and base.text in cmd.FUNCTIONS


def _argument(rest: deque[Expression]) -> bool:
    if not rest:
        return False
    first = rest[0]
    return not isinstance(first, Atom) or first.text not in BOUNDARIES


def _apply(label: list[Element], argument: list[Element]) -> Element:
    name = omml.node("fName", *label)
    return omml.node("func", name, omml.node("e", *argument))


def _fenced(expr: Fenced, render: Render) -> Element:
    left = delimiter(expr.left)
    right = delimiter(expr.right)
    parts = [render(part) for part in expr.parts]
    return omml.delimiters(left, right, *parts, separator=delimiter(expr.separator))


def _stacked(scripts: Scripts, *, display: bool) -> bool:
    if scripts.placement:
        return scripts.placement == r"\limits"
    base = scripts.base
    if isinstance(base, Atom):
        return display and base.text in DISPLAY_LIMITS
    return isinstance(base, (Call, Text)) and base.command in STACKED


@dataclass(frozen=True)
class _Renderer:
    display: bool
    font: str = ""

    def render(self, expr: Expression) -> list[Element]:
        """Convert one expression, keeping local font and style changes scoped."""
        if isinstance(expr, Scripts):
            return self._indexed(expr, deque())
        if isinstance(expr, Atom) and expr.text in cmd.OPERATORS:
            return self._indexed(Scripts(expr, None, None), deque())
        if isinstance(expr, (Atom, Text)):
            return leaf(expr, self.font)
        return self._compound(expr)

    def _compound(self, expr: Group | Matrix | Fenced | Call) -> list[Element]:
        if isinstance(expr, Group):
            return self._group(expr)
        if isinstance(expr, Matrix):
            return [array(expr, self.render)]
        if isinstance(expr, Fenced):
            return [_fenced(expr, self.render)]
        if expr.command in cmd.FONTS:
            return replace(self, font=expr.command).render(expr.arguments[0])
        return layout(expr, self.render)

    def _group(self, group: Group) -> list[Element]:
        children: list[Element] = []
        rest = deque(group.children)
        renderer = self
        while rest:
            expr = rest[0]
            if isinstance(expr, Atom) and expr.text in cmd.STYLES:
                renderer = replace(renderer, display=expr.text == r"\displaystyle")
                rest.popleft()
            else:
                children.extend(renderer._operand(rest))
        return children

    def _indices(self, scripts: Scripts) -> omml.Scripts:
        indices: omml.Scripts = {}
        small = replace(self, display=False)
        if scripts.lower is not None:
            indices["_"] = small.render(scripts.lower)
        if scripts.upper is not None:
            indices["^"] = small.render(scripts.upper)
        return indices

    def _operand(self, rest: deque[Expression]) -> list[Element]:
        expr = rest.popleft()
        if isinstance(expr, Scripts):
            return self._indexed(expr, rest)
        operator = isinstance(expr, Atom) and expr.text in cmd.OPERATORS
        if _function(expr) or operator:
            return self._indexed(Scripts(expr, None, None), rest)
        return self.render(expr)

    def _indexed(self, scripts: Scripts, rest: deque[Expression]) -> list[Element]:
        base = scripts.base
        stacked = _stacked(scripts, display=self.display)
        if isinstance(base, Atom) and base.text in cmd.OPERATORS:
            limits = self._indices(scripts)
            body = self._operand(rest) if _argument(rest) else []
            return [omml.operator(glyph(base.text), limits, body, stacked=stacked)]
        label = self._scripts(scripts, stacked=stacked)
        if _function(base) and _argument(rest):
            return [_apply(label, self._operand(rest))]
        return label

    def _scripts(self, scripts: Scripts, *, stacked: bool) -> list[Element]:
        body = self.render(scripts.base)
        indices = self._indices(scripts)
        if not stacked:
            return omml.scripted(body, indices)
        for marker, label in indices.items():
            body = [stack(body, label, above=marker == "^")]
        return body


def equation(source: str, *, display: bool = True) -> Element:
    """Build an equation or report the source position of an invalid command."""
    try:
        children = _Renderer(display).render(parser.parse(source))
    except FormulaError as exc:
        raise BuildError(str(exc)) from exc
    except RecursionError as exc:
        message = str(FormulaError(len(source), "Слишком глубокая вложенность"))
        raise BuildError(message) from exc
    if not children:
        message = str(FormulaError(len(source), "Пустая формула"))
        raise BuildError(message)
    return omml.node("oMath", *children)
