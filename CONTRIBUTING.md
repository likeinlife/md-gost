# Разработка

Как менять сам инструмент. Сборка своего документа описана в
[README](README.md). Правила для ИИ-агентов — в [AGENTS.md](AGENTS.md).

## Состав репозитория

| Путь | Назначение |
|------|------------|
| `packages/md-gost/` | Команда `md-gost`: lint, format, build, postlint, lsp |
| `packages/md-gost-build/` | Сборщик Markdown → ГОСТ `.docx` и тесты |
| `packages/md-gost-lint/` | Общий парсер Markdown, линтер, форматтер и LSP |
| `packages/md-gost-postlint/` | Проверка OOXML готового `.docx` |
| `packages/idef0/` | Диаграммы IDEF0 |
| `examples/` | Образцы документов (`markup/`, lab, курсовые, ВКР) |
| `editors/zed/`, `editors/vscode/` | Расширения редактора поверх `md-gost lsp` |
| `.claude/skills/gost-doc/` | Правила текста, которые сборка не проверяет |
| `.claude/skills/gost-config/` | Опции `book.toml` и `mdlint.toml` |
| `.claude/skills/idef0/` | Правила диаграмм IDEF0 в главах |

У `packages/md-gost-postlint/` своего манифеста нет: его подключает корневой
`pyproject.toml`. У остальных пакетов свой `pyproject.toml`, и настройки Ruff,
Pyrefly и pytest живут там. Рабочие каталоги `.md-to-gost/` и `.venv/`
добавлены в `.gitignore`.

## Модель документа

Сборщик и линтер работают с общими объектами `gost_lint.markdown.Document`.
Парсер хранит блоки и дерево разметки внутри них. При изменении синтаксиса
проверьте как диапазоны текста в редакторе, так и вывод DOCX. За нумерацию
и разрешение ссылок при сборке отвечает `gost_builder/native/analysis.py`,
за запись объектов Word — модули в `gost_builder/native/`.

## Проверки

Ruff и wemake-python-styleguide запускает корневой pre-commit:

```bash
pre-commit run --all-files
```

Конфигурация WPS — `setup.cfg` в `packages/md-gost/`, `packages/md-gost-lint/`
и `packages/md-gost-build/`. Pyrefly в pre-commit не входит. Из каталога
пакета, который меняли:

```bash
uvx pyrefly check
```

У сборщика те же проверки расписаны в его
[README](packages/md-gost-build/README.md#проверки-кода).

## Тесты

Для полного набора тестов сборщика установите [PlantUML и Graphviz](INSTALL.md).
Проверки генерации Word выполняются без Pandoc. Каждую команду запускайте из корня
репозитория.

```bash
cd packages/md-gost && uv run --group dev pytest
cd packages/md-gost-build && uv run --group dev --extra plots pytest
cd packages/md-gost-lint && uv run --group dev pytest
```

Золотой тест сборщика сверяет `examples/markup/`. После правки исходников этого
документа пересоберите `examples/markup/example.docx` и коммитьте его вместе с ними.
Кеш `.md-to-gost/` в коммит не входит.
