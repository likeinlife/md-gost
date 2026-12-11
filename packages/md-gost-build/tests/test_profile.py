"""DSTU 2026 profile and work type in book.toml."""

from pathlib import Path

import pytest
from test_helpers import ENCODING

from gost_builder.errors import BuildError
from gost_builder.manifest import MANIFEST, load_manifest
from gost_builder.profile import Profile, Setting, WorkType

ROOT = Path(__file__).resolve().parents[3]
CHAPTER = "chapter.md"


def _quote(name: str) -> str:
    return f'"{name}"'


def _write_work(directory: Path, options: str, chapters: list[str] | None = None) -> None:
    names = chapters or [CHAPTER]
    for name in names:
        (directory / name).write_text("# Тема\n\nТекст.\n", encoding=ENCODING)
    quoted = ", ".join(map(_quote, names))
    text = f"chapters = [{quoted}]\n{options}"
    (directory / MANIFEST).write_text(text, encoding=ENCODING)


def _line(key: Setting, literal: str, *, quoted: bool) -> str:
    shown = f'"{literal}"' if quoted else literal
    return f"{key.value} = {shown}\n"


def test_absent_profile_keeps_the_previous_mode(tmp_path: Path) -> None:
    _write_work(tmp_path, "")
    manifest = load_manifest(tmp_path)
    assert manifest.profile is None
    assert manifest.work_type is None


def test_example_document_has_no_profile() -> None:
    manifest = load_manifest(ROOT / "examples" / "markup")
    assert manifest.profile is None
    assert manifest.work_type is None


@pytest.mark.parametrize("work_type", list(WorkType))
def test_dstu_profile_accepts_each_work_type(tmp_path: Path, work_type: WorkType) -> None:
    options = [
        _line(Setting.PROFILE, Profile.DSTU.value, quoted=True),
        _line(Setting.WORK_TYPE, work_type.value, quoted=True),
    ]
    chapters = [CHAPTER]
    if work_type in {WorkType.VKR_BACHELOR, WorkType.VKR_OTHER}:
        chapters = ["title.docx", "task.docx", "annotation.md", CHAPTER]
        options.extend(
            [
                "[frame]\n",
                "[front]\n",
                'title = "title.docx"\n',
                'assignment = "task.docx"\n',
                'annotation = "annotation.md"\n',
            ],
        )
    _write_work(tmp_path, "".join(options), chapters)
    manifest = load_manifest(tmp_path)
    assert manifest.profile is Profile.DSTU
    assert manifest.work_type is work_type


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
def test_invalid_profile_names_the_manifest_field(
    tmp_path: Path,
    options: str,
    field: Setting,
) -> None:
    _write_work(tmp_path, options)
    with pytest.raises(BuildError, match=f"`{field.value}`"):
        load_manifest(tmp_path)
