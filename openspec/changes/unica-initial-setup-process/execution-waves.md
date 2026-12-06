# План реализации по волнам

## Назначение

Этот документ задаёт обязательный порядок реализации OpenSpec change unica-initial-setup-process. Он описывает именно порядок изменения продукта. Одиннадцать стадий Unica и production Steps 1–8 — это порядок работы готового продукта; они не являются волнами разработки.

Волна — небольшой законченный объём работы локального агента. Агент выполняет только одну волну за один запуск, проверяет её результат, фиксирует отдельным коммитом и останавливается. Следующая волна начинается только после проверки предыдущей.

## Общая цепочка

W00 — исходное состояние и базовые проверки  
→ W01 — реестр зависимостей  
→ W02 — общий контракт Preflight и safety guard  
→ W03 — базовые host-level проверки Phase A  
→ W04 — skill/pinned dependencies Phase A  
→ W05 — platform tools, renderer и process cleanup Phase A  
→ W06 — Unica Phase A, доказательство активной сессии и передача результата  
→ W07 — выбор проекта через find_config  
→ W08 — read-only Phase B после подготовки workspace  
→ W09 — запуск индексации и ожидание задачи  
→ W10 — полный readiness tail Unica  
→ W06R — corrective closure: полный набор Unica runtime dependencies  
→ W11 — durable progress, fingerprints и resume  
→ W12 — пост-readiness gates и статусы сообщений  
→ W13 — Step 3 samples pack и сохранение ответов  
→ W14 — передача состояния в extraction/build  
→ W15 — основные инструкции агента  
→ W16 — question packs и связанные reference-документы  
→ W17 — пользовательская и техническая документация  
→ W18 — generated mirror и установленная копия  
→ W19 — полная интеграционная проверка и закрытие.

Выполнять волны параллельно запрещено. Даже если отдельные файлы кажутся независимыми, последовательность намеренно линейная: она ограничивает рабочий контекст, исключает одновременное изменение связанных контрактов и позволяет локализовать регрессии.

## Правила исполнения для локального агента

1. Перед началом любой волны, её проверки или приёмки проверить именно активный checkout: `git branch --show-current` должен вернуть `spec/unica-initial-setup-process`; зафиксировать HEAD и убедиться в чистоте дерева. Если текущая ветка другая, HEAD detached или дерево грязное — STOP до тестов и аудита. Не использовать временный worktree или detached checkout для обхода gate и не переключать ветку автоматически. В отчёте указать фактические branch/HEAD и причину остановки. Отдельно порученная синхронизация/настройка checkout выполняется как самостоятельная задача, не как часть волны. Не переключаться на develop и не создавать дополнительных веток.
2. За один запуск выполнять ровно одну волну. Не начинать следующую волну автоматически, даже если текущая завершилась быстро. Исключение: явно разрешённый пользователем последовательный батч (например, W09+W10) — каждая волна батча проходит свои тесты, получает свою [x] и свой отдельный commit; следующая волна батча начинается только после завершения предыдущей и её commit.
3. Перед работой убедиться, что предыдущая волна завершена, её тесты прошли и её коммит присутствует в текущей ветке.
4. Ограничение объёма одной волны: обычно 1–3 основных исходных файла и до 4–5 непосредственно связанных тестовых файлов; максимум 8 изменяемых tracked-файлов. Generated mirror-файлы не считаются ручной разработкой и обновляются только штатным генератором в W18.
5. Если для выполнения требуется больше файлов, чем допускает лимит, не расширять волну самостоятельно. Остановиться, предложить её разделение и обновить карту зависимостей до продолжения.
6. Не загружать весь репозиторий, все 113 OpenSpec-документов или весь набор тестов в контекст каждой волны. Читать только карточку текущей волны, указанные требования, целевые исходники, непосредственных callers и соответствующие тесты.
7. Рабочий контекст: целевой объём до 20 000 входных токенов; 25 000 — предупредительный порог; 30 000 — жёсткий предел. Настроенные 130 000 токенов — предел окна, а не рабочий бюджет. При превышении лимита разбить волну или сократить загружаемые фрагменты. Эти лимиты выбраны консервативно для локального запуска на GPU 16 ГБ; они не являются оценкой точного потребления VRAM.
8. Начинать каждую волну в чистом/свежем контексте. Передавать только краткий отчёт предыдущей волны, её commit SHA и актуальную карточку следующей волны.
9. Не выполнять несвязанный рефакторинг, форматирование всего проекта, массовые переименования или улучшения «заодно».
10. Сначала добавить/уточнить тест, фиксирующий контракт текущей волны; затем внести минимальную реализацию; запустить только целевые тесты этой волны. Полный набор тестов запускается в W19.
11. Если тест не проходит, волна не завершена. Исправлять только её scope; не переходить дальше и не объявлять тест пропущенным успешным.
12. Если обнаружен новый прямой dependency, противоречие спецификации или неподтверждённая возможность Unica API, остановиться. Добавить находку в impact-matrix.md, определить её зависимость и пересчитать последующие волны. Не расширять scope молча и не имитировать неподтверждённое поведение.
13. Не подменять отсутствующие доказательства предположениями. Внешняя возможность, которую нельзя проверить, остаётся INCOMPLETE и оформляется как blocker.
14. После успешной проверки отметить ровно текущую волну как [x] в tasks.md и создать один отдельный commit. Commit содержит изменения её scope и только её отметку завершения. Для W00 commit фиксирует только успешное baseline-прохождение и отметку W00; пустой commit не создавать. При неуспехе не отмечать волну, не создавать завершающий commit и не начинать следующую.
15. Отчёт после волны ограничить: результат; изменённые файлы; выполненные команды и результаты; commit SHA; оставшиеся blockers. Не писать общий аудит всего проекта.
16. Не принимать незапланированные архитектурные решения посреди волны: любые вопросы, не разрешённые согласованными требованиями — STOP и отдельное решение пользователя. Параметры backoff (W09), filesystem snapshot source inventory (W11) и non-ZCode evidence (W06) — согласованы и зафиксированы в этой карте; не переосмыслять их в волне. Локальная модель не подставляет обоснованные-по-виду значения. Если вопрос требует выбора пользователя — подготовь конкретный вопрос и остановись.
17. Каждая волна W00–W19 включает проверку согласованности затрагиваемых требований и связанных артефактов. При обнаружении противоречия агент обязан устранить его минимальным дополнением нормативной спецификации до продолжения реализации, затем синхронизировать связанные документы, проверки и матрицу. Если проблема требует нового решения пользователя — агент останавливается. Переходить к следующей волне с известным неразрешённым противоречием запрещено. Это не разрешение на произвольное расширение проекта: дополнения минимальны, обоснованы и ограничены текущей волной и её зависимостями.

