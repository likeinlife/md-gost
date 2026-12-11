"""Structured ``#bib:`` type and field completions."""

from pathlib import Path

from gost_lint.lsp.completion_bibliography import bibliography_suggestions
from gost_lint.lsp.completion_markup import markup_suggestions
from gost_lint.lsp.completion_types import Suggestion
from gost_lint.lsp.titles import title_for
from gost_lint.markdown import Document

CURSOR = "◊"
CHAPTER = Path("references.md")


def _document(marked: str) -> Document:
    return Document.from_text(CHAPTER, CHAPTER.parent, marked.replace(CURSOR, ""))


def _choices(marked: str, *, snippets: bool = False) -> list[Suggestion]:
    before = marked.partition(CURSOR)[0]
    document = _document(marked)
    line = before.count("\n")
    column = len(before.rsplit("\n", 1)[-1])
    found = bibliography_suggestions(document, line, column, snippets=snippets)
    assert found is not None
    return found


def _apply(marked: str, choice: Suggestion) -> str:
    line = marked[: marked.index(CURSOR)].count("\n")
    lines = marked.replace(CURSOR, "").split("\n")
    previous = lines[line]
    prefix = previous[: choice.start]
    suffix = previous[choice.end :]
    lines[line] = prefix + choice.text + suffix
    return "\n".join(lines)


class TestBibliographyCompletion:
    def test_kinds_after_key(self) -> None:
        labels = {choice.label for choice in _choices("<!-- #bib:gost ◊-->")}
        assert labels == {"book", "article", "web"}

    def test_kind_prefix(self) -> None:
        choice = _choices("<!-- #bib:gost b◊-->")[0]
        assert choice.label == "book"
        assert 'author=""' in _apply("<!-- #bib:gost b◊-->", choice)

    def test_missing_fields(self) -> None:
        marked = '<!-- #bib:gost book author="А" ◊-->'
        labels = {choice.label for choice in _choices(marked)}
        assert labels == {"title", "place", "publisher", "year"}
        assert "author" not in labels

    def test_field_prefix(self) -> None:
        marked = '<!-- #bib:site web title="T" u◊-->'
        choice = _choices(marked)[0]
        assert choice.label == "url"
        assert _apply(marked, choice) == '<!-- #bib:site web title="T" url=""-->'

    def test_outside_marker_is_silent(self) -> None:
        document = _document("Текст ◊")
        assert bibliography_suggestions(document, 0, 6, snippets=False) is None

    def test_structured_templates(self) -> None:
        document = _document("bib-book")
        choices = markup_suggestions(document, [document], 0, 8, snippets=False)
        labels = {choice.label for choice in choices}
        assert "Источник book" in labels
        book = next(choice for choice in choices if choice.label == "Источник book")
        assert 'book author=""' in book.text

    def test_hover_title_for_structured_entry(self) -> None:
        document = _document(
            '<!-- #bib:gost book author="ГОСТ" title="Описание" '
            'place="Москва" publisher="Стандартинформ" year="2018" -->',
        )
        block = document.of_kind("bib_marker")[0]
        assert title_for(document, block) == "book: ГОСТ, Описание (2018)"
