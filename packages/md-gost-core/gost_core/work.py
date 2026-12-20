"""A work: one book.toml manifest plus the chapters it lists.

Labels, citations and section numbering are shared across chapters, so
cross-file rules need this grouping; a lone .md is linted as a work of one.
"""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Self

from gost_core.diagram import is_diagram
from gost_core.manifest import manifest_chapters, read_settings
from gost_core.markdown import Block, Document
from gost_core.paths import relative_path, source_files
from gost_core.profile import MANIFEST, Profile, WorkType, read_choice
from gost_core.work_index import WorkIndex

DefinitionMap = dict[str, Block]
DocumentDefinitions = tuple[Document, DefinitionMap]
DocumentLoader = Callable[[Path, Path], Document | None]


def _is_markdown(name: str) -> bool:
    return Path(name).suffix.lower() == ".md"


def load_chapter(path: Path, root: Path) -> Document | None:
    """Load chapter."""
    return Document.load(path, root) if path.is_file() else None


@dataclass
class _Chapters:
    """The chapters and source snapshots that belong to one document."""

    root: Path
    manifest: Path | None
    chapters: list[str]
    docs: list[Document] = field(default_factory=list)
    toc: bool = True
    profile: Profile | None = None
    work_type: WorkType | None = None
    diagrams: list[Path] = field(default_factory=list)
    # Paths selected for diagnostics, relative to the configuration root.
    focus: set[str] = field(default_factory=set)
    _index: WorkIndex | None = field(default=None, init=False, repr=False, compare=False)

    @property
    def index(self) -> WorkIndex:
        """Rebuild dependent lookups only when the chapter sequence changes."""
        if self._index is None or not self._index.matches(self.docs):
            self._index = WorkIndex(tuple(self.docs))
        return self._index

    def definitions(self) -> list[DocumentDefinitions]:
        """Handle definitions."""
        return [(doc, dict(labels)) for doc, labels in self.index.definitions]


class Work(_Chapters):
    """Load and select a complete book or a standalone source."""

    @classmethod
    def from_manifest(
        cls,
        manifest: Path,
        repo_root: Path,
        only: set[str] | None = None,
        *,
        loader: DocumentLoader = load_chapter,
    ) -> Self:
        """Read source settings and chapters for the linter or editor."""
        cfg = read_settings(manifest)
        profile, work_type = read_choice(cfg)
        work = cls(
            manifest.parent,
            manifest,
            manifest_chapters(cfg),
            toc=cfg.get("toc", True),
            profile=profile,
            work_type=work_type,
        )
        work.load_chapters(repo_root, loader=loader, only=only)
        return work

    def load_chapters(
        self,
        repo_root: Path,
        *,
        loader: DocumentLoader = load_chapter,
        only: set[str] | None = None,
    ) -> None:
        """Load Markdown in manifest order, sharing one tree per source path."""
        paths = [self.root / name for name in self.chapters if _is_markdown(name)]
        sources: dict[Path, Document] = {}
        for path in dict.fromkeys(paths):
            doc = loader(path, repo_root)
            if doc is not None:
                sources[path] = replace(doc, profile=self.profile, work_type=self.work_type)
        self.docs = [sources[key] for key in paths if key in sources]
        self.focus = {document.rel for document in self.docs} if only is None else only

    @classmethod
    def from_file(cls, path: Path, repo_root: Path) -> Self:
        """Lint a single file — with its work's context when there is one."""
        manifest = find_manifest(path, repo_root)
        if manifest is None:
            doc = Document.load(path, repo_root)
            return cls(
                path.parent,
                None,
                [path.name],
                [doc],
                focus={doc.rel},
            )
        work = cls.from_manifest(manifest, repo_root, only=set())
        select_chapter(work, path, repo_root)
        return work

    @classmethod
    def from_diagram(cls, path: Path, repo_root: Path) -> Self:
        """Build a work from a diagram file and its include chain."""
        manifest = find_manifest(path, repo_root)
        root = manifest.parent if manifest else path.parent
        return cls(root, None, [], diagrams=[path])

    def diagram_sources(self) -> list[Path]:
        """Diagram files to follow: named as targets, or linked from a chapter."""
        found: list[Path] = [path for path in self.diagrams if path.exists()]
        for doc in self.docs:
            for block in doc.of_kind("image"):
                src = block.meta.get("src", "")
                if src and is_diagram(src) and (self.root / src).exists():
                    found.append(self.root / src)
        return found

    def is_lab(self) -> bool:
        """One chapter, no table of contents — the shape every lab here has."""
        chapters = list(filter(_is_markdown, self.chapters))
        return len(chapters) == 1 and not self.toc


def select_chapter(work: Work, path: Path, repo_root: Path) -> None:
    """Include a requested chapter or an unlisted draft in the diagnostics scope."""
    relative = relative_path(path, repo_root)
    work.focus.add(relative)
    if not any(doc.rel == relative for doc in work.docs):
        draft = Document.load(path, repo_root)
        chapter = replace(draft, profile=work.profile, work_type=work.work_type)
        work.docs.append(chapter)


def find_manifest(path: Path, boundary: Path | None = None) -> Path | None:
    """Find the nearest manifest above a file, including the boundary directory."""
    for directory in path.parents:
        manifest = directory / MANIFEST
        if manifest.is_file():
            return manifest
        if directory == boundary:
            break
    return None


def find_manifests(directory: Path) -> list[Path]:
    """Find manifests without traversing dependencies and build artifacts."""
    return sorted(source_files(directory, MANIFEST))
