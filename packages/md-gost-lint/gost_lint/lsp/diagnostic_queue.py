"""Debounce live diagnostics without overlapping uncancellable background checks."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from gost_lint.file_cache import FileCache
from gost_lint.lsp.diagnostics import LintReports

DEBOUNCE_SECONDS = 0.15
LOGGER = logging.getLogger(__name__)

Diagnose = Callable[[], Awaitable[LintReports]]
Publish = Callable[[LintReports], None]


class DiagnosticQueue:
    """Run one worker and coalesce intervening edits into the next snapshot."""

    def __init__(self) -> None:
        """Isolate cached results and scheduling within one language server."""
        self.cache = FileCache()
        self.pending: asyncio.Task[None] | None = None
        self._changed = asyncio.Event()

    def refresh(self, diagnose: Diagnose, publish: Publish) -> None:
        """Request a fresh snapshot even when a worker is already busy."""
        self._changed.set()
        if self.pending is None or self.pending.done():
            self.pending = asyncio.create_task(self._run(diagnose, publish))

    async def _run(self, diagnose: Diagnose, publish: Publish) -> None:
        while self._changed.is_set():
            await self._wait_for_quiet()
            try:
                reports = await diagnose()
            except Exception:
                LOGGER.exception("Live diagnostics failed")
            else:
                if not self._changed.is_set():
                    publish(reports)

    async def _wait_for_quiet(self) -> None:
        while self._changed.is_set():
            self._changed.clear()
            try:
                await asyncio.wait_for(self._changed.wait(), timeout=DEBOUNCE_SECONDS)
            except TimeoutError:
                return
