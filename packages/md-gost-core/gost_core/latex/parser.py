"""Recursive descent for mathematical LaTeX. No TeX expansion or file access."""

from gost_core.latex import commands as cmd
from gost_core.latex.arrays import environment
from gost_core.latex.nodes import Atom, Call, Expression, Fenced, Group, Text
from gost_core.latex.scripts import INDEX, PLACEMENT, expression
from gost_core.latex.tokens import FormulaError, Tokens, plain_roman

RIGHT = r"\right"
MIDDLE = r"\middle"
ROOT = r"\sqrt"
CLOSING = frozenset(("}", "$", "&", "%", "#", r"\\", r"\end", RIGHT, MIDDLE))
INVALID = INDEX | PLACEMENT | CLOSING


def _sequence(tokens: Tokens, stops: frozenset[str]) -> Group:
    children: list[Expression] = []
    while tokens.peek and tokens.peek not in stops:
        children.append(expression(tokens, _argument))
    return Group(tuple(children))


def _group(tokens: Tokens, closing: str) -> Group:
    tokens.take()
    group = _sequence(tokens, frozenset((closing,)))
    tokens.expect(closing)
    return group


def _fence(tokens: Tokens) -> str:
    if tokens.peek not in cmd.DELIMITERS:
        tokens.fail("Ожидалась граница выражения")
    return tokens.take().text


def _delimiters(tokens: Tokens) -> Fenced:
    tokens.take()
    left = _fence(tokens)
    stops = frozenset((MIDDLE, RIGHT))
    parts = [_sequence(tokens, stops)]
    separator = ""
    while tokens.peek == MIDDLE:
        tokens.take()
        if separator and tokens.peek != separator:
            tokens.fail("Разные разделители в одной паре скобок")
        separator = _fence(tokens)
        parts.append(_sequence(tokens, stops))
    tokens.expect(RIGHT)
    return Fenced(left, _fence(tokens), tuple(parts), separator)


def _command(tokens: Tokens) -> Expression:
    atom = tokens.take()
    name = atom.text
    if name in cmd.TEXT or (name == r"\mathrm" and plain_roman(tokens)):
        return Text(name, tokens.plain())
    if name in cmd.SIZED:
        return Atom(_fence(tokens), atom.start)
    if name in cmd.BINARY:
        return Call(name, (_argument(tokens), _argument(tokens)))
    if name not in cmd.UNARY:
        return atom
    optional = None
    if (name == ROOT or name in cmd.ARROWS) and tokens.peek == "[":
        optional = _group(tokens, "]")
    return Call(name, (_argument(tokens),), optional)


def _argument(tokens: Tokens) -> Expression:
    if tokens.peek in INVALID:
        tokens.fail(f"Неожиданный символ {tokens.peek}")
    if tokens.peek == "{":
        return _group(tokens, "}")
    if tokens.peek in {r"\begin", r"\substack"}:
        return environment(tokens, _sequence)
    if tokens.peek == r"\left":
        return _delimiters(tokens)
    return _command(tokens)


def parse(source: str) -> Group:
    """Parse a complete formula, retaining offsets for symbol diagnostics."""
    tokens = Tokens(source)
    try:
        tree = _sequence(tokens, frozenset())
    except RecursionError as exc:
        raise FormulaError(tokens.offset, "Слишком глубокая вложенность") from exc
    if not tree.children:
        tokens.fail("Пустая формула")
    return tree
