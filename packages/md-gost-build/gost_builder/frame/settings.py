"""Read and validate frame settings from book.toml."""

import re
import sys
from pathlib import Path
from types import MappingProxyType
from typing import Any

from gost_core.profile import MANIFEST, Profile

from gost_builder.errors import BuildError
from gost_builder.front import VKR_TYPES
from gost_builder.profile import read_choice, read_settings

FrameSettings = dict[str, str | int]

DEFAULTS = MappingProxyType(
    {
        "author": "Иванов И.И.",
        "checker": "Петров П.П.",
        "title": "Отчет по учебной технологической (проектно-технологической) практике",
        "org": "ДГТУ, кафедра «ИТ»",
        "designation": "УП.280000.000",
        "first_sheet": "1",
        "page_start": 1,
    },
)
SHEETS = "sheets"
FRAME_KEYS = frozenset(DEFAULTS) | {SHEETS}

# DD.DD.DD.XX0000.000 ПЗ — direction, record book, revision, document kind.
VKR_CIPHER = re.compile(r"^\d{2}\.\d{2}\.\d{2}\.\d{6}\.000 ПЗ$")
VKR_CIPHER_EXAMPLE = "09.03.03.760000.000 ПЗ"
VKR_CIPHER_PATTERN = "DD.DD.DD.XX0000.000 ПЗ"
DESIGNATION = "designation"


def load_params(manifest: Path, *, continuous: bool = False) -> FrameSettings:
    """Load params."""
    return frame_params(read_settings(manifest), continuous=continuous)


def frame_params(cfg: dict[str, Any], *, continuous: bool) -> FrameSettings:
    """Resolve the stamp from the same manifest snapshot as the chapters."""
    frame = cfg.get("frame")
    frame_settings = dict(DEFAULTS)
    if continuous:
        frame_settings.pop("first_sheet")
    if isinstance(frame, dict):
        _warn_unknown_keys(frame)
        frame_settings.update(_known_frame_settings(frame))
    _check_vkr_designation(cfg, frame_settings)
    return frame_settings


def _warn_unknown_keys(frame: dict[str, str | int]) -> None:
    unknown = sorted(set(frame) - FRAME_KEYS)
    if unknown:
        keys = ", ".join(unknown)
        sys.stdout.write(f"add_frame: WARNING — ignoring unknown [frame] keys: {keys}\n")


def _known_frame_settings(frame: FrameSettings) -> FrameSettings:
    return {key: setting_value for key, setting_value in frame.items() if key in FRAME_KEYS}


def _check_vkr_designation(config: dict[str, Any], frame_settings: FrameSettings) -> None:
    profile, work_type = read_choice(config)
    if profile is not Profile.DSTU or work_type not in VKR_TYPES:
        return
    frame = config.get("frame")
    if not isinstance(frame, dict) or DESIGNATION not in frame:
        return
    cipher = frame_settings[DESIGNATION]
    if isinstance(cipher, str) and VKR_CIPHER.fullmatch(cipher):
        return
    message = (
        f"{MANIFEST}: `[frame].{DESIGNATION}` must match {VKR_CIPHER_PATTERN} "
        f"(e.g. {VKR_CIPHER_EXAMPLE}), got {cipher!r}"
    )
    raise BuildError(message)
