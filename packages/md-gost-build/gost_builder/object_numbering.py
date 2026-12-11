"""Object numbering mode from book.toml."""

from enum import StrEnum
from typing import Any

from gost_builder.errors import BuildError
from gost_builder.profile import Profile, Setting

MANIFEST = "book.toml"
OPTION = "object_numbering"


class ObjectNumbering(StrEnum):
    """How figures, tables, formulas and listings are numbered in the main text."""

    CONTINUOUS = "continuous"
    SECTION = "section"


def read_object_numbering(config: dict[str, Any]) -> ObjectNumbering:
    """Parse `object_numbering` or return the continuous default."""
    if OPTION not in config:
        return ObjectNumbering.CONTINUOUS
    setting = config[OPTION]
    if not isinstance(setting, str):
        message = f"{MANIFEST}: `{OPTION}` must be a string"
        raise BuildError(message)
    if any(member.value == setting for member in ObjectNumbering):
        return ObjectNumbering(setting)
    expected = ", ".join(ObjectNumbering)
    message = f"{MANIFEST}: unknown `{OPTION}` {setting!r}; expected one of {expected}"
    raise BuildError(message)


def require_dstu_for_section(mode: ObjectNumbering, profile: Profile | None) -> None:
    """Reject section mode unless the DSTU profile is selected."""
    if mode is ObjectNumbering.CONTINUOUS or profile is Profile.DSTU:
        return
    message = (
        f'{MANIFEST}: `{OPTION}` = "{ObjectNumbering.SECTION}" '
        f'requires `{Setting.PROFILE}` = "{Profile.DSTU}"'
    )
    raise BuildError(message)
