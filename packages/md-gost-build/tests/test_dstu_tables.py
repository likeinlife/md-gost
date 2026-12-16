"""DSTU table captions, row height, header border, and figure legends."""

from pathlib import Path
from xml.etree import ElementTree as ET

import dstu_tables_helpers as helpers
import pytest
from conftest import WorkFactory, needs_pandoc
from grid_span_helpers import VALUE_ATTR, W_NS
from png_helpers import make_png

from gost_builder.postprocess.tables.dstu import ROW_MIN_HEIGHT_TWIPS
from gost_builder.reference.constants import NOTE_LABEL_SPACING_TWIPS

pytestmark = [needs_pandoc, pytest.mark.build]


def _build(work: WorkFactory, body: str, *, profile: bool = True) -> Path:
    completed, directory = work(
        body,
        manifest=helpers.manifest(profile=profile, page_break_before_h1=False),
    )
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return directory / helpers.OUTPUT


@pytest.mark.parametrize("profile", [True, False])
def test_caption_font_sizes(work: WorkFactory, *, profile: bool) -> None:
    docx = _build(work, "# Раздел\n\nТекст.\n", profile=profile)
    styles = ET.fromstring(helpers.xml_part(docx, helpers.STYLES))
    for name in (
        "Caption",
        "ImageCaption",
        "TableCaption",
        "GOSTImageCaption",
        "GOSTFigureLegend",
        "GOSTTableCaption",
        "GOSTListingCaption",
    ):
        size = styles.find(f"w:style[@w:styleId='{name}']/w:rPr/w:sz", W_NS)
        assert size is not None, name
        assert size.get(VALUE_ATTR) == "28", name
    compact = styles.find("w:style[@w:styleId='Compact']/w:rPr/w:sz", W_NS)
    assert compact is not None
    assert compact.get(VALUE_ATTR) == "24"


def test_caption_spacing_and_hyphens(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСм. таблицу [@tbl:demo].\n\n"
        "<!-- #tbl:demo Длинная подпись таблицы на две строки текста -->\n\n"
        "| А | Б |\n|---|---|\n| 1 | 2 |\n\nИтог.\n"
    )
    styles = helpers.xml_part(_build(work, body), helpers.STYLES)
    assert f'w:val="{NOTE_LABEL_SPACING_TWIPS}"' in styles
    assert "suppressAutoHyphens" in styles


def test_untitled_table_caption(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСм. таблицу [@tbl:bare].\n\n"
        "<!-- #tbl:bare -->\n\n"
        "| А | Б |\n|---|---|\n| 1 | 2 |\n\nИтог.\n"
    )
    text = helpers.document_text(_build(work, body))
    assert "Таблица 1" in text
    assert "Таблица 1 –" not in text


def test_min_row_height_and_header_border(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nДанные в таблице [@tbl:plan].\n\n"
        "<!-- #tbl:plan План и факт -->\n\n"
        f"{helpers.GRID}\nИтог.\n"
    )
    rows = helpers.document_root(_build(work, body)).findall("w:body/w:tbl/w:tr", W_NS)
    helpers.assert_row_heights(rows, ROW_MIN_HEIGHT_TWIPS)
    helpers.assert_header_double_border(rows[1])


def test_figure_legend_between_image_and_caption(
    work: WorkFactory,
    tmp_path: Path,
) -> None:
    make_png(tmp_path / "shot.png", 8, 8)
    completed, directory = work(
        (
            "# Раздел\n\nСхема на рисунке [@fig:demo].\n\n"
            "![Схема](shot.png){#fig:demo}\n\n"
            '::: {custom-style="GOSTFigureLegend"}\n'
            "1 – вход; 2 – выход\n"
            ":::\n\nИтог.\n"
        ),
        manifest=helpers.manifest(page_break_before_h1=False),
    )
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    document = helpers.xml_part(directory / helpers.OUTPUT, helpers.DOCUMENT)
    assert document.index('w:val="GOSTFigureLegend"') < document.index(
        'w:val="GOSTImageCaption"',
    )


def test_no_profile_skips_dstu_row_rules(work: WorkFactory) -> None:
    body = (
        "# Раздел\n\nСм. [@tbl:x].\n\n"
        "<!-- #tbl:x Данные -->\n\n"
        "| А | Б |\n|---|---|\n| 1 | 2 |\n\nИтог.\n"
    )
    row = helpers.document_root(_build(work, body, profile=False)).find(
        "w:body/w:tbl/w:tr",
        W_NS,
    )
    assert row is not None
    assert row.find("w:trPr/w:trHeight", W_NS) is None
