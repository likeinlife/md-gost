"""Resolve repository roots and paths used in lint diagnostics."""

import os
from collections.abc import Iterator
from pathlib import Path

PRUNE = (".git", ".venv", ".md-to-gost", "node_modules", "__pycache__")


def _prune(children: list[str]) -> None:
    for excluded in PRUNE:
        if excluded in children:
            children.remove(excluded)
    children.sort()


def source_files(directory: Path, pattern: str) -> Iterator[Path]:
    """Prune tool directories before descending into a source tree."""
    for folder, children, files in os.walk(directory):
        _prune(children)
        for name in sorted(files):
            path = Path(folder) / name
            if path.match(pattern) and not path.is_symlink():
                yield path


def repository_root(start: Path) -> Path | None:
    """Handle repository root."""
    for directory in (start, *start.parents):
        if (directory / ".git").exists():
            return directory
    return None


def relative_path(target: Path, root: Path) -> str:
    """Handle relative path."""
    try:
        return str(target.relative_to(root))
    except ValueError:
        return str(target)
