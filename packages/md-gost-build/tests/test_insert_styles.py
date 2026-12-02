"""Check that global Word styles and numbering from two documents stay independent."""

import pytest
from docx import Document
from docx.styles.style import ParagraphStyle
from insert_style_helpers import Package, attr, get_style, imported_list, package
from lxml import etree

from gost_builder.frame.sections import word_tag
from gost_builder.inserts.format_parts import WORD_VAL, xml_part
from gost_builder.inserts.styles import import_formatting

HOST_AND_COPIES = 3
PRIVATE_NORMAL = "Import1_Normal"


@pytest.fixture
def source() -> Package:
    doc = Document()
    normal = doc.styles["Normal"]
    assert isinstance(normal, ParagraphStyle)
    normal.font.name = "Georgia"
    doc.add_paragraph("Титульный лист")
    doc.add_heading("Название")
    doc.add_table(1, 1)
    return package(doc)


def test_implicit_styles_and_themed_defaults(source: Package) -> None:
    host = package(Document())
    formatting = import_formatting(host, source, 1)
    root = etree.fromstring(source["word/document.xml"])
    formatting.apply(root)
    styles = [node.attrib[WORD_VAL] for node in root.iter(word_tag("pStyle"))]
    assert styles == [PRIVATE_NORMAL, "Import1_Heading1", formatting.cell_styles[PRIVATE_NORMAL]]
    assert next(root.iter(word_tag("tblStyle"))).get(WORD_VAL) == "Import1_TableNormal"
    assert get_style(host, "Normal").get(word_tag("default")) == "1"


def test_imported_typeface_and_outline(source: Package) -> None:
    host = package(Document())
    import_formatting(host, source, 1)
    font = word_tag("ascii")
    assert attr(get_style(host, PRIVATE_NORMAL), "rFonts", font) == "Georgia"
    assert attr(get_style(host, "Import1_DocumentDefaults"), "rFonts", font) == "Cambria"
    assert attr(get_style(host, "Import1_Heading1"), "outlineLvl") == "9"


def test_list_ids_belong_to_each_occurrence(source: Package) -> None:
    host = package(Document())
    ids = {"1", imported_list(host, source, 1), imported_list(host, source, 2)}
    assert len(ids) == HOST_AND_COPIES
    definitions = xml_part(host, "numbering")
    assert definitions is not None
    lists = {
        node.attrib[word_tag("numId")]: node[0].attrib[WORD_VAL]
        for node in definitions.iter(word_tag("num"))
    }
    assert len({lists[identifier] for identifier in ids}) == HOST_AND_COPIES


def test_field_operands_follow_their_own_chapter(source: Package) -> None:
    host = package(Document())
    first = import_formatting(host, source, 1).field_instruction
    second = import_formatting(host, source, 2).field_instruction
    assert first(r' STYLEREF "Heading 1" \l') == r' STYLEREF "Import1_heading 1" \l'
    assert first(" STYLEREF 1 ") == ' STYLEREF "Import1_heading 1" '
    assert first(r" SEQ Рисунок \* ARABIC") == r" SEQ Import1_Seq1 \* ARABIC"
    assert first("SEQ рисунок") == "SEQ Import1_Seq1"
    assert second("SEQ рисунок") == "SEQ Import2_Seq1"


def test_table_spacing_precedes_source_defaults(source: Package) -> None:
    host = package(Document())
    import_formatting(host, source, 1)
    table = get_style(host, "Import1_TableGrid")
    assert attr(table, "spacing", word_tag("after")) == "0"
    assert attr(table, "sz") == "22"
    assert attr(table, "rFonts", word_tag("ascii")) == "Cambria"
