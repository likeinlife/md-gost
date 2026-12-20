"""Translate a shared profile validation error into a build failure."""

from typing import Any

from gost_core import profile

from gost_builder.errors import BuildError


def read_choice(config: dict[str, Any]) -> profile.Choice:
    """Keep build callers independent of the parser's error protocol."""
    try:
        return profile.read_choice(config)
    except profile.ManifestError as exc:
        raise BuildError(str(exc)) from exc
