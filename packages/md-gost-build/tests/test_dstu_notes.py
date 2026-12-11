"""DSTU note styles, table notes, and letter-spaced intros."""

import re
import zipfile
from pathlib import Path
from types import MappingProxyType

import pytest
from conftest import WorkFactory, needs_pandoc
from test_helpers import W_T

from gost_builder.profile import Profile, WorkType
from gost_builder.reference.constants import NOTE_LABEL_SPACING_TWIPS

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
ENCODING = "utf-8"
DOCUMENT = "word/document.xml"
STYLES = "word/styles.xml"
BOOL_TEXT = MappingProxyType({True: "true", False: "false"})


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(*, profile: bool = True, **flags: bool) -> str:
    lines = ['output = "out.docx"', 'chapters = ["CHAPTER_1.md"]']
    if profile:
        lines.append(_field("profile", Profile.DSTU.value))
        lines.append(_field("work_type", WorkType.COURSE_PAPER.value))
    for key, enabled in flags.items():
        lines.append(f"{key} = {BOOL_TEXT[enabled]}")
    return "\n".join([*lines, ""])


def _build(work: WorkFactory, body: str, *, profile: bool = True) -> Path:
    completed, directory = work(
        body,
        manifest=_manifest(profile=profile, page_break_before_h1=False),
    )
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return directory / OUTPUT


def _xml(docx: Path, name: str) -> str:
    return zipfile.ZipFile(docx).read(name).decode(ENCODING)


def test_note_styles_and_intro(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nТекст.\n\n"
        '::: {custom-style="GOSTNote"}\nПримечание – одиночное.\n:::\n\n'
        '::: {custom-style="GOSTNotes"}\nПримечания\n\n1 Первое.\n\n2 Второе.\n:::\n'
    )
    docx = _build(work, body)
    styles = _xml(docx, STYLES)
    document = _xml(docx, DOCUMENT)
    assert f'w:val="{NOTE_LABEL_SPACING_TWIPS}"' in styles
    assert 'w:val="GOSTNoteLabel"' in document
    assert "1 Первое." in "".join(W_T.findall(document))


def test_table_note_order(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСм. [@tbl:demo].\n\n"
        "<!-- #tbl:demo Пример -->\n\n"
        "| Параметр | Значение |\n|----------|----------|\n| A | 1 |\n\n"
        '::: {custom-style="GOSTTableFootnote"}\n1 Пояснение к ячейке.\n:::\n\n'
        '::: {custom-style="GOSTTableNote"}\nПримечание – ко всей таблице.\n:::\n\n'
        "Итог.\n"
    )
    document = _xml(_build(work, body), DOCUMENT)
    table = next(
        block
        for block in re.findall(r"<w:tbl\b.*?</w:tbl>", document, re.DOTALL)
        if "Параметр" in block
    )
    assert table.index("1 Пояснение к ячейке.") < table.index("ко всей таблице")


def test_figure_note_style(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nОписание схемы.\n\n"
        '::: {custom-style="GOSTNote"}\nПримечание – к рисунку.\n:::\n'
    )
    document = _xml(_build(work, body), DOCUMENT)
    assert 'w:val="GOSTNote"' in document
    assert 'w:val="GOSTNoteLabel"' in document