## W00. Исходное состояние и baseline

**Зависит от:** нет.  
**Цель:** не начинать реализацию на неверной ветке, грязном дереве или с незафиксированным состоянием спецификации.

**Scope:** без изменения runtime-файлов.

**Действия:**
- первым шагом подтвердить активный checkout: ветка строго `spec/unica-initial-setup-process`, HEAD зафиксирован, дерево чистое; при несовпадении — STOP до остальных действий W00, без worktree/detached обхода;
- проверить рабочее дерево и отсутствие чужих незакоммиченных изменений;
- выполнить `openspec validate --strict unica-initial-setup-process` для текущего change (item-name form; filepath form НЕ поддерживается) и `openspec validate --strict <item-name>` для затронутых active changes, перечисленных в impact-matrix.md; использовать фактический exit code и issues-список, не интерпретировать warnings как success;
- зафиксировать baseline-issues отдельно от будущих регрессий: все issues и их severity (предполагаемо только WARNING-уровень; при любой ERROR-level находке — STOP с отдельным решением). Политика — design.md, «Политика валидации OpenSpec»: WARNING-level baseline = известное явное отклонение, не считается чистой валидацией; новые WARNING/ERROR в любых волнах — блокировка продолжения.
- проверить, что нормативная сверка 113 active OpenSpec документов, зафиксированная в impact-matrix.md, не получила новых противоречий; не перечитывать все документы без конкретной находки;
- определить по существующему tests/run_all.py поддерживаемый способ запуска целевых тестов; не придумывать CLI-флаги;
- сохранить зафиксированный baseline как файл `openspec/changes/unica-initial-setup-process/validation-baseline.json` (W00), чтобы W19 мог сравнить текущие counts/severity с ним. Структура файла — design.md, «Артефакт baseline валидации»: версия формата (`tz-validation-baseline/v1`), дата, branch/HEAD, `openspecVersion`, по каждому проверенному change — `{ change, command, exit_code, warnings, errors, issues[] }`; `issues[]` — `{ severity, file, requirement, message }` в порядке вывода `openspec validate --strict`; + `issues_summary`. Файл создаётся и коммитится в W00; W19 сравнивает с ним (сравнение — design.md: WARNING с идентичным `(change, file, requirement, message)` = известное отклонение; новая WARNING и любой ERROR = blocker).

**Завершение:** ветка верна, дерево чистое, OpenSpec валиден (строго по фактическому exit code/issues, с зафиксированными baseline-warnings), тестовый способ запуска известен. При ERROR-level проблеме — STOP; сначала отдельное решение по blocker. WARNING-level baseline фиксируется как известный и не считается чистой валидацией.

## W01. Реестр зависимостей

**Зависит от:** W00.  
**Результат:** единый фазовый реестр зависимостей готов до изменения Preflight.

**Основные файлы:**
- .zcode/skills/tz-rezultat-hz/references/deps.template.ru.yaml
- .zcode/skills/tz-rezultat-hz/scripts/gen_deps.py
- generated .zcode/skills/tz-rezultat-hz/references/deps.yaml

**Тесты:**
- test_gen_deps.py (W01, NEW) — генератор и реестр: детерминированность, уникальность id, фазы A|B, порядок, схема (required обязательна; id/name строковые; phase точный A|B без нормализации), drift/parity generated↔template, отсутствие потери записей. Статус: PASS (29/29). Owner: W01.
- test_deps_walk.py — W01 VERIFY (name-based dispatch/order) + W02 UPDATE (Phase A/B dispatch isolation). В W01: PASS (3/3); W02 owner изменений фазового контракта.
- test_preflight_gen_py.py (VERIFY, НЕ W01) — Word COM gen_py cache repair; не тестирует генератор. Статус: PASS (6/6). Owner: — (без W01-правок).
- test_preflight_deps.py — W01: VERIFY существующего compat load_template (17/17 PASS); W02: UPDATE тестового контракта для phase mapping. Owner изменения: W02.
- test_runtime_dependencies.py (VERIFY, без изменений) — pinned import probes; независимая приёмка W01: PASS (28/28, portable Python, commit `a585060`); ранее записанные 3 FAIL не воспроизведены. Причина расхождения не установлена; повторить проверку в целевой среде в W04. Owner: W04.

