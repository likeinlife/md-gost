"""Turn a Markdown annotation into a DOCX sheet that precedes the TOC."""

from dataclasses import replace
from pathlib import Path

from gost_builder.front import MARKDOWN, Front
from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest
from gost_builder.ooxml.package import GeneratedChapter, document_parts
from gost_builder.postprocess.document import format_document
from gost_builder.render import RenderSession

ANNOTATION_DOC = "annotation.docx"


def chapters_with_annotation(
    session: RenderSession,
    manifest: Manifest,
    work: Path,
) -> list[str | GeneratedChapter]:
    """Replace a Markdown annotation with a rendered DOCX in the chapter list."""
    front = manifest.front
    if not isinstance(front, Front) or not _is_markdown(front):
        return list(manifest.chapters)
    destination = work / ANNOTATION_DOC
    chapters: list[str | GeneratedChapter] = list(manifest.chapters)
    chapters[chapters.index(front.annotation)] = _render(
        session,
        manifest,
        front.annotation,
        destination,
    )
    return chapters


def _is_markdown(front: Front) -> bool:
    return Path(front.annotation).suffix.lower() == MARKDOWN


def _render(
    session: RenderSession,
    manifest: Manifest,
    name: str,
    destination: Path,
) -> GeneratedChapter:
    plain = replace(
        manifest,
        toc=False,
        frame=False,
        page_numbers=False,
        number_sections=False,
        chapters=[name],
    )
    order = ChapterOrder.prepare(session.src, [name])
    doc = session.render(plain, order, destination)
    format_document(
        doc,
        page_break_before_h1=False,
        profile=plain.profile,
        work_type=plain.work_type,
    )
    return GeneratedChapter(name, document_parts(doc))
