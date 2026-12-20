"""Detect forbidden row-number columns and misplaced in-cell numbering."""

import re
from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.profile import Profile

from gost_lint.rules.registry import rule
from gost_lint.rules.table_rows import RowPosition, TableRows

FileIssue = Iterator[tuple[int, int, str]]
ORDER_HEADER = re.compile(
    r"^(?:№\s*п/?п\.?|№|N\s*п/?п\.?|номер\s+по\s+порядку)$",
    re.IGNORECASE,
)
BARE_NUMBER = re.compile(r"^\d+$")
MINIMUM_ROWS = 2


@rule("STYLE006", "error", "номер строки внутри ячейки таблицы")
def table_row_numbering(doc: Document) -> FileIssue:
    """Handle table row numbering."""
    for block in doc.of_kind("table"):
        rows = TableRows.from_block(block)
        if doc.profile is Profile.DSTU:
            yield from _dstu_numbering_issues(block, rows)
            continue
        yield from _legacy_numbering_issues(block, rows)


def _legacy_numbering_issues(block: Block, rows: TableRows) -> FileIssue:
    if len(rows.rows) < MINIMUM_ROWS:
        return
    for column in range(rows.width):
        issue = rows.issue_for_column(block, column)
        if issue is not None:
            yield issue


def _dstu_numbering_issues(block: Block, rows: TableRows) -> FileIssue:
    if len(rows.rows) < MINIMUM_ROWS:
        return
    for column, header in enumerate(rows.headers):
        issue = _order_column_issue(block, rows, column, header)
        if issue is not None:
            yield issue


def _order_column_issue(
    block: Block,
    rows: TableRows,
    column: int,
    header: str,
) -> tuple[int, int, str] | None:
    title = header.strip()
    if column >= rows.width or not ORDER_HEADER.match(title):
        return None
    if not _order_column_body(rows.rows, column):
        return None
    return (
        block.start,
        1,
        (
            f"графа «{title}» — отдельную графу порядковых номеров "
            f"не включают; номер ставят в боковике перед наименованием"
        ),
    )


def _order_column_body(rows: list[RowPosition], column: int) -> bool:
    numbers = [_cell_number(cells, column) for _offset, cells in rows]
    if any(number is None for number in numbers):
        return False
    found = [number for number in numbers if number is not None]
    return found == list(range(1, len(found) + 1))


def _cell_number(cells: list[str], column: int) -> int | None:
    if column >= len(cells):
        return None
    text = cells[column].strip()
    if not BARE_NUMBER.match(text):
        return None
    return int(text)
