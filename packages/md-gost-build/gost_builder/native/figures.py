"""Resolve fenced and external figure attributes."""

from dataclasses import dataclass, field
from pathlib import Path

from gost_builder.native.listings import code_body
from gost_builder.native.objects import Part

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


@dataclass(frozen=True)
class Prepared:
    """Bind the resolved source and display attributes to the file to embed."""

    figure: Figure
    path: Path


def picture(part: Part) -> Figure:
    """Pass one complete figure request to the media renderer."""
    block = part.block
    diagram = block.kind == "diagram"
    return Figure(
        block.meta.get("src", ""),
        block.meta.get("renderer", "image"),
        code_body(block) if diagram else "",
        part.caption,
        part.number,
        {key: block.meta[key] for key in ("width", "height") if key in block.meta},
    )
