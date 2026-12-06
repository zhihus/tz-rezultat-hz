# Design: unica-initial-setup-process

## Context

Агент сегодня приступает к анализу ТЗ, опираясь на инфраструктурный preflight
(`[OK] Unica link` + `[OK] Unica session`), но без формализованного полного
порядка: первым рабочим вызовом должен быть `unica.view {}` для обнаружения
source sets; `unica.search` инициирует индексирование только после создания/
подтверждения `v8project.yaml` и Git-подготовки. Между этими этапами и
проверками остальных зависимостей не было единой последовательности. Подробнее —
`references/unica-setup.ru.md` и существующие изменения
`unica-first-call-order` / `unica-live-session-warmup` / `preflight-algorithm-fixes`.

## Goals / Non-Goals

**Goals:**
- Единый 11-стадийный процесс первоначальной подготовки и проверки Unica с
  явными условиями перехода и блокирующим завершением.
- Реализовать нормативный процесс в runtime-скриптах и тестах в рамках этого
  же OpenSpec change; не оставлять реализацию на отдельную последующую задачу.
- Одновременно синхронизировать все связанные agent-facing/user-facing
  инструкции, справочники, generated dependency files и deploy mirror; не
  допускать расхождения между спецификацией, кодом и текстовыми контрактами.
- Глобальный двухфазный Preflight для всех приложений, библиотек, навыков,
  renderer и системных инструментов: Phase A — host-level проверки; Phase B —
  проектно-зависимые проверки после выбора workspace. Unica — только один из
  компонентов общей схемы.
- Разделение `find_config.py`: регистрация в projects.yaml — только регистрация и выбор проекта; создание `v8project.yaml` — стадия агента по фактическим данным `unica.view` (не локальный скан).
- Фазовая проверка deps манифеста (A/B).
- Согласование всех смежных активных изменений и построчная матрица влияния каждого файла. Матрица проходит самопроверку и повторный поиск по оставшемуся репозиторию; каждая новая находка добавляется до закрытия.
- Актуальные контракты Unica (версия определяется фактически установленной) (`unica.view` — обзор, `unica.search` —
  индексация, `unica.check` — все страницы, MCP Tasks / `unica.task.*`).

**Non-Goals:**
- Не изменять исходники/версии самого внешнего Unica plugin и его runtime;
  внешние ограничения фиксировать как явные зависимости/блокеры.
- Не переписывать архивные OpenSpec changes и датированные code-review reports:
  они остаются историческими снимками, не действующими инструкциями.
- Не затрагивать несвязанные функции продукта и документы публикации.
- Не вводить отдельный runtime-процесс прогрева и не закреплять версию плагина.

## Decisions

1. **Один OpenSpec change = нормативная модель + её реализация + синхронизация.**
   Этот change охватывает OpenSpec-контракты, runtime-скрипты, regression tests,
   agent-facing инструкции, user/maintainer docs и generated mirror. Реализация
   или обновление любого из этих артефактов не выносится в отдельный
   implementation change. Изменения выполняются в канонических файлах и
   проверяются как единый diff. Процесс по-прежнему требует решений пользователя
   (например, явного выбора проекта).

2. **11 стадий, два режима (первоначальная подготовка / обычный запуск).** Обычный запуск не повторяет обнаружение/настройку, если артефакты не изменились; новая MCP-сессия повторяет live Phase A/session checks и контрольный поиск. Индекс считается неподтверждённым до результата поиска; при холодном индексе применяется тот же ограниченный async wait contract.

3. **Первый живой вызов — `unica.view {}`; индекс инициируется `unica.search`.**
   Первый успешный `unica.view {}` немедленно начинает Phase B orchestration.
   Project association, `v8project.yaml`, Git и post-Git view — ordered
   preparation actions внутри Phase B. Final read-only Phase B dispatch
   выполняется после подготовки; `unica.search` разрешён только после его
   успешного завершения. `unica.view` — обзор структуры, не прогрев индекса.

