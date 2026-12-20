"""Resolve fenced and external figure attributes."""

from dataclasses import dataclass, field
from pathlib import Path

from gost_core.diagram import is_diagram

from gost_builder.native.listings import code_body
from gost_builder.native.objects import Part

PLANTUML = "plantuml"
IMAGE = "image"


@dataclass(frozen=True)
class Figure:
    """An image or diagram with its resolved label and caption."""

    source: str
    renderer: str
    code: str
    caption: str
    number: str
    attrs: dict[str, str] = field(default_factory=dict)


def renderer_for(part: Part) -> str:
    """Select external tools and identify images that can be inserted as-is."""
    meta = part.block.meta
    source = Path(meta.get("src", ""))
    if is_diagram(source):
        return PLANTUML
    suffix = source.suffix.lower()
    if suffix == ".py":
        return "plot"
    if suffix == ".idef0":
        return "idef0"
    return meta.get("renderer", IMAGE)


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
        renderer_for(part),
        code_body(block) if diagram else "",
        part.caption,
        part.number,
        {key: block.meta[key] for key in ("width", "height") if key in block.meta},
    )
