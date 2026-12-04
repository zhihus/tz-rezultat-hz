# Design: unica-initial-setup-process

## Context

Агент сегодня приступает к анализу ТЗ, опираясь на preflight (`[OK] Unica link` +
`[OK] Unica session`) и на `unica-first-call-order` (первый живой вызов
`unica.search` сразу после зелёного preflight). Между этапами нет единой
формализованной последовательности: обнаружение source sets, создание
`v8project.yaml`, Git/политики и финальные проверки идут неявно. Подробнее —
`references/unica-setup.ru.md` и существующие изменения
`unica-first-call-order` / `unica-live-session-warmup` / `preflight-algorithm-fixes`.

## Goals / Non-Goals

**Goals:**
- Единый 11-стадийный процесс первоначальной подготовки и проверки Unica с
  явными условиями перехода и блокирующим завершением.
- Двухфазный Preflight (Phase A без `v8project.yaml`, Phase B с проверкой).
- Разделение `find_config.py`: регистрация в projects.yaml — только регистрация и выбор проекта; создание `v8project.yaml` — стадия агента по фактическим данным `unica.view` (не локальный скан).
- Фазовая проверка deps манифеста (A/B).
- Согласование смежных изменений (10+) без противоречия.
- Актуальные контракты Unica (версия определяется фактически установленной) (`unica.view` — обзор, `unica.search` —
  индексация, `unica.check` — все страницы, MCP Tasks / `unica.task.*`).

**Non-Goals:**
- Не менять рантайм-скрипты/документацию/тесты в этом change (только OpenSpec).
- Не вводить новый рантайм/процесс прогрева.
- Не закрепить версию плагина как постоянную.

## Decisions

1. **Порядок как OpenSpec + regression-тесты, а не рантайм-оркестратор.**
   Процесс живёт на стороне агента/сессии и требует решений пользователя
   (перезапуск, подтверждение путей).

2. **11 стадий, два режима (первоначальная подготовка / обычный запуск).**
   Обычный запуск не повторяет обнаружение/настройку, если артефакты не
   изменились; новая MCP-сессия всегда перепроверяет Phase A и готовность
   RAM-индекса.

3. **Первый живой вызов — `unica.view {}`; индекс инициируется `unica.search`.**
   `unica.view` — обзор структуры (НЕ механизм прогрева). `unica.search` —
   только после создания/подтверждения `v8project.yaml` и Git-шага.

4. **Двухфазный Preflight.** Phase A — локальная инфраструктура (плагин, версия,
   runtime, компоненты, MCP-связь, активная сессия) без `v8project.yaml`;
   Phase B — конфигурация и Git-политики. Handshake ≠ готовность. Отложенная
   проверка Phase B — явный статус, исполняется на своей фазе. Обязательная
   запись не может быть отключена через `enabled: false` (FAIL).

5. **`find_config.py` — только регистрация конфигурации→проекта.** `find_config.py` НЕ создаёт и НЕ исправляет `v8project.yaml` (это стадия агента по фактическим данным `unica.view`). Локальное сканирование не считается обнаружением. Exit 42 удалён из контракта: скрипт либо регистрирует/находит (exit 0), либо ошибается (ненулевой код с диагностикой); создание `v8project.yaml` не привязан на exit-коды скрипта. Пути/source sets/форматы — из `unica.view`.

6. **Фазовая проверка deps.** Записи маркируются фазой (A/B). Phase A не
   блокируется отсутствием `v8project.yaml`. Phase B проверяет наличие и
   корректность. Отложенная запись — явный статус, выполняется на своей фазе.

7. **Git/политики как отдельная стадия.** `git init` только в подтверждённом
   корне; запрет вложенного/родительского репозитория; индекс — `.gitignore`,
   `.gitattributes`, `v8project.yaml` (не local.yaml, не вся выгрузка);
   EOL-нормализация точечная; пути внутри workspace, без `..`, без обхода через
   symlink/reparse point. `repositoryReady` — явное требование.

8. **Ожидание по фактическому контракту:** native MCP Tasks если хост поддерживает,
   иначе `unica.task.get`/`unica.task.result` (≤ 7000 мс) / `unica.task.cancel`;
   после разрыва соединения — тот же taskId; `dependencyPending`/`indexing` —
   локальная ограниченная политика backoff с конечным лимитом попыток/времени
   (НЕ интервал Unica; конкретные числа — implementation parameters); при исчерпании —
   блокировка с причиной пользователю; доставка движка
   (`work.status=working` + `retryAfterMs`) — отдельный механизм, следовать
   retryAfterMs; `provider_absent` → передача пользователю. Никакого 7 с/900 с.

9. **Критерии готовности:** контрольный BSL-символ, полученный из фактического `unica.view {}` + `unica.view {at}` (`corpus: text` + `role: symbol`); пустой результат ≠ готовность; `unica.check` — все страницы
   до `page.stoppedBy: complete`; `ready` vs `repositoryReady`; `ok:true` при
   `status: failed`/`NotRun`/незавершённом Task ≠ успех.

10. **Resume/новая сессия:** `check_progress.py` первым; подтверждение Phase A;
    проверка текущего workspace через `unica.view {}`; контрольный поиск (RAM-индекс).
    Постоянные артефакты — проверяемый стейт (изменились — повтор соответствующей
    стадии); готовность RAM-индекса — текущим вызовом, НЕ постоянным стейтом и НЕ
    запись в `прогресс.json`.

11. **Версии плагина без закрепления:** фактически установленная стабильная
    версия + runtime manifest; после реального обновления — свежая задача ZCode
    и однократная проверка словаря операций через `unica.run {}`.

