"""Keep Markdown in one Pandoc run and mark the positions of native Word chapters."""

from dataclasses import dataclass, field
from pathlib import Path

from lxml import etree
from lxml.etree import _Element as Element

from gost_builder.frame.sections import word_tag
from gost_builder.manifest import Manifest
from gost_builder.ooxml import WORD_NAMESPACE


def _chapter_path(src: Path, name: str) -> Path:
    path = Path(name)
    if path.is_absolute():
        return path
    return src / name


def _marker(index: int) -> Element:
    paragraph = etree.Element(word_tag("p"), nsmap={"w": WORD_NAMESPACE})
    properties = etree.SubElement(paragraph, word_tag("pPr"))
    style = etree.SubElement(properties, word_tag("pStyle"))
    style.set(word_tag("val"), f"MDGostInsert{index}")
    return paragraph


@dataclass
class ChapterOrder:
    """Use markers outside Pandoc for inserts before its TOC or after its bibliography."""

    sources: list[Path] = field(default_factory=list)
    inputs: list[Path] = field(default_factory=list)
    leading: list[int] = field(default_factory=list)
    trailing: list[int] = field(default_factory=list)

    @classmethod
    def prepare(
        cls,
        src: Path,
        chapters: list[str],
        work: Path,
        manifest: Manifest | None = None,
    ) -> "ChapterOrder":
        """Write a raw OpenXML placeholder only for inserts between Markdown chapters."""
        if manifest is not None:
            # Imported lazily: front_render renders through this module.
            from gost_builder.front_render import chapters_with_annotation  # noqa: PLC0415

            chapters = chapters_with_annotation(src, manifest, work)
        order = cls()
        for name in chapters:
            path = _chapter_path(src, name)
            if path.suffix.lower() == ".docx":
                indices = order.trailing if order.inputs else order.leading
                indices.append(len(order.sources))
                order.sources.append(path)
            else:
                order._flush_markers(work)
                order.inputs.append(path)
        return order

    def mark_edges(self, body: Element) -> None:
        """Place exterior inserts around all generated content, including the TOC."""
        for offset, index in enumerate(self.leading):
            body.insert(offset, _marker(index))
        for index in self.trailing:
            body.insert(len(body) - 1, _marker(index))

    def _flush_markers(self, work: Path) -> None:
        for index in self.trailing:
            marker_file = work / f"insert-{index}.md"
            xml = etree.tostring(_marker(index), encoding="unicode")
            marker_file.write_text(f"```{{=openxml}}\n{xml}\n```\n", encoding="utf-8")
            self.inputs.append(marker_file)
        self.trailing.clear()
