# design

- Тест — единственное место с парсингом отчёта; регулярка 
  `DOCX -> (.+?\.docx)` достаточно детерминирована.
- Пайплайн — одна правка в `_match_table()`: если ни одной таблицы с
  `has_caption` среди density+variations — вернуть False (как при пустом списке).
- MIRRORS — `конвейер/` и `.zcode/skills/tz-rezultat-hz/scripts/` — синхронно
  (sync_check обязателен).