Этап проверки: tests/run_all.py автоматически находит test_gen_deps.py (glob test_*.py); runner не изменён.

**Действия и критерии:**
- каждой существующей зависимости назначить Phase A или Phase B по её фактическим входам;
- сохранить requiredness, enabled, platforms, stable IDs и порядок;
- Phase A не должна требовать проектные артефакты; Phase B должна проверять проектные артефакты;
- проверить дубликаты/невалидные декларации и детерминированность генерации;
- сгенерировать deps.yaml штатным генератором, не редактировать его вручную.

**Граница:** не менять Preflight orchestration и не ослаблять существующие проверки.

**Phase-registry completeness:** полный mapping «спект-item → disposition» (manifest row / shared guard / preparation action / separate check с владельцем и волной) — файл `phase-registry-mapping.md` в той же папке change; каждая проверка учтена ровно один раз. Статус: полный (Phase A: 11 registry rows + shared guard + preparation items; Phase B: 1 registry row + separate checks).

## W02. Общий контракт Preflight и safety guard

**Зависит от:** W01.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_check_write.py, test_preflight_main.py, test_preflight_order.py, test_preflight_restart.py, test_preflight_deps.py, test_deps_walk.py.

**Согласованное расширение W02:** дополнительно исправить прямые противоречия нового Preflight exit-контракта в canonical `SKILL.md`, `references/step-protocol.ru.md` и `references/unica-setup.ru.md`; точные generated mirrors `конвейер/SKILL.md` и `конвейер/unica-setup.ru.md`, а также обязательное зеркало `конвейер/preflight.py` входят в тот же commit. Уточнить B1 в `phase-registry-mapping.md`: legacy find_config exit 42 переводится в Preflight [FAIL]/exit 1 до W07, который удаляет legacy exit 42. Исторические архивные OpenSpec snapshots и исторические code-review artifacts остаются RETAIN.

**Действия и критерии:**
- закрепить единый формат результатов, агрегированный verdict и phase-aware entry points;
- сохранить различие PASS, FAIL, SKIP, NOT_APPLICABLE, DEFERRED и INCOMPLETE;
- сохранить exit contract Preflight: 0 — успешный запрошенный объём; 1 — failure; 2 — Phase A прошла, но Phase B отложена/не выполнена;
- check_write должен предшествовать внешним, дорогим и изменяющим состояние проверкам;
- Phase A/B invocation не должна сама по себе объявлять полную готовность Unica; standalone --phase B до W06/W08 — промежуточная проверка, не readiness verdict.

**Граница:** пока не реализовывать полный набор Phase A/B checks и Unica indexing.

## W03. Базовые host-level проверки Phase A

**Зависит от:** W02.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_runtime_dependencies.py, test_bootstrap.py, test_bootstrap_ps1.py.

**Действия и критерии:**
- включить проверки Python/runtime/bootstrap и Harness в Phase A;
- сохранить host-level проверки Python/runtime и их platform applicability;
- сохранить исходную глубину обязательных проверок и диагностику;
- подтвердить независимость Bootstrap от exit-кодов Preflight;
- не делать workspace-вызовов и не требовать v8project.yaml.

**Граница:** не менять skill-integrity, renderer, proxy и Unica-specific probes этой волной.

## W04. Skill и pinned dependencies в Phase A

**Зависит от:** W03.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_preflight_skills.py, test_preflight_format_agent.py, test_preflight_grilling.py, test_preflight_extras.py.

**Действия и критерии:**
- распределить skill-integrity, format-agent и grilling checks по Phase A;
- сохранить exact pins, integrity checks, requiredness и platform applicability;
- сохранить диагностику и remediation для отсутствующих/повреждённых компонентов;
- ни одна проверка не должна быть удалена или превращена в необязательную без нормативного основания.

**Граница:** не менять renderer, proxy и process cleanup; это следующая волна.

## W05. Platform tools, renderer и process cleanup в Phase A

**Зависит от:** W04.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_preflight_libreoffice.py, test_preflight_soffice.py, test_preflight_proc_cleanup.py, test_proxy_host_port.py, test_proxy_scheme.py (+ test_preflight_platform_tools.py — корректирующий W05-фикс 2026-12-05).

**Действия и критерии:**
- распределить применимые Windows/renderer/COM/LibreOffice/PowerShell/WScript checks по Phase A;
- сохранить поведение proxy parsing и transport diagnostics;
- проверить cleanup дочерних процессов;
- optionality и platform applicability должны совпадать с реальными средами.

**Граница:** не добавлять workspace-зависимости и не менять Unica Phase A transport/session probe.

## W06. Unica Phase A: transport, активная сессия и handoff

**Зависит от:** W05.  
**Основные файлы:** scripts/preflight.py, scripts/tz_common.py.  
**Тесты:** test_preflight_unica.py, test_preflight_unica_mcp.py, test_unica_session_check.py, test_preflight_harness.py, test_unica_mcp_config.py, test_preflight_phase_handoff.py (ADD).

