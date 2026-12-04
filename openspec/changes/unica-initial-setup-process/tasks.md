# Tasks

TEST FIRST: красный тест → фикс → зелёный; зеркала + sync_check на каждый коммит.

## 1. Regression-тесты (тест-первым)

- [ ] 1.1 Красный тест `test_unica_initial_setup.py` (если нет — создать): маркеры 11 стадий (обновление плагина → Phase A → unica.view → v8project.yaml → Git/политики → сессия → unica.search → ожидание/контроль → unica.check всех страниц → контрольное чтение → DESCRIPTION GATE); два режима (первоначальная/обычный запуск); Phase A без v8project.yaml; Phase B обязательна.
- [ ] 1.2 Красный тест `test_unica_warmup_verdict.py` (расширить): пустой/неполный контрольный поиск ≠ готово; `unica.check` все страницы; `ok:true` при failed/NotRun ≠ успех; `ready` vs `repositoryReady`.
- [ ] 1.3 Красный тест `test_find_config_split.py` (если нет — создать): регистрация в projects.yaml сохраняется; find_config НЕ создаёт v8project.yaml (создание — стадия агента по фактическим данным unica.view); локальное сканирование не доказательство обнаружения.
- [ ] 1.4 Красный тест `test_deps_phase.py` (если нет — создать): записи маркируются фазой A/B; Phase A не блокируется отсутствием v8project.yaml; обязательная запись нельзя отключить через enabled:false (FAIL); отложенная проверка — явный статус и исполняется на своей фазе.
- [ ] 1.5 Красный тест возобновления (`test_progress_resume.py`, если нет — создать): check_progress первым → Phase A → unica.view {} (workspace) → контрольный поиск; постоянные артефакты (settings.yaml, v8project.yaml, .gitignore/.gitattributes, Git-репозиторий/индекс) — проверяемый стейт; готовность RAM-индекса текущим вызовом, НЕ записывается в прогресс.json; повторная настройка только при изменившихся артефактах.
- [ ] 1.6 Тесты проходят (зелёные) после правок кода/конфигурации.

## 2. Разделение find_config.py

- [ ] 2.1 Регистрацию связки конфигурации→проекта в projects.yaml сохранить; существующие данные/логику выбора проекта не потерять.
- [ ] 2.2 Исключить генерацию v8project.yaml до unica.view; пути/source sets/форматы — только из фактического результата Unica.
- [ ] 2.3 Не использовать локальный поиск файлов как доказательство обнаружения.
- [ ] 2.4 Удалить exit 42 из контракта find_config: exit 0 = hit/регистрация; другие коды = ошибка с диагностикой; создание v8project.yaml — отдельная стадия агента (не exit-коды скрипта).
- [ ] 2.5 Определить контракт необходимости новой MCP-сессии после изменения конфигурации: подтверждение текущего состояния через unica.view {} (workspaceRoot/source sets/форматы); переподключение только при невозможности подтверждения или несовпадении состояния; полный перезапуск — только при реальном отказе/обновлении плагина.

## 3. Двухфазный Preflight

- [ ] 3.1 Phase A: весь host-level набор — Harness, Python/bootstrap и pinned packages, settings, format-agent, grilling, tz-1c-style и прочие навыки, Word COM/LibreOffice trial render, PowerShell, WScript, Unica plugin/runtime/MCP handshake/session; без v8project/project layout/samples/Git.
- [ ] 3.2 Phase B: project association, projects manifest, project/sample layout, v8project/source sets, Git root/policies/repositoryReady и любые другие project-scoped зависимости; после `unica.view` и выбора workspace.
- [ ] 3.3 Отложенная Phase B — явный статус, исполняется на своей фазе; обязательные записи не маскируются enabled:false/SKIP/фиктивный PASS.
- [ ] 3.4 Составить инвентаризацию всех существующих проверок и назначить каждой ровно одну фазу или shared-guard; не менять их обязательность, полноту, remediation и формат сообщений.
- [ ] 3.5 test_preflight_order.py / test_preflight_unica_mcp.py / test_preflight_unica_index.py — зелёные.

## 4. Фазовая проверка deps

