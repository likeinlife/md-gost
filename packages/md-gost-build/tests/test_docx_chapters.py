"""Exercise native chapters through the same manifest and builder as end users."""

import json
from pathlib import Path

import pytest
from conftest import needs_pandoc
from docx import Document
from lxml import etree
from test_helpers import ENCODING, build

from gost_builder.frame.archive import read_package
from gost_builder.frame.constants import PART_FIRST
from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import DOCUMENT
from gost_builder.ooxml import WORD_NAMESPACE

OUTPUT = "out.docx"
TITLE = "Титул.docx"
ACT = "Акт.docx"
END = "Задание.docx"


def _manifest(root: Path, names: list[str], extra: str = "") -> None:
    chapters = json.dumps(names, ensure_ascii=False)
    manifest = f'output = "{OUTPUT}"\nchapters = {chapters}\n{extra}'
    (root / "book.toml").write_text(manifest, encoding=ENCODING)


def _native(root: Path, name: str) -> None:
    document = Document()
    document.add_paragraph(Path(name).stem)
    document.save(str(root / name))


@needs_pandoc
def test_mixed_manifest(tmp_path: Path) -> None:
    for name in (TITLE, ACT, END):
        _native(tmp_path, name)
    _manifest(tmp_path, [TITLE, "a.md", ACT, ACT, "b.md", END], "number_sections=true\n[frame]\n")
    (tmp_path / "a.md").write_text("# Введение\n\nСм. формулу [@eq:sum].\n", encoding=ENCODING)
    (tmp_path / "b.md").write_text("# Итоги\n\n<!-- #eq:sum -->\n\n$$x=y$$\n", encoding=ENCODING)
    original = (tmp_path / ACT).read_bytes()
    completed = build(tmp_path)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert (tmp_path / ACT).read_bytes() == original
    _check_mixed(tmp_path / OUTPUT)


def _check_mixed(path: Path) -> None:
    package = read_package(path)
    root = etree.fromstring(package[DOCUMENT])
    texts = [node.text for node in root.iter(word_tag("t"))]
    expected = ["Титул", "Содержание", "1 Введение", "Акт", "Акт", "2 Итоги", "Задание"]
    assert list(filter(expected.__contains__, texts)) == expected
    assert "См. формулу (1)." in "".join(filter(None, texts))
    assert b"MDGostInsert" not in package[DOCUMENT]
    _check_stamp_fields(package)


def _check_stamp_fields(package: dict[str, bytes]) -> None:
    namespaces = {"w": WORD_NAMESPACE}
    styles = etree.fromstring(package["word/styles.xml"])
    fields = etree.fromstring(package[PART_FIRST]).findall(".//w:fldSimple", namespaces)
    assert {field.get(word_tag("instr")) for field in fields} == {"PAGE", "NUMPAGES"}
    for field in fields:
        paragraph = next(field.iterancestors(word_tag("p")))
        style = paragraph.find("w:pPr/w:pStyle", namespaces)
        assert style is not None
        style_id = style.get(word_tag("val"))
        size = styles.find(f"w:style[@w:styleId='{style_id}']/w:rPr/w:sz", namespaces)
        assert size is not None
        assert size.get(word_tag("val")) == "18"  # 9 pt even after field recalculation


def test_docx_only(tmp_path: Path) -> None:
    _native(tmp_path, TITLE)
    _manifest(tmp_path, [TITLE, TITLE], "[frame]\n")
    completed = build(tmp_path, lint=True)
    assert completed.returncode == 0, completed.stderr
    assert "Running pandoc" not in completed.stdout
    package = read_package(tmp_path / OUTPUT)
    assert PART_FIRST not in package
    root = etree.fromstring(package[DOCUMENT])
    texts = [node.text for node in root.iter(word_tag("t"))]
    assert texts == ["Титул", "Титул"]


@pytest.mark.parametrize("bad", [ACT, OUTPUT])
def test_invalid_source_preserves_output(tmp_path: Path, bad: str) -> None:
    original = b"last successful build"
    (tmp_path / ACT).write_bytes(b"corrupt")
    (tmp_path / OUTPUT).write_bytes(original)
    _manifest(tmp_path, [bad])
    completed = build(tmp_path)
    assert completed.returncode
    assert bad in completed.stderr
    assert (tmp_path / OUTPUT).read_bytes() == original
