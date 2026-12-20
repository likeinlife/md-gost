"""Translate a shared profile validation error into a build failure."""

from pathlib import Path
from typing import Any

from gost_core import manifest, profile

from gost_builder.errors import BuildError


def read_settings(path: Path) -> dict[str, Any]:
    """Report malformed TOML and invalid flags through the build interface."""
    try:
        return manifest.read_settings(path)
    except profile.ManifestError as exc:
        raise BuildError(str(exc)) from exc


def read_choice(config: dict[str, Any]) -> profile.Choice:
    """Keep build callers independent of the parser's error protocol."""
    try:
        return profile.read_choice(config)
    except profile.ManifestError as exc:
        raise BuildError(str(exc)) from exc
