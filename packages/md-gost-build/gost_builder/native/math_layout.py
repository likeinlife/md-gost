"""Build fractions, accents, labelled arrows and stacked annotations."""

from types import MappingProxyType

from gost_core.latex import commands as cmd
from gost_core.latex.nodes import Call
from lxml.etree import _Element as Element

from gost_builder.native.math_arrays import Render
from gost_builder.native.math_nodes import ARGUMENT, delimiters, fraction, node, radical, run
from gost_builder.native.math_symbols import glyph

GROUPS = MappingProxyType(
    {
        r"\overbrace": "⏞",
        r"\underbrace": "⏟",
        r"\overrightarrow": "→",
        r"\overleftarrow": "←",
        r"\overleftrightarrow": "↔",
        r"\underrightarrow": "→",
        r"\underleftarrow": "←",
    },
)
ARROWS = MappingProxyType({r"\xrightarrow": "→", r"\xleftarrow": "←", r"\xleftrightarrow": "↔"})
PHANTOMS = MappingProxyType({r"\phantom": "", r"\hphantom": "zeroAsc", r"\vphantom": "zeroWid"})


def stack(body: list[Element], label: list[Element], *, above: bool) -> Element:
    """Position an expression above or below a base."""
    kind = "limUpp" if above else "limLow"
    return node(kind, node(ARGUMENT, *body), node("lim", *label))


def _decoration(name: str, body: list[Element]) -> Element:
    if name in cmd.ACCENTS or name == r"\not":
        accent = node("chr", setting=glyph(name))
        return node("acc", node("accPr", accent), node(ARGUMENT, *body))
    position = node("pos", setting="bot" if name.startswith(r"\under") else "top")
    symbol = GROUPS.get(name)
    if symbol:
        mark = node("chr", setting=symbol)
        return node("groupChr", node("groupChrPr", mark, position), node(ARGUMENT, *body))
    return node("bar", node("barPr", position), node(ARGUMENT, *body))


def _phantom(name: str, body: list[Element]) -> Element:
    properties = node("phantPr", node("show", setting="off"))
    if PHANTOMS[name]:
        properties.append(node(PHANTOMS[name], setting="on"))
    if name == r"\hphantom":
        properties.append(node("zeroDesc", setting="on"))
    return node("phant", properties, node(ARGUMENT, *body))


def _binary(name: str, first: list[Element], second: list[Element]) -> Element:
    if name in cmd.FRACTIONS:
        return fraction(first, second)
    if name in cmd.BINOMIALS:
        return delimiters("(", ")", [fraction(first, second, line="noBar")])
    return stack(second, first, above=name != r"\underset")


def _unary(name: str, body: list[Element]) -> list[Element]:
    if name == r"\boxed":
        return [node("borderBox", node(ARGUMENT, *body))]
    if name in PHANTOMS:
        return [_phantom(name, body)]
    if name == r"\pmod":
        return [delimiters("(", ")", [run("mod ", style="p"), *body])]
    if name in {r"\mathop", r"\mathord", r"\mathrel", r"\mathbin"}:
        return body
    return [_decoration(name, body)]


def layout(call: Call, render: Render) -> list[Element]:
    """Translate a command whose arguments may themselves contain any formula."""
    name = call.command
    optional = render(call.optional) if call.optional else []
    body = render(call.arguments[0])
    if name in cmd.BINARY:
        return [_binary(name, body, render(call.arguments[1]))]
    if name == r"\sqrt":
        return [radical(optional, body)]
    symbol = ARROWS.get(name)
    if symbol:
        arrow = [run(symbol)]
        if optional:
            arrow = [stack(arrow, optional, above=False)]
        return [stack(arrow, body, above=True)]
    return _unary(name, body)
