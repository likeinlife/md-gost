"""Test the public API and the order of warnings in the standalone package."""

from pathlib import Path
from zipfile import ZipFile

import pytest
from samples import INVALID_DOCUMENT, STYLES, caption, package, picture, row

from gost_docx_lint import Finding, check, inspect_docx

KEEP = "<w:keepNext/>"
LOCKED = "<w:cantSplit/>"
HEADER = "<w:tblHeader/>"
FORMULA = "GOSTFormula"
TALL = "POST002"
TABLE_CAPTION = "tab"
DETACHED = "POST005"


def test_layout_warnings_in_report_order(tmp_path: Path) -> None:
    first = row(HEADER) + row("") * 5
    equation = row("", caption(FORMULA))
    body = (
        caption(TABLE_CAPTION)
        + caption("listing")
        + caption("fig")
        + f"<w:tbl>{first}</w:tbl><w:tbl>{equation}</w:tbl>"
        + picture("635001")
    )
    findings = inspect_docx(package(tmp_path, body))
    assert [finding.code for finding in findings] == [
        DETACHED,
        DETACHED,
        "POST006",
        "POST001",
        "POST004",
        "POST008",
        "POST007",
        TALL,
        "POST003",
    ]
    assert "1, 2, 3, 4, 5…" in findings[3].message
    assert "таблице 2" in findings[6].message
    assert "125%" in findings[7].message


def test_imported_styles(tmp_path: Path) -> None:
    styles = STYLES.replace("GOST", "Import0__Import1_GOST")
    equation = row("", caption("_TableParagraph_Import0_GOSTFormula"))
    captions = caption(TABLE_CAPTION) + caption("fig")
    body = f"{captions}<w:tbl>{equation}</w:tbl>"
    findings = inspect_docx(package(tmp_path, body, styles))
    assert [finding.code for finding in findings] == [DETACHED, "POST006", "POST007"]


@pytest.mark.parametrize("flag", ["0", "false", "off"])
def test_disabled_properties(tmp_path: Path, flag: str) -> None:
    unlocked = f'<w:cantSplit w:val="{flag}"/>'
    ordinary = f'<w:tblHeader w:val="{flag}"/>'
    detached = caption("normal", f'<w:keepNext w:val="{flag}"/>')
    rows = row(HEADER + unlocked, detached)
    rows += row(ordinary + LOCKED, detached)
    findings = inspect_docx(package(tmp_path, f"<w:tbl>{rows}</w:tbl>"))
    assert [finding.code for finding in findings] == ["POST001", "POST004"]


def test_kept_layout_and_small_picture(tmp_path: Path) -> None:
    kept = caption("normal", KEEP)
    cells = row(HEADER + LOCKED, kept)
    cells += row(LOCKED, kept) * 2 + row(LOCKED)
    equation = row("", caption(FORMULA, KEEP))
    body = (
        caption(TABLE_CAPTION, KEEP)
        + f"<w:tbl>{cells}</w:tbl><w:tbl>{equation}</w:tbl>"
        + picture("330200")
        + caption("fig", "<w:keepLines/>")
    )
    assert not inspect_docx(package(tmp_path, body))


@pytest.mark.parametrize(
    ("height", "codes"),
    [
        ("bad", []),
        ("330200", []),
        ("330201", [TALL]),
        ("635000", [TALL]),
        ("635001", [TALL, "POST003"]),
    ],
)
def test_strict_image_thresholds(tmp_path: Path, height: str, codes: list[str]) -> None:
    findings = inspect_docx(package(tmp_path, picture(height)))
    assert [finding.code for finding in findings] == codes


def test_findings_do_not_fail_check(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = package(tmp_path, caption(TABLE_CAPTION))
    message = "подпись таблицы не удерживается вместе с объектом"
    assert inspect_docx(path) == [Finding(DETACHED, message)]
    assert capsys.readouterr() == ("", "")
    assert check(path) == 0
    assert capsys.readouterr() == (
        f"{path}: warning [POST005] {message}\nmd-gost postlint: замечаний — 1\n",
        "",
    )


@pytest.mark.parametrize("broken", ["zip", "missing_part", "xml", "styles"])
def test_unreadable_document(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    broken: str,
) -> None:
    path = tmp_path / "broken.docx"
    if broken == "zip":
        path.write_bytes(b"not a zip file")
    else:
        with ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", "<" if broken == "xml" else "<doc/>")
            if broken == "styles":
                archive.writestr("word/styles.xml", "<broken>")
    assert check(path) == INVALID_DOCUMENT
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err.startswith(f"md-gost postlint: не удалось прочитать OOXML {path}: ")
