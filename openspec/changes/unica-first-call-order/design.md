# Design: unica-first-call-order

## Context

`unica-live-session-warmup` уже убрал ложный прогрев из preflight: preflight
доказывает регистрацию (`[OK] Unica link`) и живую сессию (`[OK] Unica
session`), но НЕ прогревает индекс и НЕ заявляет его готовность. Обзор —
первый живой вызов `unica.view {}`; прогрев — первый вызов, инициирующий
индексацию (`unica.search`), выполняемый в активной сессии (агент).

Осталось незакреплённым ПОРЯДОК: Step 2 начинается с `check_description.py`
(DESCRIPTION GATE) и FULL SCAN «via Unica». Документация не закреплена
явно: `unica.view {}` — ПЕРВЫЙ живой вызов, `unica.search` — первый вызов,
инициирующий индексацию, оба до гейта описания, вопросов, анализа и поиска
образцов.

## Decision

Первоначальная подготовка (`unica-initial-setup`) — последнее действие
Step 1 (условие его завершения), перед DESCRIPTION GATE Step 2. Порядок:

1. Preflight (скрипт) → `[OK] Unica link` + `[OK] Unica session` (Phase A).
2. Операционные вопросы (корень проекта, пути исходников) + обнаружение
   через `unica.view {}`.
3. Создание/подтверждение `v8project.yaml` по фактическим данным + Git-шаг.
4. Если `v8project.yaml` создан/исправлен (стадия агента, НЕ find_config.py) → минимальная реакция (см. `preflight-restart-check`): подтверждение ТЕКУЩЕГО состояния через `unica.view {}` (workspaceRoot/source sets/форматы против ожидаемого файла); полный перезапуск — только при реальном обновлении плагина или реальном разрыве связи.
5. Первый вызов, инициирующий индексацию — `unica.search` (после
   `v8project.yaml` + Git). При `working` — ожидание по фактическому контракту
   Unica (native MCP Tasks либо `unica.task.get`/`unica.task.result`
   (≤ 7000 мс), тот же taskId после разрыва; `dependencyPending`/`indexing` —
   локальная политика backoff; `retryAfterMs` — доставка; `provider_absent` —
   пользователю). Валидный контрольный поиск → `unica.check {}` по всем
   страницам → Step 1 завершён.
6. Step 2: DESCRIPTION GATE (`check_description.py`) → FULL SCAN по тёплому
   индексу → DEEP RESEARCH → Self-Grill → вопросы.

До первого живого вызова запрещены: `check_description.py`, вопросы, анализ
предметной области, поиск образцов.

## Mechanism

- Документация: новый пункт «FIRST LIVE CALL (warm-up)» в Step 1
  (SKILL.md + step-protocol.ru.md) с явным списком запрещённых действий до
  первого живого вызова и исключением для подтверждения состояния через `unica.view {}`.
- process.md Step 1 Exit уже говорит «Unica index confirmed by the first
  live `unica.search` call» — уточнить, что это последнее действие Step 1
  и фиксация готовности — подтверждением агента (не скриптом).
- process-ru.md (зеркало для пользователя): в Step 1 — индекс подтверждается
  первым живым вызовом.
- unica-setup.ru.md: Call discipline §1 — первый живой вызов до
  `check_description.py` и аналитических действий.
- Тест `tests/test_unica_first_call_order.py`: порядок (FIRST LIVE CALL
  перед DESCRIPTION GATE) + наличие списка запрещённых действий.

## Risks / Trade-offs

- Порядок закреплён документацией, а не кодом: модель может не соблюсти его.
  Регрессионный тест защищает только текст документации, не поведение
  модели. Это ограничение принято: порядок — часть оркестрации скилла,
  которую выполняет модель по тексту.
- `прогресс.json` не фиксирует прогрев (это действие агента, не скрипта).
  Условие завершения Step 1 — подтверждением валидным результатом живого
  вызова; при возобновлении агент сверяет `check_progress.py` и, если Step
  1 не завершён, делает первый живой вызов.
