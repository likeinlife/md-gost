"""Validate the generated Office package."""

import sys
import zipfile
from pathlib import Path

from gost_builder.errors import BuildError


def verify_output(output: Path) -> None:
    """Check the final ZIP and report its media count."""
    sys.stdout.write("==> Verifying integrity\n")
    with zipfile.ZipFile(output) as archive:
        damaged = archive.testzip()
        if damaged is not None:
            message = f"corrupt archive member: {damaged}"
            raise BuildError(message)
        media = [name for name in archive.namelist() if name.startswith("word/media/")]
    sys.stdout.write(f"OK: embedded media: {len(media)}\n")
