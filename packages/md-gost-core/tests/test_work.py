"""The parser owns chapter snapshots independently of any renderer or linter."""

from pathlib import Path
from unittest.mock import patch

import pytest

from gost_core import MANIFEST, Block, Document, Inline, ManifestError, Profile, Work, WorkType
from gost_core.markdown import source

CHAPTER = "chapter.md"
TEXT = "# Глава\n\nТекст с *выделением*.\n"
UTF8 = "utf-8"


def test_loads_each_source_once_in_manifest_order(tmp_path: Path) -> None:
    (tmp_path / CHAPTER).write_text(TEXT, encoding=UTF8)
    book = Work(
        tmp_path,
        tmp_path / MANIFEST,
        [CHAPTER, "act.docx", CHAPTER],
        profile=Profile.DSTU,
        work_type=WorkType.OTHER,
    )
    with patch.object(source, "parse_markdown", wraps=source.parse_markdown) as parse:
        book.load_chapters(tmp_path)
        parse.assert_called_once_with(TEXT)
    first, repeated = book.docs
    assert first is repeated
    assert first.profile is Profile.DSTU
    assert first.work_type is WorkType.OTHER
    assert book.focus == {CHAPTER}


def test_public_node_types(tmp_path: Path) -> None:
    first = Document.from_text(tmp_path / CHAPTER, tmp_path, TEXT)
    assert isinstance(first, Document)
    assert isinstance(first.blocks[1], Block)
    assert isinstance(first.blocks[1].inlines[0], Inline)


def test_selected_chapter_is_not_parsed_twice(tmp_path: Path) -> None:
    (tmp_path / MANIFEST).write_text(f'chapters = ["{CHAPTER}"]\n', encoding=UTF8)
    chapter = tmp_path / CHAPTER
    chapter.write_text(TEXT, encoding=UTF8)
    with patch.object(source, "parse_markdown", wraps=source.parse_markdown) as parse:
        book = Work.from_file(chapter, tmp_path)
        parse.assert_called_once_with(TEXT)
    assert book.focus == {CHAPTER}
    assert book.docs[0].path == chapter


def test_unlisted_file_keeps_chapter_context(tmp_path: Path) -> None:
    (tmp_path / MANIFEST).write_text(f'chapters = ["{CHAPTER}"]\n', encoding=UTF8)
    (tmp_path / CHAPTER).write_text(TEXT, encoding=UTF8)
    draft = tmp_path / "draft.md"
    draft.write_text("Черновик.\n", encoding=UTF8)
    book = Work.from_file(draft, tmp_path)
    assert [doc.rel for doc in book.docs] == [CHAPTER, draft.name]
    assert book.focus == {draft.name}


@pytest.mark.parametrize("chapters", ["[]", '[""]', "[42]", '"chapter.md"'])
def test_invalid_chapters_have_a_manifest_error(tmp_path: Path, chapters: str) -> None:
    manifest = tmp_path / MANIFEST
    manifest.write_text(f"chapters = {chapters}\n", encoding=UTF8)
    with pytest.raises(ManifestError, match="chapters"):
        Work.from_manifest(manifest, tmp_path)
