"""DSTU listing caption size and appendix letter prefixes."""

import re
import zipfile

import pytest
from conftest import WorkFactory, needs_pandoc
from test_helpers import ENCODING, W_T

from gost_builder.profile import Profile, WorkType
from gost_builder.reference.constants import BODY_FONT_SIZE

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
HALF_POINTS = 2
STYLE_CHUNK = 800


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(*, profile: bool) -> str:
    lines = ['output = "out.docx"', 'chapters = ["CHAPTER_1.md"]']
    if profile:
        lines.extend(
            [
                _field("profile", Profile.DSTU.value),
                _field("work_type", WorkType.COURSE_PAPER.value),
            ],
        )
    return "\n".join([*lines, ""])


def _parts(work: WorkFactory, body: str, *, profile: bool) -> dict[str, str]:
    completed, directory = work(body, manifest=_manifest(profile=profile))
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    archive = zipfile.ZipFile(directory / OUTPUT)
    return {
        name: archive.read(name).decode(ENCODING)
        for name in ("word/document.xml", "word/styles.xml")
    }


def _listing_caption_size(styles: str) -> int | None:
    start = styles.find('w:styleId="GOSTListingCaption"')
    if start < 0:
        return None
    chunk = styles[start : start + STYLE_CHUNK]
    match = re.search(r'<w:sz\s+w:val="(\d+)"', chunk)
    return int(match.group(1)) if match else None


APPENDIX_LISTING = (
    "# Анализ\n\n"
    "Код приведён в листинге [@lst:only].\n\n"
    "# Приложение А. Код\n\n"
    '```{.python #lst:only caption="Обработчик"}\n'
    "def handle():\n"
    "    return 0\n"
    "```\n\n"
    "Фрагмент показывает точку входа.\n"
)


def test_dstu_listing_caption_is_body_size(work: WorkFactory) -> None:
    parts = _parts(work, APPENDIX_LISTING, profile=True)
    text = "".join(W_T.findall(parts["word/document.xml"]))
    assert "Листинг 1 – Обработчик" in text
    assert "в листинге 1." in text
    size = _listing_caption_size(parts["word/styles.xml"])
    assert size == BODY_FONT_SIZE * HALF_POINTS


def test_plain_code_does_not_count_as_a_second_listing(work: WorkFactory) -> None:
    body = APPENDIX_LISTING + "\n```python\nprint(42)\n```\n"
    parts = _parts(work, body, profile=True)
    text = "".join(W_T.findall(parts["word/document.xml"]))
    assert "Листинг 1 – Обработчик" in text


def test_default_listing_caption_is_body_size(work: WorkFactory) -> None:
    body = (
        "# Реализация\n\n"
        "Код приведён в листинге [@lst:only].\n\n"
        '```{.python #lst:only caption="Обработчик"}\n'
        "def handle():\n"
        "    return 0\n"
        "```\n\n"
        "Фрагмент показывает точку входа.\n"
    )
    parts = _parts(work, body, profile=False)
    size = _listing_caption_size(parts["word/styles.xml"])
    assert size == BODY_FONT_SIZE * HALF_POINTS
