"""DSTU formula explanation and unnumbered-computation lint rules."""

from pathlib import Path

from conftest import rules_found

from gost_lint.profile import Profile, Setting, WorkType

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
RULE_COLON = "EQ007"
RULE_ORDER = "EQ008"
RULE_PAIR = "EQ005"
RULE_MARKER = "EQ001"


def _rules(target: Path) -> set[str]:
    return rules_found(target, NO_CONFIG)


def _option(key: Setting, literal: str) -> str:
    return f'{key.value} = "{literal}"\n'


def _work(directory: Path, body: str, *, profile: bool = True) -> Path:
    (directory / CHAPTER).write_text(body, encoding=UTF8)
    parts = [f'chapters = ["{CHAPTER}"]\n']
    if profile:
        parts = [
            _option(Setting.PROFILE, Profile.DSTU.value),
            _option(Setting.WORK_TYPE, WorkType.COURSE_PAPER.value),
            *parts,
        ]
    (directory / "book.toml").write_text("".join(parts), encoding=UTF8)
    return directory


class TestExplanation:
    def test_colon_after_gde(self, sandbox: Path) -> None:
        body = (
            "# Оценка\n\n"
            "Показатель считается по формуле [@eq:k].\n\n"
            "<!-- #eq:k -->\n\n"
            "$$K = a / b$$\n\n"
            "где: $a$ — числитель;\n"
            "$b$ — знаменатель.\n\n"
            "Значение сравнивается с пороговым.\n"
        )
        assert RULE_COLON in _rules(_work(sandbox, body))

    def test_colon_silent_without_profile(self, sandbox: Path) -> None:
        body = (
            "# Оценка\n\n"
            "Показатель считается по формуле [@eq:k].\n\n"
            "<!-- #eq:k -->\n\n"
            "$$K = a / b$$\n\n"
            "где: $a$ — числитель;\n"
            "$b$ — знаменатель.\n\n"
            "Значение сравнивается с пороговым.\n"
        )
        assert RULE_COLON not in _rules(_work(sandbox, body, profile=False))

    def test_explanation_order(self, sandbox: Path) -> None:
        body = (
            "# Оценка\n\n"
            "Показатель считается по формуле [@eq:k].\n\n"
            "<!-- #eq:k -->\n\n"
            "$$K = a / b$$\n\n"
            "где $b$ — знаменатель;\n"
            "$a$ — числитель.\n\n"
            "Значение сравнивается с пороговым.\n"
        )
        assert RULE_ORDER in _rules(_work(sandbox, body))


class TestUnnumbered:
    def test_unnumbered_with_label(self, sandbox: Path) -> None:
        body = "# Оценка\n\n<!-- #eq:k {.unnumbered} -->\n\n$$K = 1$$\n\nТекст после формулы.\n"
        assert RULE_MARKER in _rules(_work(sandbox, body, profile=False))

    def test_unnumbered_beside_marker(self, sandbox: Path) -> None:
        body = (
            "# Оценка\n\n"
            "<!-- #eq:k -->\n\n"
            "<!-- {.unnumbered} -->\n\n"
            "$$K = 1$$\n\n"
            "Текст после формулы.\n"
        )
        found = _rules(_work(sandbox, body, profile=False))
        assert RULE_PAIR in found
        assert RULE_MARKER in found

    def test_clean_unnumbered(self, sandbox: Path) -> None:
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
            "где $C$ — результат.\n\n"
            "Значения сравниваются с пороговым.\n"
        )
        found = _rules(_work(sandbox, body))
        assert RULE_PAIR not in found
        assert "EQ006" not in found
        assert RULE_COLON not in found
        assert RULE_ORDER not in found
