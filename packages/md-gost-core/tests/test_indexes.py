"""Regression tests for index ownership, source order and editor coordinates."""

from dataclasses import replace
from pathlib import Path

from gost_core import Document, Profile, Work

LABEL = "tbl:x"
CHAPTER = Path("test.md")
TEXT = "# Данные\r\n\r\nСм. [@tbl:x].\r\n\r\n<!-- #tbl:x Итог -->\r\n"


def _chapter(text: str = TEXT) -> Document:
    return Document.from_text(CHAPTER, CHAPTER.parent, text)


def test_profile_variants_share_only_syntax() -> None:
    source = _chapter()
    chapter = replace(source, profile=Profile.DSTU)
    assert chapter.index is source.index
    assert chapter.prose is source.prose
    assert chapter.profile != source.profile
    assert chapter.references() == [(LABEL, 3, 7)]
    assert next(source.reference_spans()) is next(chapter.reference_spans())


def test_positions_and_replacement() -> None:
    source = _chapter()
    chapter = replace(source)
    assert chapter.of_kind("paragraph", "heading", "heading") == source.blocks[:2]
    assert chapter.of_kind() == []
    changed = replace(source, blocks=_chapter("# Заголовок").blocks, text="# Заголовок")
    assert changed.index is not source.index
    assert not changed.references()


def test_repeated_chapters() -> None:
    source = _chapter()
    work = Work(Path(), None, [], [source, source])
    original = work.index
    assert len(original.definitions) == len(work.docs)
    assert original.first_use[LABEL] == (0, 3)
    work.definitions()[0][1].clear()
    assert work.index is original
    assert original.labels == {LABEL}


def test_reordered_chapters() -> None:
    source = _chapter()
    work = Work(Path(), None, [], [source, source])
    assert work.index.labels == {LABEL}
    work.docs[0] = _chapter("См. [@tbl:y].")
    assert work.index.first_use == {"tbl:y": (0, 1), LABEL: (1, 3)}
    work.docs.reverse()
    assert work.index.first_use[LABEL] == (0, 3)
    work.docs.clear()
    assert not work.index.labels
