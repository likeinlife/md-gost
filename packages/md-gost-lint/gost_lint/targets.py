"""Resolve command-line paths to lintable works."""

from collections.abc import Iterator
from pathlib import Path

from gost_core.diagram import is_diagram
from gost_core.paths import source_files
from gost_core.profile import MANIFEST, ManifestError
from gost_core.work import Work, find_manifest, find_manifests, select_chapter


class Targets:
    """Path validation and work discovery operations."""

    lintable = (".md", ".puml", ".iuml")

    def check_targets(self, paths: list[Path]) -> None:
        """Check targets."""
        problems: list[str] = []
        allowed = ", ".join(self.lintable)
        for target in paths:
            if not target.exists():
                problems.append(f"путь не найден: {target}")
            elif target.is_file() and target.suffix.lower() not in self.lintable:
                problems.append(f"проверять можно только {allowed}: {target}")
        if problems:
            raise ManifestError("\n".join(problems))

    def collect_works(self, paths: list[Path], root: Path) -> list[Work]:
        """Load each book once and combine selections from overlapping targets."""
        self.check_targets(paths)
        books: dict[Path, Work] = {}
        for target in _targets(paths):
            if target.name == MANIFEST:
                existing = books.get(target)
                if existing is None:
                    books[target] = Work.from_manifest(target, root)
                else:
                    existing.focus.update(doc.rel for doc in existing.docs)
            else:
                _include(books, target, root)
        return list(books.values())


def _targets(paths: list[Path]) -> Iterator[Path]:
    for path in paths:
        target = path.resolve()
        if target.is_file():
            yield target
        else:
            sources = find_manifests(target) or source_files(target, "*.md")
            yield from sources


def _include(books: dict[Path, Work], target: Path, root: Path) -> None:
    if is_diagram(target):
        books[target] = Work.from_diagram(target, root)
        return
    manifest = find_manifest(target, root)
    key = manifest or target
    book = books.get(key)
    if book is None:
        books[key] = Work.from_file(target, root)
    else:
        select_chapter(book, target, root)
