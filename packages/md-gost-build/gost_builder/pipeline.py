"""Build a document in manifest order from Markdown through final OOXML checks."""

import sys
import tempfile
from pathlib import Path

from gost_core import repository_root

from gost_builder import errors, front_render, lint, validation
from gost_builder.frame.document import add_frame
from gost_builder.inserts.document import insert_documents
from gost_builder.inserts.order import ChapterOrder
from gost_builder.manifest import Manifest, load_manifest
from gost_builder.postprocess.document import postprocess
from gost_builder.postprocess.page_numbers import add_page_numbers
from gost_builder.render import RenderSession, publish_images

INVALID_JOBS = "--jobs must be a positive integer"


def build(src: Path, *, lint_enabled: bool = True, jobs: int = 1) -> Path:
    """Build the work in src and return the path to the verified DOCX."""
    if isinstance(jobs, bool) or not isinstance(jobs, int) or jobs < 1:
        raise errors.BuildError(INVALID_JOBS)
    src = src.resolve()
    manifest = load_manifest(src)
    output = src / manifest.output
    with _staging_directory(src) as staging:
        staged = Path(staging) / "document.docx"
        _build_staged(src, manifest, staged, jobs, lint_enabled=lint_enabled)
        validation.verify_output(staged)
        lint.lint_docx(staged)
        publish_images(staged, src / ".md-to-gost" / "img")
        staged.replace(output)
    sys.stdout.write(f"==> Done: {output}\n")
    return output


def _staging_directory(src: Path) -> tempfile.TemporaryDirectory[str]:
    work = src / ".md-to-gost"
    work.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(prefix="build-", dir=work)


def _build_staged(
    src: Path,
    manifest: Manifest,
    staged: Path,
    jobs: int,
    *,
    lint_enabled: bool,
) -> None:
    session = _prepare(src, manifest, jobs, lint_enabled=lint_enabled)
    chapters = front_render.chapters_with_annotation(session, manifest, staged.parent)
    order = ChapterOrder.prepare(src, chapters)
    if order.inputs:
        _generate(session, manifest, order, staged)
    if order.sources:
        sys.stdout.write("==> Inserting native DOCX chapters\n")
        insert_documents(staged, order, hide_front=manifest.front is not None)


def _prepare(src: Path, manifest: Manifest, jobs: int, *, lint_enabled: bool) -> RenderSession:
    root = repository_root(src) or src
    book = manifest.read_work(src, root)
    if book.docs and lint_enabled:
        lint.lint_markdown(book, root)
    documents = {doc.path: doc for doc in book.docs}
    return RenderSession(src, documents, jobs)


def _generate(
    session: RenderSession,
    manifest: Manifest,
    order: ChapterOrder,
    output: Path,
) -> None:
    session.render(manifest, order, output)
    sys.stdout.write("==> Post-processing (styles, captions, tables)\n")
    postprocess(
        output,
        page_break_before_h1=manifest.page_break_before_h1,
        profile=manifest.profile,
        work_type=manifest.work_type,
    )
    if manifest.frame:
        sys.stdout.write("==> Adding GOST frame (рамка + основная надпись)\n")
        add_frame(output, manifest.frame_settings)
    if manifest.page_numbers:
        add_page_numbers(output, setting=manifest.page_numbers, framed=manifest.frame)
