"""DSTU appendix object and section numbering with letter prefixes."""

import zipfile
from pathlib import Path

import pytest
from conftest import WorkFactory, needs_pandoc
from docx import Document
from png_helpers import make_png
from test_helpers import ENCODING, W_T

from gost_builder.profile import Profile, WorkType

pytestmark = [needs_pandoc, pytest.mark.build]

OUTPUT = "out.docx"
DOCUMENT = "word/document.xml"
IMAGE = "img/scheme.png"
PNG_SIZE = 40
SECTION_MIN = 3
LISTING_BODY = (
    "# Анализ\n\n"
    "Код приведён в листинге [@lst:handler] и в листинге [@lst:check].\n\n"
    "# Приложение А. Код\n\n"
    '```{.python #lst:handler caption="Обработчик"}\n'
    "def handle():\n"
    "    return 0\n"
    "```\n\n"
    "# Приложение Б. Тесты\n\n"
    '```{.python #lst:check caption="Тест"}\nassert handle() == 0\n```\n\n'
    "# Заключение {-}\n\nИтог.\n"
)
PLAIN_BODY = (
    "# Анализ\n\n"
    "<!-- #tbl:body Таблица -->\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n"
    "# Приложение А. Данные\n\n"
    "<!-- #tbl:app Данные -->\n\n| C | D |\n|---|---|\n| 3 | 4 |\n"
)
A3_BODY = (
    "# Анализ {.landscape}\n\nЛист основной части.\n\n"
    '# Приложение А. Чертёж {.landscape paper="a3"}\n\nЛист А3.\n\n'
    "# Приложение Б. Схема\n\nЛист после А3.\n\n"
    "# Заключение {-}\n\nИтог.\n"
)


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(*, profile: bool = True) -> str:
    lines = ['output = "out.docx"', 'chapters = ["CHAPTER_1.md"]']
    if profile:
        lines.extend(
            [
                _field("profile", Profile.DSTU.value),
                _field("work_type", WorkType.COURSE_PAPER.value),
                "number_sections = true",
                "page_break_before_h1 = false",
            ],
        )
    return "\n".join([*lines, ""])


def _built_text(work: WorkFactory, body: str, *, profile: bool = True) -> str:
    completed, directory = work(body, manifest=_manifest(profile=profile))
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    xml = zipfile.ZipFile(directory / OUTPUT).read(DOCUMENT).decode(ENCODING)
    return "".join(W_T.findall(xml))


def _expect(text: str, *snippets: str) -> None:
    missing = [snippet for snippet in snippets if snippet not in text]
    assert not missing, missing


def _assert_continuous_pages(docx: Path) -> None:
    doc = Document(str(docx))
    assert len(doc.sections) >= SECTION_MIN
    for appendix in list(doc.sections)[1:]:
        assert 'w:instr="PAGE"' in appendix.footer.part.blob.decode(ENCODING)
    starts = [section._sectPr.xpath("w:pgNumType/@w:start") for section in doc.sections]
    assert all(start == [] for start in starts[1:]), starts


def test_objects_restart_per_appendix(work: WorkFactory, tmp_path: Path) -> None:
    folder = tmp_path / "img"
    folder.mkdir(exist_ok=True)
    make_png(folder / "scheme.png", PNG_SIZE, PNG_SIZE)
    body = (
        "# Анализ\n\n"
        "Таблица [@tbl:body], рисунок [@fig:body], формула [@eq:body].\n\n"
        "<!-- #tbl:body Таблица основной части -->\n\n"
        "| A | B |\n|---|---|\n| 1 | 2 |\n\n"
        f"![Схема]({IMAGE}){{#fig:body}}\n\n"
        "<!-- #eq:body -->\n\n$$\nE = mc^2\n$$\n\n"
        "# Приложение А. Модель {#appendix-a}\n\n"
        "## Источник\n\n"
        "### Поля\n\n"
        "Таблица [@tbl:a], рисунок [@fig:a], формула [@eq:a], "
        "а также таблица основной части [@tbl:body].\n\n"
        "<!-- #tbl:a Поля модели -->\n\n"
        "| Поле | Тип |\n|---|---|\n| id | int |\n\n"
        f"![Модель]({IMAGE}){{#fig:a}}\n\n"
        "<!-- #eq:a -->\n\n$$\nx = 1\n$$\n\n"
        "# Приложение Б. Проверки\n\n"
        "## Матрица\n\n"
        "<!-- #tbl:b Матрица -->\n\n"
        "| Кейс | Результат |\n|---|---|\n| 1 | ok |\n\n"
        "Таблица [@tbl:b].\n\n"
        "# Заключение {-}\n\nИтог.\n"
    )
    _expect(
        _built_text(work, body),
        "Таблица 1 – Таблица основной части",
        "Рисунок 1 – Схема",
        "(1)",
        "Таблица А.1 – Поля модели",
        "Рисунок А.1 – Модель",
        "(А.1)",
        "Таблица Б.1 – Матрица",
        "А.1 Источник",
        "А.1.1 Поля",
        "Б.1 Матрица",
    )


def test_listing_fallback_and_a3_pages(work: WorkFactory) -> None:
    text = _built_text(work, LISTING_BODY)
    _expect(
        text,
        "Листинг А.1 – Обработчик",
        "Листинг Б.1 – Тест",
        "в листинге А.1 и в листинге Б.1",
    )
    assert "Листинг 1 –" not in text

    fallback = _built_text(work, PLAIN_BODY, profile=False)
    _expect(fallback, "Таблица 1 – Таблица", "Таблица 2 – Данные")
    assert "Таблица А.1" not in fallback

    completed, directory = work(A3_BODY, manifest=_manifest())
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    _assert_continuous_pages(directory / OUTPUT)
