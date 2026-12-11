"""Build-level: single-page figures keep one caption and no «лист»."""

import re
import zipfile
from pathlib import Path

import figure_continuation_helpers as helpers
import pytest
from conftest import WorkFactory, needs_pandoc
from docx import Document
from png_helpers import make_png
from test_helpers import ENCODING, W_T

from gost_builder.postprocess.figure_continuation import has_layout_page_breaks

pytestmark = [needs_pandoc, pytest.mark.build]

CONTINUATION = re.compile(r"Рисунок\s+\S+,\s*лист")
CHAPTER = "# Раздел\n\nСхема на рисунке [@fig:demo].\n\n![Схема](shot.png){#fig:demo}\n\nИтог.\n"


def test_single_page_figure_has_no_sheet_label(
    work: WorkFactory,
    tmp_path: Path,
) -> None:
    make_png(tmp_path / "shot.png", 8, 8)
    completed, directory = work(CHAPTER, manifest=helpers.dstu_manifest())
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    _assert_baseline_docx(directory / helpers.OUTPUT)


def _assert_baseline_docx(docx: Path) -> None:
    payload = zipfile.ZipFile(docx).read(helpers.DOCUMENT)
    text = "".join(W_T.findall(payload.decode(ENCODING)))
    assert helpers.CAPTION_BODY in text
    assert CONTINUATION.search(text) is None
    assert b"lastRenderedPageBreak" not in payload
    assert has_layout_page_breaks(Document(str(docx))) is False
