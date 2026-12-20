"""Resolve fenced and external figure attributes."""

from gost_builder.native.listings import code_body
from gost_builder.native.media import Figure
from gost_builder.native.objects import Part


def picture(part: Part, title: str) -> Figure:
    """Pass one complete figure request to the media renderer."""
    block = part.block
    diagram = block.kind == "diagram"
    return Figure(
        block.meta.get("src", ""),
        block.meta.get("renderer", "image"),
        code_body(block) if diagram else "",
        part.caption or title or "Диаграмма",
        part.number,
        {key: block.meta[key] for key in ("width", "height") if key in block.meta},
    )
