"""Structured bibliography entries, citation order, and short cite forms."""

import zipfile
from pathlib import Path

import pytest
from conftest import BuiltFactory, WorkFactory
from docx import Document
from lxml.etree import _Element as Element
from lxml.etree import fromstring
from test_helpers import ENCODING, W_T, build
from test_helpers import MANIFEST as DEFAULT_MANIFEST

from gost_builder.postprocess.numbering import INDENT_TWIPS, MARKER_GAP_TWIPS

pytestmark = pytest.mark.build
OUTPUT = "out.docx"
DOCUMENT_XML = "word/document.xml"
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DSTU_MANIFEST = """\
output = "out.docx"
chapters = ["CHAPTER_1.md"]
profile = "dstu-2026"
work_type = "course-paper"
page_break_before_h1 = false
"""
LONG_BIB = (
    '<!-- #bib:gost book author="ГОСТ Р 7.0.100–2018" '
    'title="Библиографическая запись. Библиографическое описание. '
    'Общие требования и правила составления" '
    'place="Москва" publisher="Стандартинформ" year="2018" pages="128" -->'
)


class TestBibliography:
    @pytest.mark.parametrize("suffix", ["", " {-}"])
    def test_reuse_existing_heading(self, work: WorkFactory, suffix: str) -> None:
        title = "Перечень использованных информационных ресурсов"
        body = (
            f"# Анализ\n\nСсылка [@bib:book].\n\n# {title}{suffix}\n\n"
            "Описание перечня.\n\n<!-- #bib:book Источник. -->\n\n"
            "# Приложение А. Данные\n\nТекст.\n"
        )
        completed, directory = work(body, manifest=DSTU_MANIFEST + "number_sections = true\n")
        assert completed.returncode == 0, completed.stderr
        texts = [p.text for p in Document(str(directory / OUTPUT)).paragraphs]
        assert [text for text in texts if title in text] == [title]
        assert texts.index(title) < texts.index("Описание перечня.") < texts.index("Источник.")
        assert texts.index("Источник.") < texts.index("Приложение А\nДанные")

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

    def test_circular_note(self, work: WorkFactory) -> None:
        completed, _ = work("Текст.[^a]\n\n[^a]: Ссылка.[^b]\n\n[^b]: Ссылка.[^a]\n")
        assert completed.returncode != 0
        assert "Circular footnote" in completed.stderr

    def test_note_citation_order(self, built: BuiltFactory) -> None:
        parts = built(
            "# Глава\n\nТекст.[^first] Далее [@bib:body].\n\n"
            "[^unused]: Лишняя ссылка [@bib:skip].\n\n"
            "[^first]: Данные [@bib:note].\n\n"
            "<!-- #bib:skip Неиспользованный источник. -->\n"
            "<!-- #bib:body Второй источник. -->\n"
            "<!-- #bib:note Первый источник. -->\n",
        )
        text = _document_text(parts)
        assert "Данные [1]." in "".join(W_T.findall(parts["word/footnotes.xml"]))
        assert "Далее [2]." in text
        assert text.index("Первый источник.") < text.index("Второй источник.")
        assert "Неиспользованный источник." not in text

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

    @pytest.mark.parametrize("manifest", [DSTU_MANIFEST, DEFAULT_MANIFEST], ids=["dstu", "default"])
    def test_first_line_indent_period_marker_justified(
        self,
        work: WorkFactory,
        manifest: str,
    ) -> None:
        completed, directory = work(
            f"# Глава\n\nСсылка [@bib:gost].\n\n{LONG_BIB}\n",
            manifest=manifest,
        )
        assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
        docx = directory / OUTPUT
        entry = _bibliography_paragraph(docx)
        with zipfile.ZipFile(docx) as archive:
            styles = fromstring(archive.read("word/styles.xml"))
        style = styles.find(f"{WORD}style[@{WORD}styleId='GOSTBibliography']")
        assert style is not None
        _assert_bibliography_layout(style)
        _assert_bibliography_layout(entry)
        tab = entry.find(f"{WORD}pPr/{WORD}tabs/{WORD}tab")
        assert tab is not None
        assert tab.get(f"{WORD}pos") == str(INDENT_TWIPS + MARKER_GAP_TWIPS)
        assert _bibliography_marker(docx, entry) == "%1."
        assert not _has_soft_break(entry)


def _assert_bibliography_layout(element: Element) -> None:
    indent = element.find(f"{WORD}pPr/{WORD}ind")
    assert indent is not None
    assert indent.get(f"{WORD}firstLine") == str(INDENT_TWIPS)
    assert indent.get(f"{WORD}left", "0") == "0"
    assert indent.get(f"{WORD}hanging") is None
    alignment = element.find(f"{WORD}pPr/{WORD}jc")
    assert alignment is not None
    assert alignment.get(f"{WORD}val") == "both"


def _bibliography_paragraph(docx: Path) -> Element:
    root = fromstring(zipfile.ZipFile(docx).read(DOCUMENT_XML))
    body = root.find(f"{WORD}body")
    assert body is not None
    for paragraph in body.findall(f"{WORD}p"):
        style = paragraph.find(f"{WORD}pPr/{WORD}pStyle")
        if style is not None and style.get(f"{WORD}val") == "GOSTBibliography":
            return paragraph
    message = "missing GOSTBibliography paragraph"
    raise AssertionError(message)


def _bibliography_marker(docx: Path, entry: Element) -> str:
    num_id = entry.find(f"{WORD}pPr/{WORD}numPr/{WORD}numId")
    assert num_id is not None
    wanted = num_id.get(f"{WORD}val")
    numbering = fromstring(zipfile.ZipFile(docx).read("word/numbering.xml"))
    abstract_id = None
    for num in numbering.findall(f"{WORD}num"):
        if num.get(f"{WORD}numId") == wanted:
            ref = num.find(f"{WORD}abstractNumId")
            assert ref is not None
            abstract_id = ref.get(f"{WORD}val")
            break
    assert abstract_id is not None
    for abstract in numbering.findall(f"{WORD}abstractNum"):
        if abstract.get(f"{WORD}abstractNumId") != abstract_id:
            continue
        level = abstract.find(f"{WORD}lvl")
        assert level is not None
        marker = level.find(f"{WORD}lvlText")
        assert marker is not None
        return marker.get(f"{WORD}val") or ""
    message = "bibliography abstractNum missing"
    raise AssertionError(message)


def _has_soft_break(paragraph: Element) -> bool:
    return paragraph.find(f"{WORD}r/{WORD}br") is not None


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
