"""Verify that the renderer shares neither unfinished images nor document styles."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import CompletedProcess
from threading import Barrier
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from png_helpers import make_png
from test_helpers import ENCODING, MANIFEST

from gost_builder.pipeline import build
from gost_builder.postprocess.styles import cached_style_names, style_name

WORKERS = 2
SOURCE = '```{.plot #fig:demo caption="Проверка"}\npass\n```\n'


def test_concurrent_plots(tmp_path: Path) -> None:
    (tmp_path / "book.toml").write_text(MANIFEST, encoding=ENCODING)
    (tmp_path / "CHAPTER_1.md").write_text(SOURCE, encoding=ENCODING)
    renderer = _Renderer()
    with (
        patch("gost_builder.native.renderers.subprocess.run", renderer),
        ThreadPoolExecutor(max_workers=WORKERS) as pool,
    ):
        outputs = list(pool.map(_build, [tmp_path] * WORKERS))
    assert len(set(renderer.paths)) == WORKERS
    preview = tmp_path / ".md-to-gost" / "img" / "plot_01.png"
    with ZipFile(outputs[0]) as package:
        assert package.read("word/media/image1.png") == preview.read_bytes()
    assert all(not path.exists() for path in renderer.paths)


def _build(folder: Path) -> Path:
    return build(folder, lint_enabled=False)


class _Renderer:
    def __init__(self) -> None:
        self.paths: list[Path] = []
        self.ready = Barrier(WORKERS)

    def __call__(self, command: list[str], *, cwd: Path, check: bool) -> CompletedProcess[str]:
        assert cwd.is_dir()
        assert not check
        target = Path(command[-1])
        self.paths.append(target)
        make_png(target, 30, 30)
        self.ready.wait(timeout=10)
        return CompletedProcess(command, 0)


def test_repeated_style_lookup() -> None:
    doc = Document()
    paragraphs = [doc.add_paragraph() for _ in range(10)]
    with patch("gost_builder.postprocess.styles._read_name", return_value="Normal") as read:
        with cached_style_names():
            assert all(style_name(para) == "Normal" for para in paragraphs)
        read.assert_called_once()
        read.reset_mock()
        style_name(paragraphs[0])
        read.assert_called_once()


def test_style_scope() -> None:
    first = Document()
    second = Document()
    first.styles.add_style("Sample", WD_STYLE_TYPE.PARAGRAPH)
    second.styles.add_style("Sample", WD_STYLE_TYPE.PARAGRAPH)
    paragraph = first.add_paragraph(style="Sample")
    other = second.add_paragraph(style="Sample")
    second.styles["Sample"].name = "Another"
    with cached_style_names():
        assert style_name(paragraph) == "Sample"
        assert style_name(other) == "Another"
        paragraph.style = "Heading 1"
        assert style_name(paragraph) == "Heading 1"
