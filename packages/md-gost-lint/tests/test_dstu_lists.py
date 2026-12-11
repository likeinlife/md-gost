"""DSTU list-form rules for ordinary enumerations."""

from pathlib import Path

from conftest import rules_found

from gost_lint.profile import Profile, Setting, WorkType

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"


def _rules(target: Path) -> set[str]:
    return rules_found(target, NO_CONFIG)


def _option(key: Setting, literal: str) -> str:
    return f'{key.value} = "{literal}"\n'


def _work(directory: Path, body: str) -> Path:
    (directory / CHAPTER).write_text(body, encoding=UTF8)
    options = (
        _option(Setting.PROFILE, Profile.DSTU.value),
        _option(Setting.WORK_TYPE, WorkType.COURSE_PAPER.value),
        f'chapters = ["{CHAPTER}"]\n',
    )
    (directory / "book.toml").write_text("".join(options), encoding=UTF8)
    return directory


def test_list_without_intro_phrase(sandbox: Path) -> None:
    body = "# Раздел\n\n- первый пункт;\n- второй пункт.\n\nЗакрывающий абзац.\n"
    assert "STYLE007" in _rules(_work(sandbox, body))


def test_correct_list_is_silent(sandbox: Path) -> None:
    body = (
        "# Раздел\n\n"
        "Состав работ включает:\n\n"
        "- первый пункт;\n"
        "- второй пункт.\n\n"
        "Перечисление закрыто абзацем.\n"
    )
    found = _rules(_work(sandbox, body))
    assert "STYLE007" not in found
    assert "STYLE008" not in found


def test_nested_list_punctuation(sandbox: Path) -> None:
    body = (
        "# Раздел\n\n"
        "Состав включает:\n\n"
        "1) верхний;\n"
        "   а) вложенный один;\n"
        "   б) вложенный два.\n"
        "2) ещё верхний.\n\n"
        "Закрывающий абзац.\n"
    )
    assert "STYLE008" not in _rules(_work(sandbox, body))


def test_resources_list_is_not_rewritten(sandbox: Path) -> None:
    body = (
        "# Перечень использованных информационных ресурсов\n\n"
        "1. Иванов И. И. Книга.\n"
        "2. Петров П. П. Статья.\n"
    )
    found = _rules(_work(sandbox, body))
    assert "STYLE007" not in found
    assert "STYLE008" not in found
