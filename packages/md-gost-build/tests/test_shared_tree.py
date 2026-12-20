"""Regression tests for the shared lint and render snapshot."""

from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import pytest
from conftest import BuiltFactory
from docx import Document
from docx.oxml.ns import qn
from gost_core import Work
from gost_core.markdown import source
from gost_lint import api as markdown_lint
from test_helpers import MANIFEST

from gost_builder.pipeline import build

pytestmark = pytest.mark.build


def test_build_renders_checked_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-reading the file between lint and rendering would publish unchecked text."""
    (tmp_path / "book.toml").write_text(MANIFEST, encoding="utf-8")
    chapter = tmp_path / "CHAPTER_1.md"
    original = "# Анализ\n\nРезультат проверки.\n"
    chapter.write_text(original, encoding="utf-8")
    check = markdown_lint.check

    def check_and_edit(book: Work, root: Path) -> int:
        code = check(book, root)
        chapter.write_text("Непроверенная версия.\n", encoding="utf-8")
        return code

    monkeypatch.setattr(markdown_lint, "check", check_and_edit)
    with patch.object(source, "parse_markdown", wraps=source.parse_markdown) as parser:
        output = build(tmp_path)
    parser.assert_called_once_with(original)
    assert chapter.read_text(encoding="utf-8") == "Непроверенная версия.\n"
    assert Document(str(output)).paragraphs[-1].text == "Результат проверки."


def test_repeated_automatic_anchors_match_editor_identifiers(built: BuiltFactory) -> None:
    parts = built(
        "# Итоги\n\nСм. [второй раздел](#итоги-1).\n\n## Итоги\n\nПовторное измерение.\n",
    )
    root = ET.fromstring(parts["word/document.xml"])
    starts = [node.get(qn("w:name")) for node in root.iter(qn("w:bookmarkStart"))]
    links = [node.get(qn("w:anchor")) for node in root.iter(qn("w:hyperlink"))]
    assert len(set(starts)) == len(starts)
    assert links == [starts[1]]


def test_references_and_formatting_inside_notes(built: BuiltFactory) -> None:
    parts = built(
        "# Данные\n\nСм. расчёт.[^a] Дополнение.^[Источник [@bib:test].]\n\n"
        "[^a]: *Формула* [@eq:x] и $x_i$, см. [методику](https://example.org/).\n\n"
        "<!-- #eq:x -->\n\n$$x=1$$\n\n<!-- #bib:test Методика. -->\n",
    )
    notes = ET.fromstring(parts["word/footnotes.xml"])
    text = "".join(notes.itertext())
    assert "Формула (1)" in text
    assert "Источник [1]" in text
    assert notes.find(".//{*}sSub") is not None
    assert notes.find(".//{*}i") is not None
    assert notes.find(".//{*}hyperlink") is not None
