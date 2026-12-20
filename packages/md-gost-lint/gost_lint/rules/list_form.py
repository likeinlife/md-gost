"""Parse and validate DSTU enumeration items, including wrapped lines."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from gost_core.markdown import Block
from gost_core.markdown.syntax import INLINE_CODE

FileIssue = Iterator[tuple[int, int, str]]
MIN_POINTS = 2
ITEM_LINE = re.compile(
    r"^(?P<indent>\s*)(?P<marker>(?:[-*+]|\d+[.)]|[a-zA-Zа-яА-ЯёЁ][.)]))\s+"
    r"(?P<body>\S.*)$",
)
FIRST_WORD = re.compile(r"(?![А-ЯЁ]\.)[А-ЯЁ][а-яё]*\b(?!-[А-ЯЁ])")
# Match abbreviations first so their periods cannot start another sentence.
SENTENCE = re.compile(
    rf"{INLINE_CODE.pattern}"
    r"|\b(?:[а-яёА-ЯЁ]|см|рис|табл|стр|им|пр|др|руб|тыс|млн|напр)\."
    r"|[.!?…]+[»”)]*\s+[«„(]*(?P<lower>[а-яё])",
)


@dataclass
class ListEntry:
    """Keep source coordinates for a logical item across physical lines."""

    line: int
    indent: int
    column: int
    lines: list[str]

    @property
    def body(self) -> str:
        """Join the item without the marker or trailing whitespace."""
        return "\n".join(self.lines).rstrip()

    def location(self, offset: int) -> tuple[int, int]:
        """Map a body offset to a one-based line and column."""
        body = self.body
        breaks = body.count("\n", 0, offset)
        if not breaks:
            return self.line, self.column + offset
        column = offset - body.rindex("\n", 0, offset)
        return self.line + breaks, column


def list_entries(block: Block) -> list[ListEntry]:
    """Keep continuation lines with the preceding marker."""
    found: list[ListEntry] = []
    for offset, line in enumerate(block.lines):
        match = ITEM_LINE.match(line)
        if match:
            found.append(
                ListEntry(
                    block.start + offset,
                    len(match.group("indent").expandtabs(4)),
                    match.start("body") + 1,
                    [match.group("body")],
                ),
            )
        elif found:
            found[-1].lines.append(line)
    return found


def check_entries(entries: list[ListEntry], names: set[str]) -> FileIssue:
    """Yield form issues for each indent level that has at least two points."""
    buckets: dict[int, list[ListEntry]] = {}
    for entry in entries:
        buckets.setdefault(entry.indent, []).append(entry)
    for group in buckets.values():
        if len(group) >= MIN_POINTS:
            yield from _check_level(group, names)


def _check_level(group: list[ListEntry], names: set[str]) -> FileIssue:
    for index, entry in enumerate(group):
        yield from _capitalization(entry, names)
        ending = "." if index == len(group) - 1 else ";"
        body = entry.body
        if not body.endswith(ending):
            label = "точкой" if ending == "." else "точкой с запятой"
            yield (
                *entry.location(len(body) - 1),
                f"пункт перечисления должен оканчиваться {label}",
            )


def _capitalization(entry: ListEntry, names: set[str]) -> FileIssue:
    # ГОСТ Р 2.105-2019 § 6.7.1: the first word may require a capital.
    body = entry.body
    first = FIRST_WORD.match(body)
    if first and first.group() not in names:
        yield (entry.line, entry.column, "пункт перечисления начинают со строчной буквы")
    for match in SENTENCE.finditer(body):
        if match.group("lower"):
            yield (
                *entry.location(match.start("lower")),
                "следующее предложение в пункте начинают с прописной буквы",
            )