- [ ] 4.1 Единый источник истины deps — shipped references/deps.yaml (генератор gen_deps.py из references/deps.template.ru.yaml); НЕ per-project <workdir>/deps.yaml; маркировка записей фазой (A/B).
- [ ] 4.2 check_deps: фаза A не блокируется отсутствием v8project.yaml; фаза B проверяет наличие и корректность; статус отложенной записи — явный `[DEFERRED]`, никогда `[SKIP]`; обязательная запись нельзя отключить (enabled: false → FAIL).
- [ ] 4.3 test_deps_walk.py / test_preflight_deps.py — зелёные.

## 5. Контракт создания/проверки v8project.yaml

- [ ] 5.1 Создание/исправление по фактическим данным unica.view (пути относительные, без .., без внешних абсолютных путей, без обхода через symlink/reparse point).
- [ ] 5.2 Машинно-зависимые параметры — только в v8project.local.yaml; source sets/форматы — только в v8project.yaml.
- [ ] 5.3 Существующий файл — не перезаписывать без проверки назначения и последствий; показать назначения до изменения.

## 6. Git-подготовка

- [ ] 6.1 git init только в подтверждённом корне; запрет вложенного/родительского репозитория.
- [ ] 6.2 .gitignore точечно; .gitattributes без binary для текстовых ресурсов; индекс — .gitignore/.gitattributes/v8project.yaml (не local.yaml и не вся выгрузка).
- [ ] 6.3 EOL-нормализация (git add --renormalize) — точечная, для затронутых текстовых файлов.
- [ ] 6.4 repositoryReady — явное требование; symlink/reparse-point обход за пределы workspace — блокировка.

## 7. Ожидание и контроль индекса

- [ ] 7.1 Контракт ожидания: native MCP Tasks / unica.task.get|result (≤ 7000 мс) / unica.task.cancel; тот же taskId после разрыва; без повторного запуска исходного вызова.
- [ ] 7.2 dependencyPending/indexing — локальная политика backoff (НЕ часть контракта Unica) с ограниченным лимитом попыток/времени; при исчерпании — блокировка с причиной в пользу пользователя; work.status=working + retryAfterMs — отдельный серверный механизм, следовать retryAfterMs; provider_absent → передача пользователю.
- [ ] 7.3 Контрольный поиск — по заведомо существующему BSL-символу, полученному из реального unica.view {} + unica.view {at} (corpus: text, role: symbol); пустой/ошибочный результат ≠ готово; если символ надёжно установить нельзя — операционный вопрос пользователю или блокирующее сообщение.
- [ ] 7.4 unica.check — все страницы до page.stoppedBy: complete; ready vs repositoryReady; ok:true при failed/NotRun/незавершённом Task ≠ успех.

## 8. Новая/возобновлённая сессия

- [ ] 8.1 Проверка текущей сессии после изменения конфигурации — через unica.view {} (workspaceRoot/source sets/форматы против ожидаемого v8project.yaml); валидный ответ на тот же объект недостаточен; полный перезапуск Harness не безусловен.
- [ ] 8.2 После РЕАЛЬНОГО обновления плагина — свежая задача ZCode + однократный unica.run {} (словарь операций, не обнаружение/индексация); первый рабочий вызов — unica.view {}; unica.run {} не выполняется в нормальных прогонах.
- [ ] 8.3 Resume в новой сессии — в этом порядке: check_progress.py → Phase A → unica.view {} (workspace) → контрольный поиск; постоянные артефакты (settings.yaml, v8project.yaml, .gitignore/.gitattributes, Git-репозиторий/индекс) — проверяемый стейт; временная активность (MCP-связь, RAM-индекс, контрольный поиск) — НЕ пишется в прогресс.json; повторная настройка — только при изменившихся артефактах.
- [ ] 8.4 test_unica_session_check.py / test_preflight_restart.py / test_find_config_restart.py — зелёные.

## 9. Документация и обновление затронутых файлов

- [ ] 9.1 SKILL.md / step-protocol.ru.md / process.md / unica-setup.ru.md / process-ru.md — новые 11 стадий, два режима, Phase A/B, контракты ожидания, критерии готовности, запреты.
- [ ] 9.2 Зеркала конвейер/ + установленный скилл в том же коммите; sync_check.py → «чисто».
- [ ] 9.3 Обновить unica-setup.ru.md: «Initial setup» — 11 стадий; контракт find_config и exit codes; машинно-зависимые параметры в local.yaml.

