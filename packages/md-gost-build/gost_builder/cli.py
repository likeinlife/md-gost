"""Command-line interface for the document builder."""

import argparse
import sys
from pathlib import Path

from gost_builder.errors import BuildError
from gost_builder.pipeline import build


def main(argv: list[str] | None = None) -> None:
    """Run the command."""
    parser = argparse.ArgumentParser(prog="md-gost build")
    parser.add_argument("--no-lint", action="store_true")
    parser.add_argument("--jobs", "-j", default=1, type=int)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    try:
        build(args.directory, lint_enabled=not args.no_lint, jobs=args.jobs)
    except BuildError as exc:
        sys.exit(f"md-gost: {exc}")
