"""The directory lint and a single chapter read one DSTU profile."""

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import TOOL

from gost_lint.profile import MANIFEST, ManifestError, Profile, Setting, WorkType
from gost_lint.work import Work

UTF8 = "utf-8"
CHAPTER = "chapter.md"
USAGE_ERROR = 2


def _write_work(directory: Path, options: str) -> Path:
    chapter = directory / CHAPTER
    chapter.write_text("# Тема\n\nТекст.\n", encoding=UTF8)
    listing = f'chapters = ["{CHAPTER}"]\n'
    (directory / MANIFEST).write_text(options + listing, encoding=UTF8)
    return chapter


def _line(key: Setting, literal: str, *, quoted: bool) -> str:
    shown = f'"{literal}"' if quoted else literal
    return f"{key.value} = {shown}\n"


def _lint(target: Path) -> subprocess.CompletedProcess[str]:
    script = str(TOOL / "md_lint.py")
    command = [sys.executable, script, str(target), "--rules", "BUILD002"]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def test_chapter_sees_the_same_profile(tmp_path: Path) -> None:
    chapter = _write_work(
        tmp_path,
        "".join(
            (
                _line(Setting.PROFILE, Profile.DSTU.value, quoted=True),
                _line(Setting.WORK_TYPE, WorkType.VKR_BACHELOR.value, quoted=True),
            ),
        ),
    )
    directory = Work.from_manifest(tmp_path / MANIFEST, tmp_path)
    single = Work.from_file(chapter, tmp_path)
    expected = (Profile.DSTU, WorkType.VKR_BACHELOR)
    assert (directory.profile, directory.work_type) == expected
    assert (single.profile, single.work_type) == (directory.profile, directory.work_type)
    assert single.docs[0].profile is directory.docs[0].profile
    assert single.docs[0].work_type is directory.docs[0].work_type


def test_absent_profile_stays_unset(tmp_path: Path) -> None:
    chapter = _write_work(tmp_path, "")
    directory = Work.from_manifest(tmp_path / MANIFEST, tmp_path)
    single = Work.from_file(chapter, tmp_path)
    assert directory.profile is None
    assert single.profile is None
    assert directory.work_type is None
    assert single.work_type is None


@pytest.mark.parametrize("work_type", list(WorkType))
def test_both_modes_accept_profile(tmp_path: Path, work_type: WorkType) -> None:
    options = (
        _line(Setting.PROFILE, Profile.DSTU.value, quoted=True),
        _line(Setting.WORK_TYPE, work_type.value, quoted=True),
    )
    chapter = _write_work(tmp_path, "".join(options))
    directory = _lint(tmp_path)
    single = _lint(chapter)
    assert directory.returncode == 0, directory.stderr
    assert single.returncode == 0, single.stderr


@pytest.mark.parametrize(
    ("options", "field"),
    [
        (_line(Setting.PROFILE, "gost", quoted=True), Setting.PROFILE),
        (_line(Setting.PROFILE, Profile.DSTU.value, quoted=True), Setting.WORK_TYPE),
        (
            "".join(
                (
                    _line(Setting.PROFILE, Profile.DSTU.value, quoted=True),
                    _line(Setting.WORK_TYPE, "diploma", quoted=True),
                ),
            ),
            Setting.WORK_TYPE,
        ),
        (_line(Setting.WORK_TYPE, WorkType.VKR_BACHELOR.value, quoted=True), Setting.WORK_TYPE),
        (_line(Setting.PROFILE, "1", quoted=False), Setting.PROFILE),
        (
            "".join(
                (
                    _line(Setting.PROFILE, Profile.DSTU.value, quoted=True),
                    _line(Setting.WORK_TYPE, "1", quoted=False),
                ),
            ),
            Setting.WORK_TYPE,
        ),
    ],
)
def test_invalid_profile_fails_both_modes(tmp_path: Path, options: str, field: Setting) -> None:
    chapter = _write_work(tmp_path, options)
    with pytest.raises(ManifestError, match=f"`{field.value}`"):
        Work.from_manifest(tmp_path / MANIFEST, tmp_path)
    with pytest.raises(ManifestError, match=f"`{field.value}`"):
        Work.from_file(chapter, tmp_path)
    directory = _lint(tmp_path)
    single = _lint(chapter)
    assert directory.returncode == USAGE_ERROR
    assert single.returncode == USAGE_ERROR
    assert f"`{field.value}`" in directory.stderr
    assert directory.stderr == single.stderr