4. **Глобальный двухфазный Preflight для всего инструментария.** Phase A содержит проверки host-level зависимостей — Harness, work-folder guard, Python/bootstrap и pinned packages, settings, format-agent, grilling, tz-1c-style и другие навыки, Word COM/LibreOffice, PowerShell, WScript, а также инфраструктурный slice Unica. Phase B содержит проверки, требующие выбранный проект/workspace: project association, projects manifest, project/sample layout, v8project/source sets, Git/repository и другие project-scoped зависимости. Принадлежность фазе определяется входными артефактами проверки, а не названием приложения. Все существующие проверки сохраняют глубину, обязательность, platform applicability, диагностику и remediation. `check_write` предшествует внешним/дорогим probes; `[DEFERRED]` — отдельный статус, не PASS/SKIP. Phase B использует валидные результаты Phase A того же запуска и повторяет только общие guards, session-bound/volatile или проверки с изменившимися входами; отдельный процесс Phase B обязан проверить идентичность результата Phase A.
5. **`find_config.py` — только регистрация конфигурации→проекта.**
   Скрипт НЕ создаёт и НЕ исправляет `v8project.yaml`; локальное сканирование
   не считается обнаружением. Коды возврата сохраняют активный контракт:
   0 — ассоциация найдена/зарегистрирована; 1 — отсутствует PyYAML; 2 —
   некорректный/недоступный входной путь или рабочая папка; 3 — однозначная
   ассоциация не найдена, результат WARN и обязательный выбор проекта
   пользователем (не MCP restart); 4 — внутренняя ошибка с диагностикой.
   Неописанный код — FAIL/INCOMPLETE. Код 3 приостанавливает проектно-зависимую
   подготовку до выбора пользователя; он не считается ни успехом ассоциации,
   ни ошибкой скрипта. Пути/source sets/форматы — из `unica.view`.

6. **Фазовая проверка deps.** Записи маркируются фазой (A/B). Phase A не
   блокируется отсутствием `v8project.yaml`. Phase B проверяет наличие и
   корректность. Отложенная запись — явный статус, выполняется на своей фазе.

7. **Git/политики как отдельная стадия.** `git init` только в подтверждённом
   корне; запрет вложенного/родительского репозитория; индекс — `.gitignore`,
   `.gitattributes`, `v8project.yaml` (не local.yaml, не вся выгрузка);
   EOL-нормализация точечная; пути внутри workspace, без `..`, без обхода через
   symlink/reparse point. `repositoryReady` — явное требование.

8. **Ожидание по фактическому контракту (решение пользователя: вариант C, retryAfterMs-first):** native MCP Tasks если хост поддерживает,
   иначе task-result operation из текущей схемы Unica; сохранять исходный
   taskId, использовать допустимые wait/deadline из текущего tool/task contract
   и не повторять исходный вызов для polling. Доставка движка
   (`work.status=working` + `retryAfterMs`) — основной механизм ожидания:
   следовать `retryAfterMs`, ограниченному диапазоном 1–30 секунд. Если
   `retryAfterMs` отсутствует или невалиден — локальный fallback 2, 4, 8, 16,
   30 секунд с потолком 30 секунд. Максимум 20 опросов и 5 минут общего
   ожидания. `dependencyPending`/`indexing` — та же ограниченная политика;
   `provider_absent` → передача пользователю. При исчерпании — блокировка с
   причиной пользователю. Фиксированные polling interval и global timeout
   (7s/7000ms/900s/2×7s) не являются контрактом Unica.
   Native task API (текущая схема): `waitMs` в task-result operation не превышает 7000 мс — большее значение передавать нельзя;
   ожидание за пределами одного вызова реализуется последовательным polling по той же сохранённой taskId, а не увеличением waitMs.

