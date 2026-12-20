"""Read common settings before resolving chapters in any consumer."""

import tomllib
from pathlib import Path
from typing import Any

from gost_core.profile import ManifestError

_FLAGS = ("toc", "number_sections", "page_break_before_h1", "prefer_vector")


def read_settings(path: Path) -> dict[str, Any]:
    """Read a single snapshot and reject ambiguous truthy TOML values."""
    try:
        with path.open("rb") as stream:
            settings = tomllib.load(stream)
    except (OSError, ValueError) as exc:
        message = f"{path}: {exc}"
        raise ManifestError(message) from exc
    for key in _FLAGS:
        if key in settings and not isinstance(settings[key], bool):
            message = f"{path}: `{key}` must be true or false"
            raise ManifestError(message)
    if not isinstance(settings.get("frame", False), (bool, dict)):
        message = f"{path}: `frame` must be a boolean or a table"
        raise ManifestError(message)
    return settings
