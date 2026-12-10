"""Profile and work type selected in book.toml.

The members and error text must stay identical to gost_builder.profile.
"""

from enum import StrEnum
from typing import Any

MANIFEST = "book.toml"


class ManifestError(ValueError):
    """A book.toml value the linter rejects before checking chapters."""


class Profile(StrEnum):
    """Formatting profile stored in book.toml."""

    DSTU = "dstu-2026"


class WorkType(StrEnum):
    """Kind of writing the DSTU profile applies to."""

    VKR_BACHELOR = "vkr-bachelor"
    VKR_OTHER = "vkr-other"
    COURSE_PROJECT = "course-project"
    COURSE_PAPER = "course-paper"
    OTHER = "other"


class Setting(StrEnum):
    """book.toml keys that select the profile."""

    PROFILE = "profile"
    WORK_TYPE = "work_type"


Choice = tuple[Profile | None, WorkType | None]


def read_choice(config: dict[str, Any]) -> Choice:
    """Return the selected profile, or reject a contradictory book.toml."""
    profile_text = _text(config, Setting.PROFILE)
    work_type_text = _text(config, Setting.WORK_TYPE)
    problem = _problem(profile_text, work_type_text)
    if problem is not None:
        raise ManifestError(problem)
    if profile_text is None or work_type_text is None:
        return None, None
    return Profile(profile_text), WorkType(work_type_text)


def _text(config: dict[str, Any], key: Setting) -> str | None:
    if key not in config:
        return None
    setting = config[key]
    if isinstance(setting, str):
        return setting
    message = f"{MANIFEST}: `{key}` must be a string"
    raise ManifestError(message)


def _problem(profile_text: str | None, work_type_text: str | None) -> str | None:
    if profile_text is None and work_type_text is None:
        return None
    if profile_text != Profile.DSTU:
        missing = (
            f'{MANIFEST}: `{Setting.WORK_TYPE}` requires `{Setting.PROFILE}` = "{Profile.DSTU}"'
        )
        unknown = f"{MANIFEST}: unknown `{Setting.PROFILE}` {profile_text!r}"
        return missing if profile_text is None else unknown
    if work_type_text is None:
        return (
            f"{MANIFEST}: `{Setting.WORK_TYPE}` is required when "
            f'`{Setting.PROFILE}` is "{Profile.DSTU}"'
        )
    if any(member.value == work_type_text for member in WorkType):
        return None
    expected = ", ".join(WorkType)
    return (
        f"{MANIFEST}: unknown `{Setting.WORK_TYPE}` {work_type_text!r}; expected one of {expected}"
    )