9. **Критерии готовности:** контрольный BSL-символ, полученный из фактического `unica.view {}` + `unica.view {at}` (`corpus: text` + `role: symbol`); пустой результат ≠ готовность; `unica.check` — все страницы
   до `page.stoppedBy: complete`; `ready` vs `repositoryReady`; `ok:true` при
   `status: failed`/`NotRun`/незавершённом Task ≠ успех.

10. **Resume/новая сессия:** `check_progress.py` первым; перепроверка текущей
    MCP-связи и session-bound Phase A checks, а также host-level проверок с
    изменившимися входами или истёкшей актуальностью. Неизменённые same-run
    результаты дорогих проверок библиотек, renderer и навыков переиспользуются.
    Затем — текущий workspace через `unica.view {}` и контрольный поиск.
    Постоянные артефакты — проверяемый стейт; готовность RAM-индекса — только
    текущий live-вердикт, НЕ постоянный стейт и НЕ запись в `прогресс.json`.

11. **Версии плагина без закрепления:** фактически установленная стабильная
    версия + runtime manifest; после реального обновления — свежая задача ZCode
    и однократная проверка словаря операций через `unica.run {}`.

12. **Полная замкнутость runtime-зависимостей Unica определяется её собственным manifest.**
    Для выбранной версии плагина `runtime-manifest.json` — единственный источник
    списка runtime-артефактов и их версий: `pluginVersion` задаёт версию плагина,
    `artifacts.*.version` — версии отдельных компонентов. Для текущей платформы
    проверяются все объявленные файлы каждого применимого артефакта по
    manifest-пути и SHA-256. Установка недостающего выполняется только штатным
    bootstrap Unica из выбранного plugin root; затем повторно проверяется весь
    набор. Exit code 0, наличие `unica.exe`, старый каталог версии или
    `.ready.json` одного артефакта не доказывают полноту. Эффективный runtime
    root у Preflight, bootstrap и MCP command обязан совпадать. Не закреплять
    имена/версии зависимостей в коде. Это НЕ `references/deps.yaml` и НЕ
    `bootstrap/manifest.json` скилла: эти манифесты описывают другие наборы
    зависимостей. Phase A может пополнять только внешний Unica runtime cache,
    но не изменять файлы workspace.

## Risks / Trade-offs

- [OpenSpec-согласование 10+ изменений] → матрица изменений + проверка
  `openspec validate --strict` каждого изменения; явные MODIFIED deltas там,
  где есть target spec, прямой редактирование in-flight иначе.
- [Контракт Unica может измениться] → запреты на закрепление версии; проверка
  словаря операций после обновления.
- [Согласование без артефактов исходников] → explicit unknowns (см. Open Questions).

## Migration Plan

Все deliverables остаются в одной ветке и одном OpenSpec change, но
реализуются небольшими последовательными волнами из
`execution-waves.md`. Порядок волны определяется dependency graph, а не
порядком разделов файлов или списком всех runtime-файлов.

Цепочка: исходный baseline → реестр зависимостей → общий Preflight contract →
host-level Phase A → Unica Phase A/session handoff → project association →
read-only Phase B → indexing/task wait → полный Unica readiness → resume →
Stage 11 gates → Step 3 samples pack → extraction/build handoff → agent
instructions → question/reference docs → user/maintainer docs → generated
mirror/install → full validation.

Focused tests пишутся/обновляются и запускаются внутри той волны, которая
меняет соответствующее поведение. Они не откладываются до отдельной общей
тестовой фазы. Canonical runtime и docs редактируются до mirror; generated
`references/deps.yaml` создаётся в волне реестра зависимостей, а
`конвейер/` и installed skill обновляются только после завершения всех
canonical changes.

Каждая волна завершается отдельным проверенным commit. Следующая волна
не начинается при незавершённых тестах или blocker. Новая dependency
останавливает текущую волну и сначала требует обновить impact matrix и
execution-waves.md. Полный критерий закрытия — W19.

