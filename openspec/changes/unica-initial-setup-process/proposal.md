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
  подтверждение текущего workspace повторным `unica.view {}` → финальный
  read-only dispatch Phase B → первый вызов индексации
  `unica.search` → ожидание и контроль индекса → `unica.check {}` (все страницы) →
  контрольное чтение метаданных → DESCRIPTION GATE / вопросы / анализ.
- Общий двухфазный Preflight для ВСЕГО набора зависимостей, а не только Unica:
  Phase A — проверки хоста, приложений, библиотек, навыков, рантаймов, renderer,
  системных инструментов и подключений; Phase B — проектные проверки после
  обнаружения и выбора workspace (project association, layouts/samples,
  v8project, Git и иные зависимости, требующие артефактов проекта). Каждая
  существующая проверка сохраняет глубину, обязательность и диагностику.
  `check_write` предшествует всем внешним/тяжёлым probes; `[DEFERRED]` — отдельный
  статус, не PASS/SKIP; `enabled: false` не маскирует обязательную зависимость.
- Разделить `find_config.py`: регистрация связки конфигурации→проекта в
  `projects.yaml` сохраняется; генерация `v8project.yaml` до `unica.view` запрещена;
  локальное сканирование не доказательство обнаружения; создание `v8project.yaml`
  — отдельная стадия агента (`find_config.py` не создаёт и не исправляет его).
  Коды возврата: 0 — ассоциация найдена/зарегистрирована; 1 — нет PyYAML; 2 —
  некорректный/недоступный входной путь или рабочая папка; 3 — нет однозначной
  ассоциации, WARN и обязательный выбор проекта пользователем без MCP restart;
  4 — внутренняя ошибка с диагностикой. Неописанные коды — FAIL/INCOMPLETE.
  Пути/source sets/форматы — только из фактического результата Unica.
- Фазовая проверка манифеста зависимостей (единый shipped `references/deps.yaml`,
  генерируемый из шаблона через `gen_deps.py`; per-project экземпляр отменяется):
  фаза A не блокируется отсутствием ещё не созданного файла; фаза B обязана
  проверить наличие и корректность; статус отложенной записи — явный `[DEFERRED]`;
  обязательная запись нельзя отключить (`enabled: false` → FAIL).
- Согласовать в их собственных активных change-файлах следующие нормативные
  контракты: `unica-first-call-order`, `unica-live-session-warmup`,
  `preflight-restart-check`, `fix-pipeline-live-run-defects`,
  `preflight-algorithm-fixes`, `deps-template`, `deps-walk`, `process-flow`,
  `progress-check-project-lifecycle`, `public-repo-scope`, `synthetic-samples`,
  `answer-consistency-check`, `question-packs-batching`.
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
- Версии и обновление плагина: без закрепления 0.13.0/0.17.0; версия пакета
  берётся из `pluginVersion` выбранного Unica `runtime-manifest.json`, а
  `artifacts.*.version` относится к отдельным runtime-бинарникам. Путь
  `mcp.servers.unica.command` — указатель на объявленный артефакт, не источник
  версии. Bootstrap `manifest.json` описывает только Python/runtime этого
  скилла. После реального обновления — свежая задача ZCode и однократная
  `unica.run {}`; первый workspace-вызов — `unica.view {}`.