## 10. Регрессия, валидация, коммит

- [ ] 10.1 Полный regression: portable/python/python.exe tests/run_all.py.
- [ ] 10.2 openspec validate --strict для каждого изменённого change.
- [ ] 10.3 Зеркала + sync_check; коммит(ы) + push в рабочую ветку.

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.

## 11. Fingerprint-based resume and control-symbol selection

- [ ] 11.1 Implement versioned SHA-256 snapshots for settings.yaml, projects.yaml,
  v8project.yaml, v8project.local.yaml, .gitignore and .gitattributes plus
  Git root/HEAD/index-tree/tracked-diff digests AND a source-inventory digest
  for all Unica-indexable files under selected source sets (tracked, untracked
  and Git-ignored). Store digests only; do not store file contents or raw paths.
- [ ] 11.2 Add tests for legacy records without fingerprints, absent optional
  local profile, changed artifact, Git index/worktree drift and baseline
  advancement only after successful gates.
- [ ] 11.3 Control-symbol regression: select actual CONFIGURATION/EXTENSION
  source sets with readable BSL modules; do not assume the first source set
  contains BSL code.

- [ ] Git/source fingerprint tests: change a tracked file that is already
  marked modified and verify Git digest changes; add/edit/delete/rename an
  untracked BSL file inside a selected source set and verify source inventory
  digest changes; an untracked file outside every source set must not change it.
## 12. Preflight compatibility and output regression

- [ ] 12.1 Inventory every existing check and map it exactly once to Phase A,
  Phase B or an explicit shared guard; no check may be deleted, weakened,
  duplicated, made optional or reduced in semantic depth.
- [ ] 12.2 Preserve full-depth checks for Harness; write access; Python/bootstrap;
  every pinned package/library; settings; format-agent; grilling; tz-1c-style;
  every other installed skill; Word COM and LibreOffice trial/aggregate;
  PowerShell; WScript; Unica plugin/runtime/cache/handshake/session; project
  registry/association; project and sample layout; v8project; Git and repository.
- [ ] 12.3 Add explicit --phase A / --phase B orchestration; reuse valid Phase A
  results in the same run; Phase B revalidates only shared guards, volatile/
  session-bound checks and invalidated inputs, not every expensive Phase A
  probe; separate Phase B runs must verify Phase A result identity. Exit 0 only after complete A+B success,
  exit 1 for blockers/order errors, exit 2 for Phase A passed / Phase B pending.
- [ ] 12.4 Add platform matrix tests: required+enabled+wrong platform =
  NOT_APPLICABLE (non-blocking); required+disabled = FAIL; optional+disabled
  = SKIP; required failure on applicable platform = blocker.
- [ ] 12.5 Add status tests for DEFERRED: visible in report, never PASS/SKIP,
  not an A-phase blocker, and prevents overall readiness.
- [ ] 12.6 Add output regression tests: multiple distinct blockers all shown;
  same message key deduplicated; child USER_MESSAGE forwarded on exit 0 and
  non-zero; final report printed once after exception/SystemExit; existing
  message catalogue keys and _line()/emit_user_message() retained.
- [ ] 12.7 Run strict validation for every changed OpenSpec change and record
  the exact command/result; do not claim validation unless executed.

## 13. Phase A/B handoff and version-source regression

- [ ] 13.1 Test Phase A sidecar `tz-preflight-phase-a/v1`: run_id, 4-hour expiry,
  work-root/host/deps/build fingerprints, per-row input fingerprints, canonical
  payload SHA-256, atomic temp write and no raw paths or session-ready claim.
- [ ] 13.2 Test Phase B sidecar use: matching run consumes only unchanged stable
  rows; current-session rows rerun; missing/expired/corrupt/mismatched sidecar
  exits 1 and never uses `прогресс.json` as a transfer channel.
- [ ] 13.3 Test Unica version truth: plugin `runtime-manifest.json.pluginVersion`
  is package version; `artifacts.*.version` is artifact version; command
  resolves to declared artifact/target; Bootstrap manifest is not used.
