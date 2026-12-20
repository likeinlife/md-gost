"""DSTU footnote size, separator, and per-page restart."""

import re
import zipfile
from types import MappingProxyType

import pytest
from conftest import WorkFactory
from test_helpers import W_T

from gost_builder.profile import Profile, WorkType
from gost_builder.reference.constants import NOTE_FONT_SIZE

pytestmark = pytest.mark.build

OUTPUT = "out.docx"
ENCODING = "utf-8"
DOCUMENT = "word/document.xml"
STYLES = "word/styles.xml"
FOOTNOTES = "word/footnotes.xml"
SIZE = str(NOTE_FONT_SIZE * 2)
BOOL_TEXT = MappingProxyType({True: "true", False: "false"})


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(*, profile: bool, page_break: bool) -> str:
    lines = ['output = "out.docx"', 'chapters = ["CHAPTER_1.md"]']
    if profile:
        lines.append(_field("profile", Profile.DSTU.value))
        lines.append(_field("work_type", WorkType.COURSE_PAPER.value))
    lines.append(f"page_break_before_h1 = {BOOL_TEXT[page_break]}")
    return "\n".join([*lines, ""])


def _build(work: WorkFactory, body: str, *, profile: bool, page_break: bool) -> dict[str, str]:
    completed, directory = work(body, manifest=_manifest(profile=profile, page_break=page_break))
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    archive = zipfile.ZipFile(directory / OUTPUT)
    return {
        name: archive.read(name).decode(ENCODING)
        for name in archive.namelist()
        if name.endswith(".xml")
    }


def _style(styles: str, style_id: str) -> str:
    marker = f'w:styleId="{style_id}"'
    start = styles.rfind("<w:style ", 0, styles.index(marker))
    return styles[start : styles.index("</w:style>", start)]


def test_footnote_dstu_look(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nПервая сноска.[^a]\n\n[^a]: Текст первой сноски.\n\n"
        "# Второй раздел\n\nВторая сноска.[^b]\n\n[^b]: Текст второй сноски.\n"
    )
    parts = _build(work, body, profile=True, page_break=True)
    assert f'w:val="{SIZE}"' in _style(parts[STYLES], "FootnoteText")
    assert 'w:val="superscript"' in _style(parts[STYLES], "FootnoteReference")
    assert 'w:val="eachPage"' in parts[DOCUMENT]
    assert "separator" in parts[FOOTNOTES]
    notes = "".join(W_T.findall(parts[FOOTNOTES]))
    assert "Текст первой сноски." in notes


def test_no_profile_keeps_notes_out(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСноска.[^a]\n\n[^a]: Текст.\n\n"
        "<!-- #tbl:demo Пример -->\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n"
        '::: {custom-style="GOSTTableNote"}\nПримечание – снаружи.\n:::\n'
    )
    parts = _build(work, body, profile=False, page_break=False)
    assert 'w:val="eachPage"' not in parts[DOCUMENT]
    assert 'w:val="eachSect"' in parts[DOCUMENT]
    tables = re.findall(r"<w:tbl\b.*?</w:tbl>", parts[DOCUMENT], re.DOTALL)
    assert "снаружи" not in next(table for table in tables if "A" in table)
