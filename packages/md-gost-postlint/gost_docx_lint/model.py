"""Shared OOXML namespace names and public warning records."""

from dataclasses import dataclass

WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"


@dataclass(frozen=True)
class Finding:
    """One layout warning found in a generated document."""

    code: str
    message: str