- Resume: `check_progress.py` первым; затем перепроверка текущей MCP-связи и session-bound Phase A checks, а также Phase A checks с изменившимися входами или истёкшей актуальностью. Неизменённые same-run результаты дорогих проверок библиотек, renderer и навыков переиспользуются; полный повтор Phase A не запускается без причины. Далее — проверка workspace через `unica.view {}` и контрольный поиск. Новая MCP-сессия НЕ наследует готовность RAM-индекса: если серверный индекс ещё тёплый, контрольный поиск подтверждает его; если индекс отсутствует или вернул `dependencyPending`/`indexing`, применяется обычный ограниченный async/task wait contract. Постоянные артефакты (settings.yaml, `v8project.yaml`, `.gitignore`/`.gitattributes`, Git-репозиторий (root, HEAD, Git index tree и tracked-worktree diff) — проверяемый стейт; временная активность (MCP-связь, RAM-индекс, контрольный поиск) — НЕ постоянный стейт; готовность индекса НЕ записывается в `прогресс.json` как постоянный результат.

**BREAKING**: нет.

## Capabilities

### New Capabilities

- `unica-initial-setup`: 11-stage, two-mode initial setup and verification of
  Unica, including the wait contract, readiness criteria and blocking gates.
- `preflight-integration`: a common two-phase Preflight contract for all
  applications, libraries, skills, renderers and operating-system tools.

### Related active changes reconciled in-place

The changes `unica-first-call-order`, `unica-live-session-warmup`,
`preflight-restart-check`, `fix-pipeline-live-run-defects`,
`preflight-algorithm-fixes`, `deps-template`, `deps-walk`, `process-flow`
and `progress-check-project-lifecycle` remain independent active OpenSpec
changes. Their normative files are updated in their own change directories;
they are not declared as Modified Capabilities here because they are not yet
archived base capabilities. The active `public-repo-scope`,
`synthetic-samples`, `answer-consistency-check` and `question-packs-batching`
changes are also aligned.

## Impact

### Downstream implementation impact (outside this change)

The resulting normative contracts will later affect:
- Skill documentation and mirrors: `SKILL.md`, `references/step-protocol.ru.md`,
  `references/process.md`, `references/unica-setup.ru.md`, `docs/process-ru.md`
  and `конвейер/`.
- Runtime scripts/configuration: `find_config.py`, `preflight.py`,
  `gen_deps.py`, dependency templates, `.gitignore` and `.gitattributes`.
- Regression coverage: the existing Unica, Preflight, dependency and progress/resume
  test suites listed in the implementation follow-up.

These are impact targets for a separate implementation change; they are NOT files
to modify or execute as part of this change.

**Current change boundary: only `openspec/**` (proposals, designs, tasks and
normative specs, including reconciled active change deltas). Runtime code,
product documentation, mirrors, tests and test execution are out of scope.**
- Resume uses versioned SHA-256 fingerprints for the persistent setup files
  and a compact Git-state fingerprint. Legacy progress without a baseline is
  unverified; the baseline advances only after its owning stage succeeds.
  File contents and credentials are never stored in progress.

Git-state fingerprints include SHA-256 of the raw tracked worktree diff
against HEAD (`git diff --raw -z --no-abbrev HEAD`). This digest covers only
tracked files. A separate `source_inventory_sha256` hashes every Unica-indexable
file under the selected source sets, including untracked and Git-ignored
source files. Only digests are stored; no source contents or full local path
lists are persisted.
### Preflight compatibility guarantees

This change preserves every existing Preflight check and its full-depth
semantics; it changes only phase ownership and invocation order. Phase A
covers all host-level checks across applications, libraries, installed skills,
runtime packages, renderers and OS tools, including the Unica connectivity
slice. Phase B covers every selected-project/workspace check, including project
association, project and sample layout, v8project, Git and repository checks.
Unica discovery is only the handoff into workspace-aware checks. `check_write`
precedes external/expensive probes for every dependency. Phase B reuses valid
Phase A results from the same orchestration and revalidates only volatile,
session-bound or input-invalidated checks; it does not rerun all expensive Phase
A probes by default. The report retains the shared result registry, `_line()`,
`emit_user_message()`, existing message catalogue and final report behavior.
Distinct blockers are never suppressed by deduplication.

Dependency applicability is evaluated independently of requiredness:
an enabled required row on another platform is NOT_APPLICABLE and non-blocking;
required+disabled is FAIL; optional+disabled is SKIP. DEFERRED is an explicit
not-yet-run status, never success. Phase A returns 2 (Phase B pending), Phase B returns 0 only after all
applicable mandatory checks pass; 1 means blocker or invalid phase/order.
