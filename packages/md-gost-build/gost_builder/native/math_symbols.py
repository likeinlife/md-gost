"""Map TeX names to Unicode while keeping fonts editable in Word."""

from types import MappingProxyType

from gost_core.latex import commands as cmd
from gost_core.latex.nodes import Atom, Text
from gost_core.latex.tokens import FormulaError
from latex2mathml.symbols_parser import convert_symbol
from lxml.etree import _Element as Element

from gost_builder.native.math_nodes import NORMAL, run

HEXADECIMAL = 16
# Preserve existing glyphs and use the combining arrow above for vectors.
OVERRIDES = MappingProxyType(
    {
        "-": "\u2212",
        "~": "\u00a0",
        r"\cdot": "⋅",
        r"\sim": "\u223c",
        r"\setminus": "\u2216",
        r"\vec": "\u20d7",
        r"\,": "\u2009",
        r"\thinspace": "\u2009",
        r"\:": "\u205f",
        r"\>": "\u205f",
        r"\;": "\u2005",
        r"\quad": "\u2003",
        r"\qquad": "\u2003\u2003",
        r"\ ": " ",
        r"\enspace": "\u2002",
        r"\space": " ",
        r"\bmod": "mod",
        r"\limsup": "lim sup",
        r"\liminf": "lim inf",
        r"\argmax": "arg max",
        r"\argmin": "arg min",
    },
)
STYLES = MappingProxyType(
    {
        r"\text": NORMAL,
        r"\mbox": NORMAL,
        r"\hbox": NORMAL,
        r"\textnormal": NORMAL,
        r"\mathit": "i",
        r"\mathnormal": "i",
        r"\textit": "i",
        r"\mathbf": "b",
        r"\textbf": "b",
        r"\bm": "bi",
        r"\boldsymbol": "bi",
    },
)
FAMILIES = MappingProxyType(
    {
        r"\mathbb": "double-struck",
        r"\mathcal": "script",
        r"\mathscr": "script",
        r"\mathfrak": "fraktur",
        r"\mathsf": "sans-serif",
        r"\textsf": "sans-serif",
        r"\mathtt": "monospace",
        r"\texttt": "monospace",
    },
)
FENCES = MappingProxyType({".": "", "<": "⟨", ">": "⟩"})


def glyph(name: str, offset: int = 0) -> str:
    """Look up one symbol. Never silently print an unknown command."""
    replacement = OVERRIDES.get(name)
    if replacement is not None:
        return replacement
    if not name.startswith("\\"):
        return name
    if name in cmd.FUNCTIONS:
        return name[1:]
    code = convert_symbol(name)
    if code is None:
        raise FormulaError(offset, f"Команда {name} не поддерживается")
    return chr(int(code, HEXADECIMAL))


def delimiter(name: str) -> str:
    """Interpret the special dot and angle brackets only in delimiter context."""
    return FENCES[name] if name in FENCES else glyph(name)


def leaf(atom: Atom | Text, font: str) -> list[Element]:
    """Emit literal text, an upright function name or a mathematical symbol."""
    if isinstance(atom, Text):
        return [
            run(
                atom.literal,
                style=STYLES.get(atom.command, "p"),
                font=FAMILIES.get(atom.command, ""),
            ),
        ]
    if atom.text in cmd.STYLES or atom.text == r"\!":
        return []
    default = "p" if font or atom.text in cmd.FUNCTIONS else ""
    style = STYLES.get(font, default)
    symbol = glyph(atom.text, atom.start)
    return [run(symbol, style=style, font=FAMILIES.get(font, ""))]
