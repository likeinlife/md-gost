"""Complete the type and fields of a structured ``<!-- #bib:… -->`` marker."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from gost_core.bibliography import FIELD, OPTIONAL, REQUIRED, parse_entry
from gost_core.markdown import Document

from gost_lint.lsp.bibliography_templates import DESCRIPTION, entry_snippet, field_snippet
from gost_lint.lsp.completion_templates import template_text
from gost_lint.lsp.completion_types import Suggestion

# Consume just one separator. The next space may belong to an auto-inserted " -->".
MARKER = re.compile(r"^\s*<!--\s*#bib:[\w-]+\s")
TOKEN = re.compile(rf"(?<!\S)(?:{DESCRIPTION}|[a-zA-Z_]*)(?!\S)")
KIND_DETAIL = {
    "book": "книга / ГОСТ",
    "article": "статья",
    "web": "электронный ресурс",
}


@dataclass(frozen=True)
class _Slot:
    """A single editable word, possibly empty, between complete fields."""

    prefix: str
    start: int
    end: int
    kind: str | None
    present: frozenset[str]
    closing: str

    def suggestion(
        self,
        label: str,
        detail: str,
        template: str,
        *,
        snippets: bool,
    ) -> Suggestion:
        """Replace the whole token, including any suffix to the right of the cursor."""
        return Suggestion(
            label,
            detail,
            template_text(template, snippets=snippets) + self.closing,
            self.start,
            self.end,
            snippet=snippets,
            filter_text=f"{DESCRIPTION} {label}" if self.prefix == DESCRIPTION else label,
        )


def marker_at(document: Document, line: int) -> re.Match[str] | None:
    """Recognize an open or closed marker outside code and other literal blocks."""
    if line >= len(document.lines):
        return None
    found = MARKER.match(document.lines[line])
    if found is None or not document.is_prose_position(line, 0):
        return None
    return found


def bibliography_suggestions(
    document: Document,
    line: int,
    column: int,
    *,
    snippets: bool,
) -> list[Suggestion] | None:
    """Return type or field edits when the cursor is inside a ``#bib:`` marker."""
    marker = marker_at(document, line)
    if marker is None:
        return None
    slot = _slot(marker, column)
    if slot is None:
        return None
    if slot.kind is None:
        return list(_kinds(slot, snippets=snippets))
    return list(_fields(slot, slot.kind, snippets=snippets))


def _slot(marker: re.Match[str], column: int) -> _Slot | None:
    offset = marker.end()
    body, close, _ = marker.string[offset:].partition("-->")
    relative = column - offset
    token = next(
        (part for part in TOKEN.finditer(body) if part.start() <= relative <= part.end()),
        None,
    )
    if token is None:
        return None

    # Both sides must be valid independently. A word inside a quoted title
    # leaves an unfinished field to its left, even in an unclosed comment.
    before = body[: token.start()]
    after = body[token.end() :]
    entry = parse_entry(before)
    if (before.strip() and entry is None) or FIELD.sub("", after).strip():
        return None
    prefix = DESCRIPTION if token[0] == DESCRIPTION else body[token.start() : relative].casefold()
    return _Slot(
        prefix,
        offset + token.start(),
        offset + token.end(),
        entry.kind if entry else None,
        frozenset(match["name"] for match in FIELD.finditer(body)),
        " -->" if not close and not after else "",
    )


def _kinds(slot: _Slot, *, snippets: bool) -> Iterator[Suggestion]:
    for kind, required in REQUIRED.items():
        if slot.prefix != DESCRIPTION and not kind.startswith(slot.prefix):
            continue
        fields = ", ".join(required)
        yield slot.suggestion(
            kind,
            f"{KIND_DETAIL[kind]} — {fields}",
            entry_snippet(kind, slot.present),
            snippets=snippets,
        )


def _fields(slot: _Slot, kind: str, *, snippets: bool) -> Iterator[Suggestion]:
    for name in (*REQUIRED[kind], *OPTIONAL[kind]):
        if name in slot.present or not name.startswith(slot.prefix):
            continue
        status = "обязательное" if name in REQUIRED[kind] else "необязательное"
        yield slot.suggestion(
            name,
            f"{status} поле {kind}",
            field_snippet(name),
            snippets=snippets,
        )
