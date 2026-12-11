"""DSTU keep-with-next on long headings and section number spacing."""

import re
import zipfile
from pathlib import Path
from types import MappingProxyType

import pytest
from conftest import WorkFactory, needs_pandoc
from test_helpers import ENCODING, W_T

from gost_builder.profile import Profile, WorkType

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
DOCUMENT = "word/document.xml"
STYLES = "word/styles.xml"
FILLER_REPEATS = 40
BOOL_TEXT = MappingProxyType({True: "true", False: "false"})


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(**flags: bool) -> str:
    lines = [
        'output = "out.docx"',
        'chapters = ["CHAPTER_1.md"]',
        _field("profile", Profile.DSTU.value),
        _field("work_type", WorkType.COURSE_PAPER.value),
    ]
    for key, enabled in flags.items():
        lines.append(f"{key} = {BOOL_TEXT[enabled]}")
    lines.append("")
    return "\n".join(lines)


def _build(work: WorkFactory, body: str, manifest: str) -> Path:
    completed, directory = work(body, manifest=manifest)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return directory / OUTPUT


def _heading_block(styles: str, style_id: str) -> str:
    marker = f'w:styleId="{style_id}"'
    start = styles.rfind("<w:style ", 0, styles.index(marker))
    return styles[start : styles.index("</w:style>", start)]


def _document_text(docx: Path) -> str:
    payload = zipfile.ZipFile(docx).read(DOCUMENT).decode(ENCODING)
    return "".join(W_T.findall(payload))


def test_long_subsection_keep_next(work: WorkFactory) -> None:
    """keepNext on the heading style keeps the title with the following lines."""
    filler = "Текст абзаца. " * FILLER_REPEATS
    body = (
        f"# Раздел\n\n{filler}\n\n"
        "## Очень длинный подзаголовок который занимает несколько строк "
        "у нижней границы листа\n\n"
        "Первая строка после подзаголовка.\n"
        "Вторая строка после подзаголовка.\n"
    )
    docx = _build(work, body, _manifest())
    styles = zipfile.ZipFile(docx).read(STYLES).decode(ENCODING)
    heading2 = _heading_block(styles, "Heading2")
    assert "keepNext" in heading2
    assert "suppressAutoHyphens" in heading2
    assert "Очень длинный подзаголовок" in _document_text(docx)


def test_section_number_without_dot(work: WorkFactory) -> None:
    body = (
        "# Введение {-}\n\nТекст [@bib:k].\n\n# Анализ предметной области\n\nРаздел.\n\n"
        "# Заключение {-}\n\nИтог.\n\n"
        "<!-- #bib:k Иванов И.И. Источник. — Москва, 2024. — 10 с. -->\n"
    )
    docx = _build(work, body, _manifest(number_sections=True, page_break_before_h1=False))
    text = _document_text(docx)
    assert "1 Анализ предметной области" in text
    assert re.search(r"1\.\s*Анализ", text) is None
