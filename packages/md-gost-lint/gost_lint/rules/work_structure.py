"""Work-level naming convention for the final section."""

from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.structural import CONCLUSION, bare_title
from gost_core.work import Work

from gost_lint.rules.registry import rule

WorkIssue = Iterator[tuple[Document, int, int, str]]
FINAL_TITLE = CONCLUSION
FINAL_ALIASES = ("вывод", "выводы", "итог", "итоги", "заключительная часть")
SECTION_LEVEL = 2
WORK_SCOPE = "work"
ERROR_LEVEL = "error"


def _title(heading: Block) -> str:
    return heading.meta.get("title", "").strip()


@rule("STRUCT007", ERROR_LEVEL, "последний раздел работы назван не «Заключение»", scope=WORK_SCOPE)
def final_section_naming(work: Work) -> WorkIssue:
    """Handle final section naming."""
    for doc in reversed(work.docs):
        headings = [heading for heading, _ in doc.main_sections() if heading.level <= SECTION_LEVEL]
        if headings:
            yield from _check_final_title(doc, headings[-1])
            return


def _check_final_title(doc: Document, last: Block) -> WorkIssue:
    title = bare_title(_title(last))
    title_lower = title.casefold()
    if title_lower == FINAL_TITLE.casefold() or title_lower not in FINAL_ALIASES:
        return
    yield (
        doc,
        last.start,
        1,
        f"последний раздел работы назван «{title}» — по ГОСТ он называется «{FINAL_TITLE}»",
    )
