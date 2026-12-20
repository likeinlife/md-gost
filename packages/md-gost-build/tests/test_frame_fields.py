"""Page fields in the DrawingML and VML versions of the large stamp."""

from pathlib import Path

import pytest
from frame_helpers import write_manifest
from lxml.etree import fromstring

from gost_builder.frame.headers import build_headers
from gost_builder.frame.sections import word_tag
from gost_builder.frame.settings import load_params

FRAME_VARIANTS = 2


@pytest.mark.parametrize("frame", ["frame = true", "[frame]"])
def test_automatic_sheet_count(tmp_path: Path, frame: str) -> None:
    path = write_manifest(tmp_path, f'chapters = ["a.md"]\n{frame}\n')
    first, default = build_headers(load_params(path))
    fields = list(fromstring(first).iter(word_tag("fldSimple")))
    assert len(fields) == FRAME_VARIANTS
    for field in fields:
        assert field.get(word_tag("instr")) == "NUMPAGES"
        assert field.get(word_tag("dirty")) == "true"
    assert b"NUMPAGES" not in default


@pytest.mark.parametrize("sheets", ['"41"', "41"])
def test_explicit_sheet_count(tmp_path: Path, sheets: str) -> None:
    path = write_manifest(tmp_path, f'chapters = ["a.md"]\n[frame]\nsheets = {sheets}\n')
    first, _default = build_headers(load_params(path, continuous=True))
    header = fromstring(first)
    assert [node.text for node in header.iter(word_tag("t"))].count("41") == FRAME_VARIANTS
    fields = [field.get(word_tag("instr")) for field in header.iter(word_tag("fldSimple"))]
    assert fields == ["PAGE"] * FRAME_VARIANTS
