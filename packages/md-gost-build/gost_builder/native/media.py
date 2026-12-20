"""Insert a ready picture and its caption in the main Word document."""

from pathlib import Path

from docx.document import Document
from docx.image.exceptions import (
    InvalidImageStreamError,
    UnexpectedEndOfFileError,
    UnrecognizedImageError,
)
from docx.text.run import Run

from gost_builder.errors import BuildError
from gost_builder.native.figures import Prepared
from gost_builder.native.media_svg import dimension, insert_svg
from gost_builder.postprocess.styles import style_name

IMAGE_ERRORS = (InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError)


def _raster(run: Run, path: Path, attrs: dict[str, str]) -> None:
    try:
        run.add_picture(
            str(path),
            width=dimension(attrs.get("width", "")),
            height=dimension(attrs.get("height", "")),
        )
    except IMAGE_ERRORS as exc:
        message = f"invalid image file: {path}"
        raise BuildError(message) from exc


def insert_picture(doc: Document, prepared: Prepared, title: str = "") -> None:
    """Resolve fallback captions in the context of the preceding text."""
    figure = prepared.figure
    paragraphs = doc.paragraphs
    style = "Body Text"
    if paragraphs and style_name(paragraphs[-1]).startswith("Heading"):
        style = "First Paragraph"
    run = doc.add_paragraph(style=style).add_run()
    if prepared.path.suffix.lower() == ".svg":
        insert_svg(doc, run, prepared.path, figure.attrs)
    else:
        _raster(run, prepared.path, figure.attrs)
    caption = figure.caption or title or "Диаграмма"
    doc.add_paragraph(f"Рисунок {figure.number} – {caption}", style="GOSTImageCaption")
