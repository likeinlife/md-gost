"""Completions for ``book.toml`` and ``mdlint.toml``."""

from pathlib import Path

from gost_lint.lsp.completion_toml import TomlText, toml_suggestions
from gost_lint.lsp.completion_types import Suggestion

CURSOR = "◊"
BOOK = "book.toml"
MDLINT = "mdlint.toml"


def _choices(path: str, marked: str) -> list[Suggestion]:
    before = marked.partition(CURSOR)[0]
    lines = marked.replace(CURSOR, "").split("\n")
    line = before.count("\n")
    column = len(before.rsplit("\n", 1)[-1])
    return toml_suggestions(TomlText(Path(path), lines, line, column))


def _labels(path: str, marked: str) -> set[str]:
    return {choice.label for choice in _choices(path, marked)}


def _apply(path: str, marked: str, label: str) -> str:
    selected = next(choice for choice in _choices(path, marked) if choice.label == label)
    line_no = marked.index(CURSOR)
    line = marked[:line_no].count("\n")
    lines = marked.replace(CURSOR, "").split("\n")
    previous = lines[line]
    lines[line] = previous[: selected.start] + selected.text + previous[selected.end :]
    return "\n".join(lines)


class TestBookToml:
    def test_root_keys(self) -> None:
        assert _labels(BOOK, "pro◊") == {"profile"}
        assert "object_numbering" in _labels(BOOK, "object_◊")

    def test_profile_value(self) -> None:
        assert _apply(BOOK, 'profile = "◊', "dstu-2026") == 'profile = "dstu-2026"'

    def test_work_type_values(self) -> None:
        assert _labels(BOOK, 'work_type = "course-◊') == {"course-project", "course-paper"}

    def test_object_numbering(self) -> None:
        assert _labels(BOOK, 'object_numbering = "◊') == {"continuous", "section"}

    def test_front_and_frame_keys(self) -> None:
        assert _labels(BOOK, "[front]\nti◊") == {"title"}
        assert _labels(BOOK, "[frame]\ndes◊") == {"designation"}

    def test_boolean_without_quotes(self) -> None:
        assert _apply(BOOK, "toc = t◊", "true") == "toc = true"

    def test_ignores_other_toml(self) -> None:
        assert not _choices("pyproject.toml", "name = ◊")


class TestMdlintToml:
    def test_root_keys(self) -> None:
        assert "rules" in _labels(MDLINT, "ru◊")

    def test_rule_ids(self) -> None:
        labels = _labels(MDLINT, "[rules]\nSTRUCT01◊")
        assert "STRUCT010" in labels
        assert all(label.startswith("STRUCT01") for label in labels)

    def test_severity_values(self) -> None:
        assert _labels(MDLINT, '[rules]\nSTRUCT010 = "wa◊') == {"warning"}

    def test_path_section_rules(self) -> None:
        labels = _labels(MDLINT, '[paths."examples/markup/*"]\nBIB00◊')
        assert {"BIB001", "BIB002", "BIB003", "BIB004"} <= labels
