"""Generate image files in isolated child processes without writing Word elements."""

import re
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from gost_builder.errors import BuildError
from gost_builder.native.figures import PLANTUML, Figure, Prepared, picture
from gost_builder.native.objects import Part
from gost_builder.plantuml_cmd import resolve_plantuml

PLOTS = Path(__file__).resolve().parents[1] / "plots.py"
START = re.compile(r"@start([A-Za-z]+)")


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


@dataclass(frozen=True)
class Renderer:
    """Use physical figure positions for independent paths, including in appendices."""

    src: Path
    images: Path
    prefer_vector: bool

    def pictures(self, parts: list[Part]) -> Iterator[Prepared]:
        """Yield pictures lazily, in the same order as the Word writer."""
        slots = enumerate((part for part in parts if part.is_figure), start=1)
        return map(self.prepare, slots)

    def prepare(self, request: tuple[int, Part]) -> Prepared:
        """Resolve one source snapshot without touching any DOCX state."""
        position, part = request
        return self.render(position, picture(part))

    def render(self, position: int, figure: Figure) -> Prepared:
        """Return the original image or generate a private file at this position."""
        if figure.renderer == "image":
            return Prepared(figure, _require_file(self.src / figure.source, "image"))
        target = self._target(position, figure)
        target.unlink(missing_ok=True)
        if figure.renderer == PLANTUML:
            self._diagram(figure, target)
        else:
            self._plot(figure, target)
        return Prepared(figure, _require_file(target, figure.renderer))

    def _target(self, position: int, figure: Figure) -> Path:
        self.images.mkdir(parents=True, exist_ok=True)
        prefix = "diagram" if figure.renderer == PLANTUML else "plot"
        suffix = "svg" if self.prefer_vector else "png"
        index = str(position).zfill(2)
        return self.images / f"{prefix}_{index}.{suffix}"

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
