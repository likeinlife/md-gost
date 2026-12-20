# Правила оформления ДГТУ 2026

В работе — [согласованность и надёжность пакетов](changes/harden-package-contracts/proposal.md)
и [план внедрения](changes/harden-package-contracts/tasks.md).
Принятые требования лежат в `specs/`, история внедрения — в
`changes/archive/`. Пункты отсылают к [правилам ДГТУ](../.git-no-index/rules.md).
Оригинал Word (`.git-no-index/Правила ОФОРМЛЕНИЕ Письменных работ  2026.doc`)
локален и в git не входит.

## Волна 1 (архив 2026-12-11)

| Архив | Объём | §§ |
|---|---|---|
| [Профиль](changes/archive/2026-12-11-add-dstu-2026-profile/) | `profile` / `work_type` | 1, 3, 5.6.1, 5.8 |
| [Первые листы и TOC](changes/archive/2026-12-11-assemble-dstu-front-matter/) | `[front]`, формы 2/2а | 3.3, 5.1–5.4 |
| [Рамки и шифр](changes/archive/2026-12-11-format-dstu-page-frame/) | 25/5 мм, шифр ПЗ | 4, 5.1 |
| [Структура и заголовки](changes/archive/2026-12-11-format-dstu-document-structure/) | заголовки, списки, обязательные разделы | 3.3, 5.1, 5.5, 5.6.1, 5.8, 5.9 |
| [Приложения](changes/archive/2026-12-11-number-dstu-appendices/) | буквы, `А.1` | 5.6.3–5.6.5, 5.11, 9.6 |
| [Таблицы и рисунки](changes/archive/2026-12-11-format-dstu-tables-and-figures/) | шапки, подписи, боковик | 5.1, 5.6.4–5.6.5, 5.6.8 |
| [Формулы и листинги](changes/archive/2026-12-11-format-dstu-formulas-and-listings/) | без номера, экспликация, Courier | 5.6.3, 9 |
| [Технический текст](changes/archive/2026-12-11-lint-dstu-technical-prose/) | UNIT001–005 | 5.1, 5.6.2 |
| [Примечания и сноски](changes/archive/2026-12-11-format-dstu-notes-and-footnotes/) | GOSTNote*, сноски | 5.1, 5.6.5–5.6.8 |
| [Перечень ресурсов](changes/archive/2026-12-11-validate-dstu-bibliography/) | `#bib:`, порядок цитирования | 5.6.8, 5.10 |

## Волна 2 (архив 2026-12-11, после сверки с ОД-2026)

| Архив | Объём | §§ |
|---|---|---|
| [Диаметр и системы единиц](changes/archive/2026-12-11-lint-dstu-unit-systems/) | UNIT006/007 | 5.1, 5.6.2 |
| [Типографика прозы](changes/archive/2026-12-11-format-dstu-prose-typography/) | переносы body, § 9.5, landscape | 5.1, 5.6.5, 9.5 |
| [Секционная нумерация](changes/archive/2026-12-11-number-dstu-section-objects/) | `object_numbering` | 5.1, 5.6.3–5.6.5 |
| [Продолжение таблицы](changes/archive/2026-12-11-continue-dstu-tables/) | `tblHeader` + `continue-tables --break` | 5.6.5 |
| [Продолжение рисунка](changes/archive/2026-12-11-continue-dstu-figures/) | baseline + helper «лист k» | 5.6.4 |

Автопагинация Word для «Продолжение…» / «лист k» не подключена: надписи
ставятся только по известным разрывам (CLI/API), иначе — повтор головки /
одна подпись.

## Принятые решения по вёрстке

- Красная строка **1,25 см** (в оригинале опечатка «1,25 мм»).
- Подписи — одинарный интервал.
- «Продолжение таблицы» не вшивается в `tblHeader` заранее.

## Вне автоматики

Кафедральные бланки, антиплагиат, отзыв, доклад, § 6 чертежи, содержание
введения/БЖ/заключения, полный ГОСТ Р 7.0.100 для свободных `#bib:`.

```bash
openspec validate --all --strict
openspec list --specs
```