**Действия и критерии:**
- ограничить Unica в Phase A package/runtime/handshake/transport и доказательством активной сессии;
- **поддерживаемый host: только ZCode.** Размеры evidence — активная сессия ZCode (`ZCODE_SESSION_ID` / zcode log `mcp.server.connected` для sessionId + workspaceKey активной рабочей папки). Для non-ZCode host НЕ существует зафиксированного механизма: его генерировать, выводить из отсутствия `ZCODE_SESSION_ID` или заменять пробным workspace-вызовом запрещено. Отсутствие evidence → INCOMPLETE и blocker, а не PASS;
- test_preflight_harness.py проверяет только ZCode paths (session/workspace evidence; отсутствие session ID не является доказательством наличия tools); non-ZCode paths НЕ поддерживаются в рамках текущего change (решено пользователем): отсутствие ZCode-evidence → INCOMPLETE, не PASS;
- отсутствие session ID не считать доказательством наличия tools;
- не вызывать unica.view/search/check и другие workspace operations в Phase A;
- реализовать same-run A→B handoff с проверкой run identity, срока действия, целостности и контекста;
- при отсутствии обязательного evidence возвращать INCOMPLETE, а не PASS.

**Контракт handoff (same-run A→B), обязательный для реализации:**
- Phase A генерирует run_id: 128-bit random hex (32 нижний-регистр hex chars, `secrets.token_hex(16)`);
- sidecar `<system-temp>/tz-rezultat-hz/preflight/<run_id>/phase-a.json`, schema `tz-preflight-phase-a/v1`;
- содержимое sidecar: run_id, created_at_utc, expires_at_utc (max 4 ч), work_root_sha256 (SHA-256 нормализованного реального пути), host_fingerprint_sha256, deps_sha256 (digest сгенерированного deps + template), preflight_build_sha256, checks (stable rows: check id/verdict/requiredness/input fingerprint/reuse marker), optional session_id_sha256, payload_sha256;
- payload_sha256: SHA-256 над canonical UTF-8 JSON (sorted keys, compact separators) всего тела sidecar минус сам payload_sha256;
- atomic write: temp file → fsync → rename; restrictive permissions; sidecar ephemeral, одноразовый, не сохраняется/не коммитится/не переиспользуется позже;
- Phase A печатает stdout line `[PHASE_A_HANDOFF] run_id=<32-lowercase-hex> expires_at_utc=<RFC3339-UTC>`;
- orchestrator парсит токен, хранит его в orchestration context и передаёт в `preflight.py --phase B --run-id <run_id>`; токен никогда не записывается в прогресс.json;
- Phase B выводит sidecar по run_id; при отсутствии/невалидном/checksum-invalid/expired/wrong-work-root/wrong-host/wrong-deps/wrong-build handoff — exit 1 с инструкцией перезапуска, далее Phase A;
- reuse только stable-rows с совпадающими fingerprints; session-bound rows перевалидируются; session_id_sha256 mismatch invalidates только session-bound results;
- A→B не является сертификатом живой MCP-сессии после restart; durable progress не сохраняется live-состояние.

**Граница:** не запускать индексацию и не подтверждать workspace readiness. Non-ZCode evidence — явно НЕ поддерживается в рамках текущего change (решено пользователем): отсутствие ZCode evidence означает INCOMPLETE; само отсутствие поддержки non-ZCode НЕ блокирует W19.

## W07. Ассоциация проекта через find_config

**Зависит от:** W06.  
**Основной файл:** scripts/find_config.py.  
**Тесты:** test_find_config_exitcodes.py, test_find_config_restart.py, test_check_projects.py.

**Действия и критерии:**
- оставить find_config только для association/selection и projects.yaml;
- полностью исключить генерацию/изменение v8project.yaml и управление restart;
- сохранить exits 0/1/2/3/4;
- запускать find_config отдельно один раз в Phase B preparation после первого live `unica.view {}`; Preflight не вызывает find_config ни в Phase A, ни в финальной Phase B;
- exit 3 означает явный `[WARN]` + существующее сообщение пользователю + паузу всей последующей подготовки; устранить причину по диагностике (путь, выбор/создание проекта, дубликаты), повторно вызвать find_config с `--path` и/или `--name` по необходимости, продолжать только при exit 0;
- финальная Phase B проверяет сохранённую ассоциацию read-only через `check_projects`, не вызывает find_config и не изменяет проект;
- проверить отсутствие побочных изменений файлов проекта и покрыть exit 3 → WARN/pause отдельным integration test.

**Граница:** find_config не обнаруживает source sets и не выполняет подготовку workspace.

## W08. Финальная read-only Phase B

**Зависит от:** W07.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_preflight_deps.py, test_preflight_order.py, test_check_projects.py, test_check_layout_read_only.py, test_preflight_skills.py, test_preflight_gen_py.py, test_preflight_format_agent.py, test_run59_preflight_guard.py, test_preflight_phase_handoff.py.

**Предварительное условие процесса:** агент уже получил фактические данные через unica.view {}, выполнил association, подготовил v8project.yaml по этим данным, выполнил Git/policy preparation и повторный unica.view {}.

