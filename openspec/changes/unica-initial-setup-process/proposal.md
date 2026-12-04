# Proposal: unica-initial-setup-process

## Why

Агент сегодня не имеет единого закреплённого процесса первоначальной подготовки
и проверки Unica: порядок первого вызова, ожидание индекса, проверка `v8project.yaml`
и Git-политик не согласованы между документацией, preflight и смежными изменениями.
Это даёт обход Unica при сбоях, работу по невалидной конфигурации, некорректные
`.gitignore`/`.gitattributes` и незамеченные рассинхронизации репозитория, исходников
и конфигурации. Нужен единый 11-стадийный процесс с двумя режимами (первоначальная
подготовка / обычный запуск), двухфазным Preflight и полными критериями готовности.

## What Changes

- Закрепить единый целевой процесс первоначальной подготовки и проверки Unica
  (11 стадий, два режима): ручное обновление плагина (только при наличии
  стабильного обновления) → Phase A инфраструктуры → обнаружение через
  `unica.view {}` → `v8project.yaml` по фактическим данным → Git/политики →
  подтверждение сессии после изменения конфигурации → первый вызов индексации
  `unica.search` → ожидание и контроль индекса → `unica.check {}` (все страницы) →
  контрольное чтение метаданных → DESCRIPTION GATE / вопросы / анализ.
- Двухфазный Preflight: Phase A — локальная инфраструктура/плагин/runtime/
  компоненты/MCP-связь/активная сессия (без `v8project.yaml`); Phase B — проверка
  созданной конфигурации и Git-политик после `unica.view`. Отложенная проверка
  Phase B — явный статус, обязательна на своей фазе; обязательные проверки не
  маскируются `enabled: false`/SKIP/фиктивный PASS.
- Разделить `find_config.py`: регистрация связки конфигурации→проекта в
  `projects.yaml` сохраняется; генерация `v8project.yaml` до `unica.view` запрещена;
  локальное сканирование не доказательство обнаружения; exit 42 не безусловный;
  пути/source sets/форматы — только из фактического результата Unica.
- Фазовая проверка манифеста зависимостей (`deps.yaml`, template, `gen_deps.py`):
  фаза A не блокируется отсутствием ещё не созданного файла; фаза B обязана
  проверить наличие и корректность; отложенная проверка — явный статус.
- Согласовать смежные изменения: `unica-first-call-order`,
  `unica-live-session-warmup`, `preflight-restart-check`,
  `fix-pipeline-live-run-defects`, `preflight-algorithm-fixes`, `deps-template`,
  `deps-walk`, `process-flow`, `progress-check-project-lifecycle`.
- Контракты ожидания: native MCP Tasks / `unica.task.*` (≤ 7000 мс, тот же taskId),
  `dependencyPending`/`indexing` — локальная политика backoff (интервал НЕ
  приписывается Unica), доставка движка `work.status=working` + `retryAfterMs` —
  отдельный серверный механизм, `provider_absent` → передача пользователю.
  Никакого 900 с/7 с.
- Критерии готовности: контрольный объект из результата `unica.view`, поиск
  role `symbol`; пустой результат ≠ готовность; `unica.check` — все страницы до
  `page.stoppedBy: complete`; отличие `ready` vs `repositoryReady`; `ok:true`
  при `status: failed`/`NotRun`/незавершённом Task ≠ успех. Для Git — явное
  требование к `repositoryReady`.
- Git-подготовка: `git init` только в подтверждённом корне; запрет вложенного и
  родительского репозитория; индекс — `.gitignore`/`.gitattributes`/
  `v8project.yaml` (не local.yaml и не вся выгрузка); EOL-нормализация точечная;
  пути внутри workspace, без `..`/внешних абсолютных путей/обхода через
  symlink/reparse point (realpath внутри workspace).
- Версии и обновление плагина: без закрепления 0.13.0/0.17.0; фактически установленная
  стабильная версия + runtime manifest; после реального обновления — свежая
  задача ZCode и однократная проверка словаря операций через `unica.run {}`.
- Resume: `check_progress.py` первым; сессия и RAM-индекс подтверждаются текущим
  вызовом; постоянные артефакты ≠ готовность RAM-индекса; готовность индекса не
  записывается в `прогресс.json` как постоянный результат.

**BREAKING**: нет.

## Capabilities

### New Capabilities

- `unica-initial-setup`: 11-стадийный двухрежимный процесс первоначальной
  подготовки и проверки Unica с двухфазным Preflight, ожиданием по
  контракту Unica, критериями готовности и блокирующим завершением.

### Modified Capabilities

- `unica-first-call-order`: порядок первого живого вызова (`unica.view` — первая
  операция, `unica.search` — первый вызов индексации ПОСЛЕ `v8project.yaml` и Git
  -шага); ожидание по локальной политике backoff/MCP Tasks; условие завершения
  Step 1; перезапуск после `find_config` (полная повторная подготовка).
- `unica-live-session`: снятие требования «первый вызов `unica.search` сразу
  после Preflight»; снятие 7 с/900 с; согласование view→config→Git→search.
- `preflight-unica`: двухфазный Preflight (Phase A без `v8project.yaml`, Phase B
  с проверкой конфигурации и Git-политик); снятие find_config-до-Unica-check,
  warm-up в preflight и fallback на прямое сканирование.
- `unica-plugin-link`: перезапуск ТОЛЬКО при реальном обновлении плагина или
  изменении `v8project.yaml`; полный перезапуск Harness не безусловен; после
  реального обновления — свежая задача/сессия.
- `process-flow`: постоянные артефакты ≠ готовность RAM-индекса; готовность
  индекса не записывается в `прогресс.json`; resume в новой сессии — check_progress
  затем подтверждение сессии и индекса.
- `preflight-algorithm`: обязательный `v8project.yaml` согласован с фазами
  (Phase B); контракт find_config и exit codes.

## Impact

- Документация скилла `tz-rezultat-hz` (`SKILL.md`, `references/step-protocol.ru.md`,
  `references/process.md`, `references/unica-setup.ru.md`, `docs/process-ru.md`,
  зеркала `конвейер/` и установленного скилла) — порядок, контракты, запреты.
- Regression-тесты: `test_unica_first_call_order.py`, `test_unica_warmup_verdict.py`,
  `test_preflight_unica_index.py`, `test_unica_session_check.py`,
  `test_preflight_restart.py`, `test_find_config_restart.py`,
  `test_preflight_order.py`, `test_unica_no_false_ready.py`,
  `test_unica_probe_verdict.py`, `test_preflight_unica_mcp.py`,
  `test_deps_walk.py`, `test_preflight_deps.py` + новые проверки прогресса/
  возобновления (поведение, не текстовые маркеры).
- Скрипты (`find_config.py`, `preflight.py`, `gen_deps.py`, deps template),
  `.gitignore`/`.gitattributes` — в части контрактов и фаз.
- Смежные in-flight изменения: `unica-first-call-order`,
  `unica-live-session-warmup`, `preflight-restart-check`,
  `fix-pipeline-live-run-defects`, `preflight-algorithm-fixes`, `deps-template`,
  `deps-walk`, `process-flow`, `progress-check-project-lifecycle`.

**Объём работы: только OpenSpec (specs/proposal/design/tasks + смежные изменения).
Код, документация скилла и тесты НЕ изменяются в этом change.**
