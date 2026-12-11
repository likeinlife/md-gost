"""List marker indent: 1.25 cm marker, half-tab gap to text."""

import zipfile
from pathlib import Path

import pytest
from conftest import WorkFactory, needs_pandoc
from lxml.etree import fromstring

from gost_builder.postprocess.numbering import INDENT_TWIPS, MARKER_GAP_TWIPS

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MANIFEST = """\
output = "out.docx"
chapters = ["CHAPTER_1.md"]
profile = "dstu-2026"
work_type = "course-paper"
page_break_before_h1 = false
"""

BODY = """\
# Раздел

Состав:

- первый пункт;
- второй пункт.

Шаги:

1) один;
2) два.

Буквы:

a) альфа;
b) бета.
"""


def _levels(docx: Path) -> list[dict[str, str]]:
    root = fromstring(zipfile.ZipFile(docx).read("word/numbering.xml"))
    found: list[dict[str, str]] = []
    for level in root.iter(f"{WORD}lvl"):
        indent = level.find(f"{WORD}pPr/{WORD}ind")
        assert indent is not None
        found.append(
            {
                "left": indent.get(f"{WORD}left") or "",
                "hanging": indent.get(f"{WORD}hanging") or "",
                "firstLine": indent.get(f"{WORD}firstLine") or "",
            },
        )
    return found


def test_marker_gap_is_half_tab(work: WorkFactory) -> None:
    completed, directory = work(BODY, manifest=MANIFEST)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    text_left = str(INDENT_TWIPS + MARKER_GAP_TWIPS)
    gap = str(MARKER_GAP_TWIPS)
    for level in _levels(directory / OUTPUT):
        assert level["firstLine"] == ""
        assert level["hanging"] == gap
        assert level["left"] == text_left
