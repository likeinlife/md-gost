"""DSTU placement of formal listings and main-text references."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

from gost_lint.markdown import Document
from gost_lint.markdown.refs import strip_code
from gost_lint.profile import Profile, WorkType
from gost_lint.rules.registry import ERROR_LEVEL, WORK_SCOPE, rule

if TYPE_CHECKING:
    from gost_lint.markdown import Block
    from gost_lint.work import Work

WorkIssue = Iterator[tuple[Document | Path, int, int, str]]
FileIssue = Iterator[tuple[int, int, str]]
LISTING_KIND = "listing"
LISTING_WORD = re.compile(r"листин[ггауеов]\w*", re.IGNORECASE)
LISTING_REF = re.compile(r"\[@lst:([\w-]+)\]")
FORMAL_WORK = frozenset(
    (
        WorkType.VKR_BACHELOR,
        WorkType.VKR_OTHER,
        WorkType.COURSE_PROJECT,
        WorkType.COURSE_PAPER,
    ),
)
SKIP_REF = frozenset(
    (
        "code",
        "diagram",
        LISTING_KIND,
        "comment",
        "bib_marker",
        "formula",
        "eq_marker",
        "eq_unnumbered",
    ),
)
BODY_NOTE = (
    "оформленный листинг (#lst: / caption= / file=) относится к приложению — "
    "в основной части оставляют обычный блок кода без подписи"
)
MAIN_REF_NOTE = (
    "нет ссылки из пояснительной записки со словом «листинг» — "
    "пишите «приведён в листинге [@lst:…]»"
)


def _is_formal(profile: Profile | None, work_type: WorkType | None) -> bool:
    return profile is Profile.DSTU and work_type in FORMAL_WORK


@rule("LST004", ERROR_LEVEL, "оформленный листинг стоит вне приложения")
def listing_outside_appendix(doc: Document) -> FileIssue:
    """Under DSTU VKR/KP/KR, formal listings belong in an appendix."""
    if not _is_formal(doc.profile, doc.work_type):
        return
    for _heading, body in doc.main_sections():
        for block in body:
            if block.kind == LISTING_KIND:
                yield (block.start, 1, BODY_NOTE)


@rule(
    "LST005",
    "warning",
    "листинг без ссылки со словом «листинг» из пояснительной записки",
    scope=WORK_SCOPE,
)
def listing_needs_main_reference(work: Work) -> WorkIssue:
    """Require a main-text [@lst:] reference that spells out «листинг»."""
    if not _is_formal(work.profile, work.work_type):
        return
    referenced = _main_listing_refs(work)
    for doc, labels in work.definitions():
        for label, block in labels.items():
            if label.startswith("lst:") and label not in referenced:
                yield (doc, block.start, 1, f"на #{label} {MAIN_REF_NOTE}")


def _main_listing_refs(work: Work) -> set[str]:
    found: set[str] = set()
    for doc in work.docs:
        for block in _main_prose_blocks(doc):
            found.update(_refs_in_block(block))
    return found


def _main_prose_blocks(doc: Document) -> Iterator[Block]:
    in_appendix = False
    for block in doc.blocks:
        if block.kind == "heading" and block.level == 1:
            in_appendix = block.is_appendix
            continue
        if not in_appendix and block.kind not in SKIP_REF:
            yield block


def _refs_in_block(block: Block) -> set[str]:
    found: set[str] = set()
    for line in block.lines:
        text = strip_code(line)
        if LISTING_WORD.search(text) is None:
            continue
        for match in LISTING_REF.finditer(text):
            found.add(f"lst:{match.group(1)}")
    return found
