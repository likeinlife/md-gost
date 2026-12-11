"""DSTU technical-prose rules: units, signs, ranges; profile-gated."""

import subprocess
import sys
from pathlib import Path

from conftest import TOOL, rules_found, run_lint

from gost_lint.unit_names import NBSP
from gost_lint.unit_space import UNIT_SPACE

UTF8 = "utf-8"
NO_CONFIG = "--no-config"
CHAPTER = "chapter.md"
MANIFEST = 'profile = "dstu-2026"\nwork_type = "course-paper"\nchapters = ["chapter.md"]\n'
MARKS = "UNIT002"
STANDARD = "UNIT003"
SPAN = "UNIT004"
PRODUCT = "UNIT005"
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


class TestProfileGate:
    def test_absent_profile_silent(self, sandbox: Path) -> None:
        chapter = sandbox / CHAPTER
        chapter.write_text("# Тема\n\nЗначение 80% и 20 °С по ГОСТ.\n", encoding=UTF8)
        unit_rules = {rule for rule in _rules(chapter) if rule.startswith("UNIT")}
        assert unit_rules == set()


class TestUnitSpace:
    def test_percent_celsius_nbsp(self, sandbox: Path) -> None:
        work = _work(sandbox, "Доля 80% при температуре 20 °С, угол +20°.")
        assert UNIT_SPACE in _rules(work)
        _fix(work)
        after = (work / CHAPTER).read_text(encoding=UTF8)
        assert f"80{NBSP}%" in after
        assert f"20{NBSP}°С" in after
        assert "+20°" in after
        assert UNIT_SPACE not in _rules(work)


class TestBareSigns:
    def test_bare_signs_and_index(self, sandbox: Path) -> None:
        body = "Доля равна %, номер №, порог >, оформление по ГОСТ."
        found = _rules(_work(sandbox, body))
        assert {MARKS, STANDARD} <= found

    def test_numbered_forms_silent(self, sandbox: Path) -> None:
        body = f"Доля 80{NBSP}%, номер № 3, порог > 5, по ГОСТ 19.701-90 и ГОСТ Р 7.0.100."
        found = _rules(_work(sandbox, body))
        assert found.isdisjoint({UNIT_SPACE, MARKS, STANDARD})

    def test_header_explication_ok(self, sandbox: Path) -> None:
        body = (
            "Показатель по формуле [@eq:k].\n\n"
            "<!-- #eq:k -->\n\n"
            "$$K = a$$\n\n"
            "где $a$ — длина, мм;\n"
            "$b$ — доля, %.\n\n"
            "Состав в таблице [@tbl:x].\n\n"
            "<!-- #tbl:x Состав -->\n\n"
            "| Длина, мм | Доля, % |\n|---|---|\n| 1 | 2 |\n\n"
            "Итог раздела.\n"
        )
        assert MARKS not in _rules(_work(sandbox, body))


class TestRangesAndProducts:
    def test_range_and_percent(self, sandbox: Path) -> None:
        work = _work(sandbox, "Интервал от 1 мм до 5 мм и от 15 % до 30 %.")
        assert SPAN in _rules(work)
        _, issues = run_lint(work, NO_CONFIG)
        notes = [row[NOTE] for row in issues if row["rule"] == SPAN]
        assert any("от 1 до 5 мм" in note for note in notes)
        assert all("%" not in note for note in notes)

    def test_product_sign(self, sandbox: Path) -> None:
        body = "Произведение кг х мс и мм x см."
        assert PRODUCT in _rules(_work(sandbox, body))

    def test_skips_opaque_and_meter(self, sandbox: Path) -> None:
        body = (
            "В том числе см. текст; длина 10 м не ловится.\n\n"
            "Код: `80%` и ссылка [сайт](https://example.com/80%).\n\n"
            "$$\n"
            "x = 80%\n"
            "$$\n\n"
            "```\n"
            "80%\n"
            "```\n"
        )
        found = _rules(_work(sandbox, body))
        blocked = {UNIT_SPACE, MARKS, SPAN, PRODUCT, "UNIT006", "UNIT007"}
        assert found.isdisjoint(blocked)
