"""Combined acceptance cases for the original and direct DOCX writers."""

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest
from docx import Document
from test_helpers import build

pytestmark = pytest.mark.build

MANIFEST = """chapters = ["intro.md", "analysis.md", "sources.md", "appendix.md"]
output = "result.docx"
number_sections = true
object_numbering = "section"
profile = "dstu-2026"
work_type = "course-project"
toc_depth = 3
"""
CHAPTERS = {
    "intro.md": """# Введение {-}

См. формулу [@eq:k], таблицу [@tbl:ops] и листинг [@lst:sum].
Методика описана в источниках [@bib:web; @bib:book].[^src]

[^src]: Измерения за два периода.
""",
    "analysis.md": r"""# Обработка данных

## Сравнение *результатов* {.page}

В таблице [@tbl:ops] приведены исходные данные.

<!-- #tbl:ops Операции -->

| Ключ | Значение |
|------|----------|
| `a|b` | $x_1$ |
| итог | [@eq:k] |

<!-- #eq:k -->

$$K = \frac{\sum_{i=1}^{n} w_i x_i}{\sum_{i=1}^{n} w_i}$$

где $w_i$ — вес критерия;
$x_i$ — оценка.

<!-- {.unnumbered} -->

$$K = 1$$

Результат описан в [приложении А](#code).
""",
    "sources.md": """<!-- #bib:book Описание книги. -->
<!-- #bib:web Описание сайта. -->
""",
    "appendix.md": """# Приложение А. Реализация {#code .landscape paper="a3"}

```{.python #lst:sum caption="Подсчёт"}
return sum(xs)
```

Упоминание [@bib:web] и пример `[@fig:literal]`.
""",
}


def _write_example(root: Path) -> Path:
    (root / "book.toml").write_text(MANIFEST, encoding="utf-8")
    for name, chapter in CHAPTERS.items():
        (root / name).write_text(chapter, encoding="utf-8")
    return root / "result.docx"


def test_cross_chapter_layout(tmp_path: Path) -> None:
    output = _write_example(tmp_path)
    completed = build(tmp_path)
    assert completed.returncode == 0, completed.stderr
    doc = Document(str(output))
    paragraphs = [para.text for para in doc.paragraphs]
    text = "\n".join(paragraphs)
    assert "формулу (1.1), таблицу 1.1 и листинг 1" in text
    assert "источниках [1, 2]" in text
    assert "Упоминание [1] и пример [@fig:literal]" in text
    assert paragraphs.index("Описание сайта.") < paragraphs.index("Описание книги.")
    assert paragraphs.index("Описание книги.") < paragraphs.index("Приложение А\nРеализация")
    assert doc.tables[0].cell(1, 0).text == "a|b"
    assert doc.tables[0].cell(2, 1).text == "(1.1)"
    assert doc.sections[-1].page_width == pytest.approx(420 * 36000, abs=700)
    with ZipFile(output) as archive:
        xml = ET.fromstring(archive.read("word/document.xml"))
        assert xml.find(".//{*}oMath/{*}f") is not None
        assert xml.find(".//{*}footnoteReference") is not None
        assert "Измерения" in archive.read("word/footnotes.xml").decode()


def test_failed_rebuild_preserves_previous_file(tmp_path: Path) -> None:
    output = _write_example(tmp_path)
    assert build(tmp_path).returncode == 0
    previous = output.read_bytes()
    (tmp_path / "analysis.md").write_text("# Глава\n", encoding="utf-8")
    failed = build(tmp_path)
    assert failed.returncode != 0
    assert "Undefined cross-reference" in failed.stderr
    assert output.read_bytes() == previous
