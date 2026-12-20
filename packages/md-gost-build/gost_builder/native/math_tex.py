"""Parse the supported TeX math subset directly into editable OMML nodes."""

import re
from types import MappingProxyType
from typing import Never

from lxml.etree import _Element as Element

from gost_builder.errors import BuildError
from gost_builder.native import math_nodes as omml

TOKEN = re.compile(r"\\(?:[a-zA-Z]+|.)|[^\s]", re.DOTALL)
OPERATORS = MappingProxyType({r"\sum": "∑", r"\prod": "∏", r"\int": "∫"})
SYMBOLS = MappingProxyType(
    {
        r"\alpha": "\u03b1",
        r"\beta": "β",
        r"\gamma": "\u03b3",
        r"\delta": "δ",
        r"\epsilon": "ϵ",
        r"\varepsilon": "ε",
        r"\zeta": "ζ",
        r"\eta": "η",
        r"\theta": "θ",
        r"\iota": "\u03b9",
        r"\kappa": "κ",
        r"\lambda": "λ",
        r"\mu": "μ",
        r"\nu": "\u03bd",
        r"\xi": "ξ",
        r"\pi": "π",
        r"\rho": "\u03c1",
        r"\sigma": "\u03c3",
        r"\tau": "τ",
        r"\upsilon": "\u03c5",
        r"\phi": "ϕ",
        r"\varphi": "φ",
        r"\chi": "χ",
        r"\psi": "ψ",
        r"\omega": "ω",
        r"\Gamma": "Γ",
        r"\Delta": "Δ",
        r"\Theta": "Θ",
        r"\Lambda": "Λ",
        r"\Xi": "Ξ",
        r"\Pi": "Π",
        r"\Sigma": "Σ",
        r"\Upsilon": "\u03a5",
        r"\Phi": "Φ",
        r"\Psi": "Ψ",
        r"\Omega": "Ω",
        r"\le": "≤",
        r"\ge": "≥",
        r"\leq": "≤",
        r"\geq": "≥",
        r"\ne": "≠",
        r"\neq": "≠",
        r"\approx": "≈",
        r"\equiv": "≡",
        r"\infty": "∞",
        r"\pm": "±",
        r"\cdot": "⋅",
        r"\times": "\u00d7",
        r"\div": "÷",
        r"\to": "→",
        r"\rightarrow": "→",
        r"\partial": "∂",
        r"\nabla": "∇",
        r"\in": "∈",
        r"\%": "%",
        r"\_": "_",
        r"\{": "{",
        r"\}": "}",
        r"\$": "$",
        "-": "\u2212",
        r"\,": "\u2009",
        r"\;": "\u2005",
        r"\quad": "\u2003",
        r"\ ": " ",
    },
)
FENCES = frozenset(("(", ")", "[", "]", r"\{", r"\}", "|", "."))
FUNCTIONS = frozenset(("sin", "cos", "tan", "ln", "log", "exp", "min", "max", "lim"))
LITERAL = re.compile(r"\\(?:text|mathrm)\s*\{([^{}\\]*)\}")


class _Tokens:
    """Track the original offset to locate errors even inside a nested group."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.current = TOKEN.search(source)

    @property
    def peek(self) -> str:
        """Return the next token or an empty sentinel at end of input."""
        return self.current[0] if self.current else ""

    def fail(self, detail: str, cause: Exception | None = None) -> Never:
        """Describe a malformed or unsupported expression to the author."""
        offset = self.current.start() if self.current else len(self.source)
        position = offset + 1
        message = f"Ошибка формулы, позиция {position}. {detail}"
        raise BuildError(message) from cause

    def take(self) -> str:
        """Read one non-whitespace token."""
        if not self.current:
            self.fail("Ожидался аргумент")
        found = self.current
        self.current = TOKEN.search(self.source, found.end())
        return found[0]

    def fence(self) -> str:
        """Map a TeX delimiter or an invisible dot to an OMML character."""
        if self.peek not in FENCES:
            self.fail("Ожидалась граница выражения")
        mark = self.take()
        return "" if mark == "." else mark.lstrip("\\")

    def literal(self) -> str:
        """Preserve spaces inside a plain text group."""
        offset = self.current.start() if self.current else len(self.source)
        found = LITERAL.match(self.source, offset)
        if not found:
            self.fail("Ожидался текст в фигурных скобках без вложенных команд")
        self.current = TOKEN.search(self.source, found.end())
        return found[1]


def _sequence(tokens: _Tokens, end: str = "") -> list[Element]:
    children: list[Element] = []
    while tokens.peek and tokens.peek != end:
        children.extend(_expression(tokens))
    if end:
        if not tokens.peek:
            tokens.fail(f"Пропущен символ {end}")
        tokens.take()
    return children


def _scripts(tokens: _Tokens) -> dict[str, list[Element]]:
    scripts: dict[str, list[Element]] = {}
    while tokens.peek in omml.SCRIPTS:
        if tokens.peek in scripts:
            tokens.fail(f"Повторный индекс {tokens.peek}")
        marker = tokens.take()
        scripts[marker] = _argument(tokens)
    return scripts


def _expression(tokens: _Tokens) -> list[Element]:
    if tokens.peek in OPERATORS:
        symbol = OPERATORS[tokens.take()]
        limits = _scripts(tokens)
        body = _expression(tokens) if tokens.peek and tokens.peek not in "}]" else []
        return [omml.operator(symbol, limits, body)]
    base = _argument(tokens)
    return omml.scripted(base, _scripts(tokens))


def _argument(tokens: _Tokens) -> list[Element]:
    command = tokens.peek
    if command in {r"\text", r"\mathrm"}:
        return [omml.run(tokens.literal(), roman=True)]
    if command in omml.SCRIPTS or command in {"}", "$", "&", "%", "#"}:
        tokens.fail(f"Неожиданный символ {command}")
    if command.startswith("\\") and command not in SYMBOLS:
        return _command(tokens)
    tokens.take()
    if command == "{":
        return _sequence(tokens, "}")
    return [omml.run(SYMBOLS.get(command, command))]


def _command(tokens: _Tokens) -> list[Element]:
    command = tokens.peek
    if command == r"\left":
        tokens.take()
        opening = tokens.fence()
        body = _sequence(tokens, r"\right")
        return [omml.delimiters(opening, tokens.fence(), body)]
    if command[1:] in FUNCTIONS:
        return [omml.run(tokens.take()[1:], roman=True)]
    if command in {r"\frac", r"\dfrac", r"\tfrac"}:
        tokens.take()
        return [omml.fraction(_argument(tokens), _argument(tokens))]
    if command == r"\sqrt":
        tokens.take()
        degree: list[Element] = []
        if tokens.peek == "[":
            tokens.take()
            degree = _sequence(tokens, "]")
        return [omml.radical(degree, _argument(tokens))]
    return tokens.fail(f"Команда {command} не поддерживается")


def equation(source: str) -> Element:
    """Build a complete Office Math equation, failing on unsupported input."""
    tokens = _Tokens(source)
    try:
        children = _sequence(tokens)
    except RecursionError as exc:
        tokens.fail("Слишком глубокая вложенность", exc)
    if not children:
        tokens.fail("Пустая формула")
    return omml.node("oMath", *children)
