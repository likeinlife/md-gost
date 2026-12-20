"""The published Word document must be the exact package checked by postlint."""

import json
from pathlib import Path

import gost_docx_lint
import pytest
from docx import Document
from test_helpers import ENCODING, NO_LINT

from gost_builder.cli import main
from gost_builder.errors import BuildError
from gost_builder.pipeline import build

pytestmark = pytest.mark.build
INSERT = "act.docx"
CHAPTER = "chapter.md"


def _book(directory: Path, chapters: tuple[str, ...]) -> Path:
    document = Document()
    document.add_paragraph("Акт приёмки")
    document.save(str(directory / INSERT))
    if CHAPTER in chapters:
        (directory / CHAPTER).write_text("# Анализ\n\nРезультат проверки.\n", encoding=ENCODING)
    manifest = f'output = "out.docx"\nchapters = {json.dumps(chapters)}\n'
    (directory / "book.toml").write_text(manifest, encoding=ENCODING)
    return directory / "out.docx"


@pytest.mark.parametrize("chapters", [(CHAPTER, INSERT), (INSERT,)], ids=["mixed", "docx-only"])
@pytest.mark.parametrize("flags", [(), (NO_LINT,)], ids=["lint", "no-lint"])
def test_checks_assembled_document_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    chapters: tuple[str, ...],
    flags: tuple[str, ...],
) -> None:
    output = _book(tmp_path, chapters)
    checked: list[bytes] = []
    check = gost_docx_lint.check

    def inspect(path: Path) -> int:
        assert not output.exists()
        texts = [paragraph.text for paragraph in Document(str(path)).paragraphs]
        assert "Акт приёмки" in texts
        if CHAPTER in chapters:
            assert texts.index("Результат проверки.") < texts.index("Акт приёмки")
        checked.append(path.read_bytes())
        return check(path)

    monkeypatch.setattr(gost_docx_lint, "check", inspect)
    main([*flags, str(tmp_path)])
    assert len(checked) == 1
    assert checked[0] == output.read_bytes()


def test_failed_postlint_preserves_previous_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = _book(tmp_path, (CHAPTER, INSERT))
    previous = b"previous successful build"
    output.write_bytes(previous)
    rejected: list[Path] = []

    def reject(path: Path) -> int:
        rejected.append(path)
        assert path.is_file()
        assert output.read_bytes() == previous
        return 2

    monkeypatch.setattr(gost_docx_lint, "check", reject)
    with pytest.raises(BuildError):
        build(tmp_path, lint_enabled=False)
    assert len(rejected) == 1
    assert not rejected[0].exists()
    assert output.read_bytes() == previous
