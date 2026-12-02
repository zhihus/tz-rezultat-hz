# Tasks

## Часть A — проверка (TEST FIRST)
- [x] 1.1 `tests/test_check_language.py` — красный: DOCX с чужим языком
  (docDefaults, run), PPTX со `lang="en-US"` и без языка в стилях,
  правка не на месте, API конвейера, блок языка в final_gate.
- [x] 1.2 `tz_common.py`: ядро — `scan_language` / `normalize_language` /
  `set_language_ru` / `lang_tag` (DOCX: все части `word/*.xml`, включая
  `stylesWithEffects`; PPTX: presentation, слайды, макеты, мастера,
  заметки).
- [x] 1.3 `scripts/check_language.py` — CLI: отчёт переписи, `--fix --out`
  (правка на месте — код 2), коды 0/1/2.
- [x] 1.4 Зелёный тест (21/21).

## Часть B — конвейер ставит язык сам
- [x] 2.1 `build_from_spec.py`: `set_language_ru` после `doc.save()`,
  язык из `spec.meta.language`, предупреждение при остатке дефектов.
- [x] 2.2 `render_md.py`: то же для итогового DOCX.
- [x] 2.3 Контракт-проверки в тесте: оба скрипта зовут нормализацию.

## Часть C — гейт и правила
- [x] 3.1 `final_gate.py`: блок «язык документа» (не в `--skip`), строка
  в [ИТОГ], обновлён docstring; тест — код 1 на дефекте, код 0 на чистом.
- [x] 3.2 SKILL.md (Step 8) и `конвейер/SKILL.md`: язык в списке гейта +
  правило «любой документ пользователю — через check_language; правка
  только новой версией».
- [x] 3.3 `scripts/README.md`: строка про `check_language.py` и язык в
  описании `final_gate.py`.

## Часть D — зеркала и проверки
- [x] 4.1 Зеркала: `конвейер/` (плоское) и `~/.agents/skills/tz-rezultat-hz/`
  (структурное) — скопированы все изменённые и новые файлы.
- [x] 4.2 `scripts/sync_check.py` — «чисто».
- [x] 4.3 Полный прогон `tests/run_all.py`: standalone 72/73 — падает
  только `test_no_pii.py` (нарушения в ранее существующих
  `openspec/changes/*`, не связаны с этим изменением).
- [x] 4.4 Живая проверка на итоговом DOCX прогона
  (`temp/stage2-tests/`, имя файла — по образцу заказчика): 4 дефекта до
  правки (it-IT в docDefaults, en-US в stylesWithEffects, themeFontLang
  en-US), 0 после; документ открывается.

## Проверка
- [x] 5.1 `openspec validate document-language-check --strict` — чисто.
- [x] 5.2 Архив изменения.
- [x] 5.3 Коммит: скрипты + SKILL.md + зеркала + тест + OpenSpec.
