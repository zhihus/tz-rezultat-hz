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
  системных инструментов и подключений; Phase B orchestration начинается
  немедленно после первого успешного `unica.view {}`. Project association,
  project selection, layouts/samples, v8project и Git — подготовительные
  действия внутри Phase B; финальный read-only dispatcher запускается после
  подготовки. Каждая существующая проверка сохраняет глубину, обязательность
  и диагностику.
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
- Samples pack выполняется один раз в конце production Step 3 после подтверждения набора образцов и до Step 4 extraction. Вопросы PII mode (только business-TZ; technical-TZ получает записанный default) и незаполненного кода нового ТЗ переносятся из Step 2 §2 в этот pack; известные значения переиспользуются, код из имён файлов не выводится, повторного вопроса в Step 5 нет.
- Прогресс процесса хранит workspace-relative artifact refs, но не абсолютные машинные пути; check_progress разрешает их относительно --work и отклоняет traversal/escape.
- Согласовать в их собственных активных change-файлах следующие нормативные
  контракты: `unica-first-call-order`, `unica-live-session-warmup`,
  `preflight-restart-check`, `fix-pipeline-live-run-defects`,
  `preflight-algorithm-fixes`, `deps-template`, `deps-walk`, `process-flow`,
  `progress-check-project-lifecycle`, `public-repo-scope`, `synthetic-samples`,
  `answer-consistency-check`, `question-packs-batching`, `description-gate-script`,
  `integrate-analyst-methodology`, `question-necessity-gate`,
  `self-grill-immediate-question`, `question-packs-batching`,
  `naming-and-emphasis-universal`, `fix-publication-defects`, `run-59-fixes`
  and the directly related `fix-run-59-defects` requirements.
- Контракты ожидания: native MCP Tasks / текущая task-result operation по
  актуальной tool schema/task contract (тот же taskId; без фиксированного
  polling interval или global timeout),
  `dependencyPending`/`indexing` — локальная ограниченная политика backoff
  (вариант C: основной механизм `work.status=working` + `retryAfterMs`, следовать
  `retryAfterMs` в диапазоне 1–30 секунд; fallback 2, 4, 8, 16, 30 секунд с потолком
  30 секунд; максимум 20 опросов и 5 минут общего ожидания; интервал НЕ приписывается
  Unica);
  Native task API: `waitMs` в task-result operation не превышает 7000 мс;
  дольше одного вызова ждать — последовательным polling по той же сохранённой `taskId`,
  а не увеличением `waitMs`. При исчерпании — блокировка с причиной в пользу пользователя; доставка
  движка `work.status=working` + `retryAfterMs` — отдельный серверный механизм;
  `provider_absent` → передача пользователю.
  Никакого 900 с/7 с. Никакого бесконечного повтора.
- Критерии готовности: успешный final Phase B dispatch, контрольный
  BSL-символ из фактического `unica.view {}` + `unica.view {at}` (поиск
  `corpus: text` + `role: symbol`), все страницы `unica.check` до
  `page.stoppedBy: complete` и контрольное чтение метаданных. Пустой результат
  ≠ готовность; `ready` и `repositoryReady` — разные состояния;
  `ok:true` при `status: failed`/`NotRun`/незавершённом Task ≠ успех.
  Для Git — явное требование к `repositoryReady`.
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
- Полнота runtime-зависимостей Unica: `runtime-manifest.json` выбранной версии — источник состава артефактов; Phase A проверяет каждый применимый для host target артефакт и каждый объявленный файл по ожидаемому пути/SHA-256, при нехватке выполняет штатный Unica bootstrap prefetch и повторно проверяет весь набор. Наличие только `unica.exe`, старого каталога версии или успешного exit code bootstrap не означает готовность.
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
archived base capabilities. The active `public-repo-scope`, `synthetic-samples`, `answer-consistency-check`,
`question-packs-batching`, `description-gate-script`,
`integrate-analyst-methodology`, `question-necessity-gate`,
`self-grill-immediate-question`, `fix-publication-defects`, `run-59-fixes`,
`fix-run-59-defects`, `format-agent-upstream`, `sanitize-identifiers` and
`report-skill-install-status` changes are reconciled or explicitly retained as
independent. The complete path-by-path target behavior and verification are
recorded in `impact-matrix.md`; this matrix is the acceptance inventory. The
question-pack source changes only to relocate the PII/code prompts; all other
verbatim wording remains unchanged.

## Impact

### Normative impact inventory

`impact-matrix.md` is the per-file source of truth for affected artifacts, target behavior, verification and justified retain decisions. The inventory is iterative: after the initial mapping, the remaining repository is searched again for indirect dependencies; every new hit is added and the entire matrix is rechecked. The change is not complete while this closure review is open.

### Implementation and synchronization scope

This is one end-to-end change, not a specification-only precursor. The
implementation, regression tests, agent instructions, user/maintainer
documentation and generated mirror MUST be updated together under this
OpenSpec change. A separate implementation change/task MUST NOT be used to
defer the files listed below.

