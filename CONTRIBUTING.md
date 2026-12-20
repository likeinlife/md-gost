# Разработка

Как менять сам инструмент. Сборка своего документа описана в
[README](README.md). Правила для ИИ-агентов — в [AGENTS.md](AGENTS.md).

## Состав репозитория

| Путь | Назначение |
|------|------------|
| [`packages/md-gost/`](packages/md-gost/README.md) | Команда `md-gost` с подкомандами lint, format, build, postlint, lsp |
| [`packages/md-gost-core/`](packages/md-gost-core/README.md) | Парсер Markdown, общее дерево разметки и модель работы |
| [`packages/md-gost-build/`](packages/md-gost-build/README.md) | Сборка документа Word и вставка готовых глав |
| [`packages/md-gost-lint/`](packages/md-gost-lint/README.md) | Линтер Markdown, форматтер и LSP |
| [`packages/md-gost-postlint/`](packages/md-gost-postlint/README.md) | Проверка OOXML итогового документа |
| `packages/idef0/` | Диаграммы IDEF0 |
| `examples/` | Образцы документов (`markup/`, lab, курсовые, ВКР) |
| `editors/zed/`, `editors/vscode/` | Расширения редактора поверх `md-gost lsp` |
| [`skills/md-gost/`](skills/md-gost/SKILL.md) | Переносимый скилл для проектов с установленной командой |
| `.claude/skills/gost-doc/` | Правила текста, которые сборка не проверяет |
| `.claude/skills/gost-config/` | Опции `book.toml` и `mdlint.toml` |
| `.claude/skills/idef0/` | Правила диаграмм IDEF0 в главах |

У каждого пакета есть свой `pyproject.toml` с зависимостями и настройками
Ruff, Pyrefly и pytest. Корневой `pyproject.toml` объединяет пакеты для
установки команды `md-gost`. Рабочие каталоги `.md-to-gost/` и `.venv/`
добавлены в `.gitignore`.

## Модель документа

За синтаксис отвечает `gost_core.markdown`. Объект `Work` объединяет
Markdown-главы из `book.toml`. Каждая глава представлена объектом `Document`,
который хранит исходный текст, блоки `Block` и дерево строчной разметки
`Inline`. При изменении синтаксиса проверьте позиции в редакторе, диагностику
линтера и вывод DOCX.

Сборщик передаёт работу в `gost_lint.api.check` и использует те же объекты глав
для генерации Word. За нумерацию и разрешение ссылок отвечает
`gost_builder/native/analysis.py`, за запись объектов Word — остальные
модули в `gost_builder/native/`. После вставки готовых глав сборщик вызывает
`gost_docx_lint.check` для итогового DOCX. Обе проверки идут в процессе
сборщика. Флаг `--no-lint` пропускает только проверку правил Markdown.

## Проверки

Ruff и wemake-python-styleguide запускает корневой pre-commit:

```bash
pre-commit run --all-files
```

Конфигурация WPS хранится в `setup.cfg` каждого пакета. Pyrefly запускайте
отдельно из каталога каждого изменённого пакета.

```bash
uvx pyrefly check
```

У сборщика те же проверки расписаны в его
[README](packages/md-gost-build/README.md#проверки-кода).

## Тесты

Для полного набора тестов сборщика установите [PlantUML и Graphviz](INSTALL.md).
Запускайте команды из корня репозитория.

```bash
(cd packages/md-gost && uv run --group dev pytest)
(cd packages/md-gost-core && uv run --group dev pytest)
(cd packages/md-gost-build && uv run --group dev --extra plots pytest)
(cd packages/md-gost-lint && uv run --group dev pytest)
(cd packages/md-gost-postlint && uv run --group dev pytest)
(cd packages/idef0 && uv run --group dev pytest)
```

В CI тесты каждого пакета идут в отдельном окружении. Интеграционные тесты
IDEF0 и Matplotlib в `packages/md-gost-build/tests/test_idef0_render.py`
проверяют запись PNG и SVG. Перед публикацией релиза CI устанавливает wheel
в чистое окружение и запускает `lint`, `build` и `postlint` на копии
`examples/lab/` за пределами репозитория.

При изменении команд, разметки или опций манифеста сверьте примеры в
[`skills/md-gost/references/`](skills/md-gost/references/). Пользователю
доступны только установленная команда и содержимое `skills/md-gost/`.
Ссылки внутри скилла должны работать после копирования этой папки.
В CI архив `md-gost-skill.zip` распаковывается в отдельный проект.
Из шаблонов `assets/book.toml.in` и `assets/report.md` собирается отчёт.
Расширение `.in` исключает шаблон из поиска манифестов в проекте пользователя.

Золотой тест сверяет сборку `examples/markup/` со снимком в
`packages/md-gost-build/tests/golden.json`. Тест `test_example_parity.py`
пересобирает четыре остальные работы во временных каталогах и сравнивает
их с эталонными DOCX из `examples/`. При изменении исходников примера
пересоберите его и проверьте результат перед обновлением эталона.
Кеш `.md-to-gost/` в коммит не входит.

## Шаблоны Word

При изменении исходников стилей в `gost_builder/reference/` обновите оба
шаблона командой `(cd packages/md-gost-build && uv run python generate_templates.py)`.
Они входят в сборщик и в общий wheel. Тест `test_templates.py` сравнивает
все части шаблонов с результатом генерации из текущего кода.
