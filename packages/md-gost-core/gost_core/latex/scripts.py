"""Attach indices and explicit limit placement to one expression."""

from collections.abc import Callable

from gost_core.latex import commands as cmd
from gost_core.latex.nodes import Atom, Call, Expression, Group, Scripts, Text
from gost_core.latex.tokens import Tokens

ReadArgument = Callable[[Tokens], Expression]
PLACEMENT = frozenset((r"\limits", r"\nolimits"))
INDEX = frozenset(("_", "^", "'"))
OPERATORS = cmd.OPERATORS | cmd.FUNCTIONS


def _placement(tokens: Tokens, base: Expression) -> str:
    if tokens.peek not in PLACEMENT:
        return ""
    if isinstance(base, Atom) and base.text in OPERATORS:
        return tokens.take().text
    if isinstance(base, (Call, Text)) and base.command in {r"\mathop", r"\operatorname*"}:
        return tokens.take().text
    return tokens.fail("Положение пределов задаётся после оператора")


def _primes(tokens: Tokens) -> Group:
    primes: list[Expression] = []
    while tokens.peek == "'":
        primes.append(Atom(r"\prime", tokens.take().start))
    return Group(tuple(primes))


def expression(tokens: Tokens, read: ReadArgument) -> Expression:
    """Collect scripts in either order, rejecting a duplicate at its marker."""
    base = read(tokens)
    placement = _placement(tokens, base)
    scripts: dict[str, Expression] = {}
    while tokens.peek in INDEX:
        marker = "^" if tokens.peek == "'" else tokens.peek
        if marker in scripts:
            tokens.fail(f"Повторный индекс {marker}")
        if tokens.peek == "'":
            scripts[marker] = _primes(tokens)
        else:
            tokens.take()
            scripts[marker] = read(tokens)
    if not scripts and not placement:
        return base
    return Scripts(base, scripts.get("_"), scripts.get("^"), placement)