**Действия и критерии:**
- реализовать final preflight.py --phase B как read-only verification dispatch;
- отдельный процесс Phase B должен проверить run-scoped handoff: `--run-id` → вывод sidecar из `<system-temp>/tz-rezultat-hz/preflight/<run_id>/phase-a.json`; проверить payload_sha256, run identity (run_id/work_root_sha256/host_fingerprint_sha256/deps_sha256/preflight_build_sha256), created_at/expires_at (max 4 ч); при любой невалидности — exit 1 с инструкцией перезапуска через Phase A;
- Phase B переиспользует только stable-rows с совпадающими fingerprints; session-bound rows перевалидируются в новом процессе; session_id_sha256 mismatch invalidates только session-bound results, другие rows не задействованы;
- проверить все Phase B dependencies и подготовленные project artifacts; B5/v8project запускается только как отдельная Phase B manifest row, не внутри Phase A plugin/runtime/helper;
- format-agent runtime source проверяется в Phase A без копирования; work-folder copy создаётся только явным `preflight.py --prepare-format-agent` в Phase B preparation и проверяется read-only в финальной B;
- `check_samples_layout` и `check_layout.check_project` вызываются с `read_only=True` в финальной Phase B; `--phase all` также использует read-only режим;
- отсутствующие папки, root strays и документы, требующие переноса, дают FAIL/action без mkdir/move;
- финальный dispatcher не вызывает find_config, не создаёт v8project.yaml, не меняет Git и не повторяет подготовительные мутации;
- Phase A не разворачивает bundle skills/format-agent в work-folder и не перемещает corrupt gen_py cache; format-agent копируется только отдельной командой `--prepare-format-agent` в Phase B preparation; renderer probe temp artifacts остаются scoped/cleaned;
- до успешного Phase B индексация запрещена.

**Граница:** не вызывать unica.search внутри подготовительной части Phase B.

## W09. Индексация и ожидание native task

**Зависит от:** W08.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_preflight_unica_index.py, test_unica_warmup_verdict.py, test_unica_probe_verdict.py.

**Действия и критерии:**
- только после final Phase B выполнить первый индексирующий вызов unica.search;
- соблюдать фактическую текущую схему native MCP Tasks/task-result;
- при асинхронном ответе сохранить исходный taskId и использовать тот же taskId при polling (одинаковое значение в task-get/task-result);
- не трактовать pending, timeout, пустой или частичный ответ как готовность;
- если native task contract не может быть доказан — INCOMPLETE и blocker, а не импровизированное ожидание;
- **политика backoff — согласована пользователем (вариант C, retryAfterMs-first).** Детали — ниже.

**Контракт backoff (свойства):**
- *ограниченность*: конечное число попыток и конечное суммарное время ожидания; без бесконечного повтора и без фиксированных глобальных интервалов (7s/900s/2×7s запрещены);
- *условия повторения*: ответ `dependencyPending`/`indexing` ИЛИ native task/work entry с `status=working` и `retryAfterMs` — до подтверждения завершения (`stoppedBy: complete`/завершённый task) или до исчерпания лимита; `provider_absent` → передача пользователю;
- *условия прекращения*: (a) task завершен/успех и результат прочитан — конец ожидания; (b) любое падение/ошибки transport/task-get/task-result — ошибка, не повод для повтора, если не заданное условие повторения; (c) исчерпание попыток или общего времени — блокировка с причиной пользователю; (d) отмена/interrupt — немедленное прекращение ожидания (cancellation), без запуска новых циклов;
- *ошибки*: transient-повторы только для событий, явно указанных как ожидаемые; любые неожиданные ошибки — fail-fast в пользу пользователя с причиной; никакого импровизированного ожидания без taskId;
- *отмена*: при отмене пользователя (или прерывания) ожидание прекращается немедленно, результат не считается готовностью, волна НЕ отмечается завершённой.

**Конкретные числа (согласованы с пользователем, вариант C):**
- native task API constraint: native task/task-result operation (например `unica_task_result`) принимает `waitMs` не более 7000 мс (текущая схема native MCP Tasks); нельзя обходить это ограничение передачей большего значения, ждать фиксированные 30 с/5 мин в одном вызове или передавать больше 7000 мс в `waitMs`;
- ожидание дольше одного вызова реализуется последовательным polling по той же сохранённой `taskId` с `waitMs` в пределах допуска контракта; `retryAfterMs` остаётся управляющим сигналом интервала, но фактическая продолжительность задержки подчиняется API;
- основной механизм: `work.status=working` + `retryAfterMs` — следовать `retryAfterMs`, ограниченному диапазоном 1–30 секунд;
- fallback при отсутствии или невалидности `retryAfterMs`: 2, 4, 8, 16, 30 секунд, потолок 30 секунд;
- максимум 20 опросов и 5 минут общего ожидания; при исчерпании — блокировка с причиной пользователю;
- `dependencyPending`/`indexing` — та же ограниченная политика; `provider_absent` → передача пользователю.

**Граница:** не запускать аналитические вопросы или DESCRIPTION GATE. Реализация backoff обязательна (числа зафиксированы выше); при невозможности доказать native task contract — W09 INCOMPLETE, не PASS.

## W10. Полный readiness tail Unica

**Зависит от:** W09.  
**Основной файл:** scripts/preflight.py.  
**Тесты:** test_unica_first_call_order.py, test_unica_no_false_ready.py, test_preflight_unica_pf12.py, test_unica_probe_verdict.py.

