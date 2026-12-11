"""DSTU heading styles and first-line indent in OOXML."""

import zipfile
from pathlib import Path
from types import MappingProxyType

import pytest
from conftest import WorkFactory, needs_pandoc

from gost_builder.profile import Profile, WorkType
from gost_builder.reference.constants import (
    BODY_FONT_SIZE,
    DSTU_HEADING_LINE_SPACING,
    DSTU_SECTION_AFTER_PT,
    DSTU_SECTION_BEFORE_PT,
    DSTU_SINGLE_LINE_PT,
    DSTU_SUBSECTION_SPACE_PT,
)

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
STYLES = "word/styles.xml"
ENCODING = "utf-8"
LINE_UNIT = 240
SPACE_UNIT = 20
FIRST_LINE_TWIPS = "709"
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


def _style_xml(styles: str, style_id: str) -> str:
    marker = f'w:styleId="{style_id}"'
    start = styles.rfind("<w:style ", 0, styles.index(marker))
    return styles[start : styles.index("</w:style>", start)]


def _build(work: WorkFactory, body: str, manifest: str) -> Path:
    completed, directory = work(body, manifest=manifest)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return directory / OUTPUT


def _heading_props_ok(block: str, line_attr: str) -> None:
    assert "keepNext" in block
    assert "suppressAutoHyphens" in block
    assert line_attr in block or f'w:val="{DSTU_HEADING_LINE_SPACING}"' in block


def _check_heading_styles(styles: str) -> None:
    line_attr = f'w:line="{int(DSTU_HEADING_LINE_SPACING * LINE_UNIT)}"'
    h1 = _style_xml(styles, "Heading1")
    h2 = _style_xml(styles, "Heading2")
    _heading_props_ok(h1, line_attr)
    _heading_props_ok(h2, line_attr)
    assert f'w:before="{int(DSTU_SECTION_BEFORE_PT * SPACE_UNIT)}"' in h1
    assert f'w:after="{int(DSTU_SECTION_AFTER_PT * SPACE_UNIT)}"' in h1
    assert f'w:before="{int(DSTU_SUBSECTION_SPACE_PT * SPACE_UNIT)}"' in h2
    assert f'w:after="{int(DSTU_SUBSECTION_SPACE_PT * SPACE_UNIT)}"' in h2
    needle = f'w:firstLine="{FIRST_LINE_TWIPS}"'
    assert needle in _style_xml(styles, "Normal")
    assert needle in h2


def test_heading_styles_and_indent(work: WorkFactory) -> None:
    body = (
        "# Введение {-}\n\nТекст введения.\n\n# 1 Анализ\n\nАбзац раздела.\n\n"
        "## 1.1 Подраздел\n\nТекст подраздела.\n\n# Заключение {-}\n\nИтог.\n"
    )
    docx = _build(work, body, _manifest(number_sections=False, page_break_before_h1=False))
    styles = zipfile.ZipFile(docx).read(STYLES).decode(ENCODING)
    _check_heading_styles(styles)
    assert DSTU_SINGLE_LINE_PT == BODY_FONT_SIZE
    assert DSTU_SECTION_AFTER_PT == BODY_FONT_SIZE * 2
    assert DSTU_SUBSECTION_SPACE_PT == BODY_FONT_SIZE
