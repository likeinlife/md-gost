"""Prepare a bounded number of independent images ahead of the Word writer."""

from collections.abc import Generator, Iterator
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from itertools import islice

from gost_builder.native.figures import IMAGE, Prepared, renderer_for
from gost_builder.native.objects import Part
from gost_builder.native.renderers import Renderer

Slot = tuple[int, Part]
Task = tuple[int, Future[Prepared]]


def _slots(parts: list[Part]) -> list[Slot]:
    figures = (part for part in parts if part.is_figure)
    return list(enumerate(figures, start=1))


@contextmanager
def pictures(
    renderer: Renderer,
    parts: list[Part],
    jobs: int,
) -> Generator[Iterator[Prepared], None, None]:
    """Keep the worker lifetime inside the staging directory's lifetime."""
    slots = _slots(parts)
    generated = _generated(slots) if jobs > 1 else []
    limit = min(jobs, len(generated))
    if limit <= 1:
        yield map(renderer.prepare, slots)
        return
    pool = ThreadPoolExecutor(max_workers=limit)
    tasks = _submit(pool, renderer, generated)
    try:
        yield _ordered(renderer, slots, tasks, limit)
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


def _generated(slots: list[Slot]) -> list[Slot]:
    return [slot for slot in slots if renderer_for(slot[1]) != IMAGE]


def _submit(pool: ThreadPoolExecutor, renderer: Renderer, slots: list[Slot]) -> Iterator[Task]:
    for slot in slots:
        yield slot[0], pool.submit(renderer.prepare, slot)


def _ordered(
    renderer: Renderer,
    slots: list[Slot],
    tasks: Iterator[Task],
    limit: int,
) -> Iterator[Prepared]:
    # Only generated images occupy a worker. Static images keep their position.
    pending = dict(islice(tasks, limit))
    for slot in slots:
        future = pending.pop(slot[0], None)
        if future is None:
            yield renderer.prepare(slot)
        else:
            yield future.result()
            pending.update(islice(tasks, 1))
