"""Generate the editable Word package directly from the shared source tree."""

import sys
from pathlib import Path

from gost_core.markdown import Document

from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.native import analysis, word, word_styles
from gost_builder.native.body import Body
from gost_builder.native.chapters import Sections
from gost_builder.native.inline import TextWriter
from gost_builder.native.media import Media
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


def render(
    src: Path,
    manifest: Manifest,
    documents: dict[Path, Document],
    order: ChapterOrder,
    output: Path,
) -> None:
    """Emit a document in manifest order from the chapter snapshots."""
    sys.stdout.write("==> Rendering DOCX from Markdown AST\n")
    plan = analysis.analyze(manifest, order, documents)
    doc = word_styles.new_document(manifest.profile)
    if manifest.toc:
        word.toc(doc, manifest.toc_depth)
    writer = Writer(
        manifest,
        Body(doc, TextWriter(plan.index)),
        Media(src, output.with_suffix(".images"), manifest.prefer_vector),
        Sections(plan.root),
    )
    for part in plan.parts:
        writer.emit(part)
    writer.bibliography()
    doc.save(str(output))
