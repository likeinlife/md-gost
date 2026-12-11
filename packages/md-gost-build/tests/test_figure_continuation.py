"""Unit checks for figure sheet labels without Word pagination."""

import re

import figure_continuation_helpers as helpers
import pytest
from docx import Document

from gost_builder.postprocess.figure_continuation import (
    FigureSheetBreak,
    apply_figure_sheet_labels,
    figure_number,
    has_layout_page_breaks,
    sheet_label,
)
from gost_builder.postprocess.layout import keep_captions_with_their_object


@pytest.mark.parametrize(
    ("caption", "expected"),
    [
        (helpers.CAPTION_BODY, "1"),
        ("Рисунок 12", "12"),
        (helpers.CAPTION_APPENDIX, helpers.APPENDIX_NUMBER),
        ("Рисунок Б.3 – Чертёж", "Б.3"),
        ("Не подпись", None),
    ],
)
def test_figure_number_from_caption(caption: str, expected: str | None) -> None:
    assert figure_number(caption) == expected


def test_sheet_label_formats_appendix_number() -> None:
    assert sheet_label(helpers.APPENDIX_NUMBER, 2) == "Рисунок А.1, лист 2"
    assert sheet_label("1", 3) == "Рисунок 1, лист 3"


def test_sheet_label_rejects_first_sheet() -> None:
    with pytest.raises(ValueError, match=">= 2"):
        sheet_label("1", 1)


def test_apply_inserts_only_on_known_tails() -> None:
    document = helpers.document_with_caption(helpers.CAPTION_APPENDIX)
    tail = document.add_paragraph("хвост первого листа")
    single = document.add_paragraph("якорь одностраничного")
    breaks = (
        FigureSheetBreak(helpers.APPENDIX_NUMBER, 1, single),
        FigureSheetBreak(helpers.APPENDIX_NUMBER, 2, tail),
    )
    assert apply_figure_sheet_labels(document, breaks) == 1
    texts = [paragraph.text for paragraph in document.paragraphs]
    assert helpers.CAPTION_APPENDIX in texts
    assert "Рисунок А.1, лист 2" in texts
    assert "Рисунок А.1, лист 1" not in texts


def test_apply_rejects_unknown_number() -> None:
    document = helpers.document_with_caption()
    anchor = document.add_paragraph("хвост")
    with pytest.raises(ValueError, match=re.escape(helpers.APPENDIX_NUMBER)):
        apply_figure_sheet_labels(
            document,
            (FigureSheetBreak(helpers.APPENDIX_NUMBER, 2, anchor),),
        )


def test_fresh_document_has_no_layout_page_breaks() -> None:
    document = Document()
    document.add_paragraph(helpers.CAPTION_BODY)
    assert has_layout_page_breaks(document) is False


def test_keep_with_next_on_picture_before_caption() -> None:
    document = helpers.document_with_picture_caption()
    keep_captions_with_their_object(document)
    assert document.paragraphs[0].paragraph_format.keep_with_next is True