The normative implementation order is the wave sequence in
`execution-waves.md`. Each wave has an explicit prerequisite, bounded file
scope, focused tests and acceptance criteria. Tests are executed inside their
own implementation wave; they are not deferred to one large final batch.
The final full-suite, mirror and release checks are reserved for W19. OpenSpec validation (`openspec validate --strict`) follows a fixed policy: W00 records the full issues baseline; existing WARNING-level baseline issues are a known explicit deviation, never a clean validation; any new WARNING/ERROR issue blocks continuation; W19 re-runs the check and confirms no new issues.


**Canonical runtime and configuration**
- `.zcode/skills/tz-rezultat-hz/scripts/preflight.py`,
  `find_config.py`, `check_progress.py`, `gen_deps.py`,
  `init_project.py`, `find_samples.py`, `tz_tool.py`,
  `extract_spec.py`, `tz_common.py`, `user_messages.py`, `check_layout.py`,
  `final_gate.py`, `lint_draft.py`, `build_from_spec.py`;
- `.zcode/skills/tz-rezultat-hz/references/deps.template.ru.yaml` and its
  generated `references/deps.yaml`;
- Bootstrap entry points `bootstrap.py`, `bootstrap.ps1`, `bootstrap.sh`
  only where the final Preflight invocation/exit contract requires a change.

**Agent instructions and documentation**
- `.zcode/skills/tz-rezultat-hz/SKILL.md`;
- `.zcode/skills/tz-rezultat-hz/references/process.md`,
  `step-protocol.ru.md`, `unica-setup.ru.md`, `question-packs.ru.md`,
  `zcode-harness.ru.md`;
- `.zcode/skills/tz-rezultat-hz/scripts/README.md`;
- `docs/process-ru.md`, `docs/code-review/preflight-fix-spec.md`,
  `README.md`, `README.ru.md` and `llms.txt`, but only the sections that
  describe the affected setup/process contracts.

**Generated deployment mirror**
- Regenerate the corresponding changed files in `конвейер/`, including
  `SKILL.md`, `README.md`, `preflight.py`, `find_config.py`,
  `check_progress.py`, `gen_deps.py`, `init_project.py`,
  `find_samples.py`, `tz_tool.py`, `extract_spec.py`, `tz_common.py`,
  `user_messages.py` and `unica-setup.ru.md`.
- The canonical `.zcode/skills/tz-rezultat-hz/` tree is the source of truth.
  Do not hand-edit the mirror independently. Regenerate it and require
  `sync_check.py` to report no drift.

**Regression tests**
- Update the existing affected tests: `test_preflight_main.py`,
  `test_preflight_order.py`, `test_preflight_deps.py`,
  `test_preflight_unica.py`, `test_preflight_restart.py`,
  `test_preflight_unica_index.py`, `test_preflight_unica_mcp.py`,
  `test_preflight_unica_pf12.py`, `test_unica_first_call_order.py`,
  `test_unica_session_check.py`, `test_unica_no_false_ready.py`,
  `test_unica_probe_verdict.py`, `test_unica_warmup_verdict.py`,
  `test_find_config_exitcodes.py`, `test_find_config_restart.py`,
  `test_check_progress.py`, `test_process_contract.py`,
  `test_question_packs_contract.py`, `test_init_project_new_tz.py`,
  `test_init_project_layout.py`, `test_samples_layout.py`,
  `test_sync_check.py`, `test_sync_single_install.py`, `test_methodology_contract.py`,
  `test_progress_hooks.py`, `test_kitchen_files.py`, `test_check_layout.py`,
  `test_run59_p7_docs.py`, `test_run59_new_scripts.py`, `test_run59_cli_flags.py`,
  `test_naming_convention.py` and `test_message_emphasis.py`.
- Add contract coverage for documentation parity and for any new host-evidence,
  phase-handoff or source-inventory behavior not covered by those tests.

The dated `docs/code-review/preflight-review-2026-12-02.md` and archived
OpenSpec changes remain historical evidence and MUST NOT be rewritten. The
active `docs/code-review/preflight-fix-spec.md` is a live checklist and MUST
be reconciled with the implementation. Unrelated publication policy,
`AGENTS.md` and release procedures are outside this change.

**Completion rule:** no implementation task may be marked complete, and this
change may not be archived, while any in-scope runtime file, agent instruction,
user-facing documentation, test or generated mirror still describes the old
process or disagrees with the normative requirements.
- Resume uses versioned SHA-256 fingerprints for the persistent setup files
  and a compact Git-state fingerprint. Legacy progress without a baseline is
  unverified; the baseline advances only after its owning stage succeeds.
  File contents and credentials are never stored in progress.

Git-state fingerprints include SHA-256 of the raw tracked worktree diff
against HEAD (`git diff --raw -z --no-abbrev HEAD`). This digest covers only
tracked files. A separate `source_inventory_sha256` hashes every Unica-indexable
file under the selected source sets, including untracked and Git-ignored
source files. Symlinks and reparse points that resolve outside the workspace root (or into excluded areas) are never admitted: they are not read, followed, or included in the inventory; their presence yields INCOMPLETE, never PASS. Only digests are stored; no source contents or full local path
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
