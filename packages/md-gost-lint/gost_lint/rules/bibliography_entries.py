"""Required fields on structured bibliography markers under DSTU 2026."""

from collections.abc import Iterator

from gost_core.bibliography import missing_fields, parse_entry
from gost_core.markdown import Document
from gost_core.profile import Profile

from gost_lint.rules.registry import rule

FileIssue = Iterator[tuple[int, int, str]]


@rule("BIB004", "error", "у структурированной записи нет обязательного поля")
def structured_bibliography_fields(doc: Document) -> FileIssue:
    """Handle structured bibliography fields."""
    if doc.profile is not Profile.DSTU:
        return
    for block in doc.of_kind("bib_marker"):
        entry = parse_entry(block.meta["text"])
        if entry is None:
            continue
        source = f"bib:{block.meta['key']}"
        for field in missing_fields(entry):
            yield (
                block.start,
                1,
                f"у источника {source} нет поля {field}",
            )
