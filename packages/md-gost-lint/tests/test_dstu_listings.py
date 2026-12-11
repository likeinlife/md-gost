"""DSTU listing placement and main-text reference wording."""

from pathlib import Path

from conftest import rules_found

from gost_lint.profile import Profile, Setting, WorkType

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
RULE_PLACE = "LST004"
RULE_REF = "LST005"

BODY_LISTING = (
    "# Реализация\n\n"
    "Точка входа приведена в листинге [@lst:h].\n\n"
    '```{.python #lst:h caption="Обработчик"}\n'
    "def handle():\n"
    "    pass\n"
    "```\n\n"
    "Обработчик возвращает ответ.\n"
)

APPENDIX_OK = (
    "# Реализация\n\n"
    "Точка входа приведена в листинге [@lst:h].\n\n"
    "# Приложение А. Код\n\n"
    '```{.python #lst:h caption="Обработчик"}\n'
    "def handle():\n"
    "    pass\n"
    "```\n\n"
    "Фрагмент показывает точку входа.\n"
)

PLAIN_CODE = (
    "# Настройка\n\n"
    "Сборка запускается командой:\n\n"
    "```\n"
    "./md-gost build work/\n"
    "```\n\n"
    "Команда собирает документ.\n"
)


def _rules(target: Path) -> set[str]:
    return rules_found(target, NO_CONFIG)


def _option(key: Setting, literal: str) -> str:
    return f'{key.value} = "{literal}"\n'


def _work(
    directory: Path,
    body: str,
    *,
    profile: bool = True,
    work_type: WorkType = WorkType.COURSE_PAPER,
) -> Path:
    (directory / CHAPTER).write_text(body, encoding=UTF8)
    parts = [f'chapters = ["{CHAPTER}"]\n']
    if profile:
        parts = [
            _option(Setting.PROFILE, Profile.DSTU.value),
            _option(Setting.WORK_TYPE, work_type.value),
            *parts,
        ]
    (directory / "book.toml").write_text("".join(parts), encoding=UTF8)
    return directory


class TestPlacement:
    def test_listing_in_main_body(self, sandbox: Path) -> None:
        assert RULE_PLACE in _rules(_work(sandbox, BODY_LISTING))

    def test_plain_code_in_body_ok(self, sandbox: Path) -> None:
        found = _rules(_work(sandbox, PLAIN_CODE))
        assert RULE_PLACE not in found
        assert RULE_REF not in found

    def test_listing_in_appendix_ok(self, sandbox: Path) -> None:
        found = _rules(_work(sandbox, APPENDIX_OK))
        assert RULE_PLACE not in found
        assert RULE_REF not in found

    def test_listing_without_listing_word(self, sandbox: Path) -> None:
        body = (
            "# Реализация\n\n"
            "Точка входа приведена в [@lst:h].\n\n"
            "# Приложение А. Код\n\n"
            '```{.python #lst:h caption="Обработчик"}\n'
            "def handle():\n"
            "    pass\n"
            "```\n\n"
            "Фрагмент показывает точку входа.\n"
        )
        assert RULE_REF in _rules(_work(sandbox, body))

    def test_absent_profile_skips_placement(self, sandbox: Path) -> None:
        found = _rules(_work(sandbox, BODY_LISTING, profile=False))
        assert RULE_PLACE not in found
        assert RULE_REF not in found

    def test_other_work_type_skips_placement(self, sandbox: Path) -> None:
        found = _rules(_work(sandbox, BODY_LISTING, work_type=WorkType.OTHER))
        assert RULE_PLACE not in found
