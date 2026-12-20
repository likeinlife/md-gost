"""Preserve literal code, external listing ranges and captions."""

import re
from pathlib import Path

from docx.document import Document
from gost_core.markdown import Block

from gost_builder.errors import BuildError
from gost_builder.native.objects import Part


def code_body(block: Block) -> str:
    """Reject incomplete fences during output while allowing partial editor input."""
    if not block.meta["closed"]:
        message = "Unclosed code fence"
        raise BuildError(message)
    return "\n".join(block.meta["body"])


def _external(path: Path, selection: str) -> str:
    if not path.is_file():
        message = f"listing file not found: {path}"
        raise BuildError(message)
    source = path.read_text(encoding="utf-8")
    if not selection:
        return source.rstrip()
    lines = source.splitlines()
    first, last = _line_range(selection)
    if first < 1 or last < first or first > len(lines):
        message = f"Invalid listing range {selection} in {path}"
        raise BuildError(message)
    return "\n".join(lines[first - 1 : last]).rstrip()


def _line_range(selection: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", selection)
    if not match:
        message = f'lines="{selection}" is not a range like "10-25"'
        raise BuildError(message)
    return int(match[1]), int(match[2])


def _source(src: Path, block: Block, filename: str) -> str:
    code = code_body(block)
    selection = block.meta.get("lines", "")
    if filename and code:
        message = f"listing {filename}: both file and body supplied, keep one of them"
        raise BuildError(message)
    if selection and not filename:
        message = "lines requires file, there is nothing to cut"
        raise BuildError(message)
    if filename:
        return _external(src / filename, selection)
    return code


def listing(doc: Document, src: Path, part: Part, title: str) -> None:
    """Write a numbered listing or a plain unnumbered code block."""
    filename = part.block.meta.get("src", "")
    code = _source(src, part.block, filename)
    if part.number:
        caption = part.caption or Path(filename).name or title or "Листинг"
        doc.add_paragraph(f"Листинг {part.number} – {caption}", style="GOSTListingCaption")
    doc.add_paragraph(code, style="Source Code")
