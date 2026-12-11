"""DSTU required sections activate only with the profile."""

from pathlib import Path

import pytest
from conftest import rules_found, run_lint

from gost_lint.profile import Profile, Setting, WorkType

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
INTRO_LINE = 3
STRUCT010 = "STRUCT010"


def _rules(target: Path) -> set[str]:
    return rules_found(target, NO_CONFIG)


def _option(key: Setting, literal: str) -> str:
    return f'{key.value} = "{literal}"\n'


def _work(directory: Path, body: str, work_type: WorkType = WorkType.COURSE_PAPER) -> Path:
    (directory / CHAPTER).write_text(body, encoding=UTF8)
    options = (
        _option(Setting.PROFILE, Profile.DSTU.value),
        _option(Setting.WORK_TYPE, work_type.value),
        f'chapters = ["{CHAPTER}"]\n',
    )
    (directory / "book.toml").write_text("".join(options), encoding=UTF8)
    return directory


def test_absent_profile_keeps_fixture_rules(fixtures: Path) -> None:
    assert _rules(fixtures / "work_lab") == {"STRUCT007"}
    assert STRUCT010 not in _rules(fixtures / "clean.md")


@pytest.mark.parametrize(
    ("body", "missing"),
    [
        (
            "# Введение\n\nЦель работы сформулирована.\n\n# Анализ\n\nРаздел закрыт выводом.\n",
            True,
        ),
        (
            (
                "# Введение {-}\n\nЦель работы сформулирована.\n\n"
                "# Анализ\n\nРаздел закрыт выводом.\n\n"
                "# Заключение {-}\n\nРабота завершена.\n"
            ),
            False,
        ),
    ],
)
def test_conclusion_under_dstu(sandbox: Path, body: str, *, missing: bool) -> None:
    assert (STRUCT010 in _rules(_work(sandbox, body))) is missing


def test_subheading_inside_introduction(sandbox: Path) -> None:
    body = "# Введение\n\n## Цель\n\nЦель сформулирована.\n\n# Заключение\n\nРабота завершена.\n"
    _, issues = run_lint(_work(sandbox, body), NO_CONFIG)
    marked = [issue for issue in issues if issue["rule"] == "STRUCT011"]
    assert marked
    assert marked[0]["line"] == INTRO_LINE


@pytest.mark.parametrize(
    ("work_type", "body", "present"),
    [
        (
            WorkType.VKR_BACHELOR,
            "# Введение\n\nЦель.\n\n# Анализ\n\nВывод.\n\n# Заключение\n\nИтог.\n",
            True,
        ),
        (
            WorkType.VKR_BACHELOR,
            (
                "# Введение\n\nЦель.\n\n"
                "# Безопасность и экологичность работы\n\n"
                "Меры соблюдены.\n\n# Заключение\n\nИтог.\n"
            ),
            False,
        ),
        (
            WorkType.COURSE_PAPER,
            "# Анализ\n\nТекст раздела.\n",
            False,
        ),
    ],
)
def test_bachelor_safety_and_gates(
    sandbox: Path,
    work_type: WorkType,
    body: str,
    *,
    present: bool,
) -> None:
    found = _rules(_work(sandbox, body, work_type))
    assert ("STRUCT012" in found) is present
    if work_type is WorkType.COURSE_PAPER:
        assert STRUCT010 in found
