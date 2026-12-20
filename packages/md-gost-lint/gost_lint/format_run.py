"""Apply chapter formatting to the files selected on the command line."""

import difflib
import sys
from pathlib import Path

from gost_core.markdown import Document

from gost_lint.changes import Change, selected_documents, write_files
from gost_lint.cli import USAGE_ERROR, CommandContext
from gost_lint.formatter import format_text

PREFIX = "md-gost"


def _write_diff(changed: list[Change]) -> None:
    for change in changed:
        diff = difflib.unified_diff(
            change.before.splitlines(keepends=True),
            change.after.splitlines(keepends=True),
            fromfile=change.rel,
            tofile=change.rel,
        )
        sys.stdout.writelines(diff)


class Session:
    """Format the Markdown files a lint target would include."""

    def __init__(self, paths: list[Path], *, checking: bool, showing_diff: bool) -> None:
        """Initialize the instance."""
        self.checking = checking
        self.showing_diff = showing_diff
        self.paths = paths

    def run(self) -> int:
        """Handle run."""
        try:
            return self._format(CommandContext(self.paths, use_config=False))
        except (OSError, UnicodeError) as exc:
            sys.stderr.write(f"{PREFIX}: {exc}\n")
            return USAGE_ERROR

    def _format(self, context: CommandContext) -> int:
        documents = list(selected_documents(context.works))
        if documents:
            return self._rewrite(documents)
        listed = ", ".join(str(path) for path in context.paths)
        sys.stderr.write(f"{PREFIX}: форматировать нечего — в {listed} нет файлов .md\n")
        return 0

    def _change(self, document: Document) -> Change | None:
        before = document.text
        after = format_text(before)
        if after == before:
            return None
        return Change.for_document(document, after)

    def _rewrite(self, documents: list[Document]) -> int:
        changed: list[Change] = []
        for document in documents:
            change = self._change(document)
            if change is not None:
                changed.append(change)
        if self.showing_diff:
            _write_diff(changed)
        elif not self.checking:
            write_files(changed)
        self._summary(changed, len(documents))
        if changed and (self.checking or self.showing_diff):
            return 1
        return 0

    def _summary(self, changed: list[Change], total: int) -> None:
        stream = sys.stderr if self.showing_diff else sys.stdout
        if not changed:
            stream.write(f"{PREFIX}: без изменений — {total}\n")
            return
        if self.checking or self.showing_diff:
            stream.write(f"{PREFIX}: требуется форматирование — {len(changed)}\n")
        else:
            stream.write(f"{PREFIX}: отформатировано файлов — {len(changed)}\n")
        for change in changed:
            stream.write(f"  {change.rel}\n")
