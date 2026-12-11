"""Parse and validate punctuation of DSTU enumeration items."""

import re
from collections.abc import Iterator

from gost_lint.markdown import Block

FileIssue = Iterator[tuple[int, int, str]]
ListEntry = tuple[int, int, str]
MIN_POINTS = 2
ITEM_LINE = re.compile(
    r"^(?P<indent>\s*)(?P<marker>(?:[-*+]|\d+[.)]|[a-zA-Zа-яА-ЯёЁ][.)]))\s+"
    r"(?P<body>\S.*)$",
)
MULTI_SENTENCE = re.compile(r"[.!?…](?=\s+\S)")


def list_entries(block: Block) -> list[ListEntry]:
    """Return (line, indent, body) for each marker line in the list block."""
    found: list[ListEntry] = []
    for offset, line in enumerate(block.lines):
        match = ITEM_LINE.match(line)
        if match is None:
            continue
        found.append(
            (
                block.start + offset,
                len(match.group("indent").expandtabs(4)),
                match.group("body").strip(),
            ),
        )
    return found


def check_entries(block: Block, entries: list[ListEntry]) -> FileIssue:
    """Yield form issues for each indent level that has at least two points."""
    for group in _levels(entries):
        yield from _check_level(block, group)


def _levels(entries: list[ListEntry]) -> list[list[ListEntry]]:
    buckets: dict[int, list[ListEntry]] = {}
    for entry in entries:
        buckets.setdefault(entry[1], []).append(entry)
    return list(buckets.values())


def _check_level(block: Block, group: list[ListEntry]) -> FileIssue:
    if len(group) < MIN_POINTS:
        return
    for index, entry in enumerate(group):
        ending = "." if index == len(group) - 1 else ";"
        yield from _point_issues(block, entry[0], entry[2], ending)


def _point_issues(block: Block, line: int, body: str, ending: str) -> FileIssue:
    if not body:
        return
    yield from _capitalization(line, body[0], multi=_multi_phrase(body))
    if body.endswith(ending):
        return
    label = "точкой" if ending == "." else "точкой с запятой"
    column = max(len(block.lines[line - block.start]), 1)
    yield (line, column, f"пункт перечисления должен оканчиваться {label}")


def _multi_phrase(body: str) -> bool:
    return MULTI_SENTENCE.search(body.rstrip(".;,:")) is not None


def _capitalization(line: int, first: str, *, multi: bool) -> FileIssue:
    if not first.isalpha():
        return
    if multi and not first.isupper():
        yield (line, 1, "многофразовый пункт перечисления начинают с прописной буквы")
    if not multi and first.isupper():
        yield (line, 1, "однофразовый пункт перечисления начинают со строчной буквы")
