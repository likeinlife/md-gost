"""Completions inside ``<!-- #bib:… -->`` markers for structured DSTU entries."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from gost_lint.bibliography import FIELD, REQUIRED
from gost_lint.lsp.completion_types import Suggestion
from gost_lint.markdown import Document

MARKER = re.compile(
    r"^(?P<head><!--\s*#bib:(?P<key>[\w-]*)\s*)(?P<body>.*?)(?P<close>-->)?\s*$",
)
KIND_HEAD = re.compile(r"^(?P<kind>[a-z_]*)(?=(?:\s|$))")
NAME_TAIL = re.compile(r"[a-z_]*")
NAME_ENDING = re.compile(r"[a-z_]*$")
KINDS = tuple(REQUIRED)
KIND_DETAIL = {
    "book": "книга / ГОСТ",
    "article": "статья",
    "web": "электронный ресурс",
}


@dataclass(frozen=True)
class _Slot:
    """Editable token inside a bibliography marker body."""

    prefix: str
    start: int
    end: int
    kind: str | None
    present: frozenset[str]


def bibliography_suggestions(
    document: Document,
    line: int,
    column: int,
    *,
    snippets: bool,
) -> list[Suggestion] | None:
    """Return type or field edits when the cursor is inside a ``#bib:`` marker."""
    slot = _slot_at(document, line, column)
    if slot is None:
        return None
    if slot.kind is None:
        return list(_kinds(slot, snippets=snippets))
    return list(_fields(slot, snippets=snippets))


def _slot_at(document: Document, line: int, column: int) -> _Slot | None:
    if line >= len(document.lines):
        return None
    found = MARKER.match(document.lines[line])
    if found is None:
        return None
    body_start = found.start("body")
    if column < body_start or column > found.end("body"):
        return None
    return _slot(found["body"], body_start, column)


def _slot(body: str, offset: int, column: int) -> _Slot | None:
    relative = column - offset
    if relative < 0 or relative > len(body):
        return None
    head = KIND_HEAD.match(body)
    if head is None:
        return None
    kind_end = head.end("kind")
    kind = head["kind"]
    if relative <= kind_end:
        return _Slot(kind[:relative], offset, offset + kind_end, None, frozenset())
    if kind not in REQUIRED:
        return None
    return _field_slot(body, offset, relative, kind)


def _field_slot(body: str, offset: int, relative: int, kind: str) -> _Slot | None:
    before = body[:relative]
    start, prefix = _prefix(before, offset, relative)
    if start is None:
        return None
    tail = NAME_TAIL.match(body, relative)
    end = offset + (relative if tail is None else tail.end())
    present = frozenset(match["name"] for match in FIELD.finditer(body))
    return _Slot(prefix, start, end, kind, present)


def _prefix(before: str, offset: int, relative: int) -> tuple[int | None, str]:
    if before and before[-1] not in " \t":
        token = NAME_ENDING.search(before)
        if token is None or not token.group(0):
            return None, ""
        return offset + token.start(), token.group(0)
    return offset + relative, ""


def _kinds(slot: _Slot, *, snippets: bool) -> Iterator[Suggestion]:
    folded = slot.prefix.casefold()
    for kind in KINDS:
        if kind.startswith(folded):
            yield Suggestion(
                kind,
                KIND_DETAIL[kind],
                _kind_text(kind, snippets=snippets),
                slot.start,
                slot.end,
                snippet=snippets,
                filter_text=kind,
            )


def _fields(slot: _Slot, *, snippets: bool) -> Iterator[Suggestion]:
    kind = slot.kind
    if kind is None:
        return
    folded = slot.prefix.casefold()
    for index, name in enumerate(REQUIRED[kind]):
        if name in slot.present or not name.startswith(folded):
            continue
        text = _field_snippet(name, index + 1) if snippets else f'{name}=""'
        yield Suggestion(
            name,
            f"поле {kind}",
            text,
            slot.start,
            slot.end,
            snippet=snippets,
            filter_text=name,
        )


def _kind_text(kind: str, *, snippets: bool) -> str:
    fields = REQUIRED[kind]
    if snippets:
        rendered = [_field_snippet(name, index + 1) for index, name in enumerate(fields)]
        joined = " ".join(rendered)
    else:
        joined = " ".join(f'{name}=""' for name in fields)
    return f"{kind} {joined}"


def _field_snippet(name: str, index: int) -> str:
    return f'{name}="${{{index}:}}"'
