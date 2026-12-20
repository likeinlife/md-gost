"""Bibliography citation placement and work-specific checks."""

from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.markdown.inlines import Inline
from gost_core.work import Work

from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]
WorkIssue = Iterator[tuple[Document, int, int, str]]
PROSE_KINDS = ("paragraph", "list")
PUNCTUATION = (".", "!", "?", ";", ":", "]")


def _citations(block: Block) -> Iterator[tuple[Inline, int, int]]:
    for node, line, column in block.inline_locations("cite"):
        if node.text.startswith("[@bib:"):
            yield node, line + 1, column + 1


@rule("BIB001", "error", "[@bib:…] не в конце предложения")
def citation_placement(doc: Document) -> FileIssue:
    """Check punctuation after the group, including citations split across lines."""
    for block in doc.of_kind(*PROSE_KINDS):
        for node, line, column in _citations(block):
            if _has_trailing_prose(block, node):
                yield (
                    line,
                    column,
                    "ссылка [@bib:…] ставится в конце предложения, непосредственно перед точкой",
                )


def _has_trailing_prose(block: Block, node: Inline) -> bool:
    rest = block.text[node.end :]
    tail = rest.partition("\n")[0].lstrip("*").lstrip()
    return bool(tail) and not tail.startswith(PUNCTUATION)


@rule("BIB002", "error", "больше одной ссылки [@bib:…] в абзаце")
def one_citation_per_paragraph(doc: Document) -> FileIssue:
    """Handle one citation per paragraph."""
    for block in doc.of_kind(*PROSE_KINDS):
        found = list(_citations(block))
        if len(found) > 1:
            yield (block.start, 1, f"в абзаце {len(found)} ссылки [@bib:…] — допускается одна")


@rule("BIB003", "warning", "цитата в лабораторной работе", scope="work")
def citation_in_lab(work: Work) -> WorkIssue:
    """Handle citation in lab."""
    if not work.is_lab():
        return
    for doc in work.docs:
        for label, line, column in doc.references():
            if label.startswith("bib:"):
                yield (
                    doc,
                    line,
                    column,
                    f"в лабораторных работах библиографии нет — ссылка [@{label}] здесь лишняя",
                )
