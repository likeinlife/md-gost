"""Full first-mention forms for figures and tables under the DSTU profile."""

import re
from collections.abc import Iterator
from types import MappingProxyType

from gost_lint.markdown import Document
from gost_lint.markdown.refs import strip_code
from gost_lint.profile import Profile
from gost_lint.rules.registry import WORK_SCOPE, rule
from gost_lint.work import Work

WorkIssue = Iterator[tuple[Document, int, int, str]]
SHORT_BEFORE = re.compile(
    r"(?P<form>(?:на\s+)?(?:рис\.|табл\.))\s*\[@(?P<kind>fig|tbl):(?P<label>[\w-]+)\]",
    re.IGNORECASE,
)
OBJECT_REF = re.compile(r"\[@(?P<kind>fig|tbl):(?P<label>[\w-]+)\]")
FULL_FORMS = MappingProxyType(
    {
        "fig": "на рисунке",
        "tbl": "в таблице",
    },
)
SKIP_KINDS = frozenset(("code", "diagram", "listing", "comment", "bib_marker", "formula"))


@rule(
    "STYLE009",
    "warning",
    "сокращение рис./табл. при первом упоминании",
    scope=WORK_SCOPE,
)
def short_first_object_ref(work: Work) -> WorkIssue:
    """Require the full word on the first mention of a figure or table."""
    if work.profile is not Profile.DSTU:
        return
    seen: set[str] = set()
    for doc in work.docs:
        yield from _document_short_refs(doc, seen)


def _document_short_refs(doc: Document, seen: set[str]) -> WorkIssue:
    for block in doc.blocks:
        if block.kind in SKIP_KINDS:
            continue
        for offset, line in enumerate(block.lines):
            yield from _line_short_refs(doc, block.start + offset, strip_code(line), seen)


def _line_short_refs(
    doc: Document,
    line: int,
    text: str,
    seen: set[str],
) -> WorkIssue:
    for found in SHORT_BEFORE.finditer(text):
        issue = _first_short_issue(doc, line, found, seen)
        if issue is not None:
            yield issue
    for match in OBJECT_REF.finditer(text):
        seen.add(_object_label(match))


def _first_short_issue(
    doc: Document,
    line: int,
    found: re.Match[str],
    seen: set[str],
) -> tuple[Document, int, int, str] | None:
    label = _object_label(found)
    if label in seen:
        return None
    seen.add(label)
    kind = found.group("kind")
    return (
        doc,
        line,
        found.start("form") + 1,
        (
            f"«{found.group('form')}» — при первом упоминании пишут "
            f"полную форму «{FULL_FORMS[kind]}»"
        ),
    )


def _object_label(match: re.Match[str]) -> str:
    return f"{match.group('kind')}:{match.group('label')}"
