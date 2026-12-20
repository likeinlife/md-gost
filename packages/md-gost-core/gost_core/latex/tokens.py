"""Read TeX tokens while keeping offsets into the untouched formula source."""

import re
from typing import Never

from gost_core.latex.nodes import Atom

TOKEN = re.compile(r"\\(?:operatorname\*|[a-zA-Z]+|.)|[^\s]", re.DOTALL)
PLAIN = re.compile(r"\{((?:\\[{}%#$&_ ]|[^{}\\])*)\}")
ESCAPED = re.compile(r"\\([{}%#$&_ ])")


class FormulaError(ValueError):
    """A TeX syntax or translation error within a single formula."""

    def __init__(self, offset: int, detail: str) -> None:
        """Show the user a one-based position."""
        self.offset = offset
        position = offset + 1
        super().__init__(f"Ошибка формулы, позиция {position}. {detail}")


class Tokens:
    """Move through a math expression without losing spaces inside text groups."""

    def __init__(self, source: str) -> None:
        """Start at the first non-space token."""
        self.source = source
        self.current = TOKEN.search(source)

    @property
    def peek(self) -> str:
        """Return an empty sentinel at end of input."""
        return self.current[0] if self.current else ""

    @property
    def offset(self) -> int:
        """Locate the next token, including missing arguments at end of input."""
        return self.current.start() if self.current else len(self.source)

    def fail(self, detail: str) -> Never:
        """Report the first token that cannot be consumed."""
        raise FormulaError(self.offset, detail)

    def take(self) -> Atom:
        """Read one non-whitespace token."""
        if not self.current:
            self.fail("Ожидался аргумент")
        found = self.current
        self.current = TOKEN.search(self.source, found.end())
        return Atom(found[0], found.start())

    def expect(self, token: str) -> None:
        """Require a matching closing token."""
        if self.peek != token:
            self.fail(f"Ожидался символ {token}")
        self.take()

    def plain(self) -> str:
        """Read an environment name or literal text with escaped punctuation."""
        found = PLAIN.match(self.source, self.offset)
        if not found:
            self.fail("Ожидался текст в фигурных скобках без вложенных команд")
        self.current = TOKEN.search(self.source, found.end())
        return ESCAPED.sub(r"\1", found[1])


def plain_roman(tokens: Tokens) -> bool:
    """Keep spaces in plain roman labels, but parse mathematical indices."""
    found = PLAIN.match(tokens.source, tokens.offset)
    if not found:
        return False
    label = found[1].replace(r"\_", "")
    return "^" not in label and "_" not in label
