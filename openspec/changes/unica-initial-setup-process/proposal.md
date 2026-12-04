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
  локальное сканирование не доказательство обнаружения; создание `v8project.yaml`
  — отдельная стадия агента (find_config.py не создаёт и не исправляет его; exit 42
  у скрипта нет — коды 0 для успеха и ненулевые для ошибки); пути/source sets/
  форматы — только из фактического результата Unica.
- Фазовая проверка манифеста зависимостей (единый shipped `references/deps.yaml`,
  генерируемый из шаблона через `gen_deps.py`; per-project экземпляр отменяется):
  фаза A не блокируется отсутствием ещё не созданного файла; фаза B обязана
  проверить наличие и корректность; статус отложенной записи — явный `[DEFERRED]`;
  обязательная запись нельзя отключить (`enabled: false` → FAIL).
- Согласовать смежные изменения: `unica-first-call-order`,
  `unica-live-session-warmup`, `preflight-restart-check`,
  `fix-pipeline-live-run-defects`, `preflight-algorithm-fixes`, `deps-template`,
  `deps-walk`, `process-flow`, `progress-check-project-lifecycle`.
- Контракты ожидания: native MCP Tasks / `unica.task.*` (≤ 7000 мс, тот же taskId),
  `dependencyPending`/`indexing` — локальная ограниченная политика backoff с
  конечным лимитом попыток/времени (интервал НЕ приписывается Unica; конкретные
  числа — implementation parameters); при исчерпании — блокировка с причиной в
  пользу пользователя; доставка движка `work.status=working` + `retryAfterMs` —
  отдельный серверный механизм; `provider_absent` → передача пользователю.
  Никакого 900 с/7 с. Никакого бесконечного повтора.
- Критерии готовности: контрольный BSL-символ, полученный из фактического `unica.view {}` + `unica.view {at}` (поиск `corpus: text` + `role: symbol`); пустой результат ≠ готовность; `unica.check` — все страницы до
  `page.stoppedBy: complete`; отличие `ready` vs `repositoryReady`; `ok:true`
  при `status: failed`/`NotRun`/незавершённом Task ≠ успех. Для Git — явное
  требование к `repositoryReady`.
- Git-подготовка: `git init` только в подтверждённом корне; запрет вложенного и
  родительского репозитория; индекс — `.gitignore`/`.gitattributes`/
  `v8project.yaml` (не local.yaml и не вся выгрузка); EOL-нормализация точечная;
  пути внутри workspace, без `..`/внешних абсолютных путей/обхода через
  symlink/reparse point (realpath внутри workspace).
- Версии и обновление плагина: без закрепления 0.13.0/0.17.0; фактически установленная
  стабильная версия + runtime manifest; после РЕАЛЬНОГО обновления — свежая задача ZCode и однократная `unica.run {}` (словарь операций, НЕ обнаружение workspace, НЕ индексация); первый рабочий вызов — `unica.view {}`.
- Resume: check_progress.py первым; подтверждение Phase A; проверка текущего рабочего пространства через `unica.view {}`; контрольный поиск (готовность RAM-индекса). Постоянные артефакты (settings.yaml, `v8project.yaml`, `.gitignore`/`.gitattributes`, Git-репозиторий и индекс) — проверяемый стейт; временная активность (MCP-связь, RAM-индекс, контрольный поиск) — НЕ постоянный стейт; готовность индекса НЕ записывается в `прогресс.json` как постоянный результат.

**BREAKING**: нет.

## Capabilities

### New Capabilities

- `unica-initial-setup`: 11-стадийный двухрежимный процесс первоначальной
  подготовки и проверки Unica с двухфазным Preflight, ожиданием по
  контракту Unica, критериями готовности и блокирующим завершением.

### Modified Capabilities

- `unica-first-call-order`: порядок первого живого вызова (`unica.view` — первая
  операция, `unica.search` — первый вызов индексации ПОСЛЕ `v8project.yaml` и Git
  -шага); ожидание по локальной политике backoff/MCP Tasks; условие завершения Step 1.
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
- `preflight-algorithm`: обязательный `v8project.yaml` согласован с фазами (Phase B); контракт find_config (без exit 42 — создание v8project.yaml — стадия агента).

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

- Resume uses versioned SHA-256 fingerprints for the persistent setup files
  and a compact Git-state fingerprint. Legacy progress without a baseline is
  unverified; the baseline advances only after its owning stage succeeds.
  File contents and credentials are never stored in progress.

Git-state fingerprints include SHA-256 of the raw tracked worktree diff
against HEAD (`git diff --raw -z --no-abbrev HEAD`), not only status codes.
This detects changed blob ids for staged and unstaged tracked files without
enumerating untracked export files.
### Preflight compatibility guarantees

This change preserves every existing Preflight check and its full-depth
semantics; it changes only phase ownership and invocation order. Phase A
retains all local prerequisites and Unica connectivity checks. Phase B
retains project association, v8project, Git and repository checks. Phase B
reruns Phase A in the current session. The report retains the shared result
registry, _line(), emit_user_message(), existing message catalogue and final
report behavior. Distinct blockers are never suppressed by deduplication.

Dependency applicability is evaluated independently of requiredness:
an enabled required row on another platform is NOT_APPLICABLE and non-blocking;
required+disabled is FAIL; optional+disabled is SKIP. DEFERRED is an explicit
not-yet-run status, never success. Phase A returns 2 (Phase B pending), Phase
B returns 0 only after all applicable mandatory checks pass; 1 means blocker.
