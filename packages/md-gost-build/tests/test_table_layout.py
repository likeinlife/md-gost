"""Table fills the text margins; caption sits left and flush above it."""

import zipfile
from pathlib import Path

import pytest
from conftest import WorkFactory, needs_pandoc
from lxml.etree import _Element as Element
from lxml.etree import fromstring

from gost_builder.postprocess.tables.properties import TEXT_WIDTH_TWIPS
from gost_builder.reference.constants import NOTE_LABEL_SPACING_TWIPS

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

Данные в таблице [@tbl:latency].

<!-- #tbl:latency Сравнение задержки -->

| Вариант | Задержка, мс | Память, МиБ |
|---------|-------------:|------------:|
| Без кэша | 42 | 64 |
| В памяти | 18 | 96 |

Итог.
"""


def test_table_spans_text_margins_and_caption_is_flush(work: WorkFactory) -> None:
    completed, directory = work(BODY, manifest=MANIFEST)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    docx = directory / OUTPUT
    caption, table = _caption_and_table(docx)
    _assert_caption(caption, docx)
    _assert_table(table)


def _caption_and_table(docx: Path) -> tuple[Element, Element]:
    body = fromstring(zipfile.ZipFile(docx).read("word/document.xml")).find(f"{WORD}body")
    assert body is not None
    caption: Element | None = None
    for child in body:
        style = child.find(f"{WORD}pPr/{WORD}pStyle")
        if style is not None and style.get(f"{WORD}val") == "GOSTTableCaption":
            caption = child
            continue
        if caption is not None and child.tag == f"{WORD}tbl":
            return caption, child
    message = "GOSTTableCaption not followed by a table"
    raise AssertionError(message)


def _assert_caption(caption: Element, docx: Path) -> None:
    props = caption.find(f"{WORD}pPr")
    assert props is not None
    assert props.find(f"{WORD}keepNext") is not None
    jc = props.find(f"{WORD}jc")
    assert jc is not None
    assert jc.get(f"{WORD}val") == "left"
    indent = props.find(f"{WORD}ind")
    if indent is not None:
        assert indent.get(f"{WORD}firstLine") in (None, "", "0")
        assert indent.get(f"{WORD}left") in (None, "", "0")
    spacing = props.find(f"{WORD}spacing")
    if spacing is not None:
        assert spacing.get(f"{WORD}after") in (None, "0")
    assert caption.find(f"{WORD}r/{WORD}br") is None
    styles = zipfile.ZipFile(docx).read("word/styles.xml").decode("utf-8")
    assert f'w:val="{NOTE_LABEL_SPACING_TWIPS}"' in styles
    assert "GOSTTableLabel" in styles


def _assert_table(table: Element) -> None:
    props = table.find(f"{WORD}tblPr")
    assert props is not None
    width = props.find(f"{WORD}tblW")
    assert width is not None
    assert width.get(f"{WORD}type") == "pct"
    assert width.get(f"{WORD}w") == "5000"
    jc = props.find(f"{WORD}jc")
    assert jc is not None
    assert jc.get(f"{WORD}val") == "left"
    indent = props.find(f"{WORD}tblInd")
    assert indent is not None
    assert indent.get(f"{WORD}w") == "0"
    layout = props.find(f"{WORD}tblLayout")
    assert layout is not None
    assert layout.get(f"{WORD}type") == "fixed"
    grid = table.find(f"{WORD}tblGrid")
    assert grid is not None
    widths = [int(col.get(f"{WORD}w") or "0") for col in grid.findall(f"{WORD}gridCol")]
    assert sum(widths) == TEXT_WIDTH_TWIPS