**Действия и критерии:**
- выбрать control BSL symbol из фактически прочитанного существующего модуля;
- выполнить control search и подтвердить результат;
- получить все страницы unica.check {}; промежуточные страницы должны иметь nextCursor/next, только последняя — page.stoppedBy: complete; проверить повторные курсоры;
- проверить каждый элемент checks[] (не требовать пустого массива), явный пустой diagnostics[] и согласованность diagnosticCount, если он присутствует;
- выполнить контрольное чтение metadata;
- допуск к Stage 11/анализу выдавать только после полного набора evidence;
- если текущая схема Unica не позволяет доказать полноту или freshness, вернуть INCOMPLETE и зафиксировать blocker; не придумывать digest или поля ответа.

**Граница:** успешный search сам по себе не означает readiness.

**Evidence (2026-12-06, workspace uninitialized):** helper contracts implemented and proven by focused tests (control symbol selection, exact control search params, multi-page completeness, ready AND repositoryReady, verdicts, cursor-loop detection, metadata gate). Live control-symbol selection from an actually-read BSL module is INCOMPLETE — workspace has no source roots (`unica.view {}` → `sourceSets: []`, `effectiveSourceSet: null`; `unica.check {}` → `status: "failed"` + `source_roots_missing` despite `ok: true`). Re-run the live part after a v8project.yaml/source-set exists.

## W06R. Корректирующее закрытие полного набора Unica runtime dependencies

**Статус:** выполнена (W06R [x], 2026-12-06); обязательная retroactive correction к W06, добавленная после live-диагностики: manifest требовал дополнительные артефакты, которых не было в runtime cache. W06–W10 сохраняют фактические отметки; W06R закрывает обнаруженный пробел и блокирует продолжение.

**Зависит от:** W10 (реализация readiness tail уже принята); W06R MUST завершиться до W11 и до возобновления live Phase A/первого workspace-вызова Unica.  
**Основной файл:** `.zcode/skills/tz-rezultat-hz/scripts/preflight.py`.  
**Тесты:** `tests/test_preflight_unica_pf12.py`, `tests/test_preflight_unica.py`, `tests/test_preflight_unica_mcp.py`.

**Действия и критерии:**
- использовать выбранный plugin root и его `runtime-manifest.json`; не выбирать manifest по максимальному имени каталога/версии;
- enumerировать все artifacts с target-записью для фактической host-платформы и все их manifest-declared files; версии и SHA брать только из manifest, не hardcode;
- вычислять ожидаемый путь каждого файла из одного эффективного runtime root; доказать, что Preflight, официальный Unica bootstrap и MCP command используют согласованный cache root;
- полная локальная проверка без сети: каждый требуемый файл существует и SHA-256 совпадает; устаревшие каталоги не удовлетворяют требованию;
- если любой файл отсутствует/повреждён — вызвать поддерживаемый bootstrap Unica prefetch один раз для выбранного plugin root; не вызывать его, если полный cache уже валиден;
- после prefetch перечитать manifest и перепроверить **весь** применимый набор, включая ранее валидные artifacts; exit code 0 без полной closure — FAIL/INCOMPLETE;
- проверить, что handoff Phase A не создаётся и workspace operations не запускаются при неполном наборе;
- не смешивать Unica `runtime-manifest.json`, общий `references/deps.yaml` и `bootstrap/manifest.json` Python/runtime самого skill;
- покрыть multi-artifact fixture (включая основной Unica binary и не менее двух дополнительных artifacts), сценарии partial prefetch, stale version, SHA mismatch, ready cache/no-network и единую runtime-root конфигурацию;
- focused tests выполнить в этой волне; реальный сетевой prefetch не запускать из unit tests.

**Граница:** не закреплять текущие имена/версии (например, `bsl-analyzer` или `v8-runner`) в production logic; их появление и версии определяет manifest. Не изменять исходники/дистрибутив самого внешнего Unica plugin.

## W11. Durable progress, fingerprints и resume

**Зависит от:** W06R.  
**Основные файлы:** scripts/tz_common.py, scripts/check_progress.py, scripts/final_gate.py.  
**Тесты:** test_check_progress.py, test_progress_hooks.py, test_source_inventory_fingerprint.py (ADD), test_final_gate_f10.py.

**Действия и критерии:**
- реализовать versioned fingerprints для setup artifacts и Git state;
- source inventory fingerprint — отдельная проверка, не заменять Git-diff digest:
  - **snapshot (согласовано пользователем): локальный детерминированный filesystem snapshot** — исходные файлы selected source sets из `unica.view {}` (workspaceRoot + source sets: имя/тип/путь/формат/evidence), обход по filesystem, в который входят tracked, untracked и Git-ignored файлы (`.gitignore` НЕ исключает файлы из inventory);
  - **обязательные исключения**: `.git/`, temp, секреты, локальные служебные данные, generated-файлы, зеркала (`конвейер/`) и пакеты — всё, что не входит в selected source sets; inventory хранит только digest, не пути и не содержимое;
  - **доказуемость**: каждый admitted-файл должен быть читаем и стабилен при чтении (без missing/unreadable/changing-during-scan), его identity доказуема; `source_inventory_sha256` строится детерминированно по относительным путям и SHA-256 содержимого обычных файлов; неполное или нестабильное чтение → INCOMPLETE, а не PASS;
  - **symlink escape запрещён**: symlink/reparse-point, который ведёт за пределы `workspaceRoot` (или в `.git/`, temp, секреты и прочее исключённое пространство), НЕ может быть принят как admitted-файл; такие ссылки нельзя читать, по ним нельзя следовать и их нельзя включать в inventory — нахождение такого файла → INCOMPLETE, а не PASS;
  - **fingerprint/resume данные**: `source_inventory_sha256` (состав + содержимое, по относительным путям и SHA-256), versioned fingerprints setup artifacts и Git root/HEAD/index/tracked-worktree state; Git diff digest (`git diff --raw -z --no-abbrev HEAD`) покрывает tracked files только и MUST NOT stand in для source inventory; прогресс хранит только digests + workspace-relative artifact refs (никогда содержимое файлов, credentials, raw paths, полный список путей);
  - baseline прогресса продвигается только после успешного завершения owning stage; legacy missing baselines форсируют revalidation; изменения/list invalidation → INCOMPLETE, если доказать нельзя;
