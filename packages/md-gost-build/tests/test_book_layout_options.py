from xml.etree import ElementTree as ET

import pytest
from conftest import BuiltFactory, WorkFactory, needs_pandoc
from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from grid_span_helpers import W_NS
from test_helpers import MANIFEST

pytestmark = [needs_pandoc, pytest.mark.build]
DOCUMENT_PART = "word/document.xml"


@pytest.mark.parametrize(
    ("setting", "literal"),
    [("true", ""), ('"P-PREFIX-{page} / А"', "P-PREFIX- / А")],
)
def test_page_numbers_without_toc(work: WorkFactory, setting: str, literal: str) -> None:
    manifest = f"{MANIFEST}toc = false\npage_numbers = {setting}\n"
    completed, directory = work("# Глава\n\nТекст.\n\n# Вторая глава\n\nТекст.\n", manifest)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    doc = Document(str(directory / "out.docx"))
    assert "TOCHeading" not in doc.element.xml
    footer = doc.sections[0].footer
    assert footer.paragraphs[0].alignment == WD_ALIGN_PARAGRAPH.RIGHT
    assert footer.paragraphs[0].text == literal
    assert 'w:instr="PAGE"' in footer.part.blob.decode()


def test_toc_depth_sets_word_field_range(work: WorkFactory) -> None:
    completed, directory = work("# Глава\n\n## Раздел\n", f"{MANIFEST}toc_depth = 4\n")
    assert completed.returncode == 0, completed.stdout + completed.stderr
    doc = Document(str(directory / "out.docx"))
    instructions = doc.element.xpath(".//w:instrText/text()")
    assert any(r'TOC \o "1-4"' in instruction for instruction in instructions)


def test_template_applies_to_unframed_appendix(work: WorkFactory) -> None:
    body = (
        "# Глава\n\nТекст.\n\n"
        "# Приложение А. Схема {.landscape}\n\nЛист приложения.\n\n"
        "# Итоги\n\nТекст.\n"
    )
    manifest = f'{MANIFEST}toc = false\npage_numbers = "P-PREFIX-{{page}}"\n[frame]\n'
    completed, directory = work(body, manifest)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    _check_frame_footers(Document(str(directory / "out.docx")))


def _check_frame_footers(doc: DocxDocument) -> None:
    main, appendix, resumed = doc.sections
    assert main.footer.is_linked_to_previous
    assert appendix.footer.paragraphs[0].text == "P-PREFIX-"
    assert 'w:instr="PAGE"' in appendix.footer.part.blob.decode()
    assert not resumed.footer.is_linked_to_previous
    assert not resumed.footer.paragraphs[0].text


def test_table_caption_spaces_only_its_label(built: BuiltFactory) -> None:
    parts = built("# Глава\n\n<!-- #tbl:x Данные -->\n\n| А | Б |\n|---|---|\n| 1 | 2 |\n")
    body = ET.fromstring(parts[DOCUMENT_PART])
    labels = [
        run.findtext("w:t", namespaces=W_NS)
        for run in body.iterfind(".//w:r", W_NS)
        if run.find('w:rPr/w:rStyle[@w:val="GOSTTableLabel"]', W_NS) is not None
    ]
    assert labels == ["Таблица"]
    styles = ET.fromstring(parts["word/styles.xml"])
    assert styles.find('.//w:style[@w:styleId="GOSTTableLabel"]/w:rPr/w:spacing', W_NS) is not None
