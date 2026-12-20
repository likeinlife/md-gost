"""DSTU section-scoped object numbering in the main text."""

import zipfile
from pathlib import Path

import pytest
from conftest import WorkFactory
from gost_core.profile import Profile, WorkType
from png_helpers import make_png
from test_helpers import ENCODING, W_T

from gost_builder.errors import BuildError
from gost_builder.manifest import ObjectNumbering, load_manifest
from gost_builder.object_numbering import OPTION

pytestmark = pytest.mark.build

OUTPUT = "out.docx"
DOCUMENT = "word/document.xml"
IMAGE = "img/scheme.png"
PNG_SIZE = 40
SECTION = ObjectNumbering.SECTION.value


def _field(name: str, literal: str) -> str:
    return f'{name} = "{literal}"'


def _manifest(*, section: bool = False) -> str:
    lines = [
        'output = "out.docx"',
        'chapters = ["CHAPTER_1.md"]',
        "toc = false",
        "page_break_before_h1 = false",
        "number_sections = true",
        _field("profile", Profile.DSTU.value),
        _field("work_type", WorkType.OTHER.value),
    ]
    if section:
        lines.append(_field(OPTION, SECTION))
    return "\n".join([*lines, ""])


def _built_text(work: WorkFactory, body: str, *, section: bool = False) -> str:
    completed, directory = work(body, manifest=_manifest(section=section))
    assert completed.returncode == 0, f"{completed.stdout}\n{completed.stderr}"
    xml = zipfile.ZipFile(directory / OUTPUT).read(DOCUMENT).decode(ENCODING)
    return "".join(W_T.findall(xml))


def test_default_stays_continuous(work: WorkFactory, tmp_path: Path) -> None:
    folder = tmp_path / "img"
    folder.mkdir(exist_ok=True)
    make_png(folder / "scheme.png", PNG_SIZE, PNG_SIZE)
    body = (
        "# Анализ\n\n"
        "Таблица [@tbl:one], рисунок [@fig:one].\n\n"
        "<!-- #tbl:one Первая -->\n\n"
        "| A | B |\n|---|---|\n| 1 | 2 |\n\n"
        f"![Схема]({IMAGE}){{#fig:one}}\n\n"
        "# Модель\n\n"
        "<!-- #tbl:two Вторая -->\n\n"
        "| C | D |\n|---|---|\n| 3 | 4 |\n"
    )
    text = _built_text(work, body)
    for snippet in (
        "Таблица 1 – Первая",
        "Рисунок 1 – Схема",
        "Таблица 2 – Вторая",
        "Таблица 1,",
        "рисунок 1.",
    ):
        assert snippet in text, snippet
    assert "Таблица 1.1" not in text
    assert "Таблица 2.1" not in text


def test_section_mode_numbers_and_refs(work: WorkFactory, tmp_path: Path) -> None:
    folder = tmp_path / "img"
    folder.mkdir(exist_ok=True)
    make_png(folder / "scheme.png", PNG_SIZE, PNG_SIZE)
    body = (
        "# Введение {-}\n\n"
        "Рисунок во введении [@fig:intro].\n\n"
        f"![Вводный]({IMAGE}){{#fig:intro}}\n\n"
        "# Анализ\n\n"
        "Таблица [@tbl:a1] и [@tbl:a2], рисунок [@fig:a], формула [@eq:a], "
        "листинг [@lst:a].\n\n"
        "<!-- #tbl:a1 Первая в разделе -->\n\n"
        "| A | B |\n|---|---|\n| 1 | 2 |\n\n"
        "<!-- #tbl:a2 Вторая в разделе -->\n\n"
        "| C | D |\n|---|---|\n| 3 | 4 |\n\n"
        f"![Схема]({IMAGE}){{#fig:a}}\n\n"
        "<!-- #eq:a -->\n\n$$\nE = mc^2\n$$\n\n"
        '```{.python #lst:a caption="Обработчик"}\n'
        "def handle():\n"
        "    return 0\n"
        "```\n\n"
        "# Проектирование\n\n"
        '```{.python caption="Вызов"}\nhandle()\n```\n\n'
        "<!-- #tbl:b Таблица второго раздела -->\n\n"
        "| E | F |\n|---|---|\n| 5 | 6 |\n\n"
        "Таблица [@tbl:b].\n\n"
        "# Приложение А. Данные\n\n"
        "<!-- #tbl:app Приложение -->\n\n"
        "| G | H |\n|---|---|\n| 7 | 8 |\n\n"
        "Таблица [@tbl:app].\n"
    )
    text = _built_text(work, body, section=True)
    for snippet in (
        "Рисунок 1 – Вводный",
        "Таблица 1.1 – Первая в разделе",
        "Таблица 1.2 – Вторая в разделе",
        "Рисунок 1.1 – Схема",
        "(1.1)",
        "Листинг 1.1 – Обработчик",
        "Листинг 2.1 – Вызов",
        "Таблица 2.1 – Таблица второго раздела",
        "Таблица А.1 – Приложение",
        "Таблица 1.1 и 1.2",
        "рисунок 1.1",
        "формула (1.1)",
        "листинг 1.1",
        "Таблица 2.1.",
        "Таблица А.1.",
    ):
        assert snippet in text, snippet
    assert "Таблица 1 – Первая" not in text


@pytest.mark.parametrize(
    "option",
    [
        _field(OPTION, SECTION),
        _field(OPTION, "per-chapter"),
    ],
)
def test_object_numbering_rejected(tmp_path: Path, option: str) -> None:
    (tmp_path / "chapter.md").write_text("# Тест\n", encoding=ENCODING)
    (tmp_path / "book.toml").write_text(
        f'chapters = ["chapter.md"]\n{option}\n',
        encoding=ENCODING,
    )
    with pytest.raises(BuildError, match=OPTION):
        load_manifest(tmp_path)


def test_section_root_below_unnumbered_title(work: WorkFactory) -> None:
    body = (
        "# Работа {-}\n\n## Анализ\n\n"
        "<!-- #eq:first -->\n\n$$a = b$$\n\n"
        "## Расчёт\n\n<!-- #eq:second -->\n\n$$c = d$$\n\n"
        "Формулы [@eq:first] и [@eq:second].\n"
    )
    text = _built_text(work, body, section=True)
    assert "1 Анализ" in text
    assert "2 Расчёт" in text
    assert "Формулы (1.1) и (2.1)." in text
