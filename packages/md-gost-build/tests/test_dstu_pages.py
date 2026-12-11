"""DSTU structural heading look, page breaks, and list markers."""

import zipfile
from pathlib import Path
from types import MappingProxyType

import pytest
from conftest import WorkFactory, needs_pandoc
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from test_helpers import ENCODING

from gost_builder.profile import Profile, WorkType

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
NUMBERING = "word/numbering.xml"
BOOL_TEXT = MappingProxyType({True: "true", False: "false"})


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(work_type: WorkType = WorkType.COURSE_PAPER, **flags: bool) -> str:
    lines = [
        'output = "out.docx"',
        'chapters = ["CHAPTER_1.md"]',
        _field("profile", Profile.DSTU.value),
        _field("work_type", work_type.value),
    ]
    for key, enabled in flags.items():
        lines.append(f"{key} = {BOOL_TEXT[enabled]}")
    lines.append("")
    return "\n".join(lines)


def _build(work: WorkFactory, body: str, manifest: str) -> Path:
    completed, directory = work(body, manifest=manifest)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return directory / OUTPUT


def test_structural_headings_centered(work: WorkFactory) -> None:
    body = (
        "# Введение {-}\n\nТекст введения.\n\n# Анализ\n\nТекст раздела.\n\n"
        "# Заключение {-}\n\nИтог.\n"
    )
    docx = _build(
        work,
        body,
        _manifest(WorkType.COURSE_PROJECT, page_break_before_h1=False, number_sections=True),
    )
    expected = {"Введение", "Заключение"}
    structural = [
        paragraph for paragraph in Document(str(docx)).paragraphs if paragraph.text in expected
    ]
    assert len(structural) == len(expected)
    for paragraph in structural:
        assert paragraph.alignment == WD_ALIGN_PARAGRAPH.CENTER
        assert paragraph.paragraph_format.first_line_indent in {None, 0}
        assert paragraph.paragraph_format.page_break_before is True
        assert paragraph.paragraph_format.keep_with_next is True


@pytest.mark.parametrize(
    ("work_type", "breaks"),
    [(WorkType.COURSE_PAPER, True), (WorkType.OTHER, False)],
)
def test_numbered_section_page_break(
    work: WorkFactory,
    work_type: WorkType,
    *,
    breaks: bool,
) -> None:
    body = "# Введение {-}\n\nТекст.\n\n# Анализ\n\nРаздел.\n\n# Заключение {-}\n\nИтог.\n"
    docx = _build(
        work,
        body,
        _manifest(work_type, page_break_before_h1=False, number_sections=True),
    )
    analysis = next(
        paragraph for paragraph in Document(str(docx)).paragraphs if "Анализ" in paragraph.text
    )
    assert bool(analysis.paragraph_format.page_break_before) is breaks


def test_number_letter_markers(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСостав включает:\n\n1) первый;\n2) второй.\n\n"
        "Варианты:\n\na) один;\nb) два.\n\nЗакрывающий абзац.\n"
    )
    archive = zipfile.ZipFile(_build(work, body, _manifest()))
    assert NUMBERING in archive.namelist()
    assert "%1)" in archive.read(NUMBERING).decode(ENCODING)
