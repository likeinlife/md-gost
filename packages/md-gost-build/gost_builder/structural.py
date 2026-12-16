"""Recognize DSTU structural headings shared by reference styles and postprocess."""

import re
from typing import Final

from gost_builder.profile import WorkType

NUMBER_PREFIX = re.compile(r"^\s*[\d.]+\s*")

ANNOTATION = "Аннотация"
INTRODUCTION = "Введение"
CONCLUSION = "Заключение"
RESOURCES_TITLE = "Перечень использованных информационных ресурсов"

DSTU_STRUCTURAL_TITLES: Final = frozenset(
    (
        ANNOTATION.casefold(),
        INTRODUCTION.casefold(),
        CONCLUSION.casefold(),
        RESOURCES_TITLE.casefold(),
    ),
)

PAGE_BREAK_WORK_TYPES: Final = frozenset(
    (
        WorkType.VKR_BACHELOR,
        WorkType.VKR_OTHER,
        WorkType.COURSE_PROJECT,
        WorkType.COURSE_PAPER,
    ),
)


def bare_title(title: str) -> str:
    """Strip a hand-typed section number from a heading title."""
    return NUMBER_PREFIX.sub("", title).strip()


def folded_title(title: str) -> str:
    """Normalize a heading title for structural comparison."""
    return bare_title(title).casefold()


def is_dstu_structural_title(title: str) -> bool:
    """Return whether the title uses the DSTU centered structural style."""
    return folded_title(title) in DSTU_STRUCTURAL_TITLES
