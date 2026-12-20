"""Load the shared Markdown syntax tree and verify the final Word output."""

import subprocess
import sys
from pathlib import Path

from gost_lint.config import Chain
from gost_lint.markdown import Document
from gost_lint.paths import repository_root
from gost_lint.report import summary, text_report
from gost_lint.rules.registry import load_all as load_rules
from gost_lint.runner import RuleRun, RuleRunner
from gost_lint.work import Work

from gost_builder.errors import BuildError

TOOLS = Path(__file__).resolve().parents[2]


def _command(source: str, module: str) -> list[str]:
    script = TOOLS / source
    if script.is_file():
        return [sys.executable, str(script)]
    return [sys.executable, "-P", "-m", module]


def read_documents(src: Path, *, lint_enabled: bool) -> dict[Path, Document]:
    """Parse each chapter once, then let the linter and writer share its tree."""
    root = repository_root(src) or src
    book = Work.from_manifest(src / "book.toml", root)
    if lint_enabled:
        sys.stdout.write("==> Pre-linting Markdown sources\n")
        _check_book(book, root)
    return {doc.path: doc for doc in book.docs}


def _check_book(book: Work, root: Path) -> None:
    config = Chain(root, enabled=True)
    request = RuleRun([book], load_rules(), config, root, set(), set())
    issues = RuleRunner(request).run()
    if issues:
        sys.stdout.write(f"{text_report(issues, color=False)}\n")
    sys.stdout.write(f"{summary(issues)}\n")
    if any(issue.level == "error" for issue in issues):
        message = "md-lint found errors. Fix them, or build with --no-lint to skip the check."
        raise BuildError(message)


def lint_docx(output: Path) -> None:
    """Handle lint docx."""
    sys.stdout.write("==> Post-linting generated DOCX (OOXML)\n")
    sys.stdout.flush()
    command = _command(
        "md-gost-postlint/gost_docx_lint/post_lint.py",
        "gost_docx_lint",
    )
    subprocess.run([*command, str(output)], check=True)
