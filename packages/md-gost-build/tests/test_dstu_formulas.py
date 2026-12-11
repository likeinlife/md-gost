"""DSTU unnumbered computations and formula numbering around them."""

import zipfile

import pytest
from conftest import WorkFactory, needs_pandoc
from test_helpers import ENCODING, W_T

from gost_builder.profile import Profile, WorkType

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
DOCUMENT = "word/document.xml"
FORMULA_TABLES = 3
NUMBERED_FORMULAS = 2


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest() -> str:
    return "\n".join(
        [
            'output = "out.docx"',
            'chapters = ["CHAPTER_1.md"]',
            _field("profile", Profile.DSTU.value),
            _field("work_type", WorkType.COURSE_PAPER.value),
            "",
        ],
    )


def _document(work: WorkFactory, body: str) -> str:
    completed, directory = work(body, manifest=_manifest())
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    return zipfile.ZipFile(directory / OUTPUT).read(DOCUMENT).decode(ENCODING)


def _text(document: str) -> str:
    return "".join(W_T.findall(document))


def test_unnumbered_computation_skips_counter(work: WorkFactory) -> None:
    body = (
        "# Оценка\n\n"
        "Показатель считается по формуле [@eq:first].\n\n"
        "<!-- #eq:first -->\n\n"
        "$$A = 1$$\n\n"
        "Промежуточное вычисление:\n\n"
        "<!-- {.unnumbered} -->\n\n"
        "$$B = A + 1$$\n\n"
        "Итог по формуле [@eq:second].\n\n"
        "<!-- #eq:second -->\n\n"
        "$$C = B + 1$$\n\n"
        "Значения сравниваются с пороговым.\n"
    )
    document = _document(work, body)
    text = _text(document)
    assert "по формуле (1)" in text
    assert "по формуле (2)" in text
    assert "(3)" not in text
    # Three display formulas → three borderless tables; only two carry numbers.
    assert document.count("<w:tbl>") == FORMULA_TABLES
    assert document.count("GOSTFormulaNumber") == NUMBERED_FORMULAS


def test_unnumbered_rejects_citable_label(work: WorkFactory) -> None:
    body = "# Оценка\n\n<!-- #eq:bad {.unnumbered} -->\n\n$$A = 1$$\n\nТекст после формулы.\n"
    completed, _ = work(body, manifest=_manifest())
    assert completed.returncode != 0
    joined = f"{completed.stdout}\n{completed.stderr}"
    assert "unnumbered" in joined.lower() or "{.unnumbered}" in joined


def test_explanation_colon_stripped_in_output(work: WorkFactory) -> None:
    body = (
        "# Оценка\n\n"
        "Показатель считается по формуле [@eq:k].\n\n"
        "<!-- #eq:k -->\n\n"
        r"$$K = \frac{a}{b}$$"
        "\n\n"
        "где: $a$ — числитель;\n"
        "$b$ — знаменатель.\n\n"
        "Значение сравнивается с пороговым.\n"
    )
    text = _text(_document(work, body))
    assert "где:" not in text
    assert "где" in text
