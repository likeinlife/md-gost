# Примеры документов md-gost

Каждый подкаталог — отдельная собираемая работа со своим `book.toml`.

| Каталог | Профиль | Вид | Что показывает |
|---------|---------|-----|----------------|
| [markup/](markup/) | нет | витрина разметки | таблицы, диаграммы, формулы, ссылки и вставки DOCX |
| [lab/](lab/) | нет | лабораторная / короткий отчёт | `toc = false`, без рамки, номера страниц, сплошные `#` |
| [course-paper/](course-paper/) | `dstu-2026` | курсовая работа | рамка, списки, таблица, формула, листинг в приложении |
| [course-project/](course-project/) | `dstu-2026` | курсовой проект | `object_numbering = "section"`, `number_sections` |
| [vkr-bachelor/](vkr-bachelor/) | `dstu-2026` | ВКР бакалавра | `[front]`, шифр ПЗ, раздел БЖ, двуязычная аннотация |

Запускайте сборку из корня репозитория. Для `markup/` и `course-project/`
установите [PlantUML и Graphviz](../INSTALL.md). Дополнение `plots` нужно
для графиков и IDEF0 в `markup/`.

```bash
uv run --extra plots md-gost build examples/markup/
uv run md-gost build examples/lab/
uv run md-gost build examples/course-paper/
uv run md-gost build examples/course-project/
uv run md-gost build examples/vkr-bachelor/
```

Готовый `.docx` лежит рядом с манифестом под именем из `output`.
Опции `book.toml` — в скилле `gost-config` и в
[README сборщика](../packages/md-gost-build/README.md).