## Open Questions

- **Политика backoff (W09) — решено (вариант C, retryAfterMs-first).** Следовать
  `work.status=working` + `retryAfterMs`, ограниченному диапазоном 1–30 секунд;
  при отсутствии/невалидности `retryAfterMs` — локальный fallback 2, 4, 8, 16,
  30 секунд с потолком 30 секунд; максимум 20 опросов и 5 минут общего ожидания.
  Свойства (ограниченность, retry/stop/error/cancel) и критерии прекращения —
  execution-waves.md, W09. Числа согласованы с пользователем (2026-12-04).
- **Non-ZCode evidence — явно НЕ поддерживается в рамках текущего change.**
  Текущая реализация MUST поддерживать только ZCode-host evidence (ZCODE_SESSION_ID /
  zcode log `mcp.server.connected` для активной сессии и workspace). Non-ZCode
  механизма не существует и НЕ ДОЛЖЕН быть выдуман, выведен из отсутствия
  `ZCODE_SESSION_ID` или подменён пробным workspace-вызовом. Отсутствие ZCode
  evidence → INCOMPLETE + blocker, а не PASS. Само отсутствие поддержки
  non-ZCode НЕ блокирует W19.
- **Source inventory / snapshot (W11) — решено: локальный детерминированный filesystem snapshot.**
  Все source sets, возвращённые `unica.view {}` (workspaceRoot + source sets),
  проходятся файлово по filesystem; snapshot покрывает tracked, untracked и
  Git-ignored исходники. Исключаются только: `.git/`, temp, секреты, локальные
  служебные данные, generated-файлы, зеркала (`конвейер/`) и пакеты — всё, что
  не входит в selected source sets. Fingerprint `source_inventory_sha256`
  строится по относительным путям и SHA-256 содержимого обычных файлов.
  Неполное/нестабильное чтение (missing/unreadable/changing file, невозможность
  доказать идентичность) → INCOMPLETE, а не PASS.
- Источник версии Unica зафиксирован: `pluginVersion` из выбранного Unica
  `runtime-manifest.json`; версии отдельных бинарных компонентов —
  `artifacts.*.version`. Bootstrap `manifest.json` является отдельным манифестом
  Python/runtime этого скилла и не участвует в определении версии Unica.

## Persistent artifact fingerprinting

Resume fingerprints cover the persistent setup files and Git root/HEAD/index/
tracked-worktree state, plus `source_inventory_sha256` over a local
deterministic filesystem snapshot of every file admitted by the selected Unica
source sets (workspaceRoot and the source sets reported by `unica.view {}`).
The inventory MUST admit every file under the selected source sets — tracked,
untracked and Git-ignored files alike; `.gitignore` does NOT exclude anything
from the inventory. Exclusions are only the definitional ones: anything outside
the admitted sets (`.git/`, temp, secrets, local service data, generated files,
mirrors, packages) is never included. Every admitted file MUST be readable and
stable with its digest provable; a missing/unreadable/changing file, an
incomplete/unstable snapshot, or unprovable file identity yields INCOMPLETE,
never a fabricated PASS. `source_inventory_sha256` is computed deterministically
over the relative paths and SHA-256 of file contents; absolute paths never
participate. The Git diff digest (`git diff --raw -z --no-abbrev HEAD`) covers
tracked files only and MUST NOT be used alone to assert that Unica source
inputs are unchanged. The progress file stores
digests only, never source contents, credentials, full source path lists or
raw local paths. A baseline advances only after the owning setup stage
succeeds; legacy missing baselines force revalidation.
## Preflight compatibility contract (normative)

The global two-phase design MUST extend the complete existing Preflight
inventory across applications, libraries, skills, renderers and OS tools; it
MUST NOT replace or weaken any check. Every check is assigned exactly once
to Phase A, Phase B or an explicit shared guard, preserving its implementation,
semantic depth, requiredness, applicability, remediation and diagnostic keys.

