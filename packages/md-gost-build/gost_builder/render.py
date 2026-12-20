"""Generate the editable Word package directly from the shared source tree."""

import sys
from dataclasses import dataclass
from pathlib import Path

from docx.document import Document as WordDocument
from gost_core.markdown import Document

from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.native import analysis, render_queue, renderers, word, word_styles
from gost_builder.native.body import Body
from gost_builder.native.chapters import Sections
from gost_builder.native.inline import TextWriter
from gost_builder.native.writer import Writer


def publish_images(output: Path, cache: Path) -> None:
    """Expose finished previews only after the staged document passes validation."""
    folder = output.with_suffix(".images")
    if not folder.is_dir() or cache.is_symlink():
        return
    cache.mkdir(exist_ok=True)
    for image in folder.iterdir():
        if image.is_symlink() or not image.is_file():
            continue
        if image.suffix in {".png", ".svg"}:
            image.replace(cache / image.name)


@dataclass(frozen=True)
class RenderSession:
    """Share the checked chapters and execution settings across document parts."""

    src: Path
    documents: dict[Path, Document]
    jobs: int

    def render(self, manifest: Manifest, order: ChapterOrder, output: Path) -> WordDocument:
        """Write Word elements sequentially, consuming images in document order."""
        sys.stdout.write("==> Rendering DOCX from Markdown AST\n")
        plan = analysis.analyze(manifest, order, self.documents)
        doc = word_styles.new_document(manifest.profile)
        if manifest.toc:
            word.toc(doc, manifest.toc_depth)
        renderer = renderers.Renderer(
            self.src,
            output.with_suffix(".images"),
            manifest.prefer_vector,
        )
        with render_queue.pictures(renderer, plan.parts, self.jobs) as pictures:
            writer = Writer(
                manifest,
                Body(doc, TextWriter(plan.index)),
                self.src,
                pictures,
                Sections(plan.root),
            )
            writer.write(plan.parts)
        return doc
