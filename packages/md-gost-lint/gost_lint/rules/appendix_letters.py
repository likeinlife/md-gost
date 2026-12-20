"""DSTU sequence of appendix designations across the work."""

import re
from collections.abc import Iterator

from gost_core.markdown import Block, Document
from gost_core.profile import Profile
from gost_core.work import Work

from gost_lint.rules.registry import rule

LETTER = re.compile(r"^Приложение\s+(?P<letter>[А-ЯЁ])\.", re.IGNORECASE)
# Cyrillic alphabet without Ё, З, Й, О, Ч, Ь, Ы, Ъ, Я (§ 5.11).
ALLOWED = "АБВГДЕЖИКЛМНПРСТУФХЦШЩЭЮ"


def _letter(title: str) -> str | None:
    found = LETTER.match(title.strip())
    return None if found is None else found.group("letter").upper()


def _appendix_letter(block: Block) -> str | None:
    if not block.is_appendix:
        return None
    return _letter(block.meta.get("title", ""))


def _mismatch(
    doc: Document,
    block: Block,
    letter: str,
    index: int,
) -> tuple[Document, int, int, str] | None:
    if letter not in ALLOWED:
        return (
            doc,
            block.start,
            1,
            f"обозначение «{letter}» недопустимо — исключите Ё, З, Й, О, Ч, Ь, Ы, Ъ, Я",
        )
    if index < len(ALLOWED) and letter == ALLOWED[index]:
        return None
    expected = ALLOWED[index] if index < len(ALLOWED) else "?"
    return (
        doc,
        block.start,
        1,
        f"ожидалось обозначение «{expected}», указано «{letter}»",
    )


def _scan(work: Work) -> Iterator[tuple[Document, int, int, str]]:
    index = 0
    for doc in work.docs:
        for block in doc.of_kind("heading"):
            letter = _appendix_letter(block)
            if letter is None:
                continue
            issue = _mismatch(doc, block, letter, index)
            if issue is not None:
                yield issue
            index += 1


@rule(
    "STRUCT013",
    "error",
    "обозначение приложения вне последовательности А, Б, В…",
    scope="work",
)
def appendix_letter_sequence(work: Work) -> Iterator[tuple[Document, int, int, str]]:
    """Require allowed appendix letters in order starting from А."""
    if work.profile is Profile.DSTU:
        yield from _scan(work)
