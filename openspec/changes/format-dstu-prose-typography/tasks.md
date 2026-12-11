# Переносы и идентификаторы в прозе

## 1. Реализация

- [x] 1.1 Включить `autoHyphenation` для DSTU reference; проверить suppress на
      заголовках и подписях.
- [x] 1.2 Описать в `gost-doc` курсив/код для идентификаторов; при устойчивой
      эвристике — warning-правило с выключателем в `mdlint.toml`.
- [x] 1.3 Зафиксировать в README / `gost-config` приём `.landscape` для широкой
      таблицы.

## 2. Проверка

- [x] 2.1 OOXML: body hyphenation on, caption/heading suppress.
- [x] 2.2 Документация или lint на идентификатор; landscape-секция не ломает
      соседние листы.
