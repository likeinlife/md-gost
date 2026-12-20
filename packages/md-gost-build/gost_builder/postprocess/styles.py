"""Resolve paragraph style names once per document part and formatting pass."""

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar

from docx.text.paragraph import Paragraph

Names = dict[tuple[object, str | None], str]
_NAMES: ContextVar[Names | None] = ContextVar("style_names", default=None)


@contextmanager
def cached_style_names() -> Generator[None, None, None]:
    """Limit the lifetime of style lookups to one postprocessing run."""
    token = _NAMES.set({})
    try:
        yield
    finally:
        _NAMES.reset(token)


def style_name(paragraph: Paragraph) -> str:
    """Respect the document default when a paragraph has no explicit style."""
    names = _NAMES.get()
    if names is None:
        return _read_name(paragraph)
    key = paragraph.part, paragraph._p.style
    if key not in names:
        names[key] = _read_name(paragraph)
    return names[key]


def _read_name(paragraph: Paragraph) -> str:
    style = paragraph.style
    return (style.name or "") if style else ""
