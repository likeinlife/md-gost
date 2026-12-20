"""Structured ``#bib:`` entries for the DSTU 2026 profile.

Free-text markers stay unchanged. A marker is structured only when its body
starts with a supported type name and the rest is ``field="value"`` pairs.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import MappingProxyType

REQUIRED = MappingProxyType(
    {
        "book": ("author", "title", "place", "publisher", "year"),
        "article": ("author", "title", "journal", "year"),
        "web": ("title", "url", "accessed"),
    },
)
OPTIONAL = MappingProxyType(
    {
        "book": ("pages", "isbn"),
        "article": ("volume", "issue", "pages", "doi"),
        "web": ("author", "site"),
    },
)
FIELD = re.compile(r'\s+(?P<name>[a-z_]+)="(?P<value>[^"]*)"')
STRUCTURED = re.compile(
    r"^(?P<kind>book|article|web)(?P<body>(?:\s+[a-z]+=\"[^\"]*\")*)\s*$",
)


@dataclass(frozen=True)
class BibEntry:
    """A typed bibliography marker with parsed fields."""

    kind: str
    fields: MappingProxyType[str, str]


def parse_entry(text: str) -> BibEntry | None:
    """Return a structured entry, or ``None`` for free-text markers."""
    match = STRUCTURED.fullmatch(text.strip())
    if match is None:
        return None
    return BibEntry(match["kind"], MappingProxyType(_fields(match["body"])))


def missing_fields(entry: BibEntry) -> tuple[str, ...]:
    """Return required field names that the entry does not provide."""
    fields = entry.fields
    required = REQUIRED[entry.kind]
    return tuple(name for name in required if not fields.get(name))


def _fields(body: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for found in FIELD.finditer(body):
        parsed[found["name"]] = found["value"]
    return parsed
