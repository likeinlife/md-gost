"""Run the source and output checks in the build process."""

import sys
from pathlib import Path

import gost_docx_lint
from gost_core import Work
from gost_lint import api as markdown_lint

from gost_builder.errors import BuildError


def lint_markdown(book: Work, root: Path) -> None:
    """Check the same source snapshot that will be sent to the Word writer."""
    sys.stdout.write("==> Pre-linting Markdown sources\n")
    if markdown_lint.check(book, root):
        message = "md-lint found errors. Fix them, or build with --no-lint to skip the check."
        raise BuildError(message)


def lint_docx(output: Path) -> None:
    """Check the assembled document before replacing the previous output."""
    sys.stdout.write("==> Post-linting generated DOCX (OOXML)\n")
    if gost_docx_lint.check(output):
        message = "DOCX post-lint failed."
        raise BuildError(message)
