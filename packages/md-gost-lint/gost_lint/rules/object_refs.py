"""Full first-mention forms for figures and tables under the DSTU profile."""

import re
from collections.abc import Iterator
from types import MappingProxyType

from gost_core.markdown import Document
from gost_core.markdown.refs import LabelSpan
from gost_core.profile import Profile
from gost_core.work import Work

from gost_lint.rules.registry import WORK_SCOPE, rule

WorkIssue = Iterator[tuple[Document, int, int, str]]
SHORT_BEFORE = re.compile(r"(?P<form>(?:на\s+)?(?:рис\.|табл\.))\s*\[@$", re.IGNORECASE)
FULL_FORMS = MappingProxyType(
    {
        "fig": "на рисунке",
        "tbl": "в таблице",
    },
)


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
    for span in doc.reference_spans():
        if span.label in seen or not span.label.startswith(("fig:", "tbl:")):
            continue
        seen.add(span.label)
        prefix = doc.lines[span.line][: span.start]
        found = SHORT_BEFORE.search(prefix)
        if found:
            yield from _short_issue(doc, span, found)


def _short_issue(doc: Document, span: LabelSpan, found: re.Match[str]) -> WorkIssue:
    kind = span.label.partition(":")[0]
    yield (
        doc,
        span.line + 1,
        found.start("form") + 1,
        (
            f"«{found.group('form')}» — при первом упоминании пишут "
            f"полную форму «{FULL_FORMS[kind]}»"
        ),
    )
