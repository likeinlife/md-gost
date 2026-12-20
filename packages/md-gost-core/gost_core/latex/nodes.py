"""Immutable syntax of a TeX expression, independent of the output format."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Atom:
    """One source character or control sequence at a zero-based offset."""

    text: str
    start: int


@dataclass(frozen=True, slots=True)
class Group:
    """An ordered list of expressions, including an empty argument."""

    children: tuple[Expression, ...]


@dataclass(frozen=True, slots=True)
class Text:
    """Literal text with spaces preserved and escaped punctuation decoded."""

    command: str
    literal: str


@dataclass(frozen=True, slots=True)
class Call:
    """Command with required arguments in TeX order and an optional argument."""

    command: str
    arguments: tuple[Expression, ...]
    optional: Group | None = None

    @property
    def children(self) -> tuple[Expression, ...]:
        """Visit the optional argument before the required ones."""
        return (self.optional, *self.arguments) if self.optional else self.arguments


@dataclass(frozen=True, slots=True)
class Scripts:
    """Both scripts share a base even when the upper index comes first."""

    base: Expression
    lower: Expression | None
    upper: Expression | None
    placement: str = ""

    @property
    def children(self) -> tuple[Expression, ...]:
        """Visit the base and all present indices."""
        parts = (self.base, self.lower, self.upper)
        return tuple(part for part in parts if part is not None)


@dataclass(frozen=True, slots=True)
class Fenced:
    """One or more parts enclosed by scalable delimiters."""

    left: str
    right: str
    parts: tuple[Group, ...]
    separator: str = ""

    @property
    def children(self) -> tuple[Group, ...]:
        """Visit all expressions between delimiters."""
        return self.parts


@dataclass(frozen=True, slots=True)
class Matrix:
    """Rows and cells, with optional TeX column alignment."""

    name: str
    rows: tuple[tuple[Group, ...], ...]
    alignment: str = ""

    @property
    def children(self) -> tuple[Group, ...]:
        """Visit the cells in row order."""
        return tuple(cell for row in self.rows for cell in row)


Leaf = Atom | Text
Expression = Leaf | Group | Call | Scripts | Fenced | Matrix
