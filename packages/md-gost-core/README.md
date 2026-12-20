# md-gost-core

В пакете `gost_core` живут парсер Markdown, дерево документа и общие настройки
учебной работы. Для него достаточно Python 3.11 или новее и стандартной библиотеки.

`Work` хранит порядок глав из `book.toml`, профиль оформления и вид работы.
В `work.docs` попадают только главы Markdown. Для каждой главы `Document`
хранит исходный текст, блоки `Block`, узлы строчной разметки `Inline` и их
координаты. По ним редактор находит ссылки и показывает диагностику.

```python
from pathlib import Path

from gost_core import Work

root = Path.cwd()
work = Work.from_manifest(root / "examples/markup/book.toml", root)
for chapter in work.docs:
    for heading in chapter.of_kind("heading"):
        print(chapter.rel, heading.start, heading.text)
```

Для отдельной строки или буфера редактора используйте
`Document.from_text(path, root, text)`. Метод `Work.from_file(path, root)`
добавляет контекст соседних глав для проверки одного файла.

[Сборщик](../md-gost-build/README.md) передаёт в `Work` уже проверенные
настройки и загружает главы методом `load_chapters`. [Линтер](../md-gost-lint/README.md)
проверяет эту работу, а генератор Word читает те же объекты `Document`.
[Постлинтер](../md-gost-postlint/README.md) работает с готовым DOCX и
не требует парсера Markdown.

## Установка и проверка

Общая установка `md-gost` уже включает `gost_core`. Чтобы использовать
только парсер из другого проекта, установите `uv pip install /path/to/md-gost/packages/md-gost-core`.

Из каталога пакета можно запустить тесты и собрать отдельный wheel.

```bash
uv run --group dev pytest
uvx pyrefly check
uv build --wheel
```
