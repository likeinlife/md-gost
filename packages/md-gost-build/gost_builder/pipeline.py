"""Build a document in manifest order from Markdown through final OOXML checks."""

import sys
import tempfile
from pathlib import Path

from gost_builder.frame.document import add_frame
from gost_builder.inserts.document import insert_documents
from gost_builder.inserts.order import ChapterOrder
from gost_builder.lint import lint_docx, lint_markdown
from gost_builder.manifest import MANIFEST, Manifest, load_manifest
from gost_builder.postprocess.document import postprocess
from gost_builder.postprocess.page_numbers import add_page_numbers
from gost_builder.render import render
from gost_builder.validation import preflight, verify_output


def build(src: Path, *, lint_enabled: bool = True) -> Path:
    """Build the work in src and return the path to the verified DOCX."""
    src = src.resolve()
    manifest = load_manifest(src)
    output = src / manifest.output
    with _staging_directory(src) as staging:
        staged = Path(staging) / "document.docx"
        _build_staged(src, manifest, staged, lint_enabled=lint_enabled)
        verify_output(staged)
        staged.replace(output)
    sys.stdout.write(f"==> Done: {output}\n")
    return output


def _staging_directory(src: Path) -> tempfile.TemporaryDirectory[str]:
    work = src / ".md-to-gost"
    work.mkdir(exist_ok=True)
    return tempfile.TemporaryDirectory(prefix="build-", dir=work)


def _build_staged(src: Path, manifest: Manifest, staged: Path, *, lint_enabled: bool) -> None:
    if lint_enabled and manifest.markdown:
        lint_markdown(src, manifest.markdown)
    order = ChapterOrder.prepare(src, manifest.chapters, staged.parent, manifest)
    if order.inputs:
        _generate(src, manifest, order, staged, lint_enabled=False)
    if order.sources:
        sys.stdout.write("==> Inserting native DOCX chapters\n")
        insert_documents(staged, order, hide_front=manifest.front is not None)


def _generate(
    src: Path,
    manifest: Manifest,
    order: ChapterOrder,
    output: Path,
    *,
    lint_enabled: bool,
) -> None:
    ready = preflight(src, manifest)
    if lint_enabled:
        lint_markdown(src, manifest.markdown)
    render(src, manifest, ready, order, output)
    sys.stdout.write("==> Post-processing (styles, captions, tables)\n")
    postprocess(
        output,
        page_break_before_h1=manifest.page_break_before_h1,
        profile=manifest.profile,
        work_type=manifest.work_type,
    )
    if manifest.frame:
        sys.stdout.write("==> Adding GOST frame (рамка + основная надпись)\n")
        add_frame(output, src / MANIFEST, continuous=bool(order.sources))
    if manifest.page_numbers:
        add_page_numbers(output, setting=manifest.page_numbers, framed=manifest.frame)
    lint_docx(output)
