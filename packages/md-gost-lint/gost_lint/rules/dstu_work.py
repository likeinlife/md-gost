"""DSTU-required sections and structural-heading constraints."""

from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.profile import Profile, WorkType
from gost_core.structural import (
    CONCLUSION,
    INTRODUCTION,
    SAFETY_TITLE,
    bare_title,
    is_dstu_structural_title,
    title_is,
)
from gost_core.work import Work

from gost_lint.rules.registry import rule

WorkIssue = Iterator[tuple[Document, int, int, str]]
HEADING_KIND = "heading"
WORK_SCOPE = "work"
ERROR_LEVEL = "error"


def _title(heading: Block) -> str:
    return heading.meta.get("title", "").strip()


def _headings(work: Work) -> Iterator[Block]:
    for doc in work.docs:
        yield from doc.of_kind(HEADING_KIND)


@rule("STRUCT010", ERROR_LEVEL, "в работе нет раздела «Заключение»", scope=WORK_SCOPE)
def missing_conclusion(work: Work) -> WorkIssue:
    """Require Заключение when the DSTU profile is selected."""
    if work.profile is not Profile.DSTU:
        return
    if any(title_is(_title(block), CONCLUSION) for block in _headings(work)):
        return
    first = work.docs[0] if work.docs else None
    if first is None:
        return
    yield (
        first,
        1,
        1,
        f"в работе нет раздела «{CONCLUSION}» — добавьте структурный заголовок",
    )


@rule(
    "STRUCT011",
    ERROR_LEVEL,
    "во введении или заключении есть подраздел",
    scope=WORK_SCOPE,
)
def structural_subheadings(work: Work) -> WorkIssue:
    """Forbid subsections under Введение and Заключение for DSTU works."""
    if work.profile is not Profile.DSTU:
        return
    for doc in work.docs:
        yield from _forbidden_subheads(doc)


def _forbidden_subheads(doc: Document) -> WorkIssue:
    headings = [block for block in doc.blocks if block.kind == HEADING_KIND]
    for index, heading in enumerate(headings):
        name = _title(heading)
        if not (title_is(name, INTRODUCTION) or title_is(name, CONCLUSION)):
            continue
        yield from _subheads_until_boundary(doc, headings, index, heading.level)


def _subheads_until_boundary(
    doc: Document,
    headings: list[Block],
    index: int,
    level: int,
) -> WorkIssue:
    for following in headings[index + 1 :]:
        if following.level <= level or is_dstu_structural_title(_title(following)):
            return
        yield (
            doc,
            following.start,
            1,
            (
                f"подраздел «{bare_title(_title(following))}» недопустим внутри "
                f"«{bare_title(_title(headings[index]))}»"
            ),
        )


@rule(
    "STRUCT012",
    ERROR_LEVEL,
    "в бакалаврской ВКР нет раздела «Безопасность и экологичность работы»",
    scope=WORK_SCOPE,
)
def missing_safety_section(work: Work) -> WorkIssue:
    """Require the bachelor safety section under the DSTU profile."""
    if work.profile is not Profile.DSTU or work.work_type is not WorkType.VKR_BACHELOR:
        return
    if any(title_is(_title(block), SAFETY_TITLE) for block in _headings(work)):
        return
    first = work.docs[0] if work.docs else None
    if first is None:
        return
    yield (
        first,
        1,
        1,
        f"в бакалаврской ВКР нужен раздел «{SAFETY_TITLE}»",
    )
