"""Refuse unsafe destinations before rendering or modifying any source."""

from pathlib import Path

import pytest
from test_helpers import ENCODING

from gost_builder.errors import BuildError
from gost_builder.manifest import load_manifest
from gost_builder.pipeline import build

BOOK = "book.toml"
CHAPTER = "chapter.md"
SOURCE = "# Анализ\n\nРезультаты проверки.\n"


def _work(folder: Path, option: str) -> Path:
    (folder / CHAPTER).write_text(SOURCE, encoding=ENCODING)
    path = folder / BOOK
    path.write_text(f'chapters = ["{CHAPTER}"]\n{option}\n', encoding=ENCODING)
    return path


@pytest.mark.parametrize(
    "name",
    ['"book.toml"', '"draft.md"', '""', '"../out.docx"', '"/out.docx"', "42", "false"],
)
def test_bad_output_preserves_inputs(tmp_path: Path, name: str) -> None:
    path = _work(tmp_path, f"output = {name}")
    before = path.read_bytes()
    with pytest.raises(BuildError, match="output"):
        build(tmp_path)
    assert path.read_bytes() == before
    assert (tmp_path / CHAPTER).read_text(encoding=ENCODING) == SOURCE
    assert not (tmp_path / ".md-to-gost").exists()


def test_output_cannot_leave_via_symlink(tmp_path: Path) -> None:
    work = tmp_path / "book"
    work.mkdir()
    (work / "link").symlink_to(tmp_path, target_is_directory=True)
    _work(work, 'output = "link/out.docx"')
    with pytest.raises(BuildError, match="output"):
        load_manifest(work)


def test_nested_output_and_frame_snapshot(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    path = _work(tmp_path, 'output = "docs/out.DOCX"\n[frame]\nauthor = "Автор"')
    manifest = load_manifest(tmp_path)
    path.write_text("chapters = [", encoding=ENCODING)
    assert manifest.frame_settings["author"] == "Автор"
    with pytest.raises(BuildError, match=BOOK):
        load_manifest(tmp_path)


@pytest.mark.parametrize("second", ["| 1 | 2 |", "| --- |", "| - | : |"])
def test_invalid_divider_preserves_output(tmp_path: Path, second: str) -> None:
    _work(tmp_path, 'output = "out.docx"')
    output = tmp_path / "out.docx"
    output.write_bytes(b"previous")
    table = f"<!-- #tbl:data Значения -->\n\n| А | Б |\n{second}\n| 3 | 4 |\n"
    (tmp_path / CHAPTER).write_text(table, encoding=ENCODING)
    with pytest.raises(BuildError, match="divider"):
        build(tmp_path, lint_enabled=False)
    assert output.read_bytes() == b"previous"
