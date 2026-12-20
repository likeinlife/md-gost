"""Heading layout specific to the Word document."""

from typing import Final

from gost_core.profile import WorkType
from gost_core.structural import DSTU_STRUCTURAL_TITLES, folded_title

ANNOTATION = "Аннотация"
PAGE_BREAK_WORK_TYPES: Final = frozenset(
    (
        WorkType.VKR_BACHELOR,
        WorkType.VKR_OTHER,
        WorkType.COURSE_PROJECT,
        WorkType.COURSE_PAPER,
    ),
)


def is_dstu_structural_title(title: str) -> bool:
    """Style the separately rendered annotation like the main structural titles."""
    name = folded_title(title)
    return name == ANNOTATION.casefold() or name in DSTU_STRUCTURAL_TITLES
