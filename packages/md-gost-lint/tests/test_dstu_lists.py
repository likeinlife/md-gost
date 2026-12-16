"""DSTU list-form rules for ordinary enumerations."""

from pathlib import Path

from conftest import rules_found, run_lint

from gost_lint.profile import Profile, Setting, WorkType

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
ITEM_RULE = "STYLE008"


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
    assert ITEM_RULE not in found


def test_resources_list_is_not_rewritten(sandbox: Path) -> None:
    body = (
        "# Перечень использованных информационных ресурсов\n\n"
        "1. Иванов И. И. Книга.\n"
        "2. Петров П. П. Статья.\n"
    )
    found = _rules(_work(sandbox, body))
    assert "STYLE007" not in found
    assert ITEM_RULE not in found


class TestItemForm:
    def test_nested_list_punctuation(self, sandbox: Path) -> None:
        body = (
            "# Раздел\n\n"
            "Состав включает:\n\n"
            "1) верхний;\n"
            "   а) вложенный один;\n"
            "   б) вложенный два.\n"
            "2) ещё верхний.\n\n"
            "Закрывающий абзац.\n"
        )
        assert ITEM_RULE not in _rules(_work(sandbox, body))

    def test_names_and_multiple_sentences(self, sandbox: Path, fixtures: Path) -> None:
        body = (fixtures / "dstu_lists.md").read_text(encoding=UTF8)
        assert ITEM_RULE not in _rules(_work(sandbox, body))

    def test_list_sentence_locations(self, sandbox: Path) -> None:
        body = (
            "Этапы работы:\n\n"
            "- Сбор данных;\n"
            "- Проверка. Ошибки исправляют;\n"
            "- анализ. итоги сохраняют. отчёт печатают;\n"
            "- подготовка отчёта.\n"
            "  файл передают заказчику.\n"
        )
        _, issues = run_lint(_work(sandbox, body), NO_CONFIG)
        findings = [issue for issue in issues if issue["rule"] == ITEM_RULE]
        assert [issue["line"] for issue in findings] == [3, 4, 5, 5, 7]
        assert [issue["column"] for issue in findings] == [3, 3, 11, 28, 3]

    def test_names_still_need_punctuation(self, sandbox: Path) -> None:
        body = "Инструменты:\n\n- Python.\n- Redis;\n"
        _, issues = run_lint(_work(sandbox, body), NO_CONFIG)
        columns = [issue["column"] for issue in issues if issue["rule"] == ITEM_RULE]
        assert columns == [len("- Python."), len("- Redis;")]

    def test_no_profile(self, sandbox: Path) -> None:
        chapter = sandbox / CHAPTER
        chapter.write_text("Этапы:\n\n- Сбор;\n- анализ. итоги.\n", encoding=UTF8)
        assert ITEM_RULE not in _rules(chapter)
