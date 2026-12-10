"""Read and validate md-to-gost build manifests."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from gost_builder.errors import BuildError

DESCRIPTION = "description"
MANIFEST = "book.toml"
PAGE_NUMBER_PLACEHOLDER = "{page}"
PAGE_NUMBER_PATTERN = r"^[^{}\x00-\x1f\ufffe\uffff]*\{page\}[^{}\x00-\x1f\ufffe\uffff]*$"
MIN_TOC_DEPTH = 1
MAX_TOC_DEPTH = 6


@dataclass(frozen=True)
class Manifest:
    """Represent Manifest."""

    chapters: list[str] = field(metadata={DESCRIPTION: "Файлы .md и .docx в порядке сборки."})
    output: str = field(default="output.docx", metadata={DESCRIPTION: "Путь выходного файла."})
    frame: bool = field(default=False, metadata={DESCRIPTION: "Параметры рамки ГОСТ."})
    toc: bool = field(default=True, metadata={DESCRIPTION: "Добавить оглавление."})
    toc_depth: int = field(
        default=2,
        metadata={DESCRIPTION: "Максимальный уровень заголовков в оглавлении (от 1 до 6)."},
    )
    page_numbers: bool | str = field(
        default=False,
        metadata={DESCRIPTION: "Номера страниц справа внизу: true или шаблон P-PREFIX-{page}."},
    )
    number_sections: bool = field(default=False, metadata={DESCRIPTION: "Нумеровать разделы."})
    prefer_vector: bool = field(
        default=False,
        metadata={DESCRIPTION: "Создавать диаграммы и графики в SVG."},
    )
    page_break_before_h1: bool = field(
        default=True,
        metadata={DESCRIPTION: "Начинать заголовки первого уровня с новой страницы."},
    )

    def __post_init__(self) -> None:
        """Check the configuration for page numbers and the table of contents."""
        depth = self.toc_depth
        if (
            isinstance(depth, bool)
            or not isinstance(depth, int)
            or not MIN_TOC_DEPTH <= depth <= MAX_TOC_DEPTH
        ):
            message = f"{MANIFEST}: `toc_depth` must be an integer from 1 to 6"
            raise BuildError(message)
        setting = self.page_numbers
        if isinstance(setting, bool):
            return
        if not isinstance(setting, str) or not re.fullmatch(PAGE_NUMBER_PATTERN, setting):
            message = (
                f"{MANIFEST}: `page_numbers` must be a boolean or a template "
                f"with one {PAGE_NUMBER_PLACEHOLDER}"
            )
            raise BuildError(message)

    @property
    def markdown(self) -> list[str]:
        """Only the chapters read by Pandoc, preflight and Markdown lint."""
        return [name for name in self.chapters if Path(name).suffix.lower() == ".md"]


def _fail(text: str) -> None:
    raise BuildError(text)


def load_manifest(src: Path) -> Manifest:
    """Load manifest."""
    if not src.is_dir():
        _fail(f"not a directory: {src}")
    path = src / MANIFEST
    if not path.exists():
        _fail(
            f"no {MANIFEST} in {src}\n"
            f"  create one with:\n"
            f'    output = "thesis.docx"\n'
            f'    chapters = ["INTRO.md", "CHAPTER_1.md", "REFERENCES.md"]',
        )
    with path.open("rb") as source_file:
        cfg = tomllib.load(source_file)
    output = _validated_output(cfg)
    prefer_vector = cfg.get("prefer_vector", Manifest.prefer_vector)
    if not isinstance(prefer_vector, bool):
        _fail(f"{MANIFEST}: `prefer_vector` must be true or false")
    return Manifest(
        chapters=_validated_chapters(cfg, src, output),
        output=output,
        frame=_frame_enabled(cfg),
        toc=bool(cfg.get("toc", Manifest.toc)),
        toc_depth=cfg.get("toc_depth", Manifest.toc_depth),
        page_numbers=cfg.get("page_numbers", Manifest.page_numbers),
        number_sections=bool(cfg.get("number_sections", Manifest.number_sections)),
        prefer_vector=prefer_vector,
        page_break_before_h1=bool(cfg.get("page_break_before_h1", Manifest.page_break_before_h1)),
    )


def _frame_enabled(config: dict[str, Any]) -> bool:
    frame = config.get("frame")
    return isinstance(frame, dict) or bool(frame)


def _validated_chapters(config: dict[str, Any], src: Path, output: str) -> list[str]:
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
        if (src / name).resolve() == destination:
            _fail(f"{MANIFEST}: output is also listed as an input chapter: {name}")


def _validated_output(config: dict[str, Any]) -> str:
    output = config.get("output", Manifest.output)
    if Path(output).is_absolute() or ".." in Path(output).parts:
        message = (
            f"{MANIFEST}: `output` must be a plain name inside the chapter "
            f"directory, got {output!r}"
        )
        raise BuildError(message)
    return output