- учитывать требуемые tracked/untracked/ignored source changes; Git diff не является заменой source inventory;
- не сохранять содержимое файлов, credentials, raw machine paths или полный source file list в progress.json;
- сохранять только workspace-relative artifact refs; отклонять absolute path, traversal и symlink/reparse escape;
- live MCP connection, RAM index, control search и прочая session readiness не сохраняются как durable PASS;
- resume сначала проверяет persistent state, затем повторяет все volatile/session-bound checks.


**Граница:** не сохранять содержимое файлов, credentials, raw machine paths или полный source file list в progress.json.

## W12. Post-readiness gates и протокол сообщений

**Зависит от:** W11.  
**Основные файлы:** scripts/check_description.py, scripts/check_questions.py, scripts/user_messages.py.  
**Тесты:** test_description_gate.py, test_check_questions.py, test_user_message_protocol.py, test_methodology_contract.py.

**Действия и критерии:**
- DESCRIPTION GATE, scan/research и question workflow допускаются только после Stage 10;
- check_description exit 42 означает исключительно отсутствие/невалидность описания и не является restart;
- check_questions остаётся post-readiness gate и не запускается до полного readiness/research/content pack;
- сообщения различают Phase A failure, Phase B deferred/failure, project-selection warning, Unica readiness incomplete и description failure;
- статусы не маскируют FAIL/INCOMPLETE как PASS/SKIP.

**Граница:** не переносить сюда Step 3 samples pack и extraction logic.

## W13. Step 3 samples pack и сохранение ответов

**Зависит от:** W12.  
**Основные файлы:** scripts/find_samples.py, scripts/init_project.py.  
**Тесты:** test_find_samples_type.py, test_samples_layout.py, test_init_project_new_tz.py, test_init_project_layout.py, test_samples_pack_handoff.py (ADD).

**Действия и критерии:**
- candidate discovery отделить от подтверждения sample set пользователем;
- один samples pack выполнить в конце production Step 3, после подтверждения проекта/sample set и до Step 4;
- сохранить confirmed samples, target document code, PII mode и template scope;
- target code брать только из canonical project manifest или прямого ответа пользователя;
- sample filename codes разрешены только для поиска reference samples/existing library TZs;
- для business-ТЗ спросить sanitize/keep; для technical-ТЗ сохранить sanitize без вопроса;
- Step 5 повторно не задаёт уже закрытые вопросы и не запускает pack.

**Граница:** extraction не запускать в этой волне.

## W14. Extraction/build handoff

**Зависит от:** W13.  
**Основные файлы:** scripts/tz_tool.py, scripts/extract_spec.py, scripts/build_from_spec.py.  
**Тесты:** test_run59_cli_flags.py, test_process_contract.py, test_build_keep_bold.py, test_keep_code_token.py.

**Действия и критерии:**
- передать подтверждённый sample set, document code, PII mode и template scope из Step 3 в extraction;
- блокировать extract при отсутствии обязательных данных;
- сохранить детерминированные sanitize/keep behavior и downstream overrides;
- code token/title получают только явно сохранённый target code;
- Step 5 читает ранее сохранённое состояние и не повторяет Step 3 pack;
- проверить, что lint/render/verify/build gates остаются на своих production stages.

**Граница:** не менять алгоритмы парсинга, форматирования и построения документа, если они не нарушены новым handoff.

## W15. Основные инструкции агента

**Зависит от:** W14.  
**Файлы:**
- .zcode/skills/tz-rezultat-hz/SKILL.md
- .zcode/skills/tz-rezultat-hz/references/process.md
- .zcode/skills/tz-rezultat-hz/references/step-protocol.ru.md
- .zcode/skills/tz-rezultat-hz/references/unica-setup.ru.md

**Тесты:** test_process_contract.py, test_preflight_order.py, test_documentation_parity.py (ADD).

**Действия и критерии:**
- описать фактический порядок Phase A → view → project preparation → final Phase B → index → readiness tail;
- явно описать, что агент сам готовит v8project/Git между view и final Phase B, используя только фактические evidence;
- закрепить stop conditions, resume, session-bound checks, exits и messages;
- отделить 11 Unica initialization stages от production Steps 1–8;
- Step 3 samples pack, PII/code ownership и отсутствие повторного Step 5 pack должны совпадать с реализованным контрактом.

**Граница:** не переписывать документацию, не относящуюся к изменённому process.

## W16. Question packs и связанные reference-документы

**Зависит от:** W15.  
**Файлы:**
- .zcode/skills/tz-rezultat-hz/references/question-packs.ru.md
- .zcode/skills/tz-rezultat-hz/references/zcode-harness.ru.md
- docs/process-ru.md

