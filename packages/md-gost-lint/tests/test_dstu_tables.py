"""DSTU table numbering and full/short cross-reference forms."""

from pathlib import Path

from conftest import rules_found

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
MANIFEST = 'profile = "dstu-2026"\nwork_type = "course-paper"\nchapters = ["chapter.md"]\n'
STYLE006 = "STYLE006"
STYLE002 = "STYLE002"
STYLE009 = "STYLE009"


def _work(sandbox: Path, body: str, *, profile: bool = True) -> Path:
    options = MANIFEST if profile else 'chapters = ["chapter.md"]\n'
    (sandbox / "book.toml").write_text(options, encoding=UTF8)
    text = f"# Тема\n\n## Раздел\n\n{body}\n"
    (sandbox / CHAPTER).write_text(text, encoding=UTF8)
    return sandbox


def _rules(target: Path) -> set[str]:
    return rules_found(target, NO_CONFIG)


class TestStyle006Profile:
    def test_stub_numbering_silent(self, sandbox: Path) -> None:
        body = (
            "Показатели в таблице [@tbl:stub].\n\n"
            "<!-- #tbl:stub Показатели -->\n\n"
            "| Наименование показателя | Значение |\n|---|---|\n"
            "| 1 Плотность | 75 |\n"
            "| 2 Сжимаемость | 20 |\n\n"
            "Итог раздела.\n"
        )
        assert STYLE006 not in _rules(_work(sandbox, body))

    def test_order_column_reported(self, sandbox: Path) -> None:
        body = (
            "Стадии в таблице [@tbl:order].\n\n"
            "<!-- #tbl:order Стадии -->\n\n"
            "| № п/п | Стадия | Содержание |\n|---|---|---|\n"
            "| 1 | Первая | Обследование |\n"
            "| 2 | Вторая | Проектирование |\n\n"
            "Итог раздела.\n"
        )
        assert STYLE006 in _rules(_work(sandbox, body))

    def test_absent_profile_keeps_legacy(self, sandbox: Path) -> None:
        body = (
            "Стадии в таблице [@tbl:num].\n\n"
            "<!-- #tbl:num Стадии -->\n\n"
            "| Стадия | Содержание |\n|---|---|\n"
            "| 1. Первая | Обследование |\n"
            "| 2. Вторая | Проектирование |\n\n"
            "Итог раздела.\n"
        )
        assert STYLE006 in _rules(_work(sandbox, body, profile=False))
        assert STYLE006 not in _rules(_work(sandbox, body, profile=True))


class TestCrossRefs:
    def test_short_first_mention(self, sandbox: Path) -> None:
        body = (
            "Схема приведена на рис. [@fig:demo].\n\n![Схема](a.png){#fig:demo}\n\nИтог раздела.\n"
        )
        assert STYLE009 in _rules(_work(sandbox, body))

    def test_repeat_paren_allowed(self, sandbox: Path) -> None:
        body = (
            "Схема приведена на рисунке [@fig:demo].\n\n"
            "![Схема](a.png){#fig:demo}\n\n"
            "Фрагмент (см. рис. [@fig:demo]) уточняет вход.\n\n"
            "Итог раздела.\n"
        )
        found = _rules(_work(sandbox, body))
        assert STYLE002 not in found
        assert STYLE009 not in found

    def test_absent_profile_keeps_paren_warning(self, sandbox: Path) -> None:
        body = (
            "Схема приведена на рисунке [@fig:demo].\n\n"
            "![Схема](a.png){#fig:demo}\n\n"
            "Фрагмент (см. рис. [@fig:demo]) уточняет вход.\n\n"
            "Итог раздела.\n"
        )
        assert STYLE002 in _rules(_work(sandbox, body, profile=False))
