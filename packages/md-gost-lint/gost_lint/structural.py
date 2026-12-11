"""Shared recognition of structural headings used by lint and numbering."""

import re
from typing import Final

NUMBER_PREFIX = re.compile(r"^\s*[\d.]+\s*")
# Pandoc attributes at the end of a heading (`{-}`, `{.page}`, `{#id .class}`).
ATTRIBUTES_SUFFIX = re.compile(r"\s\{[^{}]*\}\s*$")

INTRODUCTION = "Введение"
CONCLUSION = "Заключение"
RESOURCES_TITLE = "Перечень использованных информационных ресурсов"
SAFETY_TITLE = "Безопасность и экологичность работы"

DSTU_STRUCTURAL_TITLES: Final = frozenset(
    (
        INTRODUCTION.casefold(),
        CONCLUSION.casefold(),
        RESOURCES_TITLE.casefold(),
    ),
)

STRUCTURAL_TITLES: Final = frozenset(
    (
        "содержание",
        "реферат",
        INTRODUCTION.casefold(),
        CONCLUSION.casefold(),
        "список литературы",
        "список источников",
        "список использованных источников",
        "список использованной литературы",
        "библиографический список",
        RESOURCES_TITLE.casefold(),
        "нормативные ссылки",
        "термины и определения",
        "обозначения и сокращения",
        "перечень сокращений и обозначений",
    ),
)


def bare_title(title: str) -> str:
    """Strip Pandoc attributes and a hand-typed section number from a heading."""
    without_attrs = ATTRIBUTES_SUFFIX.sub("", title).strip()
    return NUMBER_PREFIX.sub("", without_attrs).strip()


def folded_title(title: str) -> str:
    """Normalize a heading title for structural comparison."""
    return bare_title(title).casefold()


def is_structural_title(title: str) -> bool:
    """Return whether the title names a structural element of the work."""
    return folded_title(title) in STRUCTURAL_TITLES


def is_dstu_structural_title(title: str) -> bool:
    """Return whether the title uses the DSTU centered structural style."""
    return folded_title(title) in DSTU_STRUCTURAL_TITLES


def title_is(title: str, expected: str) -> bool:
    """Return whether the heading matches an exact structural name."""
    return folded_title(title) == expected.casefold()


def is_resources_title(title: str) -> bool:
    """Return whether the heading is the DSTU resources list."""
    return title_is(title, RESOURCES_TITLE)
