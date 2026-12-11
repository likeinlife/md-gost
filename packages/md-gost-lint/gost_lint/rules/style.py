"""Prose formatting the build renders without complaint but GOST forbids."""

import re
from collections.abc import Iterator

from gost_lint.markdown import Document
from gost_lint.markdown.refs import strip_code
from gost_lint.markdown.syntax import LIST_ITEM
from gost_lint.profile import Profile
from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]

PAREN_REF = re.compile(
    r"\(\s*(?:см\.\s*)?(?:таблиц\w*|рисун\w*|табл\.|рис\.)\s*"
    r"\[@(?:tbl|fig):[\w-]+\][^)]*\)",
    re.IGNORECASE,
)
DSTU_REPEAT_PAREN = re.compile(
    r"\(\s*см\.\s*(?:табл\.|рис\.|таблиц\w*|рисун\w*)\s*"
    r"\[@(?:tbl|fig):[\w-]+\][^)]*\)",
    re.IGNORECASE,
)
PROSE_KINDS = ("paragraph", "list")


@rule("STYLE002", "warning", "ссылка скобочной пометкой вместо оборота")
def parenthetical_reference(doc: Document) -> FileIssue:
    """Handle parenthetical reference."""
    for block in doc.of_kind(*PROSE_KINDS):
        yield from _paren_issues(doc, block.start, block.lines)


def _paren_issues(doc: Document, start: int, lines: list[str]) -> FileIssue:
    for offset, line in enumerate(lines):
        for found in PAREN_REF.finditer(strip_code(line)):
            if _dstu_repeat_paren(doc, found.group(0)):
                continue
            yield (
                start + offset,
                found.start() + 1,
                (
                    f"«{found.group(0)}» — ссылку вписывают в предложение: "
                    f"«приведено в таблице [@tbl:…]»"
                ),
            )


def _dstu_repeat_paren(doc: Document, text: str) -> bool:
    """§ 5.6.8 allows short repeat refs in parentheses after a full first mention."""
    return doc.profile is Profile.DSTU and DSTU_REPEAT_PAREN.fullmatch(text) is not None


@rule("STYLE004", "warning", "список из одного пункта")
def single_item_list(doc: Document) -> FileIssue:
    """Handle single item list."""
    for block in doc.of_kind("list"):
        numbered_rows = [line for line in block.lines if LIST_ITEM.match(line)]
        if len(numbered_rows) == 1:
            yield (
                block.start,
                1,
                (
                    "список из одного пункта — либо это обычный абзац, "
                    "либо не хватает остальных пунктов"
                ),
            )
