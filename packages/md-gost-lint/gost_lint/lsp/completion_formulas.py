"""Offer the symbols of a display formula while its explanation is typed."""

import re
from collections.abc import Iterator

from gost_core.latex import parser
from gost_core.latex.nodes import Atom, Expression, Text
from gost_core.latex.tokens import FormulaError
from gost_core.markdown import Block, Document

from gost_lint.lsp.completion_types import Suggestion

WHERE = re.compile(r"^\s*[Гг]де\s")
SLOT = re.compile(r"^(?:где\s+)?\$(?P<partial>[^$]*)$", re.IGNORECASE)
USED = re.compile(r"\$([^$]+)\$")
SYMBOL = re.compile(
    r"(?:\\[A-Za-z]+|[A-Za-zА-Яа-яЁё]+)"
    r"(?:_\{[A-Za-zА-Яа-яЁё0-9, ]+\}|_[A-Za-zА-Яа-яЁё0-9]+)?",
)
# Control sequences that can name a quantity in the explanation.
LETTER = re.compile(
    r"\\(?:var)?(?:alpha|beta|gamma|delta|epsilon|zeta|eta|theta|iota|kappa|lambda|mu|nu|"
    r"xi|omicron|pi|rho|sigma|tau|upsilon|phi|chi|psi|omega|ell|hbar|wp|aleph)",
    re.IGNORECASE,
)
Found = tuple[Block, str]
Slot = tuple[int, str]


def formula_symbol_suggestions(
    document: Document,
    line: int,
    column: int,
) -> list[Suggestion] | None:
    """Complete `$symbol$ — ` from the formula above a «где» paragraph."""
    found = _explication(document, line)
    if found is None:
        return None
    slot = _slot(document.lines[line][:column])
    if slot is None:
        return None
    return _choices(found, slot, column)


def _choices(found: Found, slot: Slot, column: int) -> list[Suggestion]:
    paragraph, latex = found
    start, partial = slot
    explained = set(USED.findall("\n".join(paragraph.lines)))
    return [
        Suggestion(symbol, "из формулы", f"${symbol}$ — ", start, column)
        for symbol in _symbols(latex)
        if symbol.startswith(partial) and symbol not in explained
    ]


def _explication(document: Document, line: int) -> Found | None:
    paragraph = next(
        (
            block
            for block in document.blocks
            if block.kind == "paragraph" and block.start <= line + 1 <= block.end
        ),
        None,
    )
    if paragraph is None or WHERE.match(paragraph.lines[0]) is None:
        return None
    earlier = [block for block in document.blocks if block.end < paragraph.start]
    if not earlier or earlier[-1].kind != "formula":
        return None
    text = "\n".join(earlier[-1].lines).strip()
    latex = text.removeprefix("$$").removesuffix("$$").strip()
    return paragraph, latex


def _slot(before: str) -> Slot | None:
    match = SLOT.match(before)
    if match is None:
        return None
    return match.start("partial") - 1, match["partial"]


def _variables(expr: Expression) -> Iterator[int]:
    if isinstance(expr, Atom):
        if expr.text.isalpha() or LETTER.fullmatch(expr.text):
            yield expr.start
    elif not isinstance(expr, Text):
        for child in expr.children:
            yield from _variables(child)


def _symbols(latex: str) -> list[str]:
    try:
        positions = set(_variables(parser.parse(latex)))
    except (FormulaError, RecursionError):
        return []
    candidates = SYMBOL.finditer(latex)
    matches = (match[0] for match in candidates if match.start() in positions)
    return list(dict.fromkeys(matches))
