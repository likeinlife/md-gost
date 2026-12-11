"""Shared builders for DSTU table and figure tests."""

import zipfile
from pathlib import Path
from types import MappingProxyType
from xml.etree import ElementTree as ET

from grid_span_helpers import VALUE_ATTR, W_NS
from test_helpers import W_T

from gost_builder.profile import Profile, WorkType

OUTPUT = "out.docx"
ENCODING = "utf-8"
DOCUMENT = "word/document.xml"
STYLES = "word/styles.xml"
BOOL_TEXT = MappingProxyType({True: "true", False: "false"})
GRID = """+--------------+------------------+---------------------+
| Этап         | Показатель       | Значение            |
|              |                  +----------+----------+
|              |                  | План     | Факт     |
+==============+==================+==========+==========+
| Анализ       | Интервью         | 10       | 12       |
|              +------------------+----------+----------+
|              | Требования       | 20       | 18       |
+--------------+------------------+----------+----------+
"""


def field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def manifest(*, profile: bool = True, **flags: bool) -> str:
    lines = ['output = "out.docx"', 'chapters = ["CHAPTER_1.md"]']
    if profile:
        lines.append(field("profile", Profile.DSTU.value))
        lines.append(field("work_type", WorkType.COURSE_PAPER.value))
    for key, enabled in flags.items():
        lines.append(f"{key} = {BOOL_TEXT[enabled]}")
    return "\n".join([*lines, ""])


def xml_part(docx: Path, name: str) -> str:
    return zipfile.ZipFile(docx).read(name).decode(ENCODING)


def document_root(docx: Path) -> ET.Element:
    return ET.fromstring(xml_part(docx, DOCUMENT))


def document_text(docx: Path) -> str:
    return "".join(W_T.findall(xml_part(docx, DOCUMENT)))


def assert_row_heights(rows: list[ET.Element], expected: str) -> None:
    hrule = f"{{{W_NS['w']}}}hRule"
    for row in rows:
        height = row.find("w:trPr/w:trHeight", W_NS)
        assert height is not None
        assert height.get(VALUE_ATTR) == expected
        assert height.get(hrule) == "atLeast"


def assert_header_double_border(header: ET.Element) -> None:
    bottoms = [
        border.get(VALUE_ATTR)
        for border in header.findall("w:tc/w:tcPr/w:tcBorders/w:bottom", W_NS)
    ]
    assert bottoms
    assert all(border == "double" for border in bottoms)
