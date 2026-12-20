"""Verify image placement checks after document insertion and legend processing."""

from pathlib import Path

import pytest
from samples import caption, package, picture, row

from gost_docx_lint import inspect_docx

KEEP = "<w:keepNext/>"
CAPTION = caption("fig", "<w:keepLines/>")
LEGEND = caption("legend", KEEP)
ILLUSTRATION = picture("1000")


@pytest.mark.parametrize("count", [0, 1, 3])
def test_legend_chain(tmp_path: Path, count: int) -> None:
    body = ILLUSTRATION + LEGEND * count + CAPTION
    assert not inspect_docx(package(tmp_path, body))


@pytest.mark.parametrize(
    "broken",
    [
        caption("legend"),
        caption("legend", '<w:keepNext w:val="0"/>'),
        caption("normal", KEEP),
        "<w:tbl/>",
    ],
)
def test_unlinked_legend(tmp_path: Path, broken: str) -> None:
    body = ILLUSTRATION + LEGEND + broken + LEGEND + CAPTION
    findings = inspect_docx(package(tmp_path, body))
    assert [finding.code for finding in findings] == ["POST006"]


def test_title_size_does_not_apply_to_body(tmp_path: Path) -> None:
    title = '<w:sectPr><w:pgSz w:h="2000"/><w:pgMar w:top="100" w:bottom="100"/></w:sectPr>'
    first = picture("635001").replace("<w:keepNext/>", title)
    cell = row("<w:cantSplit/>", picture("635001"))
    findings = inspect_docx(package(tmp_path, f"{first}<w:tbl>{cell}</w:tbl>"))
    assert [finding.code for finding in findings] == ["POST002", "POST003"]
    assert all("изображение 2" in finding.message for finding in findings)
    assert "125%" in findings[0].message


def test_short_title_followed_by_larger_page(tmp_path: Path) -> None:
    title = (
        '<w:p><w:pPr><w:sectPr><w:pgSz w:h="400"/>'
        '<w:pgMar w:top="100" w:bottom="100"/></w:sectPr></w:pPr></w:p>'
    )
    body = picture("300000") + title + picture("300000")
    findings = inspect_docx(package(tmp_path, body))
    assert [finding.code for finding in findings] == ["POST002", "POST003"]
    assert all("изображение 1" in finding.message for finding in findings)
