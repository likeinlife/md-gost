"""Validate chapter and publication paths together."""

from pathlib import Path
from typing import Any, NoReturn

from gost_core.profile import MANIFEST

from gost_builder.errors import BuildError


def _fail(text: str) -> NoReturn:
    raise BuildError(text)


def validated_chapters(config: dict[str, Any], src: Path, output: str) -> list[str]:
    """Resolve supported inputs and check output collisions before generation."""
    chapters = config.get("chapters")
    if not chapters or not isinstance(chapters, list):
        message = f"{MANIFEST}: `chapters` must be a non-empty list"
        raise BuildError(message)
    _check_sources(src, chapters, output)
    missing = [chapter for chapter in chapters if not (src / chapter).is_file()]
    if missing:
        missing_list = ", ".join(missing)
        message = f"chapters listed in {MANIFEST} not found: {missing_list}"
        raise BuildError(message)
    return chapters


def _check_sources(src: Path, chapters: list[str], output: str) -> None:
    destination = (src / output).resolve()
    for name in chapters:
        if not isinstance(name, str):
            _fail(f"{MANIFEST}: expected a chapter path, got {name!r}")
        if Path(name).suffix.lower() not in {".md", ".docx"}:
            _fail(f"{MANIFEST}: expected a .md or .docx chapter, got {name!r}")
        chapter = src / name
        if chapter.resolve() == destination or (
            destination.exists() and chapter.is_file() and chapter.samefile(destination)
        ):
            _fail(f"{MANIFEST}: output is also listed as an input chapter: {name}")


def validated_output(output: object, src: Path) -> str:
    """Limit publication to a DOCX in the source tree."""
    if not isinstance(output, str) or "\x00" in output:
        _fail(f"{MANIFEST}: `output` must be a .docx filename")
    path = Path(output)
    invalid = not output.lower().endswith(".docx") or not path.suffix
    if invalid or path.is_absolute() or ".." in path.parts:
        _fail(f"{MANIFEST}: `output` must be a relative .docx path, got {output!r}")
    destination = src / path
    if not destination.resolve().is_relative_to(src.resolve()) or destination.is_symlink():
        _fail(f"{MANIFEST}: `output` must stay inside the chapter directory")
    if not destination.parent.is_dir() or destination.is_dir():
        _fail(f"{MANIFEST}: invalid `output` location: {output!r}")
    return output
