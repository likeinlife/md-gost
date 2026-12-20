"""VKR explanatory-note cipher in [frame].designation."""

from pathlib import Path

import pytest
from frame_helpers import assert_cipher_run, vkr_frame, write_manifest
from lxml.etree import fromstring

from gost_builder.errors import BuildError
from gost_builder.frame.headers import build_headers
from gost_builder.frame.sections import word_tag
from gost_builder.frame.settings import (
    DESIGNATION,
    VKR_CIPHER_EXAMPLE,
    VKR_CIPHER_PATTERN,
    load_params,
)
from gost_builder.profile import WorkType

FRAME_VARIANTS = 2  # DrawingML and VML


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
    _check_names(first, frame["author"], frame["checker"])
    _check_page_field(default)


def _check_names(payload: bytes, *names: str) -> None:
    header = fromstring(payload)
    for name in names:
        runs = [run for run in header.iter(word_tag("r")) if run.findtext(word_tag("t")) == name]
        assert len(runs) == FRAME_VARIANTS
        for run in runs:
            props = run.find(word_tag("rPr"))
            assert props is not None
            fonts = props.find(word_tag("rFonts"))
            assert fonts is not None
            assert fonts.get(word_tag("hAnsi")) == "Arial"
            assert props.find(word_tag("i")) is not None


def _check_page_field(payload: bytes) -> None:
    header = fromstring(payload)
    fields = [
        node for node in header.iter(word_tag("instrText")) if "PAGE" in (node.text or "").split()
    ]
    assert len(fields) == FRAME_VARIANTS
    for field in fields:
        paragraph = next(field.iterancestors(word_tag("p")))
        alignment = paragraph.find(f"{word_tag('pPr')}/{word_tag('jc')}")
        assert alignment is not None
        assert alignment.get(word_tag("val")) == "right"
        indent = paragraph.find(f"{word_tag('pPr')}/{word_tag('ind')}")
        assert indent is not None
        # 90 twips plus the existing text box inset leave about 2 mm to the frame.
        assert indent.get(word_tag("right")) == "90"
        for run in paragraph.iter(word_tag("r")):
            props = run.find(word_tag("rPr"))
            assert props is not None
            fonts = props.find(word_tag("rFonts"))
            assert fonts is not None
            assert fonts.get(word_tag("ascii")) == fonts.get(word_tag("hAnsi")) == "Arial"
            assert props.find(word_tag("i")) is not None
            size = props.find(word_tag("sz"))
            assert size is not None
            assert size.get(word_tag("val")) == "18"
