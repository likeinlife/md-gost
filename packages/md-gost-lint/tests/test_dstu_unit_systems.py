"""DSTU diameter signs and mixed Russian/Latin unit notations."""

import subprocess
import sys
from pathlib import Path

from conftest import TOOL, rules_found, run_lint

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
MANIFEST = 'profile = "dstu-2026"\nwork_type = "course-paper"\nchapters = ["chapter.md"]\n'
DIAMETER = "UNIT006"
MIXED = "UNIT007"
NOTE = "message"


def _work(sandbox: Path, body: str) -> Path:
    (sandbox / "book.toml").write_text(MANIFEST, encoding=UTF8)
    text = f"# Тема\n\n## Раздел\n\n{body}\n"
    (sandbox / CHAPTER).write_text(text, encoding=UTF8)
    return sandbox


def _rules(target: Path) -> set[str]:
    return rules_found(target, NO_CONFIG)


def _fix(work: Path) -> None:
    script = str(TOOL / "md_lint.py")
    command = [sys.executable, script, str(work), "--fix", NO_CONFIG]
    subprocess.run(command, check=False, capture_output=True, text=True)


class TestDiameter:
    def test_diameter_in_prose(self, sandbox: Path) -> None:
        work = _work(sandbox, "Отверстие ∅20 и вал Ø 10 мм, ещё ⌀5 и ø8.")
        assert DIAMETER in _rules(work)
        _, issues = run_lint(work, NO_CONFIG)
        notes = [row[NOTE] for row in issues if row["rule"] == DIAMETER]
        assert notes
        assert all("диаметр" in note for note in notes)

    def test_diameter_in_code_silent(self, sandbox: Path) -> None:
        body = (
            "Размер в коде: `∅20`.\n\n"
            "$$\n"
            "d = ∅20\n"
            "$$\n\n"
            "```\n"
            "⌀10\n"
            "```\n\n"
            "Ссылка [чертёж](https://example.com/Ø10).\n"
        )
        assert DIAMETER not in _rules(_work(sandbox, body))

    def test_format_keeps_diameter(self, sandbox: Path) -> None:
        work = _work(sandbox, "Отверстие ∅20 мм.")
        _fix(work)
        after = (work / CHAPTER).read_text(encoding=UTF8)
        assert "∅20" in after
        assert DIAMETER in _rules(work)


class TestMixedSystems:
    def test_russian_only_silent(self, sandbox: Path) -> None:
        body = "Длина 10 мм, масса 2 кг, мощность 5 кВт."
        assert MIXED not in _rules(_work(sandbox, body))

    def test_mixed_mm_and_mm_latin(self, sandbox: Path) -> None:
        body = "Длина 10 мм.\n\nШирина 10 mm."
        work = _work(sandbox, body)
        assert MIXED in _rules(work)
        _, issues = run_lint(work, NO_CONFIG)
        mix = [row for row in issues if row["rule"] == MIXED]
        assert len(mix) == 1
        assert "мм" in mix[0][NOTE]
        assert "mm" in mix[0][NOTE]

    def test_mixed_skips_code(self, sandbox: Path) -> None:
        body = "Длина 10 мм.\n\nВ коде `10 mm` и формуле:\n\n$$\nx = 10 mm\n$$\n\n```\n10 mm\n```\n"
        assert MIXED not in _rules(_work(sandbox, body))
