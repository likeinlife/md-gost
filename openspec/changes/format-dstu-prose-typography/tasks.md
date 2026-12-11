# Переносы и идентификаторы в прозе

## 1. Реализация

- [ ] 1.1 Включить `autoHyphenation` для DSTU reference; проверить suppress на
      заголовках и подписях.
- [ ] 1.2 Описать в `gost-doc` курсив/код для идентификаторов; при устойчивой
      эвристике — warning-правило с выключателем в `mdlint.toml`.
- [ ] 1.3 Зафиксировать в README / `gost-config` приём `.landscape` для широкой
      таблицы.

## 2. Проверка

- [ ] 2.1 OOXML: body hyphenation on, caption/heading suppress.
- [ ] 2.2 Документация или lint на идентификатор; landscape-секция не ломает
      соседние листы.
