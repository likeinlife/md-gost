"""Check ordered delivery, the submission limit and atomic publication on failure."""

from pathlib import Path
from subprocess import CompletedProcess
from threading import Event
from unittest.mock import patch
from zipfile import ZipFile

import pytest
from docx import Document
from docx.shared import Cm
from png_helpers import make_png
from test_helpers import ENCODING, MANIFEST

from gost_builder.errors import BuildError
from gost_builder.pipeline import build

RUN = "gost_builder.native.renderers.subprocess.run"
CHAPTER = "CHAPTER_1.md"
CACHE = ".md-to-gost"
JOBS = 2
BODY = """# Данные

![](chart.py){#fig:first width="2cm"}

![Оценка](chart.py){#fig:second width="3cm"}

![Динамика](chart.py){#fig:third width="4cm"}

См. рисунки [@fig:first], [@fig:second] и [@fig:third].
"""


def _book(folder: Path) -> None:
    (folder / "book.toml").write_text(MANIFEST, encoding=ENCODING)
    (folder / CHAPTER).write_text(BODY, encoding=ENCODING)
    (folder / "chart.py").touch()


class _Plots:
    """Complete the second image before the first, without sleeps or timing assertions."""

    def __init__(self, *, parallel: bool = True, failure: str = "") -> None:
        self.parallel = parallel
        self.failure = failure
        self.second_done = Event()
        self.finished: list[int] = []

    def __call__(self, command: list[str], *, cwd: Path, check: bool) -> CompletedProcess[str]:
        assert not check
        assert Path(command[-2]) == cwd / "chart.py"
        target = Path(command[-1])
        index = int(target.stem.split("_")[-1])
        if index == 1 and self.parallel:
            assert self.second_done.wait(timeout=10)
        if self.failure and index == 1:
            return CompletedProcess(command, int(self.failure == "exit"))
        make_png(target, 20 + index, 20)
        self.finished.append(index)
        if index > 1:
            self.second_done.set()
        return CompletedProcess(command, 0)


def test_static_image_does_not_take_a_worker_slot(tmp_path: Path) -> None:
    _book(tmp_path)
    source = BODY.replace("![Оценка](chart.py)", "![Оценка](photo.png)")
    (tmp_path / CHAPTER).write_text(source, encoding=ENCODING)
    make_png(tmp_path / "photo.png", 15, 20)
    plots = _Plots()
    with patch(RUN, plots):
        output = build(tmp_path, lint_enabled=False, jobs=JOBS)
    assert plots.finished == [3, 1]
    _check_captions(output)


def test_parallel_matches_sequential_document(tmp_path: Path) -> None:
    _book(tmp_path)
    sequential = _Plots(parallel=False)
    with patch(RUN, sequential):
        before = _parts(build(tmp_path, lint_enabled=False))
    assert sequential.finished == [1, 2, 3]
    parallel = _Plots()
    with patch(RUN, parallel):
        output = build(tmp_path, lint_enabled=False, jobs=JOBS)
    assert parallel.finished == [2, 1, 3]
    assert _parts(output) == before
    _check_captions(output)


def _parts(path: Path) -> dict[str, bytes]:
    with ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist() if name.startswith("word/")}


def _check_captions(output: Path) -> None:
    doc = Document(str(output))
    text = [para.text for para in doc.paragraphs if para.text]
    assert "Рисунок 1 – Данные" in text
    assert "Рисунок 2 – Оценка" in text
    assert "Рисунок 3 – Динамика" in text
    assert "См. рисунки 1, 2 и 3." in text
    assert [shape.width for shape in doc.inline_shapes] == [Cm(2), Cm(3), Cm(4)]


@pytest.mark.parametrize("failure", ["exit", "missing"])
def test_failure_stops_queue_and_preserves_outputs(tmp_path: Path, failure: str) -> None:
    _book(tmp_path)
    output = tmp_path / "out.docx"
    output.write_bytes(b"previous")
    cache = tmp_path / CACHE
    preview = cache / "img" / "plot_01.png"
    preview.parent.mkdir(parents=True)
    preview.write_bytes(b"previous image")
    plots = _Plots(failure=failure)
    with patch(RUN, plots), pytest.raises(BuildError, match=r"CHAPTER_1\.md:3:"):
        build(tmp_path, lint_enabled=False, jobs=JOBS)
    assert plots.finished == [2]
    assert output.read_bytes() == b"previous"
    assert preview.read_bytes() == b"previous image"
    assert list(cache.iterdir()) == [preview.parent]


@pytest.mark.parametrize("jobs", [-1, 0, True])
def test_invalid_jobs_before_reading_book(tmp_path: Path, jobs: int) -> None:
    with pytest.raises(BuildError, match="--jobs"):
        build(tmp_path, jobs=jobs)
    assert not (tmp_path / CACHE).exists()
