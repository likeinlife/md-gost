"""DSTU table continuation: baseline build and known-split helper."""

from pathlib import Path
from typing import Any

import dstu_tables_helpers as helpers
import pytest
from conftest import WorkFactory, needs_pandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from grid_span_helpers import W_NS

from gost_builder.errors import BuildError
from gost_builder.postprocess.tables.continuation import apply_table_splits
from gost_builder.postprocess.tables.continuation_labels import continuation_label
from gost_builder.postprocess.tables.pagination import (
    PaginationUnavailableError,
    detect_table_page_breaks,
)

pytestmark = [needs_pandoc, pytest.mark.build]

CONTINUATION = "Продолжение таблицы"
ENDING = "Окончание таблицы"
CAPTION_STYLE = "GOSTTableCaption"
PARTS_TWO = 2
FIRST_ROWS = 3
CONT_ROWS = 4


def test_label_two_and_three_parts() -> None:
    assert continuation_label("5.3", part_index=1, part_count=2) == f"{CONTINUATION} 5.3"
    assert continuation_label("А.1", part_index=1, part_count=3) == f"{CONTINUATION} А.1"
    assert continuation_label("А.1", part_index=2, part_count=3) == f"{ENDING} А.1"


def test_pagination_unavailable(tmp_path: Path) -> None:
    with pytest.raises(PaginationUnavailableError):
        detect_table_page_breaks(tmp_path / "missing.docx")


def test_single_page_build_no_label(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСм. таблицу [@tbl:demo].\n\n"
        "<!-- #tbl:demo Показатели -->\n\n"
        "| А | Б |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n\nИтог.\n"
    )
    completed, directory = work(
        body,
        manifest=helpers.manifest(page_break_before_h1=False),
    )
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    text = helpers.document_text(directory / helpers.OUTPUT)
    assert "Таблица 1 – Показатели" in text
    assert CONTINUATION not in text
    assert ENDING not in text
    header = helpers.document_root(directory / helpers.OUTPUT).find(
        "w:body/w:tbl/w:tr/w:trPr/w:tblHeader",
        W_NS,
    )
    assert header is not None


def test_known_split_two_parts() -> None:
    doc = _sample_document(number="5.3", rows=6)
    apply_table_splits(doc, {0: (3,)})
    texts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
    assert texts[0] == "Таблица 5.3 – Показатели"
    assert texts[1] == f"{CONTINUATION} 5.3"
    tables = doc.element.body.findall(qn("w:tbl"))
    assert len(tables) == PARTS_TWO
    assert len(tables[0].findall(qn("w:tr"))) == FIRST_ROWS
    assert len(tables[1].findall(qn("w:tr"))) == CONT_ROWS


def test_known_split_three_parts_ending() -> None:
    doc = _sample_document(number="А.1", rows=7, title="Поля")
    apply_table_splits(doc, {0: (3, 5)})
    texts = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
    assert texts == [
        "Таблица А.1 – Поля",
        f"{CONTINUATION} А.1",
        f"{ENDING} А.1",
    ]


def test_empty_splits_noop_and_header_reject() -> None:
    doc = _sample_document(number="1", rows=4)
    apply_table_splits(doc, {})
    assert CONTINUATION not in " ".join(paragraph.text for paragraph in doc.paragraphs)
    with pytest.raises(BuildError, match="header"):
        apply_table_splits(doc, {0: (0,)})


def _sample_document(*, number: str, rows: int, title: str = "Показатели") -> Any:
    doc = Document()
    if CAPTION_STYLE not in {style.name for style in doc.styles}:
        doc.styles.add_style(CAPTION_STYLE, WD_STYLE_TYPE.PARAGRAPH)
    doc.add_paragraph(f"Таблица {number} – {title}", style=CAPTION_STYLE)
    table = doc.add_table(rows=rows, cols=2)
    _mark_header(table.rows[0])
    for index, row in enumerate(table.rows):
        row.cells[0].text = f"c{index}"
        row.cells[1].text = f"v{index}"
    return doc


def _mark_header(row: Any) -> None:
    properties = row._tr.get_or_add_trPr()
    if properties.find(qn("w:tblHeader")) is None:
        properties.append(properties.makeelement(qn("w:tblHeader"), {}))
