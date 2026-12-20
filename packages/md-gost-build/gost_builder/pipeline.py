"""Build a document in settings order from Markdown through final OOXML checks."""

import sys
import tempfile
from pathlib import Path

from docx import Document, document
from gost_core import repository_root

from gost_builder import errors, front_render, lint, manifest, render, validation
from gost_builder.frame.document import add_frame
from gost_builder.inserts.document import insert_documents
from gost_builder.inserts.order import ChapterOrder
from gost_builder.ooxml.package import write_package
from gost_builder.postprocess import document as formatting
from gost_builder.postprocess import page_numbers

INVALID_JOBS = "--jobs must be a positive integer"


def build(src: Path, *, lint_enabled: bool = True, jobs: int = 1) -> Path:
    """Build the work in src and return the path to the verified DOCX."""
    if isinstance(jobs, bool) or not isinstance(jobs, int) or jobs < 1:
        raise errors.BuildError(INVALID_JOBS)
    src = src.resolve()
    settings = manifest.load_manifest(src)
    output = src / settings.output
    with _staging_directory(src) as staging:
        staged = Path(staging) / "document.docx"
        _build_staged(src, settings, staged, jobs, lint_enabled=lint_enabled)
        validation.verify_output(staged)
        lint.lint_docx(staged)
        render.publish_images(staged, src / ".md-to-gost" / "img")
        staged.replace(output)
    sys.stdout.write(f"==> Done: {output}\n")
    return output


def _staging_directory(src: Path) -> tempfile.TemporaryDirectory[str]:
    work = src / ".md-to-gost"
    work.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(prefix="build-", dir=work)


def _build_staged(
    src: Path,
    settings: manifest.Manifest,
    staged: Path,
    jobs: int,
    *,
    lint_enabled: bool,
) -> None:
    session = _prepare(src, settings, jobs, lint_enabled=lint_enabled)
    chapters = front_render.chapters_with_annotation(session, settings, staged.parent)
    order = ChapterOrder.prepare(src, chapters)
    doc = _generate(session, settings, order, staged) if order.inputs else Document()
    if order.sources:
        sys.stdout.write("==> Inserting native DOCX chapters\n")
        members = insert_documents(doc, order, hide_front=settings.front is not None)
        write_package(staged, members)
    else:
        doc.save(str(staged))


def _prepare(
    src: Path,
    settings: manifest.Manifest,
    jobs: int,
    *,
    lint_enabled: bool,
) -> render.RenderSession:
    root = repository_root(src) or src
    book = settings.read_work(src, root)
    if book.docs and lint_enabled:
        lint.lint_markdown(book, root)
    documents = {doc.path: doc for doc in book.docs}
    return render.RenderSession(src, documents, jobs)


def _generate(
    session: render.RenderSession,
    settings: manifest.Manifest,
    order: ChapterOrder,
    output: Path,
) -> document.Document:
    doc = session.render(settings, order, output)
    sys.stdout.write("==> Post-processing (styles, captions, tables)\n")
    formatting.format_document(
        doc,
        page_break_before_h1=settings.page_break_before_h1,
        profile=settings.profile,
        work_type=settings.work_type,
    )
    if settings.frame:
        sys.stdout.write("==> Adding GOST frame (рамка + основная надпись)\n")
        add_frame(doc, settings.frame_settings)
    if settings.page_numbers:
        page_numbers.add_page_numbers(doc, setting=settings.page_numbers, framed=settings.frame)
    return doc
