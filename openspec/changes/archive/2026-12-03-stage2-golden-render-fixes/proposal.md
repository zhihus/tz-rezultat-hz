# stage2-golden-render-fixes

## Why

Golden-тесты stage2 (`tests/run_stage2_tests.py`) после перехода на
`references/business/` начали реально исполняться против образцов. Два
дефекта:

1. `_render()` парсит отчёт render_md.py регуляркой `DOCX -> (.+)` и
   захватывает суффикс ` (язык ru-RU)` — проверка существования файла
   падает и 4 теста (render-figs/set/cantsplit/sources) ложно дают FAIL.
2. `render_md._match_table()` возвращает True (плейсхолдер
   `Таблица - [НОМЕР]`) если `density.tables` пуст, но `variations.tables`
   (образцы с `has_caption: false`) присутствуют и не совпали по колонкам.
   По E-59 п.2, если в образцах нет ни одной таблицы с подписью,
   неизвестная таблица плейсхолдер НЕ получает. Регрессия словесная
   проявляется в render-no-caption.

## What Changes

- Тест: `_render()` — регулярка захватывает только путь до `.docx`.
- Пайплайн (конвейер/render_md.py + .zcode/skills/.../render_md.py синхронно):
  `_match_table()` возвращает False, если ни одна таблица spec (density +
  variations) не имеет `has_caption` — неизвестная таблица не получает
  плейсхолдер.

## Capabilities

- `stage2-golden-render-fixes` ADDED

## Impact

- `tests/run_stage2_tests.py` (тест)
- `конвейер/render_md.py` + `.zcode/skills/tz-rezultat-hz/scripts/render_md.py`
  (canon + mirror)
