"""Work-level mix of Russian and international unit notations."""

import re
from collections.abc import Iterator

from gost_core.markdown import Document
from gost_core.profile import Profile
from gost_core.work import Work

from gost_lint.dstu_text import prose_lines
from gost_lint.rules.registry import WORK_SCOPE, rule
from gost_lint.unit_names import LATIN_UNIT_RE, NBSP, NUMBER, UNIT_RE

WorkIssue = Iterator[tuple[Document, int, int, str]]
BOUNDARY = r"(?![\wа-яёА-ЯЁ°])"
RU_HIT = re.compile(rf"(?:{NUMBER})[ \t{NBSP}]*(?P<unit>{UNIT_RE}){BOUNDARY}")
LATIN_HIT = re.compile(rf"(?:{NUMBER})[ \t{NBSP}]*(?P<unit>{LATIN_UNIT_RE}){BOUNDARY}")
NOTE = "в работе смешаны русские и международные обозначения единиц (например: {0})"
SAMPLE = "{0} и {1}"
LIMIT = 3


@rule(
    "UNIT007",
    "warning",
    "смешение русских и международных обозначений единиц",
    scope=WORK_SCOPE,
)
def mixed_unit_systems(work: Work) -> WorkIssue:
    """Warn once when a DSTU work uses both Russian and Latin unit spellings."""
    if work.profile is not Profile.DSTU or not work.docs:
        return
    russian, latin = _collect(work)
    if not russian or not latin:
        return
    first = work.docs[0]
    tip = SAMPLE.format(_join(russian), _join(latin))
    yield first, 1, 1, NOTE.format(tip)


def _collect(work: Work) -> tuple[set[str], set[str]]:
    russian: set[str] = set()
    latin: set[str] = set()
    for doc in work.docs:
        _scan_doc(doc, russian, latin)
    return russian, latin


def _scan_doc(doc: Document, russian: set[str], latin: set[str]) -> None:
    for block, offset, text in prose_lines(doc):
        line = block.start + offset
        russian.update(_units(doc, line, text, RU_HIT))
        latin.update(_units(doc, line, text, LATIN_HIT))


def _units(
    doc: Document,
    line: int,
    text: str,
    pattern: re.Pattern[str],
) -> Iterator[str]:
    for found in pattern.finditer(text):
        start = found.start("unit")
        end = found.end("unit")
        if doc.format_scope.editable(line - 1, start, end):
            yield found["unit"]


def _join(names: set[str]) -> str:
    ordered = sorted(names, key=len, reverse=True)
    return ", ".join(ordered[:LIMIT])
