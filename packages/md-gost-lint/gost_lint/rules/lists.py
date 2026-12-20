"""DSTU form of ordinary enumerations in Markdown sources."""

import re
from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.markdown.adjacent_blocks import with_previous
from gost_core.markdown.refs import strip_code
from gost_core.profile import Profile
from gost_core.structural import is_resources_title

from gost_lint.rules.list_form import check_entries, list_entries
from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]
IGNORED = frozenset(("comment", "table_marker", "eq_marker", "eq_unnumbered", "bib_marker"))
LIST_KIND = "list"
HEADING_KIND = "heading"
PARAGRAPH_KIND = "paragraph"
MID_SENTENCE_NAME = re.compile(r"(?<=[а-яёa-z0-9])\s+([А-ЯЁ][а-яё]+)\b")


@rule("STYLE007", "error", "у перечисления нет вводной фразы с двоеточием")
def list_needs_intro(doc: Document) -> FileIssue:
    """Require a colon-ended phrase before an ordinary list under DSTU."""
    if doc.profile is not Profile.DSTU:
        return
    for previous, block in with_previous(doc.blocks):
        if block.kind != LIST_KIND or _skip_list(doc, block):
            continue
        if _has_colon_intro(previous):
            continue
        yield (
            block.start,
            1,
            "перед перечислением нужна вводная фраза, оканчивающаяся двоеточием",
        )


@rule("STYLE008", "error", "пункты перечисления оформлены не по правилам ДГТУ")
def list_item_form(doc: Document) -> FileIssue:
    """Check capitalization and end punctuation of DSTU list items."""
    if doc.profile is not Profile.DSTU:
        return
    names = {
        name
        for paragraph in doc.of_kind(PARAGRAPH_KIND)
        for name in MID_SENTENCE_NAME.findall(strip_code(paragraph.text))
    }
    for block in doc.of_kind(LIST_KIND):
        if _skip_list(doc, block):
            continue
        yield from check_entries(list_entries(block), names)


def _skip_list(doc: Document, block: Block) -> bool:
    if doc.is_bibliography():
        return True
    heading = _enclosing_heading(doc, block)
    return heading is not None and is_resources_title(heading.meta.get("title", ""))


def _enclosing_heading(doc: Document, block: Block) -> Block | None:
    previous: Block | None = None
    for candidate in doc.blocks:
        if candidate is block:
            return previous
        if candidate.kind == HEADING_KIND:
            previous = candidate
    return None


def _has_colon_intro(previous: Block | None) -> bool:
    if previous is None or previous.kind in IGNORED:
        return False
    if previous.kind != PARAGRAPH_KIND:
        return False
    return previous.lines[-1].rstrip().endswith(":")
