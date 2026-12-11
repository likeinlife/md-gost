"""Explicit continue-tables stage: parse --break specs and rewrite a DOCX."""

from __future__ import annotations

from typing import TYPE_CHECKING

from docx import Document

from gost_builder.postprocess.tables.continuation import apply_table_splits

if TYPE_CHECKING:
    from pathlib import Path

BREAK_HINT = "expected TABLE:ROW[,ROW...]"


def continue_tables_docx(path: Path, break_specs: list[str]) -> None:
    """Apply known page-break rows to ``path`` and save it in place."""
    doc = Document(str(path))
    apply_table_splits(doc, parse_break_specs(break_specs))
    doc.save(str(path))


def parse_break_specs(specs: list[str]) -> dict[int, tuple[int, ...]]:
    """Parse CLI ``TABLE:ROW[,ROW...]`` values into a splits mapping."""
    splits: dict[int, list[int]] = {}
    for raw in specs:
        index, rows = _one_break_spec(raw)
        splits.setdefault(index, []).extend(rows)
    return {index: tuple(rows) for index, rows in splits.items()}


def _one_break_spec(raw: str) -> tuple[int, list[int]]:
    table_text, separator, rows_text = raw.partition(":")
    if not separator or not table_text or not rows_text:
        message = f"bad --break {raw!r}, {BREAK_HINT}"
        raise ValueError(message)
    rows = [int(part) for part in rows_text.split(",") if part]
    if not rows:
        message = f"bad --break {raw!r}, {BREAK_HINT}"
        raise ValueError(message)
    return int(table_text), rows
