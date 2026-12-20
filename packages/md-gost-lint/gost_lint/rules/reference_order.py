"""Warn when a document object appears before its first reference."""

from collections.abc import Iterator, Mapping

from gost_core.markdown import Block, Document
from gost_core.work import Work

from gost_lint.rules.registry import rule

WorkIssue = Iterator[tuple[Document, int, int, str]]
Position = tuple[int, int]
FirstUses = Mapping[str, Position]


@rule("REF006", "warning", "ссылка стоит после самого объекта", scope="work")
def reference_after_definition(work: Work) -> WorkIssue:
    """Handle reference after definition."""
    document_order = {doc.rel: index for index, doc in enumerate(work.docs)}
    first_use = work.index.first_use
    yield from _definition_issues(work, document_order, first_use)


def _definition_issues(
    work: Work,
    document_order: dict[str, int],
    first_use: FirstUses,
) -> WorkIssue:
    for doc, labels in work.index.definitions:
        yield from _document_definition_issues(doc, labels, document_order, first_use)


def _document_definition_issues(
    doc: Document,
    labels: Mapping[str, Block],
    document_order: dict[str, int],
    first_use: FirstUses,
) -> WorkIssue:
    for label, block in labels.items():
        if label.startswith("bib:") or label not in first_use:
            continue
        position = (document_order[doc.rel], block.start)
        issue = _late_reference_issue(doc, label, block.start, first_use[label], position)
        if issue is not None:
            yield issue


def _late_reference_issue(
    doc: Document,
    label: str,
    line: int,
    first_use: Position,
    definition: Position,
) -> tuple[Document, int, int, str] | None:
    if first_use <= definition:
        return None
    message = (
        f"#{label} появляется раньше, чем ссылка на неё — объект должен идти "
        f"после первого упоминания"
    )
    return (doc, line, 1, message)
