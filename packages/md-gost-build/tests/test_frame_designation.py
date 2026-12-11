"""VKR explanatory-note cipher in [frame].designation."""

from pathlib import Path

import pytest
from frame_helpers import assert_cipher_run, vkr_frame, write_manifest

from gost_builder.errors import BuildError
from gost_builder.frame.headers import build_headers
from gost_builder.frame.settings import (
    DESIGNATION,
    VKR_CIPHER_EXAMPLE,
    VKR_CIPHER_PATTERN,
    load_params,
)
from gost_builder.profile import WorkType


def test_no_profile_skips_cipher(tmp_path: Path) -> None:
    path = write_manifest(tmp_path, 'chapters = ["a.md"]\n[frame]\n')
    assert load_params(path)[DESIGNATION] == "УП.280000.000"


def test_vkr_omits_cipher_check(tmp_path: Path) -> None:
    path = write_manifest(tmp_path, vkr_frame())
    assert load_params(path)[DESIGNATION] == "УП.280000.000"


@pytest.mark.parametrize("work_type", [WorkType.VKR_BACHELOR, WorkType.VKR_OTHER])
def test_vkr_accepts_cipher(tmp_path: Path, work_type: WorkType) -> None:
    body = vkr_frame(VKR_CIPHER_EXAMPLE).replace("vkr-bachelor", work_type.value)
    path = write_manifest(tmp_path, body)
    assert load_params(path)[DESIGNATION] == VKR_CIPHER_EXAMPLE


@pytest.mark.parametrize(
    "bad",
    [
        "09.03.03.760000.000",
        "09.03.03.760000.000 ВКР",
        "9.03.03.760000.000 ПЗ",
        "УП.280000.000",
        "09.03.03.76000.000 ПЗ",
    ],
)
def test_vkr_rejects_bad_cipher(tmp_path: Path, bad: str) -> None:
    path = write_manifest(tmp_path, vkr_frame(bad))
    with pytest.raises(BuildError, match=rf"`\[frame\]\.{DESIGNATION}`") as raised:
        load_params(path)
    assert VKR_CIPHER_PATTERN in str(raised.value)


def test_course_skips_vkr_cipher(tmp_path: Path) -> None:
    body = (
        'chapters = ["a.md"]\n'
        'profile = "dstu-2026"\n'
        'work_type = "course-paper"\n'
        "[frame]\n"
        'designation = "КП.090303.001"\n'
    )
    path = write_manifest(tmp_path, body)
    assert load_params(path)[DESIGNATION] == "КП.090303.001"


def test_cipher_in_both_forms() -> None:
    frame = {
        "author": "Иванов И.И.",
        "checker": "Петров П.П.",
        "title": "Тема",
        "org": "ДГТУ",
        "designation": VKR_CIPHER_EXAMPLE,
        "sheets": "10",
        "first_sheet": "1",
        "page_start": 1,
    }
    first, default = build_headers(frame)
    assert_cipher_run(first)
    assert_cipher_run(default)
