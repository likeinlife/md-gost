"""VKR front matter roles in book.toml."""

import json
from pathlib import Path

import pytest
from test_helpers import ENCODING

from gost_builder.errors import BuildError
from gost_builder.front import NAMED_ITEM_DEPTH
from gost_builder.manifest import load_manifest
from gost_builder.profile import WorkType

OUTPUT = "out.docx"
TITLE = "title.docx"
TASK = "task.docx"
NOTE_MD = "annotation.md"
NOTE_DOC = "annotation.docx"
INTRO = "intro.md"


def _files(directory: Path, names: list[str]) -> None:
    for name in names:
        (directory / name).write_bytes(b"")


def _manifest(directory: Path, chapters: list[str], extra: str) -> None:
    listing = json.dumps(chapters, ensure_ascii=False)
    text = f'output = "{OUTPUT}"\nchapters = {listing}\n{extra}'
    (directory / "book.toml").write_text(text, encoding=ENCODING)


def _vkr(annotation: str = NOTE_MD, *, work: str = WorkType.VKR_BACHELOR.value) -> str:
    return (
        'profile = "dstu-2026"\n'
        f'work_type = "{work}"\n'
        "[frame]\n"
        "[front]\n"
        f'title = "{TITLE}"\n'
        f'assignment = "{TASK}"\n'
        f'annotation = "{annotation}"\n'
    )


def test_vkr_requires_front_roles(tmp_path: Path) -> None:
    _files(tmp_path, [INTRO])
    _manifest(tmp_path, [INTRO], 'profile = "dstu-2026"\nwork_type = "vkr-bachelor"\n')
    with pytest.raises(BuildError, match="`front` is required"):
        load_manifest(tmp_path)


def test_front_is_rejected_outside_vkr(tmp_path: Path) -> None:
    _files(tmp_path, [TITLE, TASK, NOTE_MD, INTRO])
    extra = (
        'profile = "dstu-2026"\nwork_type = "course-paper"\n'
        "[front]\n"
        f'title = "{TITLE}"\nassignment = "{TASK}"\nannotation = "{NOTE_MD}"\n'
    )
    _manifest(tmp_path, [TITLE, TASK, NOTE_MD, INTRO], extra)
    with pytest.raises(BuildError, match="applies only"):
        load_manifest(tmp_path)


@pytest.mark.parametrize("work", [WorkType.VKR_BACHELOR.value, WorkType.VKR_OTHER.value])
@pytest.mark.parametrize("annotation", [NOTE_MD, NOTE_DOC])
def test_front_roles_follow_chapter_order(tmp_path: Path, work: str, annotation: str) -> None:
    _files(tmp_path, [TITLE, TASK, annotation, INTRO])
    _manifest(tmp_path, [TITLE, TASK, annotation, INTRO], _vkr(annotation, work=work))
    manifest = load_manifest(tmp_path)
    assert manifest.front is not None
    assert manifest.front.paths() == (TITLE, TASK, annotation)
    assert manifest.toc_depth == NAMED_ITEM_DEPTH


@pytest.mark.parametrize(
    ("chapters", "extra", "field"),
    [
        ([TASK, TITLE, NOTE_MD, INTRO], _vkr(), "title, assignment"),
        ([TITLE, TASK, INTRO], _vkr(), "title, assignment"),
        ([TITLE, TASK, NOTE_MD], _vkr(), "Markdown chapter"),
        (
            [TITLE, TASK, NOTE_MD, INTRO],
            _vkr().replace("[frame]\n", "toc = false\n[frame]\n"),
            "`toc`",
        ),
        ([TITLE, TASK, NOTE_MD, INTRO], _vkr().replace("[frame]\n", ""), r"\[frame\]"),
        (
            [TITLE, TASK, "note.md", INTRO],
            _vkr("note.md").replace('title = "title.docx"', 'title = "note.md"'),
            "front.title",
        ),
    ],
)
def test_invalid_front_names_the_problem(
    tmp_path: Path,
    chapters: list[str],
    extra: str,
    field: str,
) -> None:
    _files(tmp_path, chapters)
    _manifest(tmp_path, chapters, extra)
    with pytest.raises(BuildError, match=field):
        load_manifest(tmp_path)
