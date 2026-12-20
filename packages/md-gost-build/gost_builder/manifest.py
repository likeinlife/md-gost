"""Read and validate md-to-gost build manifests."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NoReturn

from gost_core import Work
from gost_core.profile import MANIFEST, Profile, Setting, WorkType

from gost_builder.errors import BuildError
from gost_builder.frame.settings import FrameSettings, frame_params
from gost_builder.front import NAMED_ITEM_DEPTH, VKR_TYPES, Front, read_front
from gost_builder.object_numbering import (
    ObjectNumbering,
    read_object_numbering,
    require_dstu_for_section,
)
from gost_builder.profile import read_choice, read_settings
from gost_builder.source_paths import validated_chapters, validated_output

DESCRIPTION = "description"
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
    object_numbering: ObjectNumbering = field(
        default=ObjectNumbering.CONTINUOUS,
        metadata={
            DESCRIPTION: (
                "Нумерация рисунков, таблиц, формул и листингов: continuous — сквозная; "
                "section — в пределах раздела основной части (только dstu-2026). "
                "Приложения всегда с буквой."
            ),
        },
    )
    prefer_vector: bool = field(
        default=False,
        metadata={DESCRIPTION: "Создавать диаграммы и графики в SVG."},
    )
    page_break_before_h1: bool = field(
        default=True,
        metadata={DESCRIPTION: "Начинать заголовки первого уровня с новой страницы."},
    )
    profile: Profile | None = field(
        default=None,
        metadata={DESCRIPTION: "Профиль оформления. Для правил ДГТУ 2026 укажите dstu-2026."},
    )
    work_type: WorkType | None = field(
        default=None,
        metadata={DESCRIPTION: "Вид письменной работы. Обязателен, когда выбран профиль ДГТУ."},
    )
    front: Front | None = field(
        default=None,
        metadata={
            DESCRIPTION: "Титул, задание и аннотация ВКР. Содержание ставится после аннотации.",
        },
    )

    frame_settings: FrameSettings = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        """Check page numbers, the table of contents, and the DSTU profile."""
        chosen: dict[str, str] = {}
        if self.profile is not None:
            chosen[Setting.PROFILE] = str(self.profile)
        if self.work_type is not None:
            chosen[Setting.WORK_TYPE] = str(self.work_type)
        read_choice(chosen)
        require_dstu_for_section(self.object_numbering, self.profile)
        depth = self.toc_depth
        if (
            self.front is not None
            and isinstance(depth, int)
            and not isinstance(depth, bool)
            and depth < NAMED_ITEM_DEPTH
        ):
            depth = NAMED_ITEM_DEPTH
            object.__setattr__(self, "toc_depth", depth)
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

    def read_work(self, src: Path, root: Path) -> Work:
        """Load chapters using the settings already validated for this build."""
        work = Work(
            src,
            src / MANIFEST,
            self.chapters,
            toc=self.toc,
            profile=self.profile,
            work_type=self.work_type,
        )
        work.load_chapters(root)
        return work


def _fail(text: str) -> NoReturn:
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
    return _from_settings(read_settings(path), src)


def _from_settings(cfg: dict[str, Any], src: Path) -> Manifest:
    profile, work_type = read_choice(cfg)
    output = validated_output(cfg.get("output", Manifest.output), src)
    chapters = validated_chapters(cfg, src, output)
    framed = _frame_enabled(cfg)
    return Manifest(
        chapters=chapters,
        output=output,
        frame=framed,
        frame_settings=_frame_settings(cfg, chapters) if framed else {},
        toc=cfg.get("toc", Manifest.toc),
        toc_depth=cfg.get(
            "toc_depth",
            NAMED_ITEM_DEPTH if work_type in VKR_TYPES else Manifest.toc_depth,
        ),
        page_numbers=cfg.get("page_numbers", Manifest.page_numbers),
        number_sections=cfg.get("number_sections", Manifest.number_sections),
        object_numbering=read_object_numbering(cfg),
        prefer_vector=cfg.get("prefer_vector", Manifest.prefer_vector),
        page_break_before_h1=cfg.get("page_break_before_h1", Manifest.page_break_before_h1),
        profile=profile,
        work_type=work_type,
        front=read_front(cfg, work_type, chapters),
    )


def _frame_settings(config: dict[str, Any], chapters: list[str]) -> FrameSettings:
    continuous = any(name.lower().endswith(".docx") for name in chapters)
    return frame_params(config, continuous=continuous)


def _frame_enabled(config: dict[str, Any]) -> bool:
    frame = config.get("frame")
    return isinstance(frame, dict) or bool(frame)
