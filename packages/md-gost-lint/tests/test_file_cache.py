"""The cache follows the lifetime and settings of a Markdown snapshot."""

import gc
from dataclasses import replace
from pathlib import Path
from weakref import ref

from gost_core import Document
from gost_core.profile import Profile, WorkType

from gost_lint.file_cache import FileCache
from gost_lint.rules.registry import load_all as load_rules

CHAPTER = Path("chapter.md")
LISTING = '# Глава\n\n~~~{.python #lst:h caption="Модуль"}\npass\n~~~\n'


def test_work_type_changes_without_a_new_parse() -> None:
    cache = FileCache()
    rule = load_rules()["LST004"]
    source = Document.from_text(CHAPTER, CHAPTER.parent, LISTING)
    chapter = replace(source, profile=Profile.DSTU, work_type=WorkType.OTHER)
    assert not cache.findings(chapter, rule)
    paper = replace(chapter, work_type=WorkType.COURSE_PAPER)
    assert paper.index is chapter.index
    assert cache.findings(paper, rule)
    assert not cache.findings(chapter, rule)


def test_cache_releases_replaced_snapshot() -> None:
    cache = FileCache()
    chapter = Document.from_text(CHAPTER, CHAPTER.parent, "См.  главу.\n")
    previous = ref(chapter.index)
    assert cache.findings(chapter, load_rules()["TYPO003"])
    chapter = Document.from_text(CHAPTER, CHAPTER.parent, "# Итоги")
    gc.collect()
    assert previous() is None
