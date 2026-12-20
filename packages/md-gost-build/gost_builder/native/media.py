"""Generate and embed figures in chapter order independently of visible numbering."""

import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from docx.document import Document
from docx.image.exceptions import (
    InvalidImageStreamError,
    UnexpectedEndOfFileError,
    UnrecognizedImageError,
)
from docx.text.run import Run

from gost_builder.errors import BuildError
from gost_builder.native.media_svg import dimension, insert_svg
from gost_builder.plantuml_cmd import resolve_plantuml
from gost_builder.postprocess.styles import style_name

PLOTS = Path(__file__).resolve().parents[1] / "plots.py"
START = re.compile(r"@start([A-Za-z]+)")
IMAGE_ERRORS = (InvalidImageStreamError, UnexpectedEndOfFileError, UnrecognizedImageError)
PLANTUML = "plantuml"


@dataclass(frozen=True)
class Figure:
    """An image or diagram with its resolved label and caption."""

    source: str
    kind: str
    code: str
    caption: str
    number: str
    attrs: dict[str, str] = field(default_factory=dict)

    @property
    def renderer(self) -> str:
        """Determine the renderer for an external diagram or an inline block."""
        suffix = Path(self.source).suffix.lower()
        if suffix in {".puml", ".iuml"}:
            return PLANTUML
        if suffix == ".py":
            return "plot"
        if suffix == ".idef0":
            return "idef0"
        return self.kind


def _require_file(path: Path, kind: str) -> Path:
    if not path.is_file():
        message = f"{kind} file not found: {path}"
        raise BuildError(message)
    return path


def _diagram_text(source: Path | None, code: str) -> str:
    if source:
        original = _require_file(source, "diagram").read_text(encoding="utf-8")
        start = START.search(original)
        kind = start[1] if start else "uml"
        return f"@start{kind}\n!include {source}\n@end{kind}\n"
    if START.search(code):
        return code
    return f"@startuml\n{code}\n@enduml\n"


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


@dataclass
class Media:
    """Keep render indices unique even when appendix numbering restarts."""

    src: Path
    images: Path
    prefer_vector: bool
    _sequence: int = field(default=0, init=False)

    def add(self, doc: Document, figure: Figure) -> None:
        """Append an inline picture and its numbered caption."""
        self._sequence += 1
        path = self._path(figure)
        paragraphs = doc.paragraphs
        style = "Body Text"
        if paragraphs and style_name(paragraphs[-1]).startswith("Heading"):
            style = "First Paragraph"
        run = doc.add_paragraph(style=style).add_run()
        if path.suffix.lower() == ".svg":
            insert_svg(doc, run, path, figure.attrs)
        else:
            _raster(run, path, figure.attrs)
        doc.add_paragraph(f"Рисунок {figure.number} – {figure.caption}", style="GOSTImageCaption")

    def _path(self, figure: Figure) -> Path:
        if figure.renderer == "image":
            return _require_file(self.src / figure.source, "image")
        self.images.mkdir(parents=True, exist_ok=True)
        prefix = "diagram" if figure.renderer == PLANTUML else "plot"
        suffix = "svg" if self.prefer_vector else "png"
        index = str(self._sequence).zfill(2)
        target = self.images / f"{prefix}_{index}.{suffix}"
        # A renderer can exit successfully without writing an image.
        target.unlink(missing_ok=True)
        if figure.renderer == PLANTUML:
            self._diagram(figure, target)
        else:
            self._plot(figure, target)
        return _require_file(target, figure.renderer)

    def _diagram(self, figure: Figure, target: Path) -> None:
        path = target.with_suffix(".puml")
        source = self.src / figure.source if figure.source else None
        path.write_text(_diagram_text(source, figure.code), encoding="utf-8")
        launcher = resolve_plantuml()
        kind = target.suffix[1:]
        command = [launcher.command, *launcher.prefix, "-charset", "UTF-8"]
        command.extend([f"-t{kind}", "-o", str(self.images)])
        command.append(str(path))
        self._run(command, path)

    def _plot(self, figure: Figure, target: Path) -> None:
        if figure.source:
            source = _require_file(self.src / figure.source, "plot")
        else:
            source = target.with_suffix(".idef0" if figure.renderer == "idef0" else ".py")
            source.write_text(figure.code, encoding="utf-8")
        command = [sys.executable, str(PLOTS), str(source), str(target)]
        self._run(command, source)

    def _run(self, command: list[str], path: Path) -> None:
        completed = subprocess.run(command, cwd=self.src, check=False)  # noqa: S603
        if completed.returncode:
            message = f"failed to render {path}"
            raise BuildError(message)
