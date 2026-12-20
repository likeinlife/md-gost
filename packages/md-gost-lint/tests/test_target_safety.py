"""Checks for destructive operations, diagnostics and grouped target loading."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from gost_core.markdown import source
from test_cli import cli

from gost_lint.changes import Change, write_files
from gost_lint.format_run import Session
from gost_lint.targets import Targets

BOOK = "book.toml"
CHAPTER = "first.md"
SECOND = "second.md"
TEXT = "# Анализ\r\n\r\nТекст  главы.\r\n"
UTF8 = "utf-8"
FIX = "--fix"
JSON = ("--format", "json")
USAGE_ERROR = 2
EXCLUDED = (".venv", ".git", "node_modules", ".md-to-gost", "__pycache__")


@pytest.mark.parametrize("fix", [True, False])
def test_skip_tool_directories(tmp_path: Path, *, fix: bool) -> None:
    for name in EXCLUDED:
        folder = tmp_path / name
        folder.mkdir()
        (folder / CHAPTER).write_bytes(TEXT.encode())
    target = tmp_path / CHAPTER
    target.write_bytes(TEXT.encode())
    mode = target.stat().st_mode
    if fix:
        completed = cli(str(tmp_path), FIX, *JSON)
        assert completed.stdout.strip() == "[]"
    else:
        assert Session([tmp_path], checking=False, showing_diff=False).run() == 0
    assert target.read_bytes() == TEXT.replace("  ", " ").encode()
    assert target.stat().st_mode == mode
    for name in EXCLUDED:
        assert (tmp_path / name / CHAPTER).read_bytes() == TEXT.encode()


@pytest.mark.parametrize("target", ["chapter", "missing", "diagram"])
def test_broken_config_preserves_first_file(tmp_path: Path, target: str) -> None:
    other = tmp_path / "second"
    other.mkdir()
    first = tmp_path / CHAPTER
    first.write_bytes(TEXT.encode())
    (other / "mdlint.toml").write_text("bad =", encoding=UTF8)
    if target == "diagram":
        other = other / "source.puml"
        other.write_text("@startuml\n@enduml", encoding=UTF8)
    elif target == "missing":
        (other / BOOK).write_text('chapters = ["missing.md"]', encoding=UTF8)
    else:
        (other / CHAPTER).write_bytes(TEXT.encode())
    completed = cli(str(first), str(other), FIX)
    assert completed.returncode == USAGE_ERROR
    assert "mdlint.toml" in completed.stderr
    assert "Traceback" not in completed.stderr
    assert first.read_bytes() == TEXT.encode()


def test_conflict_before_publication(tmp_path: Path) -> None:
    first = tmp_path / CHAPTER
    second = tmp_path / SECOND
    first.write_bytes(TEXT.encode())
    second.write_bytes(b"edited")
    batch = [Change(path.name, path, TEXT, "formatted") for path in (first, second)]
    with pytest.raises(OSError, match="изменился"):
        write_files(batch)
    assert first.read_bytes() == TEXT.encode()
    assert second.read_bytes() == b"edited"


def test_missing_chapter_and_docx_only(tmp_path: Path) -> None:
    (tmp_path / BOOK).write_text('chapters = ["title.docx"]', encoding=UTF8)
    missing = cli(str(tmp_path), *JSON)
    assert missing.returncode == 1
    assert [issue["rule"] for issue in json.loads(missing.stdout)] == ["BUILD002"]
    title = tmp_path / "title.docx"
    title.write_bytes(b"PK\xff")
    assert cli(str(tmp_path), *JSON).stdout.strip() == "[]"
    rejected = cli(str(title))
    assert rejected.returncode == USAGE_ERROR
    assert "Traceback" not in rejected.stderr


def test_one_parse_per_chapter(tmp_path: Path) -> None:
    names = [CHAPTER, SECOND, "context.md"]
    (tmp_path / BOOK).write_text(f"chapters = {json.dumps(names)}", encoding=UTF8)
    for name in names:
        (tmp_path / name).write_bytes(TEXT.encode())
    paths = [tmp_path / CHAPTER, tmp_path / SECOND, tmp_path / CHAPTER]
    with patch.object(source, "parse_markdown", wraps=source.parse_markdown) as parse:
        works = Targets().collect_works(paths, tmp_path)
    assert parse.call_count == len(names)
    assert len(works) == 1
    assert works[0].focus == {CHAPTER, SECOND}


def test_bad_encoding_preserves_first_file(tmp_path: Path) -> None:
    first = tmp_path / CHAPTER
    first.write_bytes(TEXT.encode())
    second = tmp_path / SECOND
    second.write_bytes(b"\xff")
    session = Session([first, second], checking=False, showing_diff=False)
    assert session.run() == USAGE_ERROR
    assert first.read_bytes() == TEXT.encode()
