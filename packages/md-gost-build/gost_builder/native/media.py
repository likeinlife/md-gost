"""Insert a ready picture and its caption in the main Word document."""

from pathlib import Path

from docx.document import Document
from docx.image.exceptions import (
    InvalidImageStreamError,
    UnexpectedEndOfFileError,
    UnrecognizedImageError,
)
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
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


def _picture_style(doc: Document) -> str:
    # Only the last top-level paragraph matters. Avoid wrapping all preceding paragraphs.
    paragraphs = doc.element.body.iterchildren(qn("w:p"), reversed=True)
    previous = next(paragraphs, None)
    if previous is not None and style_name(Paragraph(previous, doc)).startswith("Heading"):
        return "First Paragraph"
    return "Body Text"


def insert_picture(doc: Document, prepared: Prepared, title: str = "") -> None:
    """Resolve fallback captions in the context of the preceding text."""
    figure = prepared.figure
    run = doc.add_paragraph(style=_picture_style(doc)).add_run()
    if prepared.path.suffix.lower() == ".svg":
        insert_svg(doc, run, prepared.path, figure.attrs)
    else:
        _raster(run, prepared.path, figure.attrs)
    caption = figure.caption or title or "Диаграмма"
    doc.add_paragraph(f"Рисунок {figure.number} – {caption}", style="GOSTImageCaption")