## Risks / Trade-offs

- [OpenSpec-согласование 10+ изменений] → матрица изменений + проверка
  `openspec validate --strict` каждого изменения; явные MODIFIED deltas там,
  где есть target spec, прямой редактирование in-flight иначе.
- [Контракт Unica может измениться] → запреты на закрепление версии; проверка
  словаря операций после обновления.
- [Согласование без артефактов исходников] → explicit unknowns (см. Open Questions).

## Migration Plan

Только OpenSpec: specs + proposal + design + tasks + смежные изменения в той же
ветке (`spec/unica-initial-setup-process`). Без изменения кода/документации/
тестов. Зеркала и тесты обновляются в фазе реализации (отдельной задачей).
Откат — откат документации.

## Open Questions

- Точная политика backoff (интервал/попытки) — открыта, определяется реализацией;
  локальная политика не приписывается Unica.
- Ожидаемая структура runtime manifest и её ключ для версии — открыто (нужен
  фактический артефакт).

## Persistent artifact fingerprinting

Resume fingerprints cover settings.yaml, projects.yaml, v8project.yaml,
v8project.local.yaml, .gitignore and .gitattributes (SHA-256 of exact bytes,
with explicit present/absent state), plus Git root identity digest, HEAD,
git write-tree and SHA-256 of raw tracked-worktree diff (`git diff --raw -z --no-abbrev HEAD`). The progress file stores
digests only, never contents, credentials or raw local paths. A baseline is
advanced only after the owning setup stage succeeds; legacy missing baselines
force revalidation. Git-only policy changes repeat Git and unica.check stages,
not source discovery. Source/project changes repeat dependent workspace,
search and check stages.
## Preflight compatibility contract (normative)

The two-phase design MUST extend the existing Preflight checks, not replace or
weaken them. Every existing check remains required at its current semantic
depth; only its phase and invocation point may change. In particular, retain
Harness detection, work-folder writability, Python/runtime and pinned-package
checks, renderer selection/aggregate verdict, settings, format-agent, project
layout, sample layout, skill presence/layout, Unica plugin/cache/runtime
integrity, handshake and active-session checks. Keep the existing check
implementations and dispatch slices; do not duplicate or approximate them.

Phase A order: Harness and work-folder prerequisites; dependency manifest
integrity; platform/runtime and pinned packages; existing local component,
settings, format-agent, project/sample/skill/layout checks; renderer aggregate
verdict; Unica plugin/runtime/cache, handshake and active-session checks.
No Phase A check may require v8project.yaml, Git readiness, find_config or an
index. A failure in an existing mandatory check blocks before workspace
mutation or Unica discovery.

Phase B starts only after the agent has completed unica.view {}, prepared
v8project.yaml and Git. It reruns the complete Phase A gate in the current
session, then executes the existing Phase B checks: project association via
find_config, v8project validation, Git policy/readiness, Phase B dependency
records and full Unica repository checks. No check is deleted, silently
downgraded, or treated as passed merely because it moved to another phase.
A required Phase B check remains mandatory.

### Result and platform semantics

The canonical result statuses are PASS, WARN, FAIL, SKIP, NOT_APPLICABLE,
INCOMPLETE and DEFERRED. DEFERRED means not executed yet; it is never PASS,
SKIP or completion. It is expected only for a later phase. It does not block
the current Phase A gate, but it prevents the overall process from being
reported ready until Phase B passes.

Evaluation order for each dependency row is: validate declaration; reject
required + enabled:false as FAIL; apply optional disabled as SKIP; evaluate
platform applicability; then dispatch. A valid enabled required row whose
platform does not match is NOT_APPLICABLE and non-blocking. Requiredness
applies only on platforms to which the row applies. An enabled required row
on an applicable platform that returns FAIL or INCOMPLETE blocks. An optional
row's FAIL/INCOMPLETE is displayed as WARN. Unknown ids, malformed records
and missing required declarations are configuration FAILs, not
NOT_APPLICABLE.

### Output and message compatibility

All checks MUST continue to register structured results through the shared
result registry and render rows through _line(); user-facing messages MUST
continue through emit_user_message() and the existing message catalogue.
Do not print ad-hoc competing diagnostics. Deduplicate only identical message
keys; a previously emitted message MUST NOT suppress a different blocker.
When a child script emits a [USER_MESSAGE], the parent MUST forward it whether
the child exits zero or non-zero, and MUST avoid only the exact duplicate
message key. Preserve stdout/stderr diagnostics and numeric child exit details.

The final report MUST be printed exactly once from the existing finally path,
including after unexpected exceptions and SystemExit handling. It MUST list
all distinct blockers, warnings, skipped, not-applicable and deferred checks;
one failure must not hide later checks or messages. Phase A reports deferred
Phase B rows explicitly and MUST say that the project is not yet ready.

### Phase invocation and exit contract

Preflight supports explicit --phase A and --phase B. --phase A runs only Phase
A and reports Phase B rows as DEFERRED. If Phase A has no blockers it exits
2 (PHASE_PENDING), not 0: this is a successful transition to the agent's
unica.view/configuration/Git work, not permission to begin analysis.
--phase B MUST rerun Phase A in the current session before running Phase B.
It exits 0 only when every applicable mandatory check in both phases has
completed successfully; exit 1 means a blocker or invalid phase/order;
exit 2 means Phase A passed but Phase B remains pending. No code 42 is used.
Analysis and DESCRIPTION GATE are allowed only after exit 0.
