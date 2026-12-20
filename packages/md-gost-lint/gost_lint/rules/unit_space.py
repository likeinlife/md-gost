"""DSTU spacing between a number and a recognized unit."""

from collections.abc import Iterator

from gost_core.markdown import Document

from gost_lint.rules.registry import rule
from gost_lint.unit_space import UNIT_SPACE, unit_repairs

FileIssue = Iterator[tuple[int, int, str]]


@rule(UNIT_SPACE, "warning", "между числом и единицей нужен неразрывный пробел")
def number_unit_space(doc: Document) -> FileIssue:
    """Report missing or ordinary spaces between a number and a unit."""
    for repair in unit_repairs(doc):
        yield repair.finding()
