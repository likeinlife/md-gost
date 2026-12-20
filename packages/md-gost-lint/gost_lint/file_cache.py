"""Reuse local rule findings only while their exact Markdown snapshot is live."""

from pathlib import Path
from typing import TYPE_CHECKING
from weakref import WeakKeyDictionary

from gost_core.markdown import Document
from gost_core.profile import Profile, WorkType

from gost_lint.rules.registry import Rule

if TYPE_CHECKING:
    from gost_core.markdown.index import DocumentIndex

FileKey = tuple[Path, str, Profile | None, WorkType | None, str]
Findings = tuple[tuple[int, int, str], ...]


class FileCache:
    """Store raw positions and messages without retaining closed buffers or severity."""

    def __init__(self) -> None:
        """Give each language server its own cache."""
        self._entries: WeakKeyDictionary[DocumentIndex, dict[FileKey, Findings]] = (
            WeakKeyDictionary()
        )

    def findings(self, document: Document, rule: Rule) -> Findings:
        """Skip only local checks on the same source under the same book settings."""
        known = self._entries.setdefault(document.index, {})
        key = document.path, document.rel, document.profile, document.work_type, rule.id
        if key not in known:
            known[key] = tuple(rule.check(document))
        return known[key]
