# Design: unica-first-call-order

## Context

`unica-live-session-warmup` уже убрал ложный прогрев из preflight: preflight
доказывает регистрацию (`[OK] Unica link`) и живую сессию (`[OK] Unica
session`), но НЕ прогревает индекс и НЕ заявляет его готовность. Прогрев —
первый живой вызов `unica.search` в активной сессии (агент).

Осталося незакреплённым ПОРЯДОК: в Step 2 первым идёт `check_description.py`
(DESCRIPTION GATE), затем FULL SCAN «via Unica». Документация не говорит
явно, что `unica.search` — ПЕРВОЕ действие после preflight, до гейта
описания, вопросов, анализа и поиска образцов.

## Decision

Прогрев — последнее действие Step 1 (его условие завершения), перед
DESCRIPTION GATE Step 2. Порядок:

1. Preflight (скрипт) → `[OK] Unica link` + `[OK] Unica session`.
2. Preflight pack (вопрос описания) + CONFIGURATION (`find_config`).
3. Если `find_config` создал/обновил `v8project.yaml` → exit 42 →
   перезапуск; в новой сессии — к пункту 4.
4. **FIRST LIVE CALL (warm-up)**: проверить доступность инструментов
   Unica в активной сессии → первый живой вызов `unica.search`. При
   `working` → опрос `unica_task_result`, шаг 7 с, бюджет 900 с. Валидный
   результат → индекс подтверждён → Step 1 завершён.
5. Step 2: DESCRIPTION GATE (`check_description.py`) → FULL SCAN по тёплому
   индексу → DEEP RESEARCH → Self-Grill → вопросы.

До первого живого вызова запрещены: `check_description.py`, вопросы, анализ
предметной области, поиск образцов.

## Mechanism

- Документация: новый пункт «FIRST LIVE CALL (warm-up)» в Step 1
  (SKILL.md + step-protocol.ru.md) с явным списком запрещённых действий до
  первого живого вызова и исключением для перезапуска.
- process.md Step 1 Exit уже говорит «Unica index confirmed by the first
  live `unica.search` call» — уточнить, что это последнее действие Step 1
  и фиксация готовности — подтверждением агента (не скриптом).
- process-ru.md (зеркало для пользователя): в Step 1 — индекс
  подтверждается первым живым вызовом.
- unica-setup.ru.md: Call discipline §1 — первый живой вызов до
  `check_description.py` и аналитических действий.
- Тест `tests/test_unica_first_call_order.py`: порядок (FIRST LIVE CALL
  перед DESCRIPTION GATE) + наличие списка запрещённых действий.

## Risks / Trade-offs

- Порядок закреплён документацией, а не кодом: модель может не
  соблюсти его. Регрессионный тест защищает только текст документации, не
  поведение модели. Это ограничение принято: порядок — часть оркестрации
  скилла, которую выполняет модель по тексту.
- `прогресс.json` не фиксирует прогрев (это действие агента, не скрипта).
  Условие завершения Step 1 — подтверждением валидным результатом живого
  вызова; при возобновлении агент сверяет `check_progress.py` и, если Step
  1 не завершён, делает первый живой вызов.