Phase A covers host-level prerequisites: Harness and work-folder guards;
deps manifest integrity; Python/bootstrap and pinned packages; settings;
format-agent, grilling, tz-1c-style and other installed-skill integrity; Word
COM/LibreOffice renderer trial and aggregate verdict; PowerShell/WScript; and
Unica plugin/runtime/cache, handshake and active-session checks. No Phase A
check may require `v8project.yaml`, Git readiness, project association or an
index. The `check_write` guard MUST pass before external/network/child-process/
COM/renderer/MCP probes that depend on the work folder. A Phase A failure in
any required applicable check blocks before workspace mutation.

Phase B orchestration starts immediately after the first successful
`unica.view {}` returns `workspaceRoot` and source-set evidence. The
workspace root is accepted as the execution context; this is not project
association or project selection. Project association, `v8project.yaml`
creation/verification, Git preparation and post-Git `unica.view {}` comparison
are ordered preparation actions INSIDE Phase B. Only after they complete does
the final read-only Phase B checker dispatch validate all project-scoped checks:
project association via `find_config`, projects manifest validation,
project/sample layout, `v8project` and source-set validation, Git policy and
repository readiness, and every other enabled Phase B dependency. Unica
workspace setup is not the phase dispatcher and MUST NOT skip unrelated Phase B
checks. Within the same orchestration Phase B reuses successful Phase A results
and revalidates only shared guards, volatile/session-bound checks and checks
invalidated by changed inputs; a separate Phase B process MUST verify same-run
Phase A identity and current-session guards. No check may be treated as passed
merely because it moved to a later phase.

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
--phase B MUST reuse verified same-run Phase A results and revalidate only shared guards, volatile/session-bound checks and checks invalidated by changed inputs. It MUST NOT rerun all expensive Phase A checks by default.
It exits 0 only when every applicable mandatory check in both phases has
completed successfully; exit 1 means a blocker or invalid phase/order;
exit 2 means Phase A passed but Phase B remains pending. No code 42 is used.
Analysis and DESCRIPTION GATE are allowed only after exit 0.

## Политика валидации OpenSpec (нормативная)

Команда валидации: `openspec validate --strict <item-name>` (item-name form;
filepath form НЕ поддерживается; OpenSpec 1.16.0). Strict mode возвращает
exit 1 при наличии warnings ИЛИ errors — ненулевой exit code сам по себе не
является ошибкой, интерпретировать его нужно по списку issues.

1. **W00 фиксирует baseline.** `openspec validate --strict unica-initial-setup-process`
   для текущего change и `--strict <item-name>` для затронутых active changes
   (по impact-matrix.md). Полный список issues записывается с severity;
   результат обоих валидаций фиксируется в `openspec/changes/unica-initial-setup-process/validation-baseline.json` (см. блок «Артефакт baseline валидации»);
   ожидаемо только WARNING-уровень (все warnings — требования >500 символов;
   историческая запись 2026-12-04: 21 WARNING, 0 ERROR; ИЗМЕРЕНО 2026-12-04 (аудит W00): 23 WARNING, 0 ERROR, exit 1).
   W00 ОБЯЗАН зафиксировать полный фактический список issues (с severity и именами требований),
   а не полагаться на историческое число выше; список W00 является авторитетным baseline.
   Разница 21 → 23: два дополнительных WARNING-а приходятся на те требования, которые
   были добавлены или расширены после исторической записи (например, «Git fingerprint
   does not stand in for the Unica source inventory», «Progress records do not persist
   absolute machine paths», «Phase B result handoff» и др. — точные имена определяет W00 по
   фактическому списку); все warnings — это требований >500 символов, никаких новых
   ERROR-уровней. ERROR-level находка — STOP
   с отдельным решением, волную не завершают успехом.
