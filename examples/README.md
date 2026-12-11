# Примеры документов md-gost

Каждый подкаталог — отдельная собираемая работа со своим `book.toml`.
Исходный [example/](../example/) остаётся полной витриной разметки без профиля
ДГТУ. Здесь — короткие образцы разных видов работ и опций манифеста.

| Каталог | Профиль | Вид | Что показывает |
|---------|---------|-----|----------------|
| [lab/](lab/) | нет | лабораторная / короткий отчёт | `toc = false`, без рамки, номера страниц, сплошные `#` |
| [course-paper/](course-paper/) | `dstu-2026` | курсовая работа | рамка, списки, таблица, формула, листинг в приложении |
| [course-project/](course-project/) | `dstu-2026` | курсовой проект | `object_numbering = "section"`, `number_sections` |
| [vkr-bachelor/](vkr-bachelor/) | `dstu-2026` | ВКР бакалавра | `[front]`, шифр ПЗ, раздел БЖ, двуязычная аннотация |

Сборка из корня репозитория:

```bash
uv run md-gost build examples/lab/
uv run md-gost build examples/course-paper/
uv run md-gost build examples/course-project/
uv run md-gost build examples/vkr-bachelor/
```

Готовый `.docx` лежит рядом с манифестом под именем из `output`.
Опции `book.toml` — в скилле `gost-config` и в
[README сборщика](../packages/md-gost-build/README.md).