**Тесты:** test_question_packs_contract.py, test_run59_p7_docs.py, test_methodology_contract.py.

**Действия и критерии:**
- удалить из Step 2 §2 только PII-mode prompt и unresolved target-code prompt;
- перенести их в Step 3 samples pack;
- сохранить весь остальной текст вопросов и варианты ответов без изменений;
- сохранить AskUserQuestion schema/round/batching constraints;
- привести пользовательский процесс к той же последовательности без внутренних технических подробностей.

**Граница:** никакой новой формулировки или перестановки остальных вопросов без отдельного нормативного основания.

## W17. Остальная пользовательская и техническая документация

**Зависит от:** W16.  
**Файлы:**
- .zcode/skills/tz-rezultat-hz/scripts/README.md
- docs/code-review/preflight-fix-spec.md
- README.md
- README.ru.md
- llms.txt

**Тесты:** test_documentation_parity.py; test_no_pii.py.

**Действия и критерии:**
- синхронизировать CLI, exits и сообщения с готовым runtime;
- удалить прежние search-first, exit-42 restart, automatic v8project и Step 5 samples-pack инструкции;
- README менять только при наличии затронутого operational claim;
- llms.txt описывает тот же актуальный процесс;
- исторические отчёты и архивные OpenSpec changes не переписывать.

**Граница:** не добавлять новые product features и не менять release policy.

## W18. Generated mirror и установленная копия

**Зависит от:** W17.  
**Основные источники:** canonical .zcode/skills/tz-rezultat-hz/.  
**Назначения:** tracked конвейер/ mirror и локальная ~/.agents/skills/tz-rezultat-hz/ installation.  
**Тесты:** test_sync_check.py, test_sync_single_install.py.

**Действия и критерии:**
- запустить установленный sync workflow после завершения всех canonical edits;
- не редактировать generated mirror вручную;
- обновить один установленный skill copy, не создавая дубликаты;
- sync_check должен показать нулевой drift: нет пропусков, лишних или отличающихся файлов;
- проверить правила release allowlist: OpenSpec matrix и developer-only execution plan не попадают в package.

**Граница:** не менять canonical source в процессе синхронизации; при необходимости вернуться к соответствующей canonical wave.

## W19. Финальная интеграционная проверка и закрытие

**Зависит от:** W18.  
**Scope:** только общая проверка и исправления в соответствующей волне, без широкого рефакторинга.

**Обязательные действия (каждая проверка — PASS/FAIL/SKIPPED-with-reason):**
- выполнить `openspec validate --strict <item-name>` для текущего change и всех затронутых active changes (impact-matrix раздел 3); записать фактические exit codes и issue counts; сравнить с W00 baseline — файлом `openspec/changes/unica-initial-setup-process/validation-baseline.json` (создан W00): любой ERROR-level issue — blocker; новый WARNING, не зафиксированный W00 — blocker; WARNING-level issue, совпадающий с W00 baseline — известное явное отклонение, зафиксированное как baseline, а не как чистая валидация; валидация strict mode всегда возвращает exit 1 при warnings, поэтому exit code не является оценкой (политика — design.md, «Политика валидации OpenSpec»);
- запустить `portable/python/python.exe tests/run_all.py` (или эквивалент по tests/run_all.py) и записать точный результат;
- запустить `scripts/sync_check.py` — обязателен PASS (нулевой drift: нет пропусков, лишних или отличающихся файлов);
- запустить `scripts/build_release.py` и проверить содержимое package: canonical scripts/references included, OpenSpec matrix/dev-only files excluded, ZIP правильно собран; записать результат;
- повторно запустить целевые VERIFY-тесты матрицы (map/kitchen/layout/lint_draft/diff_description/run_all_verdict/verify_template/build_from_spec/no_pii); их PASS не должен опираться только на W19;
- проверить, что W06R отмечена [x], все её multi-artifact runtime tests прошли, а runtime dependency closure по manifest доказана; незакрытая W06R блокирует завершение change и live Unica readiness;
- выполнить stale-contract search по текущим, неархивным файлам (search-first, exit-42 restart, fixed waits, v8project auto-generation, Step5 pack, code-from-filename);
- выполнить privacy/no-PII scan;
- проверить полный diff, impact-matrix coverage, все новые/изменённые файлы и отсутствие неучтённых dependencies;
- явно перечислить blockers текущего состояния: non-ZCode НЕ поддерживается в рамках текущего change (не блокирует W19); source-inventory чтение неполное/нестабильное — W11 остаётся INCOMPLETE, а не PASS (не архитектурный блокер, но и не PASS); любые другие unresolved-вопроса — отдельные blockers.

**Завершение:** все обязательные проверки PASS (или явно задокументированные SKIPPED-with-reason); неподдерживаемые внешние проверки явно перечислены как blockers, а change не объявляется завершённым при blocker, который влияет на readiness или корректность процесса.

## Правило закрытия волны

Волна считается завершённой только одновременно при выполнении четырёх условий:

1. Сделан только разрешённый scope.
2. Все перечисленные целевые тесты выполнены и прошли.
3. Acceptance criteria текущей карточки проверены; нет незакрытого blocker.
4. Ровно эта волна отмечена [x] в tasks.md и создан отдельный commit; отчёт содержит его SHA.

Если любой пункт не выполнен, статус остаётся INCOMPLETE, следующая волна заблокирована.
