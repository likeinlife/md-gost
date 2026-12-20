"""Exercise asynchronous edits with a blocked worker instead of timing assertions."""

import asyncio
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from gost_core import Document
from pygls.workspace.position_codec import PositionCodec

from gost_lint.lsp import diagnostic_queue, session
from gost_lint.lsp.books import Books, Buffer
from gost_lint.lsp.diagnostics import LintReports

CHAPTER = Path("/chapter.md")
TIMEOUT = 5


class _Worker:
    def __init__(self) -> None:
        self.started = Event()
        self.release = Event()
        self.seen: list[int | None] = []

    def __call__(self, books: Books, _codec: PositionCodec) -> LintReports:
        revision = books.buffers[CHAPTER].version
        self.seen.append(revision)
        if revision == 1:
            self.started.set()
            assert self.release.wait(timeout=TIMEOUT)
        return {CHAPTER: []}


def _change(server: session.GostServer, revision: int) -> None:
    doc = Document.from_text(CHAPTER, CHAPTER.parent, str(revision))
    server.opened[CHAPTER] = Buffer(CHAPTER.as_uri(), revision, doc)
    server.refresh()


async def _edit(server: session.GostServer, worker: _Worker) -> None:
    _change(server, 1)
    assert await asyncio.to_thread(worker.started.wait, TIMEOUT)
    active = server.queue.pending
    _change(server, 2)
    _change(server, 3)
    worker.release.set()
    assert active is not None
    assert server.queue.pending is active
    await active


def test_diagnostics_keep_latest_version() -> None:
    server = session.GostServer()
    workspace = SimpleNamespace(position_codec=PositionCodec(), folders={}, root_path=None)
    worker = _Worker()
    with (
        patch.object(session.GostServer, "workspace", workspace),
        patch.object(diagnostic_queue, "DEBOUNCE_SECONDS", 0),
        patch.object(session, "reports_for", worker),
        patch.object(server, "text_document_publish_diagnostics") as publish,
    ):
        asyncio.run(_edit(server, worker))
        assert worker.seen == [1, 3]
        publish.assert_called_once()
        assert publish.call_args.args[0].version == worker.seen[-1]


async def _recover() -> list[LintReports]:
    queue = diagnostic_queue.DiagnosticQueue()
    published: list[LintReports] = []

    diagnose = AsyncMock(side_effect=[ValueError("bad snapshot"), {CHAPTER: []}])
    queue.refresh(diagnose, published.append)
    assert queue.pending is not None
    await queue.pending
    queue.refresh(diagnose, published.append)
    await queue.pending
    return published


def test_worker_recovers_from_exception() -> None:
    with patch.object(diagnostic_queue, "DEBOUNCE_SECONDS", 0):
        assert asyncio.run(_recover()) == [{CHAPTER: []}]
