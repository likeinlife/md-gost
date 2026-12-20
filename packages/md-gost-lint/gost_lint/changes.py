"""Prepare Markdown edits and publish each file by atomic replacement."""

import shutil
import tempfile
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

from gost_core.markdown import Document
from gost_core.work import Work


@dataclass(frozen=True)
class Change:
    """A replacement tied to the exact source snapshot, including line endings."""

    rel: str
    path: Path
    before: str
    after: str

    @classmethod
    def for_document(cls, doc: Document, after: str) -> "Change":
        """Use the path of the source file even for explicitly selected symlinks."""
        return cls(doc.rel, doc.path.resolve(), doc.text, after)

    def verify(self) -> None:
        """Refuse to overwrite a file changed since its parse."""
        if self.path.read_bytes() != self.before.encode("utf-8"):
            message = f"{self.path}: файл изменился во время обработки"
            raise OSError(message)

    def write(self) -> None:
        """Keep the original intact until the new contents and mode are ready."""
        with tempfile.TemporaryDirectory(dir=self.path.parent) as folder:
            staged = Path(folder) / self.path.name
            staged.write_bytes(self.after.encode("utf-8"))
            shutil.copymode(self.path, staged)
            self.verify()
            staged.replace(self.path)


def selected_documents(works: Iterable[Work]) -> Iterator[Document]:
    """Yield each selected source path once, in input order."""
    seen: set[Path] = set()
    for work in works:
        for doc in work.docs:
            path = doc.path.resolve()
            if doc.rel in work.focus and path not in seen:
                seen.add(path)
                yield doc


def write_files(changes: list[Change]) -> None:
    """Check the entire batch for conflicts before publishing the first edit."""
    for change in changes:
        change.verify()
    for change in changes:
        change.write()
