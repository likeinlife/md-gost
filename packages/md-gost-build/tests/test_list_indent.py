"""List marker indent: 1.25 cm marker, half-tab gap to text."""

import zipfile

import pytest
from conftest import WorkFactory, needs_pandoc
from lxml.etree import _Element as Element
from lxml.etree import fromstring
from test_helpers import MANIFEST as DEFAULT_MANIFEST

from gost_builder.postprocess.numbering import INDENT_TWIPS, MARKER_GAP_TWIPS

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
ITEM_COUNT = 6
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

- исходные данные, которые поступают из нескольких источников и проходят проверку перед
  сохранением в общей базе данных;
- второй пункт.

Шаги:

1) проверить, что все обязательные поля заполнены и значения соответствуют формату,
   заданному в описании входных данных;
2) два.

Буквы:

a) сравнить время обработки запроса до и после изменения алгоритма на одном и том же
   наборе исходных данных;
b) бета.
"""


def _assert_list_indent(properties: Element) -> None:
    indent = properties.find(f"{WORD}ind")
    assert indent is not None
    assert indent.get(f"{WORD}left") == "0"
    assert indent.get(f"{WORD}firstLine") == str(INDENT_TWIPS)
    assert indent.get(f"{WORD}hanging") is None
    tab = properties.find(f"{WORD}tabs/{WORD}tab")
    assert tab is not None
    assert tab.get(f"{WORD}val") == "num"
    assert tab.get(f"{WORD}pos") == str(INDENT_TWIPS + MARKER_GAP_TWIPS)


@pytest.mark.parametrize("manifest", [MANIFEST, DEFAULT_MANIFEST], ids=["dstu", "default"])
def test_only_first_line_is_indented(work: WorkFactory, manifest: str) -> None:
    completed, directory = work(BODY, manifest=manifest)
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    with zipfile.ZipFile(directory / OUTPUT) as archive:
        numbering = fromstring(archive.read("word/numbering.xml"))
        document = fromstring(archive.read("word/document.xml"))
    levels = numbering.findall(f".//{WORD}lvl/{WORD}pPr")
    assert levels
    for level in levels:
        _assert_list_indent(level)
    paragraphs = document.findall(f".//{WORD}pPr[{WORD}numPr]")
    assert len(paragraphs) == ITEM_COUNT
    for paragraph in paragraphs:
        _assert_list_indent(paragraph)
