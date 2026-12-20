"""Structured ``#bib:`` type and field completions."""

from pathlib import Path

import pytest

from gost_lint.lsp.completion_bibliography import bibliography_suggestions
from gost_lint.lsp.completion_markup import markup_suggestions
from gost_lint.lsp.completion_types import Suggestion
from gost_lint.lsp.titles import title_for
from gost_lint.markdown import Document

CURSOR = "◊"
CHAPTER = Path("references.md")
MARKED = "marked"
WEB = 'web title="" url="" accessed=""'


def _document(marked: str) -> Document:
    return Document.from_text(CHAPTER, CHAPTER.parent, marked.replace(CURSOR, ""))


def _choices(marked: str, *, snippets: bool = False) -> list[Suggestion]:
    before = marked.partition(CURSOR)[0]
    document = _document(marked)
    line = before.count("\n")
    column = len(before.rsplit("\n", 1)[-1])
    return bibliography_suggestions(document, line, column, snippets=snippets) or []


def _apply(marked: str, choice: Suggestion) -> str:
    line = marked[: marked.index(CURSOR)].count("\n")
    lines = marked.replace(CURSOR, "").split("\n")
    previous = lines[line]
    prefix = previous[: choice.start]
    suffix = previous[choice.end :]
    lines[line] = prefix + choice.text + suffix
    return "\n".join(lines)


class TestBibliographyCompletion:
    @pytest.mark.parametrize(
        MARKED,
        ["<!-- #bib:gost ◊-->", "<!-- #bib:gost ◊ -->", "  <!-- #bib:гост-1 ◊"],
    )
    def test_kinds_after_key(self, marked: str) -> None:
        labels = {choice.label for choice in _choices(marked)}
        assert labels == {"book", "article", "web"}

    @pytest.mark.parametrize(
        MARKED,
        [
            "<!-- #bib:site ◊ -->",
            "<!-- #bib:site w◊",
            "<!-- #bib:site ◊Описание источника -->",
            "<!-- #bib:site Описание источника◊ -->",
        ],
    )
    def test_insert_kind(self, marked: str) -> None:
        choice = next(option for option in _choices(marked) if option.label == "web")
        assert _apply(marked, choice) == f"<!-- #bib:site {WEB} -->"

    def test_kind_prefix(self) -> None:
        choice = _choices("<!-- #bib:gost b◊-->")[0]
        assert choice.label == "book"
        assert 'author=""' in _apply("<!-- #bib:gost b◊-->", choice)

    def test_reuse_existing_fields(self) -> None:
        marked = '<!-- #bib:site w◊eb title="Сайт" -->'
        choice = _choices(marked, snippets=True)[0]
        assert choice.snippet
        assert _apply(marked, choice) == (
            '<!-- #bib:site web url="${1:}" accessed="${2:}" title="Сайт" -->'
        )


class TestFieldCompletion:
    def test_missing_fields(self) -> None:
        marked = '<!-- #bib:gost book author="А" ◊-->'
        labels = {choice.label for choice in _choices(marked)}
        assert labels == {"title", "place", "publisher", "year", "pages", "isbn"}

    def test_article_fields_between_values(self) -> None:
        marked = '<!-- #bib:paper article author="А" ◊ title="Т" pages="5" -->'
        choices = {choice.label: choice for choice in _choices(marked, snippets=True)}
        assert set(choices) == {"journal", "year", "volume", "issue", "doi"}
        assert "обязательное" in choices["journal"].detail
        assert "необязательное" in choices["doi"].detail
        assert choices["doi"].text == 'doi="${1:}"'

    def test_web_fields_in_open_comment(self) -> None:
        marked = '<!-- #bib:site web title="Сайт" ◊'
        assert {choice.label for choice in _choices(marked)} == {
            "url",
            "accessed",
            "author",
            "site",
        }

    def test_field_prefix(self) -> None:
        marked = '<!-- #bib:site web title="T" u◊-->'
        choice = _choices(marked)[0]
        assert choice.label == "url"
        assert _apply(marked, choice) == '<!-- #bib:site web title="T" url=""-->'


class TestMarkerContext:
    def test_outside_marker_is_silent(self) -> None:
        document = _document("Текст ◊")
        assert bibliography_suggestions(document, 0, 6, snippets=False) is None

    @pytest.mark.parametrize(
        MARKED,
        [
            "<!-- #bib:◊ -->",
            "<!-- #bib:key◊ -->",
            "<!-- #bib:key Автор книги ◊ -->",
            "<!-- #bib:key book about ◊ -->",
            '<!-- #bib:key book title="Глава ◊" -->',
            '<!-- #bib:key book title="Глава ◊',
            '<!-- #bib:key book ti◊tle="Книга" -->',
            "<!-- #bib:key web -->◊",
            "~~~md\n<!-- #bib:key ◊-->\n~~~",
        ],
    )
    def test_skip_non_slots(self, marked: str) -> None:
        assert not _choices(marked)

    def test_structured_templates(self) -> None:
        document = _document("bib-book")
        choices = markup_suggestions(document, [document], 0, 8, snippets=False)
        labels = {choice.label for choice in choices}
        assert "Источник book" in labels
        book = next(choice for choice in choices if choice.label == "Источник book")
        assert 'book author=""' in book.text

    @pytest.mark.parametrize("prefix", ["bib", "источник"])
    def test_template_choices(self, prefix: str) -> None:
        document = _document(prefix)
        choices = markup_suggestions(document, [document], 0, len(prefix), snippets=True)
        by_label = {choice.label: choice for choice in choices}
        assert set(by_label) == {"Источник", "Источник book", "Источник article", "Источник web"}
        assert by_label["Источник web"].text == (
            '<!-- #bib:${1:web} web title="${2:}" url="${3:}" accessed="${4:}" -->'
        )

    def test_hover_title_for_structured_entry(self) -> None:
        document = _document(
            '<!-- #bib:gost book author="ГОСТ" title="Описание" '
            'place="Москва" publisher="Стандартинформ" year="2018" -->',
        )
        block = document.of_kind("bib_marker")[0]
        assert title_for(document, block) == "book: ГОСТ, Описание (2018)"
