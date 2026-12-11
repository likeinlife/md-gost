"""DSTU document hyphenation and suppress flags on non-body styles."""

import zipfile
from pathlib import Path

import pytest
from conftest import WorkFactory, needs_pandoc

from gost_builder.profile import Profile, WorkType

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
SETTINGS = "word/settings.xml"
STYLES = "word/styles.xml"
ENCODING = "utf-8"


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(*, profile: bool) -> str:
    lines = ['output = "out.docx"', 'chapters = ["CHAPTER_1.md"]']
    if profile:
        lines.extend(
            [
                _field("profile", Profile.DSTU.value),
                _field("work_type", WorkType.COURSE_PAPER.value),
            ],
        )
    lines.append("page_break_before_h1 = false")
    lines.append("")
    return "\n".join(lines)


def _build(work: WorkFactory, *, profile: bool) -> Path:
    body = (
        "# Введение {-}\n\nТекст введения.\n\n"
        "# Анализ\n\nАбзац раздела.\n\n"
        "## Подраздел\n\nТекст.\n\n"
        "См. таблицу [@tbl:demo] и листинг [@lst:demo].\n\n"
        "<!-- #tbl:demo Данные -->\n\n"
        "| А | Б |\n|---|---|\n| 1 | 2 |\n\n"
        '```{.python #lst:demo caption="Обработчик"}\n'
        "def handle():\n"
        "    return 0\n"
        "```\n\n"
        "# Заключение {-}\n\nИтог.\n"
    )
    completed, directory = work(body, manifest=_manifest(profile=profile))
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return directory / OUTPUT


def _style_block(styles: str, style_id: str) -> str:
    marker = f'w:styleId="{style_id}"'
    start = styles.rfind("<w:style ", 0, styles.index(marker))
    return styles[start : styles.index("</w:style>", start)]


def test_dstu_enables_body_hyphenation(work: WorkFactory) -> None:
    docx = _build(work, profile=True)
    with zipfile.ZipFile(docx) as package:
        settings = package.read(SETTINGS).decode(ENCODING)
        styles = package.read(STYLES).decode(ENCODING)
    assert "autoHyphenation" in settings
    assert "suppressAutoHyphens" not in _style_block(styles, "Normal")
    for style_id in (
        "Heading1",
        "Heading2",
        "GOSTImageCaption",
        "GOSTTableCaption",
        "GOSTListingCaption",
        "toc1",
    ):
        assert "suppressAutoHyphens" in _style_block(styles, style_id)


def test_no_profile_skips_document_hyphenation(work: WorkFactory) -> None:
    docx = _build(work, profile=False)
    settings = zipfile.ZipFile(docx).read(SETTINGS).decode(ENCODING)
    assert "autoHyphenation" not in settings
