"""Optional Word pagination probe for table continuation labels.

Default builds stay on the ``tblHeader``-only baseline. Detecting soft page
breaks needs the same layout engine нормоконтроль opens (typically Word).
This module is the hook for that probe; until automation is wired for the
host, callers pass known split rows to ``apply_table_splits`` instead.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from gost_builder.errors import BuildError

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

UNAVAILABLE = (
    "Table page-break detection needs Word layout automation; "
    "use md-gost continue-tables with --break, or keep the "
    "tblHeader-only baseline from md-gost build."
)


class PaginationUnavailableError(BuildError):
    """Word (or another layout engine) cannot report table page breaks here."""


def detect_table_page_breaks(_path: Path) -> Mapping[int, tuple[int, ...]]:
    """Return data-table index → row indices that start a new page.

    Raises ``PaginationUnavailableError`` when no layout automation is
    configured. The default build never calls this function. ``_path`` is
    reserved for a future Word / layout backend.
    """
    raise PaginationUnavailableError(UNAVAILABLE)
