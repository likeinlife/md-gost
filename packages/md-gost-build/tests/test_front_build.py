"""VKR front sheets, the table of contents, and hidden page numbers."""

from pathlib import Path

import pytest
from conftest import needs_pandoc
from front_samples import make_sheet
from lxml.etree import fromstring
from test_helpers import ENCODING, build

from gost_builder.frame.archive import read_package
from gost_builder.frame.constants import PART_FIRST
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import DOCUMENT

OUTPUT = "out.docx"
TITLE = "title.docx"
TASK = "task.docx"
NOTE_MD = "annotation.md"
NOTE_DOC = "annotation.docx"
INTRO = "intro.md"
BODY = "# Введение\n\nТекст введения.\n\n## Раздел\n\n### Пункт\n\nТекст.\n"
FRONT_SHEETS = (TITLE, TASK, NOTE_MD)
DEPARTMENT = "Кафедра".encode()
EXPECTED = (
    "Титул",
    "Задание",
    "Вторая страница задания",
    "Аннотация",
    "Содержание",
    "Введение",
)


def _prepare(directory: Path, annotation: str) -> None:
    make_sheet(directory, TITLE, ("Титул",), numbered=True)
    make_sheet(directory, TASK, ("Задание", "Вторая страница задания"))
    if annotation == NOTE_MD:
        (directory / NOTE_MD).write_text("# Аннотация\n\nКратко.\n", encoding=ENCODING)
    else:
        make_sheet(directory, NOTE_DOC, ("Аннотация",))
    (directory / INTRO).write_text(BODY, encoding=ENCODING)
    chapters = (TITLE, TASK, annotation, INTRO)
    labels = (f'"{chapter}"' for chapter in chapters)
    names = ", ".join(labels)
    text = (
        f'output = "{OUTPUT}"\n'
        f"chapters = [{names}]\n"
        'profile = "dstu-2026"\n'
        'work_type = "vkr-bachelor"\n'
        "[frame]\n"
        "[front]\n"
        f'title = "{TITLE}"\n'
        f'assignment = "{TASK}"\n'
        f'annotation = "{annotation}"\n'
    )
    (directory / "book.toml").write_text(text, encoding=ENCODING)


@needs_pandoc
@pytest.mark.parametrize("annotation", [NOTE_MD, NOTE_DOC])
def test_toc_after_annotation(tmp_path: Path, annotation: str) -> None:
    _prepare(tmp_path, annotation)
    completed = build(tmp_path)
    assert completed.returncode == 0, f"{completed.stdout}{completed.stderr}"
    package = read_package(tmp_path / OUTPUT)
    document = fromstring(package[DOCUMENT])
    nodes = document.iter(word_tag("t"))
    texts = [node.text for node in nodes]
    texts = [text for text in texts if text in EXPECTED]
    assert texts == list(EXPECTED)
    if annotation == NOTE_MD:
        _centered_annotation(package)
    _marks(package)
    _headers(package)
    _styles(package)


def _centered_annotation(package: dict[str, bytes]) -> None:
    document = fromstring(package[DOCUMENT])
    title = next(node for node in document.iter(word_tag("t")) if node.text == "Аннотация")
    paragraph = next(title.iterancestors(word_tag("p")))
    properties = paragraph.find(word_tag("pPr"))
    assert properties is not None
    alignment = properties.find(word_tag("jc"))
    assert alignment is not None
    assert alignment.get(word_tag("val")) == "center"
    indent = properties.find(word_tag("ind"))
    assert indent is not None
    assert indent.get(word_tag("firstLine")) == "0"


def _marks(package: dict[str, bytes]) -> None:
    starts: list[str | None] = []
    titled: list[bool] = []
    for section in fromstring(package[DOCUMENT]).iter(word_tag("sectPr")):
        numbering = section.find(word_tag("pgNumType"))
        if numbering is None:
            starts.append(None)
        else:
            starts.append(numbering.get(word_tag("start")))
        titled.append(section.find(word_tag("titlePg")) is not None)
    assert starts[0] == "1"
    assert all(start is None for start in starts[1:])
    assert titled.count(True) == 1
    assert titled.index(True) == len(FRONT_SHEETS)


def _headers(package: dict[str, bytes]) -> None:
    stamp = fromstring(package[PART_FIRST])
    for field in stamp.iter(word_tag("fldSimple")):
        instr = field.get(word_tag("instr")) or ""
        if "PAGE" in instr.split():
            break
    else:
        assert not stamp
    for pair in package.items():
        selected = pair[0].startswith("word/header") and pair[0] != PART_FIRST
        if selected and DEPARTMENT in pair[1]:
            assert b"PAGE" not in pair[1]


def _styles(package: dict[str, bytes]) -> None:
    document = package[DOCUMENT].decode(ENCODING)
    styles = package["word/styles.xml"].decode(ENCODING)
    assert r'TOC \o "1-3"' in document
    lefts = (
        _indent(_style_xml(styles, "toc 1"), "left"),
        _indent(_style_xml(styles, "toc 2"), "left"),
        _indent(_style_xml(styles, "toc 3"), "left"),
    )
    assert lefts[0] < lefts[1] < lefts[2]
    style = _style_xml(styles, "toc 1")
    assert _indent(style, "hanging") > 0
    assert 'w:val="right"' in style
    assert 'w:leader="dot"' in style


def _indent(style: str, key: str) -> int:
    marker = f'w:{key}="'
    start = style.index(marker) + len(marker)
    return int(style[start : style.index('"', start)])


def _style_xml(styles: str, name: str) -> str:
    marker = f'<w:name w:val="{name}"'
    name_at = styles.index(marker)
    start = styles.rfind("<w:style ", 0, name_at)
    block = styles[start : styles.index("</w:style>", start)]
    if name == "toc 1":
        assert "suppressAutoHyphens" in block
    return block
