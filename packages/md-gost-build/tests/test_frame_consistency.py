"""Frame anchors stay identical across form 2 / 2a headers in a built DOCX."""

import zipfile

import pytest
from conftest import WorkFactory, needs_pandoc
from lxml.etree import _Element as Element
from lxml.etree import fromstring

from gost_builder.frame import geometry, placement
from gost_builder.reference.constants import DSTU_HEADING_SPACE_PT

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
MANIFEST = """\
output = "out.docx"
chapters = ["CHAPTER_1.md"]
profile = "dstu-2026"
work_type = "course-project"
number_sections = true
toc = true

[frame]
author = "Студент С.С."
checker = "Преподаватель П.П."
title = "Проверка рамки"
org = "ДГТУ"
designation = "КП.090301.001"
sheets = "8"
page_start = 1
"""

BODY = """\
# Введение {-}

Текст введения.

# Состав конвейера

Абзац раздела.
"""


def _anchors(payload: bytes) -> list[tuple[str, str, str, str]]:
    tree = fromstring(payload)
    found: list[tuple[str, str, str, str]] = []
    for anchor in tree.iter(f"{{{placement.DRAWING}}}anchor"):
        horizontal = anchor.find(f"{{{placement.DRAWING}}}positionH")
        vertical = anchor.find(f"{{{placement.DRAWING}}}positionV")
        extent = anchor.find(f"{{{placement.DRAWING}}}extent")
        assert horizontal is not None
        assert vertical is not None
        assert extent is not None
        found.append(
            (
                horizontal.findtext(f"{{{placement.DRAWING}}}posOffset") or "",
                vertical.findtext(f"{{{placement.DRAWING}}}posOffset") or "",
                extent.get("cx") or "",
                extent.get("cy") or "",
            ),
        )
    return found


def _outer_extents(payload: bytes) -> list[tuple[str, str]]:
    tree = fromstring(payload)
    found: list[tuple[str, str]] = []
    for properties in tree.iter(f"{{{placement.WORD_GROUP}}}grpSpPr"):
        transform = properties.find(f"{{{placement.DRAWING_MAIN}}}xfrm")
        if transform is None:
            continue
        extent = transform.find(f"{{{placement.DRAWING_MAIN}}}ext")
        child = transform.find(f"{{{placement.DRAWING_MAIN}}}chExt")
        if extent is None or child is None:
            continue
        if int(extent.get("cx", "0")) < geometry.FRAME_WIDTH_EMU // 2:
            continue
        found.append((extent.get("cx") or "", extent.get("cy") or ""))
    return found


def test_frame_headers_share_page_anchors(work: WorkFactory) -> None:
    completed, directory = work(BODY, manifest=MANIFEST)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    docx = directory / OUTPUT
    with zipfile.ZipFile(docx) as archive:
        first = archive.read("word/header_frame1.xml")
        default = archive.read("word/header_frame2.xml")
    expected = (
        str(geometry.FRAME_LEFT_EMU),
        str(geometry.FRAME_TOP_EMU),
        str(geometry.FRAME_WIDTH_EMU),
        str(geometry.FRAME_HEIGHT_EMU),
    )
    assert _anchors(first) == [expected]
    assert _anchors(default) == [expected]
    assert _outer_extents(first) == [(expected[2], expected[3])]
    assert _outer_extents(default) == [(expected[2], expected[3])]


def test_new_page_heading_has_no_space_before(work: WorkFactory) -> None:
    completed, directory = work(BODY, manifest=MANIFEST)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    tree = fromstring(zipfile.ZipFile(directory / OUTPUT).read("word/document.xml"))
    two_line_gap = str(int(DSTU_HEADING_SPACE_PT * geometry.TWIPS_PER_PT))
    headings = {
        "".join(node.text or "" for node in paragraph.iter(f"{WORD}t")): paragraph
        for paragraph in tree.iter(f"{WORD}p")
        if _is_heading_one(paragraph)
    }
    for title in ("Введение", "1 Состав конвейера"):
        paragraph = headings[title]
        properties = paragraph.find(f"{WORD}pPr")
        assert properties is not None
        assert properties.find(f"{WORD}pageBreakBefore") is not None
        spacing = properties.find(f"{WORD}spacing")
        assert spacing is not None
        assert spacing.get(f"{WORD}before") == "0"
        assert spacing.get(f"{WORD}before") != two_line_gap


def _is_heading_one(paragraph: Element) -> bool:
    properties = paragraph.find(f"{WORD}pPr")
    if properties is None:
        return False
    style = properties.find(f"{WORD}pStyle")
    return style is not None and style.get(f"{WORD}val") == "Heading1"