2. **Baseline-warnings = известное отклонение.** WARNING-level issues, зафиксированные
   W00, фиксируются как известный baseline и НЕ считаются чистой валидацией;
   любая новая WARNING-level issue, не являющаяся частью baseline, — blocker.
3. **ERROR-level issue или новое WARNING любое из затронутых changes в любой
   момент волны — блокировка продолжения.** Новые issues обнаруживаются при
   W19 (и при каждой явной перепроверке); при их появлении реализация останавливается
   и требует отдельного решения пользователя.
4. **W19 повторяет проверку** для текущего change и всех затронутых active changes:
   exit codes и issue counts записываются; ERROR-level issue — blocker; новый
   WARNING, не покрытый W00 baseline, — blocker; baseline-совпадающий WARNING —
   известное явное отклонение. W19 закрывается только при отсутствии новых
   warnings и errors относительно W00.

### Артефакт baseline валидации (нормативно)

Единственное место хранения baseline — `openspec/changes/unica-initial-setup-process/validation-baseline.json` (в репозитории, один файл на весь change; не runtime-артефакт, не читается Preflight или runtime-скриптами). Файл создаётся и коммитится в W00; W19 использует именно этот файл как эталон для сравнения.

Структура (JSON):

- `format`: `tz-validation-baseline/v1` (версия формата);
- `date`: дата записи в ISO 8601 (YYYY-MM-DD);
- `branch` и `head`: ветка и HEAD на момент записи (evidence ветки/HEAD);
- `openspecVersion`: версия OpenSpec CLI на момент записи (`openspec --version`);
- `checks`: массив блоков по каждому проверенному change — `{ change, command, exit_code, warnings, errors, issues[] }`;
- `issues[]`: порядок совпадает с фактическим выводом `openspec validate --strict <item-name>` — `{ severity ("WARNING"|"ERROR"), file, requirement, message }`;
- `issues_summary`: `{ total, warnings, errors }` по каждому change.

Правило сравнения в W19: WARNING, идентичные по `(change, file, requirement, message)` зафиксированному baseline, — известное явное отклонение (не чистая валидация). Любая новая WARNING (по составу или изменённой формулировке) и ЛЮБОЙ ERROR — blocker завершения.

Валидация не является единственным артефактом успешности: она дополняется
тестовым набором, sync_check и build_release в W19.

## Impact matrix and closure protocol

impact-matrix.md is the normative per-file inventory for this change. Each row
states the required target behavior and its verification, or explains why the
file is retained unchanged. It covers runtime, configuration, OpenSpec, tests,
documentation, mirrors, test runners and packaging.

The review is iterative, not a one-time grep: build the matrix from the current
OpenSpec and call/dependency graph; check every row against the 11-stage
algorithm and neighboring rows; search the remaining repository for calls,
imports, instructions, test assertions, generation and release dependencies;
add every new affected file; then recheck the whole matrix. No non-OpenSpec
implementation edit starts until this normative closure review has no
unresolved row or newly discovered dependency.
## Second-pass decisions: question ownership and progress path safety

1. The eleven Unica initialization stages are distinct from production
   skill Steps 1–8. The Step 3 samples pack refers to the production
   pipeline, not Unica initialization Stage 3.
2. The production Step 3 samples pack is the sole owner of PII mode and an
   unresolved new-TZ code. Those prompts move from Step 2 §2; the rest of
   §2 wording remains verbatim. PII remains business-TZ-only; for
   technical-TZ the documented default is recorded. Step 3a remains only
   the new-vs-existing library classification after the code is known.
3. Progress records MUST NOT persist absolute artifact paths. record_progress
   stores workspace-relative artifact references resolved from the directory
   containing прогресс.json; check_progress resolves them from --work and
   rejects absolute paths, traversal, symlink/reparse-point escape and
   references outside the work root. Existing absolute-path records are
   unverified.
4. Changes to canonical scripts/question-pack sources are mirrored to the
   installed skill and applicable tracked flat mirror in the same delivery.