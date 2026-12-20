"""Construct editable Office Math expressions using Word's math namespace."""

from docx.oxml.ns import qn
from lxml import etree
from lxml.etree import _Element as Element

Scripts = dict[str, list[Element]]
ARGUMENT = "e"
ON = "on"
LOWER = "_"
UPPER = "^"
SCRIPTS = frozenset((LOWER, UPPER))


def node(name: str, *children: Element, setting: str | None = None) -> Element:
    """Create a math node without interpolating user text into XML."""
    element = etree.Element(qn(f"m:{name}"))
    if setting is not None:
        element.set(qn("m:val"), setting)
    element.extend(children)
    return element


def run(text: str, *, roman: bool = False) -> Element:
    """Keep variable names italic and ordinary text upright."""
    token = node("t")
    token.text = text
    if roman or not text.isalnum():
        return node("r", node("rPr", node("sty", setting="p")), token)
    return node("r", token)


def fraction(top: list[Element], bottom: list[Element]) -> Element:
    """Emit a fraction with a horizontal bar."""
    return node(
        "f",
        node("fPr", node("type", setting="bar")),
        node("num", *top),
        node("den", *bottom),
    )


def radical(degree: list[Element], body: list[Element]) -> Element:
    """Hide the empty degree position for a square root."""
    hide_degree = node("degHide", setting="off" if degree else ON)
    properties = node("radPr", hide_degree)
    index = node("deg", *degree)
    return node("rad", properties, index, node(ARGUMENT, *body))


def scripted(body: list[Element], scripts: Scripts) -> list[Element]:
    """Group lower and upper indices under the same base in either input order."""
    if not scripts:
        return body
    children = [node(ARGUMENT, *body)]
    suffix = "s"
    for marker, name in ((LOWER, "sub"), (UPPER, "sup")):
        index = scripts.get(marker)
        if index is not None:
            suffix = f"{suffix}{name.title()}"
            children.append(node(name, *index))
    return [node(suffix, *children)]


def operator(symbol: str, limits: Scripts, body: list[Element]) -> Element:
    """Attach limits and the first argument to a sum, product or integral."""
    properties = node(
        "naryPr",
        node("chr", setting=symbol),
        node("limLoc", setting="subSup" if symbol == "∫" else "undOvr"),
        node("subHide", setting="off" if LOWER in limits else ON),
        node("supHide", setting="off" if UPPER in limits else ON),
    )
    return node(
        "nary",
        properties,
        node("sub", *limits.get(LOWER, [])),
        node("sup", *limits.get(UPPER, [])),
        node(ARGUMENT, *body),
    )


def delimiters(left: str, right: str, body: list[Element]) -> Element:
    """Grow explicit TeX fences to enclose fractions and tall expressions."""
    opening = node("begChr", setting=left)
    closing = node("endChr", setting=right)
    properties = node("dPr", opening, closing, node("grow", setting=ON))
    return node("d", properties, node(ARGUMENT, *body))
