"""File checks follow source lifetimes while book diagnostics always see the latest inputs."""

from pathlib import Path
from unittest.mock import patch

from gost_core import Document
from lsprotocol.types import DiagnosticSeverity
from pygls.workspace.position_codec import PositionCodec

from gost_lint.file_cache import FileCache
from gost_lint.lsp.books import Books, Buffer
from gost_lint.lsp.diagnostics import LintReports, reports_for
from gost_lint.rules.registry import load_all as load_rules

FIRST = "chapter.md"
SECOND = "other.md"
MANIFEST = "book.toml"
CHAPTERS = 'chapters = ["chapter.md", "other.md"]\n'
UTF8 = "utf-8"
SPACING = "TYPO003"
MISSING = "REF003"
REFERENCE = "# Глава\n\nСм.  [@eq:x].\n"
FORMULA = "<!-- #eq:x -->\n\n$$x=1$$\n"


def _buffer(path: Path, text: str) -> Buffer:
    return Buffer(path.as_uri(), 1, Document.from_text(path, path.parent, text))


def _book(folder: Path) -> Books:
    (folder / MANIFEST).write_text(CHAPTERS, encoding=UTF8)
    sources = {folder / FIRST: REFERENCE, folder / SECOND: FORMULA}
    buffers = {path: _buffer(path, text) for path, text in sources.items()}
    return Books(buffers, (folder,), cache=FileCache())


def _codes(reports: LintReports, chapter: Path) -> set[int | str | None]:
    return {issue.code for issue in reports[chapter]}


def test_only_modified_file_reruns(tmp_path: Path) -> None:
    books = _book(tmp_path)
    codec = PositionCodec()
    rule = load_rules()[SPACING]
    with patch.object(rule, "check", wraps=rule.check) as check:
        assert MISSING not in _codes(reports_for(books, codec), tmp_path / FIRST)
        assert check.call_count == len(books.buffers)
        check.reset_mock()
        books.buffers[tmp_path / SECOND] = _buffer(tmp_path / SECOND, "# Итоги")
        updated = reports_for(Books(books.buffers, books.folders, cache=books.cache), codec)
        assert MISSING in _codes(updated, tmp_path / FIRST)
        check.assert_called_once()
        assert check.call_args.args[0].path == tmp_path / SECOND
    assert updated == reports_for(Books(books.buffers, books.folders), codec)


def test_changed_severity_and_skip(tmp_path: Path) -> None:
    books = _book(tmp_path)
    codec = PositionCodec()
    chapter = tmp_path / FIRST
    config = tmp_path / "mdlint.toml"
    assert SPACING in _codes(reports_for(books, codec), chapter)
    config.write_text(f'[rules]\n{SPACING}="error"', encoding=UTF8)
    issues = reports_for(books, codec)[chapter]
    assert [hit.severity for hit in issues if hit.code == SPACING] == [DiagnosticSeverity.Error]
    config.write_text('skip=["chapter.md"]', encoding=UTF8)
    assert not reports_for(books, codec)[chapter]


def test_manifest_and_disk_refresh(tmp_path: Path) -> None:
    books = _book(tmp_path)
    codec = PositionCodec()
    path = tmp_path / FIRST
    books.buffers[path] = _buffer(path, "# Глава\n\nДлина 10 мм.\n\n![Рисунок](chart.png)\n")
    before = _codes(reports_for(books, codec), path)
    assert "UNIT001" not in before
    assert "REF010" in before
    (tmp_path / "chart.png").touch()
    (tmp_path / MANIFEST).write_text(
        f'{CHAPTERS}profile="dstu-2026"\nwork_type="other"\n',
        encoding=UTF8,
    )
    after = _codes(reports_for(books, codec), path)
    assert "UNIT001" in after
    assert "REF010" not in after
