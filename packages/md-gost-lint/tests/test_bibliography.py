"""Structured bibliography markers under the DSTU 2026 profile."""

from pathlib import Path

import pytest
from conftest import rules_found, run_lint

from gost_lint.bibliography import missing_fields, parse_entry

UTF8 = "utf-8"
DSTU = 'profile = "dstu-2026"\nwork_type = "course-paper"\n'
RULE = "BIB004"


def _write_work(directory: Path, body: str, *, profile: bool) -> Path:
    chapter = "chapter.md"
    (directory / chapter).write_text(body, encoding=UTF8)
    options = DSTU if profile else ""
    (directory / "book.toml").write_text(
        f'{options}chapters = ["{chapter}"]\n',
        encoding=UTF8,
    )
    return directory


class TestBibliography:
    def test_parse_rejects_free_text(self) -> None:
        assert parse_entry("Уринцов, А. И. Управление знаниями. — Москва, 2021.") is None
        assert parse_entry('book about something author="X"') is None

    def test_parse_and_missing_web_fields(self) -> None:
        entry = parse_entry('web title="Pandoc" url="https://pandoc.org"')
        assert entry is not None
        assert entry.kind == "web"
        assert missing_fields(entry) == ("accessed",)

    def test_web_missing_accessed(self, sandbox: Path) -> None:
        body = (
            "# Тема\n\n"
            "См. сайт [@bib:site].\n\n"
            '<!-- #bib:site web title="Pandoc" url="https://pandoc.org" -->\n'
        )
        _, issues = run_lint(_write_work(sandbox, body, profile=True))
        bib = [issue for issue in issues if issue["rule"] == RULE]
        assert len(bib) == 1
        assert "accessed" in bib[0]["message"]
        assert "bib:site" in bib[0]["message"]

    def test_free_text_under_profile(self, sandbox: Path) -> None:
        body = (
            "# Тема\n\n"
            "См. книгу [@bib:book].\n\n"
            "<!-- #bib:book Уринцов, А. И. Управление знаниями. — Москва, 2021. -->\n"
        )
        assert RULE not in rules_found(_write_work(sandbox, body, profile=True))

    def test_no_profile_skips_fields(self, sandbox: Path) -> None:
        body = (
            "# Тема\n\n"
            "См. сайт [@bib:site].\n\n"
            '<!-- #bib:site web title="Pandoc" url="https://pandoc.org" -->\n'
        )
        assert RULE not in rules_found(_write_work(sandbox, body, profile=False))

    @pytest.mark.parametrize(
        "marker",
        [
            (
                '<!-- #bib:book book author="И. И. Иванов" title="Книга" '
                'place="Москва" publisher="Наука" year="2024" -->'
            ),
            (
                '<!-- #bib:paper article author="И. И. Иванов" title="Статья" '
                'journal="Журнал" year="2024" -->'
            ),
            (
                '<!-- #bib:site web title="Pandoc" url="https://pandoc.org" '
                'accessed="01.02.2024" -->'
            ),
        ],
    )
    def test_complete_structured_entry(self, sandbox: Path, marker: str) -> None:
        key = _entry_key(marker)
        body = f"# Тема\n\nСм. источник [@{key}].\n\n{marker}\n"
        assert RULE not in rules_found(_write_work(sandbox, body, profile=True))


def _entry_key(marker: str) -> str:
    start = marker.index("#") + 1
    return marker[start:].split(maxsplit=1)[0]
