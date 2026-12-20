"""Generate the editable Word package directly from the shared source tree."""

import sys
from pathlib import Path

from gost_lint.markdown import Document

from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.native import analysis, word, word_styles
from gost_builder.native.body import Body
from gost_builder.native.chapters import Sections
from gost_builder.native.inline import TextWriter
from gost_builder.native.media import Media
from gost_builder.native.writer import Writer


def _images(src: Path, order: ChapterOrder, output: Path) -> Path:
    work = output.parent if order.sources else src / ".md-to-gost"
    images = work / "img"
    images.mkdir(parents=True, exist_ok=True)
    return images


def render(
    src: Path,
    manifest: Manifest,
    documents: dict[Path, Document],
    order: ChapterOrder,
    output: Path,
) -> None:
    """Emit a document in manifest order from the chapter snapshots."""
    sys.stdout.write("==> Rendering DOCX from Markdown AST\n")
    parts, index = analysis.analyze(manifest, order, documents)
    doc = word_styles.new_document(manifest.profile)
    if manifest.toc:
        word.toc(doc, manifest.toc_depth)
    writer = Writer(
        manifest,
        Body(doc, TextWriter(index)),
        Media(src, _images(src, order, output), manifest.prefer_vector),
        Sections(analysis.numbering_root(parts)),
    )
    for part in parts:
        writer.emit(part)
    writer.bibliography()
    doc.save(str(output))
