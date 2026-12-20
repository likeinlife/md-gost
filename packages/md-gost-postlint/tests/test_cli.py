"""Verify the module entry point without installed dependencies."""

import subprocess
import sys
from pathlib import Path

import pytest
from samples import INVALID_DOCUMENT, caption, package

ROOT = Path(__file__).resolve().parents[1]


def invoke(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-S", "-m", "gost_docx_lint", *arguments],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_success(tmp_path: Path) -> None:
    path = package(tmp_path, "<w:p/>")
    completed = invoke(str(path))
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert completed.stdout == "md-gost postlint: замечаний нет\n"


def test_warning(tmp_path: Path) -> None:
    completed = invoke(str(package(tmp_path, caption("fig"))))
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert "warning [POST006]" in completed.stdout


@pytest.mark.parametrize("arguments", [(), ("a.docx", "b.docx")])
def test_usage(arguments: tuple[str, ...]) -> None:
    completed = invoke(*arguments)
    assert completed.returncode == INVALID_DOCUMENT
    assert completed.stdout == ""
    assert completed.stderr == "usage: md-gost postlint <document.docx>\n"


def test_bad_path(tmp_path: Path) -> None:
    missing = tmp_path / "missing.docx"
    wrong_suffix = package(tmp_path, "").rename(tmp_path / "wrong.zip")
    for path in (missing, wrong_suffix):
        completed = invoke(str(path))
        assert completed.returncode == INVALID_DOCUMENT
        assert completed.stdout == ""
        assert completed.stderr == f"md-gost postlint: ожидается существующий .docx: {path}\n"
