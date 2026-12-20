"""Turn a Markdown annotation into a DOCX sheet that precedes the TOC."""

from dataclasses import replace
from pathlib import Path

from gost_core.markdown import Document

from gost_builder.front import MARKDOWN, Front
from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.postprocess.document import postprocess
from gost_builder.render import render

ANNOTATION_DOC = "annotation.docx"


def chapters_with_annotation(
    src: Path,
    manifest: Manifest,
    work: Path,
    documents: dict[Path, Document],
) -> list[str]:
    """Replace a Markdown annotation with a rendered DOCX in the chapter list."""
    front = manifest.front
    if not isinstance(front, Front) or not _is_markdown(front):
        return list(manifest.chapters)
    destination = work / ANNOTATION_DOC
    _render(src, manifest, front.annotation, destination, documents)
    chapters = list(manifest.chapters)
    chapters[chapters.index(front.annotation)] = str(destination.resolve())
    return chapters


def _is_markdown(front: Front) -> bool:
    return Path(front.annotation).suffix.lower() == MARKDOWN


def _render(
    src: Path,
    manifest: Manifest,
    name: str,
    destination: Path,
    documents: dict[Path, Document],
) -> None:
    plain = replace(
        manifest,
        toc=False,
        frame=False,
        page_numbers=False,
        number_sections=False,
        chapters=[name],
    )
    order = ChapterOrder.prepare(src, [name])
    render(src, plain, documents, order, destination)
    postprocess(
        destination,
        page_break_before_h1=False,
        profile=plain.profile,
        work_type=plain.work_type,
    )
