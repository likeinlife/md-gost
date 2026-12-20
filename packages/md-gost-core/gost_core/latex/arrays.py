"""Parse table-like math environments one cell at a time."""

from collections.abc import Callable

from gost_core.latex.nodes import Group, Matrix
from gost_core.latex.tokens import FormulaError, Tokens

Rows = tuple[tuple[Group, ...], ...]
ReadGroup = Callable[[Tokens, frozenset[str]], Group]
ALIGNED = frozenset(("aligned", "align", "split"))
GATHERED = frozenset(("gather", "gathered", "multline", "equation", "substack"))
ENVIRONMENTS = ALIGNED.union(
    GATHERED,
    [
        "matrix",
        "smallmatrix",
        "pmatrix",
        "bmatrix",
        "Bmatrix",
        "vmatrix",
        "Vmatrix",
        "cases",
        "dcases",
        "rcases",
        "array",
    ],
)
ROW = r"\\"
END = r"\end"


def _alignment(tokens: Tokens, name: str) -> str:
    if name != "array":
        return ""
    alignment = "".join(tokens.plain().split())
    if not alignment or not set(alignment).issubset("lcr"):
        tokens.fail("Столбцы array задаются буквами l, c или r")
    return alignment


def _rows(tokens: Tokens, closing: str, read: ReadGroup) -> Rows:
    stops = frozenset(("&", ROW, closing))
    rows: list[tuple[Group, ...]] = []
    while tokens.peek != closing:
        cells = [read(tokens, stops)]
        while tokens.peek == "&":
            tokens.take()
            cells.append(read(tokens, stops))
        rows.append(tuple(cells))
        if tokens.peek != ROW:
            break
        tokens.take()
    if not any(cell.children for row in rows for cell in row):
        tokens.fail("Пустое окружение формулы")
    tokens.expect(closing)
    return tuple(rows)


def _close(tokens: Tokens, raw: str) -> None:
    closing = tokens.offset
    if tokens.plain() != raw:
        raise FormulaError(closing, rf"Ожидалось \end{{{raw}}}")


def environment(tokens: Tokens, read: ReadGroup) -> Matrix:
    """Keep nested environments and their separators local to their parent cell."""
    opening = tokens.take()
    if opening.text == r"\substack":
        tokens.expect("{")
        return Matrix("substack", _rows(tokens, "}", read))
    raw = tokens.plain()
    name = raw.removesuffix("*")
    if name not in ENVIRONMENTS:
        raise FormulaError(opening.start, f"Окружение {raw} не поддерживается")
    alignment = _alignment(tokens, name)
    rows = _rows(tokens, END, read)
    if alignment and max(map(len, rows)) > len(alignment):
        tokens.fail("В строке array больше ячеек, чем объявлено столбцов")
    _close(tokens, raw)
    return Matrix(name, rows, alignment)
