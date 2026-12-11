"""Structured bibliography entries, citation order, and short cite forms."""

import zipfile
from pathlib import Path

import pytest
from conftest import BuiltFactory, WorkFactory, needs_pandoc
from docx import Document
from test_helpers import ENCODING, W_T, build

pytestmark = [needs_pandoc, pytest.mark.build]
OUTPUT = "out.docx"
DOCUMENT_XML = "word/document.xml"


class TestBibliography:
    def test_book_punctuation(self, built: BuiltFactory) -> None:
        marker = (
            '<!-- #bib:book book author="Иванов, И. И." title="Основы моделирования" '
            'place="Москва" publisher="Наука" year="2024" pages="120" '
            'isbn="978-5-02-123456-7" -->'
        )
        text = _document_text(built(f"# Глава\n\nКнига [@bib:book].\n\n{marker}\n"))
        assert "Книга [1]." in text
        assert (
            "Иванов, И. И. Основы моделирования. – Москва : Наука, 2024. – 120 с. "
            "– ISBN 978-5-02-123456-7."
        ) in text

    def test_article_and_web_punctuation(self, built: BuiltFactory) -> None:
        body = (
            "# Глава\n\nСтатья [@bib:paper].\n\nСайт [@bib:site].\n\n"
            '<!-- #bib:paper article author="Петров, П. П." title="Оценка зрелости" '
            'journal="Информатика" year="2023" volume="12" issue="3" pages="45–52" -->\n\n'
            '<!-- #bib:site web author="ГОСТ" title="Описание стандарта" '
            'site="docs.cntd.ru" url="https://docs.cntd.ru/document/1200161674" '
            'accessed="01.02.2024" -->\n'
        )
        text = _document_text(built(body))
        assert "Статья [1]." in text
        assert "Сайт [2]." in text
        assert (
            "Петров, П. П. Оценка зрелости // Информатика. – 2023. – Т. 12, № 3. – С. 45–52."
        ) in text
        assert (
            "ГОСТ Описание стандарта // docs.cntd.ru. – URL: "
            "https://docs.cntd.ru/document/1200161674 (дата обращения: 01.02.2024)."
        ) in text

    def test_free_text_bibliography_is_preserved(self, built: BuiltFactory) -> None:
        raw = "Уринцов, А. И. Управление знаниями. — Москва, 2021. — 255 с."
        text = _document_text(
            built(f"# Глава\n\nСсылка [@bib:raw].\n\n<!-- #bib:raw {raw} -->\n"),
        )
        assert raw.replace("—", "–") in text
        assert "book author=" not in text

    def test_footnote_short_cite(self, built: BuiltFactory) -> None:
        parts = built(
            "# Глава\n\n"
            "Краткое описание источника.[^note]\n\n"
            "[^note]: Иванов И. И. Название работы. — Москва, 2024. — 10 с.\n",
        )
        assert "word/footnotes.xml" in parts
        notes = "".join(W_T.findall(parts["word/footnotes.xml"]))
        assert "Иванов И. И. Название работы." in notes

    def test_citation_order_body_then_appendix(self, tmp_path: Path) -> None:
        _write_ordered_sources(tmp_path)
        completed = build(tmp_path, lint=False)
        assert completed.returncode == 0, completed.stdout + completed.stderr
        texts = [para.text for para in Document(str(tmp_path / OUTPUT)).paragraphs]
        assert "Основной источник [1]." in texts
        assert "Дополнительный источник [2]." in texts
        first_at = texts.index("Первый источник.")
        second_at = texts.index("Второй источник.")
        title_at = texts.index("Перечень использованных информационных ресурсов")
        assert title_at < first_at < second_at

    def test_parenthetical_short_cite(self, work: WorkFactory) -> None:
        completed, directory = work(
            "# Глава\n\nСведения подтверждены (Росстат, 2023).\n\n"
            "Числовая отсылка [@bib:k].\n\n"
            "<!-- #bib:k Иванов И. И. Источник. — Москва, 2024. -->\n",
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        texts = _texts(directory)
        assert "Сведения подтверждены (Росстат, 2023)." in texts
        assert "Числовая отсылка [1]." in texts


def _document_text(parts: dict[str, str]) -> str:
    return "".join(W_T.findall(parts[DOCUMENT_XML]))


def _texts(directory: Path) -> list[str]:
    archive = zipfile.ZipFile(directory / OUTPUT)
    return W_T.findall(archive.read(DOCUMENT_XML).decode(ENCODING))


def _write_ordered_sources(root: Path) -> None:
    sources = {
        "book.toml": (
            'output = "out.docx"\n'
            'chapters = ["REPORT.md", "REFERENCES.md", "APPENDIX.md"]\n'
            "page_break_before_h1 = false\n"
        ),
        "REPORT.md": "# Отчёт {-}\n\nОсновной источник [@bib:first].\n",
        "REFERENCES.md": (
            "<!-- #bib:first Первый источник. -->\n<!-- #bib:second Второй источник. -->\n"
        ),
        "APPENDIX.md": "# Приложение А. Данные\n\nДополнительный источник [@bib:second].\n",
    }
    for name, source in sources.items():
        (root / name).write_text(source, encoding=ENCODING)
