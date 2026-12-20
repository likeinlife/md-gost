"""Completions for ``book.toml`` and ``mdlint.toml``."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from gost_core.profile import Profile, WorkType

from gost_lint.lsp.completion_types import Suggestion
from gost_lint.rules import registry

BOOK = "book.toml"
MDLINT = "mdlint.toml"
SECTION = re.compile(r"^\[(?P<header>[^\]]+)\]\s*$")
ASSIGNMENT = re.compile(
    r"^(?P<indent>\s*)(?P<field>[A-Za-z0-9_.-]+)\s*=\s*(?P<quote>[\"']?)(?P<body>[^\"'#]*)$",
)
KEY_PREFIX = re.compile(r"^(?P<indent>\s*)(?P<field>[A-Za-z0-9_.-]*)$")
FIELD = "field"
BODY = "body"
SEVERITIES = ("error", "warning", "off")
BOOLEANS = ("true", "false")
OBJECT_NUMBERING = ("continuous", "section")
BOOL_KEYS = frozenset(
    ("toc", "number_sections", "prefer_vector", "page_break_before_h1", "page_numbers"),
)
BOOK_ROOT = (
    ("chapters", "список глав .md / .docx"),
    ("output", "имя выходного .docx"),
    ("toc", "оглавление"),
    ("toc_depth", "глубина оглавления"),
    ("page_numbers", "номера страниц"),
    ("number_sections", "автонумерация заголовков"),
    ("object_numbering", "сквозная или секционная нумерация объектов"),
    ("prefer_vector", "диаграммы в SVG"),
    ("page_break_before_h1", "разрыв перед заголовком 1 уровня"),
    ("profile", "профиль оформления"),
    ("work_type", "вид письменной работы"),
    ("front", "титул / задание / аннотация ВКР"),
    ("frame", "рамка ГОСТ"),
)
FRONT_KEYS = (
    ("title", "титульный лист (.docx)"),
    ("assignment", "бланк задания (.docx)"),
    ("annotation", "аннотация (.md / .docx)"),
)
FRAME_KEYS = (
    ("author", "разработал"),
    ("checker", "проверил"),
    ("title", "наименование"),
    ("org", "организация"),
    ("designation", "обозначение / шифр"),
    ("sheets", "число листов вручную (по умолчанию Word считает автоматически)"),
    ("first_sheet", "первый лист"),
    ("page_start", "начальный номер страницы"),
)
MDLINT_ROOT = (
    ("skip", "маски файлов вне проверки"),
    ("rules", "глобальные уровни правил"),
    ("paths", "уровни правил по маске пути"),
)


@dataclass(frozen=True)
class TomlBuffer:
    """Opened ``book.toml`` / ``mdlint.toml`` buffer."""

    uri: str
    version: int | None
    path: Path
    text: str


@dataclass(frozen=True)
class TomlText:
    """Opened TOML buffer text with a caret position."""

    path: Path
    lines: list[str]
    line: int
    column: int

    @property
    def current(self) -> str:
        """Return the line under the caret."""
        if self.line >= len(self.lines):
            return ""
        return self.lines[self.line]

    @property
    def before(self) -> str:
        """Return the current line up to the caret."""
        return self.current[: self.column]


@dataclass(frozen=True)
class _ValueEdit:
    """Quoted or bare value replacement on the current line."""

    quote: str
    typed: str
    start: int
    end: int
    closed: bool = False


def toml_suggestions(text: TomlText) -> list[Suggestion]:
    """Return key or value edits for supported md-gost TOML files."""
    name = text.path.name.casefold()
    if name == BOOK:
        return list(_book_entries(text))
    if name == MDLINT:
        return list(_mdlint_entries(text))
    return []


def _book_entries(text: TomlText) -> Iterator[Suggestion]:
    section = _section(text)
    assignment = ASSIGNMENT.match(text.before)
    if assignment and assignment.end() == len(text.before):
        yield from _book_values(text, section, assignment)
        return
    key = KEY_PREFIX.match(text.before)
    if key is not None and _key_ready(text, key):
        yield from _key_choices(_book_table(section), key)


def _mdlint_entries(text: TomlText) -> Iterator[Suggestion]:
    section = _section(text)
    assignment = ASSIGNMENT.match(text.before)
    if assignment and assignment.end() == len(text.before):
        yield from _mdlint_values(text, section, assignment)
        return
    key = KEY_PREFIX.match(text.before)
    if key is None or not _key_ready(text, key):
        return
    yield from _key_choices(_mdlint_table(section), key)
    if _rule_section(section):
        yield from _rule_keys(key)


def _key_ready(text: TomlText, key: re.Match[str]) -> bool:
    trailing = text.current[text.column :].strip()
    return key.end() == len(text.before) and not trailing


def _rule_section(section: str) -> bool:
    return section == "rules" or section.startswith("paths.")


def _section(text: TomlText) -> str:
    for index in range(text.line, -1, -1):
        line = text.lines[index] if index < len(text.lines) else ""
        found = SECTION.match(line.strip())
        if found:
            return found["header"]
    return ""


def _book_table(section: str) -> tuple[tuple[str, str], ...]:
    folded = section.casefold()
    if folded == "front":
        return FRONT_KEYS
    if folded == "frame":
        return FRAME_KEYS
    if folded == "":
        return BOOK_ROOT
    return ()


def _mdlint_table(section: str) -> tuple[tuple[str, str], ...]:
    if section == "":
        return MDLINT_ROOT
    return ()


def _key_choices(
    pairs: tuple[tuple[str, str], ...],
    key: re.Match[str],
) -> Iterator[Suggestion]:
    prefix = key[FIELD].casefold()
    start = key.start(FIELD)
    end = key.end(FIELD)
    for name, detail in pairs:
        if name.casefold().startswith(prefix):
            yield Suggestion(name, detail, name, start, end, filter_text=name)


def _rule_keys(key: re.Match[str]) -> Iterator[Suggestion]:
    prefix = key[FIELD].casefold()
    start = key.start(FIELD)
    end = key.end(FIELD)
    for rule_id, rule in sorted(registry.load_all().items()):
        if rule_id.casefold().startswith(prefix):
            yield Suggestion(rule_id, rule.summary, rule_id, start, end, filter_text=rule_id)


def _book_values(
    text: TomlText,
    _section_name: str,
    assignment: re.Match[str],
) -> Iterator[Suggestion]:
    yield from _enum_values(assignment[FIELD].casefold(), _value_edit(text, assignment))


def _enum_values(name: str, edit: _ValueEdit) -> Iterator[Suggestion]:
    if name == "profile":
        yield from _quoted(Profile.DSTU.value, "профиль ДГТУ 2026", edit)
        return
    if name == "work_type":
        for member in WorkType:
            yield from _quoted(member.value, "вид работы", edit)
        return
    if name == "object_numbering":
        details = ("сквозная", "в пределах раздела (dstu-2026)")
        for option, detail in zip(OBJECT_NUMBERING, details, strict=True):
            yield from _quoted(option, detail, edit)
        return
    if name in BOOL_KEYS and not edit.quote:
        yield from _booleans(edit)


def _booleans(edit: _ValueEdit) -> Iterator[Suggestion]:
    for option in BOOLEANS:
        if option.startswith(edit.typed.casefold()):
            yield Suggestion(
                option,
                "логическое значение",
                option,
                edit.start,
                edit.end,
                filter_text=option,
            )


def _mdlint_values(
    text: TomlText,
    section: str,
    assignment: re.Match[str],
) -> Iterator[Suggestion]:
    if not _rule_section(section):
        return
    edit = _value_edit(text, assignment)
    for option in SEVERITIES:
        yield from _quoted(option, "уровень правила", edit)


def _value_edit(text: TomlText, assignment: re.Match[str]) -> _ValueEdit:
    quote = assignment["quote"]
    start = assignment.start(BODY)
    typed = assignment[BODY]
    if not quote:
        return _ValueEdit("", typed, start, assignment.end(BODY))
    close = text.current[start:].find(quote)
    if close >= 0:
        return _ValueEdit(quote, typed, start, start + close, closed=True)
    return _ValueEdit(quote, typed, start, len(text.current.rstrip()))


def _quoted(literal: str, detail: str, edit: _ValueEdit) -> Iterator[Suggestion]:
    if not literal.casefold().startswith(edit.typed.casefold()):
        return
    yield Suggestion(
        literal,
        detail,
        _insertion(literal, edit),
        edit.start,
        edit.end,
        filter_text=literal,
    )


def _insertion(literal: str, edit: _ValueEdit) -> str:
    if not edit.quote:
        return f'"{literal}"'
    if edit.closed:
        return literal
    return f"{literal}{edit.quote}"
