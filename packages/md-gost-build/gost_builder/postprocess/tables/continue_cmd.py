"""Explicit continue-tables stage: parse --break specs and rewrite a DOCX."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from docx import Document

from gost_builder import lint, validation
from gost_builder.postprocess.tables.continuation import apply_table_splits

BREAK_HINT = "expected TABLE:ROW[,ROW...]"


def continue_tables_docx(path: Path, break_specs: list[str]) -> None:
    """Apply known page-break rows to ``path`` and save it in place."""
    path = path.resolve()
    doc = Document(str(path))
    apply_table_splits(doc, parse_break_specs(break_specs))
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / path.name
        doc.save(str(staged))
        validation.verify_output(staged)
        lint.lint_docx(staged)
        shutil.copymode(path, staged)
        staged.replace(path)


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
