# md-gost

Инструмент собирает документ по ГОСТ из Markdown в файл `.docx`: рендерит
PlantUML-диаграммы, проставляет сквозную нумерацию рисунков и таблиц, собирает
список литературы и применяет стили (Times New Roman 14 pt, полуторный
интервал, поля 30/10/20/20 мм, обрамлённые таблицы).

В экспериментальной ветке линтер, редактор и сборщик используют
[общий парсер Markdown](packages/md-gost-core/README.md). При сборке парсер
разбирает каждую главу один раз. Генератор Word получает то же дерево
разметки, которое проверил линтер.
Поддерживается [разметка md-gost](packages/md-gost-build/README.md) и
[подмножество LaTeX для формул](packages/md-gost-build/README.md#формулы).
При переносе существующей работы проверьте в Word формулы и разрывы страниц.

В [манифесте примера](examples/markup/book.toml) между двумя готовыми DOCX перечислены
главы в Markdown. В [собранном отчёте](examples/markup/example.docx) титульный лист
стоит перед содержанием, а альбомный лист проверки завершает работу.

## Установка

Нужны Python 3.11 или новее и
[uv](https://docs.astral.sh/uv/getting-started/installation/). Из корня
репозитория:

```bash
uv tool install .
```

Команда `md-gost` после этого доступна из любого каталога. Если оболочка её
не видит, выполните `uv tool update-shell` и откройте новый терминал.
Обновление после изменений в репозитории: `uv tool install --force .`.

Графики Matplotlib и Seaborn — `uv tool install '.[plots]'`. Диагностика
в редакторе — `uv tool install '.[lsp]'` (оба сразу: `'.[lsp,plots]'`).

В своё виртуальное окружение:

```bash
uv venv
uv pip install .          # или uv pip install '.[plots]'
```

Для диаграмм PlantUML установите [PlantUML](INSTALL.md#plantuml).
Для запуска jar потребуется Java, для части диаграмм ещё и Graphviz (`dot`).
Полный пример `examples/markup/` использует PlantUML и дополнение `.[plots]`.
Проверить базовую установку без внешних программ можно на лабораторной работе.

```bash
md-gost build examples/lab/
```

Установленный пакет включает парсер, шаблоны, сборщик, линтер и постлинтер.
Для запуска хватит каталога работы. Сеть нужна при установке и обновлении
зависимостей.

Пример из любого каталога:

```bash
md-gost build /путь/к/документу
md-gost lint /путь/к/документу
```

## Сборка

Путь к каталогу с манифестом `book.toml`:

```bash
md-gost build examples/markup/
```

Сборщик создаёт стили Word, вставляет готовые главы и проверяет итоговый
документ. Только после этого он записывает файл рядом с манифестом под
именем из `output`. При ошибке предыдущая версия файла остаётся на месте.

Команда `md-gost build --no-lint examples/markup/` пропускает только проверку
правил Markdown. Неразрешённая ссылка по-прежнему прерывает сборку, а
постлинтер проверяет весь DOCX, включая вставленные главы.

## Свой документ

1. Каталог, например `docs/report/`.
2. Текст в Markdown и `book.toml`.
3. `md-gost build docs/report/`.

```toml
output = "report.docx"   # по умолчанию output.docx
toc = false              # оглавление «Содержание»; по умолчанию true
page_numbers = "P-PREFIX-{page}"  # P-PREFIX-1, P-PREFIX-2, … справа внизу

chapters = [             # обязательное поле, порядок = порядок в документе
  "Титульный лист.docx",
  "chapter.md",
  "Акт.docx",
]
```

`chapters` — единственное обязательное поле. Порядок глав задаётся списком,
файлы вне списка в сборку не входят. При включённом оглавлении `toc_depth = 4`
добавляет в него заголовки с первого по четвёртый уровень. По умолчанию глубина
равна двум. Для простых номеров `1`, `2`, `3` задайте `page_numbers = true`.
Нумерация работает и при `toc = false`.

Готовые `.docx` можно ставить в начало, между главами и в конец работы. Каждый
начинается с новой страницы и сохраняет свои разделы, ориентацию и колонтитулы.
Нумерация страниц сквозная. Рамку из `[frame]` сборщик добавляет только на
страницы, созданные из Markdown. [Вставка готовых документов](packages/md-gost-build/README.md#готовые-документы-word)

Образцы документов — в [`examples/`](examples/): полная витрина разметки
[`examples/markup/`](examples/markup/) и короткие работы разных видов.

## Проверка текста

```bash
md-gost lint examples/markup/             # документ, каталог или один файл .md
md-gost format examples/markup/
md-gost postlint путь/к/файлу.docx
```

Ошибки прерывают сборку, предупреждения печатаются. Уровни
[правил Markdown](packages/md-gost-lint/README.md) задаёт `mdlint.toml`.
Корневой файл задаёт общие настройки, файл рядом с `book.toml`
переопределяет их для одной работы.

[Постлинтер](packages/md-gost-postlint/README.md) проверяет оформление
таблиц, подписей и изображений в готовом DOCX. Его предупреждения о рисках
вёрстки не прерывают сборку.

## Редактор

Редактор запускает `md-gost lsp` по stdio. Нужен пакет с экстра `lsp`.
Zed — [README расширения](editors/zed/README.md).
VS Code и Cursor — [README расширения](editors/vscode/README.md).

## Дальше

- [Синтаксис разметки](packages/md-gost-build/README.md)
- [Парсер и модель документа](packages/md-gost-core/README.md)
- [Правила текста](.claude/skills/gost-doc/SKILL.md)
- [Конфиг `book.toml` / `mdlint.toml`](.claude/skills/gost-config/SKILL.md)
- [Правила диаграмм IDEF0](.claude/skills/idef0/SKILL.md)
- [Линтер](packages/md-gost-lint/README.md)
- [Постлинтер](packages/md-gost-postlint/README.md)
- [Команда `md-gost`](packages/md-gost/README.md)
- [Диаграммы IDEF0](packages/idef0/README.md)
- [Разработка](CONTRIBUTING.md)
