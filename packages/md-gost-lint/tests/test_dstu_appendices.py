"""DSTU appendix letter sequence across chapters."""

from pathlib import Path

import pytest
from conftest import rules_found, run_lint

from gost_lint.profile import Profile, Setting, WorkType

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
RULE = "STRUCT013"
CHAPTER = "chapter.md"


def _option(key: Setting, literal: str) -> str:
    return f'{key.value} = "{literal}"\n'


def _work(directory: Path, letters: tuple[str, ...], *, profile: bool) -> Path:
    heads = [f"# Приложение {letter}. Фрагмент\n\nТекст.\n" for letter in letters]
    body = "\n".join(["# Заключение\n\nИтог работы.\n", *heads])
    (directory / CHAPTER).write_text(body, encoding=UTF8)
    lines = [f'chapters = ["{CHAPTER}"]\n']
    if profile:
        lines = [
            _option(Setting.PROFILE, Profile.DSTU.value),
            _option(Setting.WORK_TYPE, WorkType.COURSE_PAPER.value),
            *lines,
        ]
    (directory / "book.toml").write_text("".join(lines), encoding=UTF8)
    return directory


def test_absent_profile_skips_sequence(sandbox: Path) -> None:
    target = _work(sandbox, ("Б",), profile=False)
    assert RULE not in rules_found(target, NO_CONFIG)


@pytest.mark.parametrize(
    ("letters", "forbidden"),
    [
        (("Б",), False),
        (("Ё",), True),
        (("А", "А"), False),
        (("З",), True),
        (("Й",), True),
        (("О",), True),
        (("Ч",), True),
        (("Ь",), True),
        (("Ы",), True),
        (("Ъ",), True),
        (("Я",), True),
    ],
)
def test_sequence_errors(
    sandbox: Path,
    letters: tuple[str, ...],
    *,
    forbidden: bool,
) -> None:
    target = _work(sandbox, letters, profile=True)
    assert RULE in rules_found(target, NO_CONFIG)
    if not forbidden:
        return
    _, issues = run_lint(target, NO_CONFIG)
    marked = [issue for issue in issues if issue["rule"] == RULE]
    assert marked
    assert "недопустимо" in marked[0]["message"]


def test_ordered_a_b_passes(sandbox: Path) -> None:
    target = _work(sandbox, ("А", "Б"), profile=True)
    assert RULE not in rules_found(target, NO_CONFIG)
