# Матрица влияния: unica-initial-setup-process

## Назначение и правило полноты

Это обязательный реестр файлов, затронутых новым алгоритмом первоначальной подготовки Unica и двухфазным Preflight. У каждой строки есть целевое содержание и критерий проверки либо обоснование, почему файл остаётся без изменений. Матрица учитывает не только упоминания Unica, но и вызываемые скрипты, конфигурацию, состояние процесса, вопросы, тесты, зеркала, упаковку и нормативные OpenSpec-контракты.

Статусы:
- **UPDATE** — действующий файл должен быть приведён к указанному контракту.
- **ADD** — файла пока нет; он должен быть создан в рамках реализации.
- **GENERATED** — файл генерируется из канонического источника, вручную не редактируется.
- **VERIFY** — проверить связь и тестами доказать сохранение контракта; менять только при конкретном расхождении.
- **RETAIN** — просмотрен; не описывает затрагиваемое поведение и остаётся без изменения.

Матрица задаёт будущий результат, но не утверждает, что реализация уже изменена. Если при дальнейшей проверке найден новый связанный файл, он добавляется в матрицу с точным целевым поведением и проверкой; затем заново проверяется вся матрица.

## 1. Единый алгоритм, обязательный для всех строк UPDATE

### 1.1 Первоначальная подготовка

1. Ручное обновление Unica через Plugin Manager — только при наличии стабильного обновления. После фактического обновления: новая сессия ZCode и однократная проверка словаря операций через unica.run {}; следующий рабочий вызов — unica.view {}.
2. Phase A: все применимые host-level проверки. Unica проверяется на уровне выбранного пакета, полной runtime dependency closure по runtime-manifest, handshake и транспорта активной сессии. При missing/mismatch выполняется штатный bootstrap prefetch с повторной проверкой всего набора; workspace-вызовы на этой фазе запрещены.
3. Первый живой workspace-вызов — unica.view {}. Он подтверждает workspace root и фактические source sets: имя, тип, путь, формат и доступные evidence.
4. Внутри Phase B: однократная ассоциация/выбор проекта через find_config.py; создание/обновление v8project.yaml только агентом по фактическим данным unica.view; подготовка Git и разрешённых policy-файлов; повторный unica.view {} для сверки workspace/source sets с ожидаемым состоянием.
5. После подготовки — финальный read-only preflight.py --phase B. Он проверяет подготовленные артефакты и все Phase B зависимости, но не повторяет мутационные действия.
6. Только после успешного Phase B — первый индексирующий вызов unica.search; ожидание по актуальной схеме native MCP Tasks или task-result operation с сохранением исходного taskId (waitMs не более 7000 мс; последовательный polling по той же taskId, не рост waitMs); конечный локальный backoff (вариант C: retryAfterMs 1–30 с, fallback 2/4/8/16/30 с, ≤20 опросов и ≤5 мин) для dependencyPending/indexing; затем контрольный поиск по заведомо существующему BSL-символу, полученному из фактически прочитанного модуля.
7. Затем — полный unica.check {} со всеми страницами до page.stoppedBy: complete; проверяются все checks/diagnostics, отдельно ready и repositoryReady; после — контрольное чтение метаданных через Unica.
8. Только после успешных стадий 2–10 разрешены описание доработки, DESCRIPTION GATE, полный скан, исследование и вопросы по содержанию. До этого допустимы только необходимые операционные вопросы о корне workspace и путях исходников.

### 1.2 Внутренний порядок аналитического процесса после готовности Unica

После стадии 10 порядок должен быть однозначным и одинаковым во всех инструкциях:
1. Запросить и сохранить исходное описание доработки (§1).
2. Выполнить check_description.py; продолжить только при exit 0. Exit 42 означает только отсутствие/непригодность описания и предписание запросить/исправить его. Это не сигнал перезапуска Harness.
3. После exit 0 выполнить полный скан и глубокое исследование конфигурации через готовую Unica.
4. Провести Self-Grill после исследования; первый вопрос отправляется сразу после согласия пользователя.
5. Провести content megapack.
6. Выполнить точечное дополнительное исследование новых зависимостей и проверку согласованности ответов; уточняющие вопросы допустимы только для конкретных противоречий.
7. Выполнить check_questions.py до §6.
8. Сформировать скорректированное описание и запросить подтверждение §6. До подтверждения написание ТЗ запрещено.

При новой сессии: check_progress.py первым; затем Phase A/session-bound checks, unica.view {} и контрольный поиск. Персистентный прогресс не является сертификатом живой MCP-сессии или RAM-индекса.

### 1.3 Samples pack

Samples pack выполняется один раз в конце production Step 3 после подтверждения набора образцов и проекта, до Step 4 (extract_spec). Он фиксирует sample set, target doc_code, PII mode и template scope. Вопросы PII и unresolved target code переносятся из Step2 §2 сюда; остальные вопросы §2 сохраняются verbatim. Для business-ТЗ спрашивается sanitize/keep; для technical-ТЗ вопрос пропускается, а default `sanitize` явно сохраняется. Код из sample filename может определять только reference sample/existing reference TZ и никогда не становится target doc_code. Значение target code берётся из manifest или прямого ответа пользователя; `init_project.py` получает явный code/PII/scope state и сохраняет его в проекте. Step3a классифицирует уже известный target code относительно `projects/<name>/тз/<КОД>`; отсутствующий код запрашивается один раз в Step3 pack. Step5 только использует сохранённые значения и не повторяет пакет.

### 1.4 Коды и статусы

- Preflight: exit 0 — обе фазы пройдены; exit 1 — блокирующая ошибка или неверный порядок; exit 2 — Phase A пройдена, Phase B ещё отложена.
- find_config.py: 0 — ассоциация найдена/зарегистрирована; 1 — отсутствует обязательный PyYAML; 2 — некорректный/недоступный вход; 3 — нет однозначной ассоциации, WARN и ожидание выбора проекта; 4 — внутренняя ошибка. Скрипт не создаёт/не исправляет v8project.yaml.
- Exit 42 удаляется из Preflight и find_config.py. Exit 42 у check_description.py сохраняется только для отдельного сценария запроса/повторного ввода описания.
- DEFERRED не является PASS, SKIP или готовностью. Required applicable FAIL/INCOMPLETE блокирует; optional failure остаётся WARN; несовпадающая платформа — NOT_APPLICABLE; обязательная отключённая запись — FAIL.
- Экспорт/локальный скан не заменяют первоначальное обнаружение, индексацию, контрольный поиск или начальный unica.check. Research-by-export допустим только в последующей обычной фазе после успешной первоначальной подготовки и с явной пометкой происхождения данных.
- Неполное или нестабильное чтение filesystem snapshot (source sets из unica.view {}) — INCOMPLETE, не выдуманный PASS. Git diff digest не заменяет source inventory.

## 2. Текущая OpenSpec change и базовые спецификации

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| openspec/changes/unica-initial-setup-process/proposal.md | UPDATE | Содержит 11 стадий, Phase A/B, обязательную manifest-driven runtime dependency closure Unica (все target-applicable artifacts/files, штатный prefetch и полная SHA-256 revalidation), список связанных active changes и ссылку на эту матрицу как источник полноты файлового воздействия. | What Changes, Related changes и Impact перечисляют все строки матрицы. |
| openspec/changes/unica-initial-setup-process/design.md | UPDATE | Фиксирует матрицу как итеративный реестр и Decision 12: полный Unica runtime dependency closure строго по выбранному runtime-manifest; Unica bootstrap/runtime cache отделены от skill deps.yaml и Python bootstrap manifest. | Decisions и Migration Plan не противоречат протоколу разделов 8–9 и Stage 2 runtime closure. |
| openspec/changes/unica-initial-setup-process/tasks.md | UPDATE | Содержит W06R — обязательную retroactive correction полного Unica runtime dependency closure перед W11 и live Unica run; финальный критерий явно требует её acceptance. | W06R не может быть пропущена; W11 и live Phase A/workspace calls заблокированы до её [x]. |
| openspec/changes/unica-initial-setup-process/impact-matrix.md | ADD | Нормативная построчная карта файлов, целевого поведения и проверки. | Самопроверка разделами 8–9; пути сверены с Git tree. |
| openspec/changes/unica-initial-setup-process/execution-waves.md | ADD | Обязательный dependency-ordered план W00–W19 плюс retroactive corrective wave W06R между W10 и W11; W06R закрывает полный manifest-driven Unica runtime dependency closure. | Проверить W06R scope/tests/prerequisites, блокировку W11/live run и соответствие всех UPDATE/ADD строк матрицы волнам. |
| openspec/changes/unica-initial-setup-process/phase-registry-mapping.md | UPDATE (W02/W07) | B1 описывает переходный legacy exit 42 от find_config: W02 переводит его в Preflight [FAIL]/exit 1 и не пробрасывает наружу; W07 удаляет legacy code 42 из association-only find_config. | Mapping, execution-waves и текущая реализация совпадают на каждом этапе миграции. |
| openspec/changes/unica-initial-setup-process/validation-baseline.json | ADD | Baseline валидации OpenSpec: версия формата, дата, branch/HEAD, openspecVersion, по каждому проверенному change — command, exit_code, warnings, errors и issues[] (severity, file, requirement, message), + issues_summary. | Создаётся и коммитится в W00 (владелец W00, потребитель W19); W19 сравнивает с ним — WARNING с идентичным (change, file, requirement, message) = известное отклонение; новая WARNING и любой ERROR = blocker. |
| openspec/changes/unica-initial-setup-process/specs/unica-initial-setup/spec.md | UPDATE | Stage 2 требует полную runtime dependency closure по выбранному `runtime-manifest.json`: все target-applicable artifacts/files, точные пути/SHA-256, штатный Unica prefetch при missing/mismatch и полная повторная проверка до Phase A PASS; сохраняет порядок Stage 11. | Scenarios покрывают main executable без дополнительных artifacts, exit-zero false success, stale version; согласовать с W06R и preflight-integration. |
| openspec/changes/unica-initial-setup-process/specs/preflight-integration/spec.md | UPDATE | Содержит полный A/B inventory, same-run handoff, read-only Phase B dispatch и Unica Phase A dependency closure по runtime-manifest, штатный prefetch и полную revalidation; external runtime cache разрешён, workspace mutation запрещена. | Unica Phase A PASS невозможен при missing/mismatch artifact; согласовать с Stage 2 и W06R. |
| openspec/specs/preflight-diagnostics/spec.md | UPDATE | Базовый контракт согласован с общей фазовой моделью: общий write guard, Phase A без workspace/index readiness, сохранённая глубина проверок и диагностика. | Сверить check_write, Unica handshake, renderer/COM, proxy и result registry с preflight-integration. |
| openspec/specs/runtime-dependencies/spec.md | VERIFY | Пины и обязательные импорты сохраняются; их валидация относится к Phase A, не ослабляется. | Сверить dependency rows, Phase A и Bootstrap validation. |
| openspec/specs/extract-spec/spec.md | VERIFY | Правила извлечения, происхождения и детерминизма сохраняются; extract не запускается до Step 3 samples pack и фиксации PII mode. | Без подтверждённого набора/PII mode extract блокируется; старые extract requirements проходят. |
| openspec/specs/runtime-bootstrap/spec.md | VERIFY | Bootstrap остаётся транзакционной установкой Python/runtime и не подменяет Unica Phase A/B или workspace/index readiness. | Bootstrap exits не смешиваются с Preflight/find_config exits. |

## 3. Активные OpenSpec changes, подлежащие согласованию

Нормативные документы со статусом UPDATE должны быть приведены к целевому алгоритму. Proposal/design/tasks каждого связанного change просматриваются на устаревшие операционные утверждения; историческая мотивация и независимый scope сохраняются. Архивные changes не редактируются.

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| openspec/changes/unica-first-call-order/specs/unica-first-call-order/spec.md | UPDATE | Первый workspace-вызов после Phase A — unica.view {}; после association/v8project/Git/post-view/final B первый индексирующий вызов — unica.search. | Нет требования начинать с search или искать до Phase B. |
| openspec/changes/unica-live-session-warmup/specs/unica-live-session/spec.md | UPDATE | Connection/workspace/index/repository — разные состояния; ожидание по актуальной схеме, тот же taskId; нет фиксированных 7s/900s/2×7s; readiness tail включает все check pages и metadata read. | Поиск старых числовых лимитов и проверка sync/async/empty сценариев. |
| openspec/changes/unica-live-session-warmup/specs/preflight-diagnostics/spec.md | UPDATE | Версия/launcher проверяются по выбранному runtime manifest; Phase A проверяет транспорт и сессию, но не workspace/index. Нет ложного PASS без evidence активной сессии. | Handshake или отсутствующий session ID не подменяет session evidence. |
| openspec/changes/preflight-restart-check/specs/unica-plugin-link/spec.md | UPDATE | После изменения конфигурации — повторный unica.view {} и сравнение workspace/source sets; reconnect только при mismatch/разрыве; нет безусловного restart и exit 42 у find_config. | Сценарии подтверждённого изменения и реального отказа. |
| openspec/changes/preflight-algorithm-fixes/specs/preflight-algorithm/spec.md | UPDATE | Фазовая модель, статусы, same-run handoff и find_config exit 0/1/2/3/4 совпадают с этой change; exit 42 не используется для Preflight/find_config. | Контрактный тест каждого exit code и статуса. |
| openspec/changes/fix-pipeline-live-run-defects/specs/preflight-unica/spec.md | UPDATE | Unica-specific checks задают только свой срез общей фазы; Phase A → view → Phase B prep → final B → search/check/metadata. Initial export fallback запрещён. | Полное совпадение с двумя capability specs этой change. |
| openspec/changes/deps-template/specs/deps-template/spec.md | UPDATE | Каждая запись имеет stable id/name/phase/required/enabled/platforms; A/B определяется входными данными проверки; deps.yaml — generated. | Схема, уникальность id, phase assignment и parity generator. |
| openspec/changes/deps-walk/specs/deps-walk/spec.md | UPDATE | Dispatcher выполняет проверки полной глубины в своей фазе; B в A — DEFERRED; final B read-only; независимые приложения, библиотеки, навыки и renderer сохранены. | Весь прежний check inventory сопоставлен со строками manifest. |
| openspec/changes/process-flow/specs/process-flow/spec.md | UPDATE | §1/content questions/DESCRIPTION GATE только после Unica readiness; samples pack перенесён с Step 5 на конец Step 3 до Step 4 extract; Step 5 использует сохранённые значения. | Step titles/order в process.md и русском зеркале; contract tests. |
| openspec/changes/progress-check-project-lifecycle/specs/process-flow/spec.md | UPDATE | Resume: check_progress первым, затем Phase A/session checks, view и control search. Fingerprint включает индексируемые tracked/untracked/ignored source files; live readiness не сохраняется. | New session, untracked BSL edit, stale handoff, unavailable snapshot evidence. |
| openspec/changes/description-gate-script/specs/description-gate/spec.md | UPDATE | check_description.py запускается после Stage 10 и сохранения описания, но до полного скана. Exit 42 означает только запрос/исправление описания, не restart. Скрипт создаётся в canonical scripts/. | Absent/placeholder/valid description tests; отсутствие restart side effect. |
| openspec/changes/integrate-analyst-methodology/specs/research-phase/spec.md | UPDATE | Deep Research after Stage10/full scan; Self-Grill after research; export fallback only after completed initial setup. Amend Requirement «Сохранность существующих правил»: Step2 verbatim megapack is preserved EXCEPT PII (§2 п.2) and unresolved new-TZ code (§2 п.4), which move once to Step3 samples pack; all other §1–§5 wording/options and question order remain. No duplicate questions. | Stage10 → description → scan → research → Grill; only two explicit prompt relocations; unchanged remainder is checked verbatim. |
| openspec/changes/self-grill-immediate-question/specs/analyst-dialog/spec.md | UPDATE | Немедленный первый вопрос сохраняется, но согласие на Grill запрашивается только после Stage 10 и Deep Research; вопрос отправляется сразу после «Да». | Пул готов только после research; нет паузы после согласия. |
| openspec/changes/answer-consistency-check/specs/analyst-dialog/spec.md | UPDATE | Проверка ответов выполняется после research/content megapack, до §6 и только после полной Unica readiness. Сверка — с фактическими данными. | Запрет вопросов/анализа до Stage 10 и тесты противоречий. |
| openspec/changes/question-packs-batching/specs/question-packs/spec.md | UPDATE | Content pack before §6; one samples pack at end Step3 before extract; map pack at Step6; content questions only after Stage10. Replace blanket «verbatim pack text itself is NOT edited» with a narrow exception: only PII and unresolved new-TZ code questions move from §2 to Step3; all other source wording/options remain verbatim. | Tests prove fixed points, two prompt moves only, PII business-only, no code/PII duplicate, no Step5 repeat. |
| openspec/changes/question-necessity-gate/specs/question-lint/spec.md | UPDATE | Журнал вопросов проверяется после разрешённой аналитической фазы и до §6; утверждения об отсутствии в конфигурации требуют доказуемой глубины исследования. | Сценарии без readiness и с подтверждённым/неподтверждённым источником. |
| openspec/changes/fix-publication-defects/specs/preflight-gate/spec.md | UPDATE | WARN о прямой сети относится только к необязательной network probe; не скрывает FAIL/INCOMPLETE обязательного plugin/runtime/handshake/session transport. | Недоступный прямой HTTPS + рабочий транспорт = WARN; обязательный транспорт fail = blocker. |
| openspec/changes/run-59-fixes/specs/pipeline-scripts/spec.md | UPDATE | cf/cfe path guard относится к Phase B после workspace/project selection; не выполняется до view и не заменяет source-set evidence/v8project validation. Требования --pii и check_description --text сохраняются. | Фаза path guard и проброс PII до extract/build. |
| openspec/changes/fix-run-59-defects/specs/pipeline-gates/spec.md | VERIFY | Extract/lint/map rules сохраняются и запускаются только на своих производственных шагах; не задают startup sequence. | Все G-rules проходят после process gate changes. |
| openspec/changes/run-59-fixes/specs/skill-rules/spec.md | VERIFY | Структура ТЗ и нумерация версии остаются независимы от 11 setup stages; Step 5 — production step, который использует saved samples pack. | Нет путаницы Stage 5 setup и Step 5 template build. |
| openspec/changes/public-repo-scope/specs/public-distribution/spec.md | VERIFY | Matrix остаётся tracked OpenSpec source и не попадает в user-facing release package; общая публикационная политика не меняется. | Tracking scope, privacy gate и release allowlist. |
| openspec/changes/synthetic-samples/specs/sample-handling/spec.md | VERIFY | Synthetic fixtures, golden sample slot и запрет реальных клиентских образцов сохраняются; Step 3 handoff не переносит user samples в public repo. | PII handling, sample slots and no-PII checks. |

Proposal/design/tasks перечисленных соседних changes просматриваются на устаревшие операционные описания. Менять их только при конкретном конфликте; историческая мотивация и независимые требования сохраняются. Capability specs build-spec, extract-spec и lint-gates внутри fix-pipeline-live-run-defects относятся к обработке документов: оставить неизменными, если не содержат зависимостей от startup order, question timing или Unica readiness.


### 3.1 Дополнительно найденные proposal/design/tasks и смежные capability specs

Эти файлы обнаружены при проверке содержимого соседних OpenSpec changes. Выполненные task entries сохраняются как исторический журнал; корректируются нормативные proposal/spec/design и незавершённые tasks либо добавляются явные reconciliation tasks.

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| openspec/changes/unica-first-call-order/proposal.md | UPDATE | Step 2/ DESCRIPTION GATE/вопросы не допускаются до полного readiness tail. Зафиксировать Phase A → first view → Phase B prep → second view → final B → search → control search → all-page check → metadata read → Stage 11. | Не ставить search после check_description; Step 1 exit совпадает со Stage 10. |
| openspec/changes/unica-first-call-order/tasks.md | UPDATE | Step 1 exit не считается достигнутым после одного search; требуется контрольный поиск, все страницы check и контрольное чтение метаданных. | Acceptance criteria Step1 exit совпадают с Stage 10. |
| openspec/changes/unica-live-session-warmup/proposal.md | UPDATE | Удалить фиксированные 7000 ms/900 s и смешение лимитов; ожидание только по текущей host/task schema с тем же taskId. Добавить final Phase B и full readiness tail. | Нет wait SLA, приписанного Unica; bounded local backoff указан отдельно. |
| openspec/changes/unica-live-session-warmup/tasks.md | UPDATE | Убрать ссылки на 7000 ms/900 s и старый порядок; тесты сохраняют taskId, используют current schema, ждут полный check и metadata read. | Ни одна активная задача не фиксирует старый polling contract. |
| openspec/changes/process-flow/proposal.md | UPDATE | Samples pack перемещён со Step 5 на конец Step 3 после классификации кандидатов и до Step 4 extract; content questions/description gate — после Stage 10. | Совпадение proposal с process-flow spec и question packs. |
| openspec/changes/process-flow/tasks.md | UPDATE | Step 3 pack перед Step 4; Step 4 использует сохранённые sample/code/PII/scope; Step 5 не задаёт пакет повторно. | Contract tests enforce Step3-before-Step4 and no Step5 repeat. |
| openspec/changes/question-packs-batching/proposal.md | UPDATE | Samples pack Step3 before extraction, not Step5; content/consistency questions after Stage10. Narrowly amend verbatim-source rule to allow only PII and unresolved code prompt relocation from §2; preserve all other wording and options verbatim. | Proposal, design, spec, source question pack and tests agree on the two exact moves. |
| openspec/changes/question-packs-batching/tasks.md | UPDATE | Перенести samples pack из Step 5 в Step 3; Step 5 использует сохранённые значения без повторных вопросов. | Contract tests enforce placement and no duplication. |
| openspec/changes/progress-check-project-lifecycle/proposal.md | UPDATE | Resume включает повторную проверку session-bound Phase A, current workspace view, control search и полный readiness до анализа; live index не сохраняется. | Совпадает с Phase A/B и progress spec. |
| openspec/changes/progress-check-project-lifecycle/tasks.md | UPDATE | Полный readiness tail и source-inventory invalidation, не только view/control search. | Tests cover new session, stale handoff and untracked source edit. |
| openspec/changes/description-gate-script/proposal.md | UPDATE | Скрипт запускается только после Stage 10 и сохранения описания; exit 42 — только исправление описания, не restart. | Placement matches Stage 11. |
| openspec/changes/description-gate-script/tasks.md | VERIFY | Завершённые test-first пункты о том, что скрипта ещё не было, остаются историческим журналом; не переписывать выполненный факт. | Нет активной задачи, требующей ранний gate/restart. |
| openspec/changes/integrate-analyst-methodology/proposal.md | UPDATE | Deep Research начинается после Stage10, description gate и полного скана; Self-Grill после research; export fallback только в последующем обычном Deep Research. Узкое исключение к verbatim pack rule: только PII и new-TZ code prompts перемещаются из §2 в Step3 samples pack; остальные вопросы §1–§5 и wording/options остаются неизменны. | Proposal/spec/design/tasks согласованы с новым samples pack без дублирования structural questions. |
| openspec/changes/integrate-analyst-methodology/tasks.md | VERIFY | Выполненные пункты остаются историей; live validation не считает один sample unica_search доказательством полной readiness. | Любая живая проверка учитывает полный readiness tail. |
| openspec/changes/answer-consistency-check/proposal.md | UPDATE | Consistency check после research/content megapack и до §6, но только после Stage 10. | Proposal order matches Stage 11 and question-packs. |
| openspec/changes/answer-consistency-check/tasks.md | VERIFY | Исторический checklist; менять только при обнаружении действующей инструкции, допускающей вопросы до readiness. | Нет pre-readiness execution instruction. |
| openspec/changes/self-grill-immediate-question/proposal.md | UPDATE | Grill pool подготавливается исследованием после Stage 10; первый вызов после согласия остаётся немедленным. | Stage10 → research → consent → same-response first question. |
| openspec/changes/self-grill-immediate-question/tasks.md | VERIFY | Сохранить immediate-first-question, но не допустить переноса Self-Grill до readiness/research. | Нет конфликтующего task order. |
| openspec/changes/question-necessity-gate/proposal.md | UPDATE | check_questions выполняется после Stage10/research/content pack и до §6; не создаёт вопросов до readiness. | Соответствует question-lint spec. |
| openspec/changes/question-necessity-gate/tasks.md | UPDATE | Уточнить readiness-first размещение check_questions; сам гейт остаётся до §6. | Contract tests reject pre-Stage10 execution. |
| openspec/changes/run-59-fixes/proposal.md | UPDATE | Preflight cf/cfe path guard явно относится к Phase B после view/project context; вопрос о коде ТЗ принадлежит Step 3 samples pack, не Step 2. | Proposal and pipeline-scripts spec agree. |
| openspec/changes/run-59-fixes/tasks.md | UPDATE | Добавить reconciliation для Phase B path guard и единственного места вопроса о коде; completed entries сохранить как историю. | Ни один активный пункт не помещает guard в Phase A или задаёт code twice. |
| openspec/changes/fix-run-59-defects/specs/skill-process/spec.md | UPDATE | Перенести вопрос о коде нового ТЗ из Step 2 §2 megapack в Step 3 samples pack. Код берётся из manifest/ответа пользователя; не выводится из sample filename и спрашивается один раз. Сохранить Self-Grill round rules и post-readiness-only export fallback. | Нет дублирования code question в Step2 и Step3; extract блокируется при отсутствующем обязательном коде. |
| openspec/changes/fix-run-59-defects/proposal.md | UPDATE | Уточнить P7: вопрос о коде не добавляется в Step2 §2, а принадлежит Step3 samples pack. | Proposal не назначает владельцем вопроса Step2. |
| openspec/changes/fix-run-59-defects/tasks.md | UPDATE | Сохранить completed implementation log; добавить reconciliation task для переноса code question в Step3 без дубля. | Текущие acceptance conditions совпадают с матрицей. |
| openspec/changes/preflight-algorithm-fixes/proposal.md | UPDATE | Включить Phase A exit 2 (Phase B deferred), final read-only Phase B и find_config exits 0/1/2/3/4. | Не подразумевается, что Phase A = overall ready или что существуют только exits 0/1. |
| openspec/changes/preflight-algorithm-fixes/tasks.md | UPDATE | PF-03-2 согласовать с exits 0/1/2; проверить PF-06/PF-07 against Phase B v8project и association-only find_config. | Unit tests cover exit matrix and prep-vs-dispatch separation. |
| openspec/changes/fix-pipeline-live-run-defects/proposal.md | VERIFY | Уже описывает Phase A, first view, Phase B и запрет initial export fallback; оставить, если полный check/metadata tail согласован. | Сверить каждое нормативное утверждение с новым алгоритмом. |
| openspec/changes/fix-pipeline-live-run-defects/tasks.md | UPDATE | Preflight tasks должны требовать final Phase B до search и полный readiness tail, а не останавливаться на Phase A/view/v8project/Git. | Task acceptance reaches Stage 10. |
| openspec/changes/deps-template/proposal.md | VERIFY | Уже задаёт A/B и DEFERRED semantics; сохранить, если не допускает B dispatch до окончания подготовки workspace. | Сверить с preflight-integration. |
| openspec/changes/deps-template/tasks.md | UPDATE | Незакрытые задачи включают same-run Phase A reuse, read-only final B после prep и exit 2 при deferred B. | Handoff и final-dispatch tests. |
| openspec/changes/deps-walk/proposal.md | VERIFY | Декларирует полный dependency registry и A/B dispatch; сохранить при условии, что B не запускается до project prep. | Сверить с final dispatcher decision. |
| openspec/changes/deps-walk/tasks.md | UPDATE | B dispatch read-only and post-preparation; A rows of phase B are DEFERRED and phase A exits 2. | Tests reject repeated mutation in final dispatcher. |
| openspec/changes/preflight-restart-check/proposal.md | VERIFY | Уже требует минимальную view revalidation и запрещает unconditional restart. | Нет устаревшего exit42/find_config claim. |
| openspec/changes/preflight-restart-check/tasks.md | VERIFY | Completed task history сохранить; менять только если unchecked task требует restart при обычном v8project update. | Successful same-session view does not restart. |
| openspec/changes/fix-publication-defects/proposal.md | RETAIN | Описывает только severity необязательной network probe, не startup sequence. | Обязательные transport failures остаются blocking. |
| openspec/changes/fix-publication-defects/tasks.md | RETAIN | Завершённый журнал network warning не влияет на порядок стадий. | Нет downgrade required transport failure. |
| openspec/changes/format-agent-upstream/proposal.md | VERIFY | Pinned upstream acquisition остаётся host-level dependency и проверяется в Phase A. | Format-agent row assigned to Phase A. |
| openspec/changes/format-agent-upstream/design.md | VERIFY | Pinned file set/hash/fetch algorithm остаётся неизменным; runtime integrity check сохраняет глубину. | Exact-set/hash/idempotency/offline tests. |
| openspec/changes/format-agent-upstream/specs/runtime-bootstrap/spec.md | VERIFY | Format-agent/bootstrap integrity остаётся обязательной host-level Phase A check. | Нет workspace dependency; проверка полной глубины. |
| openspec/changes/format-agent-upstream/tasks.md | VERIFY | Completed Bootstrap acquisition log остаётся; phase reassignment выполняется в Preflight change. | Не ослаблять upstream acquisition. |
| openspec/changes/report-skill-install-status/proposal.md | VERIFY | Универсальное правило отчёта о mirrors/install остаётся применимым к будущей реализации; runtime order не меняет. | Final report confirms sync, installed copy and new-session requirement. |
| openspec/changes/report-skill-install-status/tasks.md | VERIFY | То же правило относится к поставке изменённого скилла, а не к алгоритму запуска. | Проверить AGENTS mirror requirement and final delivery report. |
| openspec/changes/sanitize-identifiers/proposal.md | VERIFY | Privacy gate охватывает новую матрицу и все OpenSpec edits; примеры остаются synthetic. | test_no_pii scans tracked OpenSpec. |
| openspec/changes/sanitize-identifiers/design.md | VERIFY | Matrix/test fixtures/docs не должны содержать customer identifiers или private paths. | PII scan across all tracked files. |
| openspec/changes/sanitize-identifiers/specs/anonymization/spec.md | VERIFY | Все новые/изменённые tracked OpenSpec файлы подпадают под privacy gate. | Gate includes openspec/. |
| openspec/changes/sanitize-identifiers/tasks.md | VERIFY | Эта матрица и будущие specs должны участвовать в полном tracked-file scan. | Full tracked-file privacy scan. |
| openspec/changes/purge-git-history/proposal.md | RETAIN | History hygiene не меняет runtime startup; сохранить независимую политику. | This change performs no history rewrite. |
| openspec/changes/purge-git-history/specs/public-distribution/spec.md | VERIFY | Сохранить active/archived OpenSpec paths и public history; матрица — обычный tracked OpenSpec file. | Нет rewrite/force-push; OpenSpec retained. |
| openspec/changes/purge-git-history/tasks.md | RETAIN | Cleanup tasks независимы; текущая работа не переписывает history. | No current task requires force push. |

### 3.2 OpenSpec design documents, rechecked in the second pass

| openspec/changes/description-gate-script/design.md | UPDATE | Удалить решение «НЕ трогаем Step 1» и раннее размещение description gate: он выполняется только внутри Stage 11 после полного readiness и после запроса/сохранения описания; exit 42 остаётся description-only. | Stage 10 → initial description → check_description → scan. |
| openspec/changes/integrate-analyst-methodology/design.md | UPDATE | Production Step2 begins only after all Unica setup stages; sequence scan → deep research → Self-Grill → content megapack → targeted follow-up research/consistency → §6. Narrow exception: relocate only PII/code prompts from §2 to Step3; preserve all other pack wording/options verbatim. | Stage10 gate and verbatim exception agree with question-packs source/spec. |
| openspec/changes/fix-run-59-defects/design.md | UPDATE | Удалить ownership вопроса кода нового ТЗ в Step 2 §2 п.4; перенести code ownership в Step 3 samples pack. | Design agrees with question-pack source and tests. |
| openspec/changes/unica-first-call-order/design.md | UPDATE | Step 2 / check_description не запускаются после одного search: Step 1 exit требует full Phase B + search/control search + all-page unica.check + metadata read. Удалить fixed ≤7000 ms. | Exact Stage 1–11 sequence; no obsolete wait limit. |
| openspec/changes/unica-live-session-warmup/design.md | UPDATE | Phase A не требует v8project.yaml и не проверяет workspace; убрать v8project из Preflight Unica block. Ожидание — по current task schema, без ≤7000 ms; добавить final read-only Phase B перед search и весь readiness tail. | No Phase A project/workspace dependency; Stage 10 complete. |
| openspec/changes/process-flow/design.md | UPDATE | D3 pack points: content Step 2, samples Step 3, map Step 6; Step 3 pack owns PII/code. Resume/current-session contract aligned; add source_inventory_sha256 over tracked/untracked/ignored indexed files; Git diff alone is insufficient. | Match process-flow spec, question packs and source/index freshness contract. |
| openspec/changes/progress-check-project-lifecycle/design.md | UPDATE | Resume contract includes current Phase A/session checks, view and control search; no live readiness persisted. Full initial readiness includes all check pages and metadata read. Add source inventory freshness and relative artifact refs. | Fingerprints/resume semantics agree; no absolute paths. |
| openspec/changes/question-necessity-gate/design.md | UPDATE | check_questions remains a post-dialog validator before §6, but only after Stage 10 readiness, scan/research and content dialogue. | No analytical question gate before readiness. |
| openspec/changes/question-packs-batching/design.md | UPDATE | D1 positions: content Step2, samples Step3, map Step6. D4 permits only PII and unresolved new-TZ code prompt relocation from §2; all remaining verbatim text/options stay unchanged. D5 clarifications occur post-readiness after content pack/research and before §6. | D1/D4/D5 match source pack, integrate-analyst-methodology and process flow. |
| openspec/changes/answer-consistency-check/design.md | UPDATE | Add Stage 10 readiness prerequisite; preserve content pack → targeted supplementary research → one-fact clarification → corrected description/§6. | No consistency dialogue before readiness/research. |
| openspec/changes/fix-pipeline-live-run-defects/design.md | UPDATE | Add final read-only Phase B after project prep/post-Git view and before search; readiness tail includes all check pages and metadata read. | No stopping at view/v8project/Git/search. |
| openspec/changes/deps-template/design.md | UPDATE | Phase B preparation precedes final B dispatcher; dispatcher is read-only, validates rows and never repeats mutations. Reuse same-run A results; standalone B requires handoff. | Match preflight-integration and deps-template spec. |
| openspec/changes/deps-walk/design.md | UPDATE | Add final read-only Phase B after ordered preparation/post-Git view; preserve full-depth A/B inventory and same-run result reuse. | No Phase B mutation/duplicate preparation in dispatcher. |
| openspec/changes/preflight-algorithm-fixes/design.md | VERIFY | Already separates A/B, assigns v8project to B and defines exits 0/1/2 and find_config 0–4; retain if final read-only dispatch/handoff aligns. | Compare every exit/phase claim. |
| openspec/changes/preflight-restart-check/design.md | VERIFY | Already limits restart to real link failure/plugin update and uses unica.view revalidation after config change. | No unconditional restart or find_config exit 42. |
| openspec/changes/self-grill-immediate-question/design.md | VERIFY | Immediate first Grill question remains, but only after Stage 10 and completed Deep Research. | No Grill call before readiness/research. |
| openspec/changes/synthetic-samples/design.md | VERIFY | Synthetic demo, privacy and separate golden slot remain unchanged; Step 3 handoff cannot copy user samples into public fixtures. | PII/privacy/sample-slot tests. |
| openspec/changes/public-repo-scope/design.md | VERIFY | Public OpenSpec matrix remains tracked, release allowlist remains curated; no customer/local data. | Privacy test and release allowlist. |
| openspec/changes/naming-and-emphasis-universal/proposal.md | VERIFY | Naming/emphasis inference remains downstream of Step 4 and uses confirmed sample/PII state; no startup-order behavior. | Existing naming/emphasis behavior passes. |
| openspec/changes/naming-and-emphasis-universal/design.md | VERIFY | Data-derived naming and message-emphasis behavior remains downstream; moving sample pack does not weaken extraction/build semantics. | Prefix/emphasis tests. |
| openspec/changes/naming-and-emphasis-universal/specs/naming-convention/spec.md | VERIFY | Prefix derivation/G7 unchanged; extraction is gated until sample/code/PII state complete. | test_naming_convention and map regressions. |
| openspec/changes/naming-and-emphasis-universal/specs/message-emphasis/spec.md | VERIFY | Message emphasis remains derived from sample formatting after pre-extraction confirmation. | test_message_emphasis and build/render tests. |
| openspec/changes/naming-and-emphasis-universal/tasks.md | VERIFY | Completed downstream implementation history remains; new setup must not regress it. | Run naming/emphasis test group. |
| openspec/changes/mit-license/proposal.md | RETAIN | License and attribution do not describe setup, questions, Preflight or runtime. | No process dependency. |
| openspec/changes/mit-license/tasks.md | RETAIN | Completed license delivery is independent of startup behavior. | No process dependency. |
| openspec/changes/report-skill-install-status/design.md | VERIFY | Universal mirror/install reporting applies after implementation delivery; it does not change runtime ordering. | Final delivery reports sync/install/session state. |

### 3.3 Remaining active OpenSpec documents explicitly reviewed

| openspec/changes/fix-pipeline-live-run-defects/specs/build-spec/spec.md | VERIFY | pii=keep substitution, overrides merge, standalone verify_template and tz_tool render/build flags remain downstream; they must consume the PII/sample state produced before Step 4. | Existing build-spec regressions; no new extraction bypass. |
| openspec/changes/fix-pipeline-live-run-defects/specs/extract-spec/spec.md | VERIFY | sdt headers/footers, majority merge, nested tables and title code tokenization remain intact; extract is gated until Step3 sample confirmation and PII selection. | Existing extract regressions plus Step3 handoff gate. |
| openspec/changes/fix-pipeline-live-run-defects/specs/lint-gates/spec.md | VERIFY | G12/G13/G9 lint/map behavior remains downstream and unchanged; new initialization does not invoke lint before Stage10/production Step2. | Existing lint/map/final_gate tests. |
| openspec/changes/mit-license/specs/public-distribution/spec.md | RETAIN | License text, holder and third-party disclosure are unrelated to Unica initialization or production question timing. | No runtime/process dependency; release/license tests remain unchanged. |
| openspec/changes/public-repo-scope/proposal.md | VERIFY | Public source scope remains unchanged; this new matrix and updated OpenSpec stay tracked, while private installs/runtime/user samples remain excluded. | Privacy and release-scope tests; no release package includes development matrix. |
| openspec/changes/public-repo-scope/tasks.md | VERIFY | Existing scope checklist continues to require OpenSpec tracked, user/customer samples excluded and mirrors synchronized; no process ordering change. | test_gitignore_scope, test_no_pii and sync tests. |
| openspec/changes/report-skill-install-status/specs/dev-workflow/spec.md | VERIFY | Any later skill-file update requires reporting global install sync, single installation and new-session requirement; applies to future implementation delivery, not startup sequence. | Final report contains sync/install/session status. |
| openspec/changes/run-59-fixes/design.md | UPDATE | Preflight cf/cfe path guard belongs to Phase B after workspace/source-set confirmation; preserve output/CLI and document-code rules except that unresolved code prompt moves to Step3 pack. | Design no longer permits Phase A workspace guard or Step2 code question. |
| openspec/changes/synthetic-samples/proposal.md | VERIFY | Synthetic demo and empty user sample slot remain distinct from confirmed project sample selection; the Step3 pack must not imply public sample upload. | Sample/privacy policy and golden-slot tests. |
| openspec/changes/synthetic-samples/tasks.md | VERIFY | Existing synthetic demo/golden slot and optional sample tests remain; project-level sample confirmation is not a repository fixture and does not modify examples. | sample suite, test_no_pii and process Step3 pack tests. |

## 4. Канонический runtime и конфигурация

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| .zcode/skills/tz-rezultat-hz/scripts/preflight.py | UPDATE | Phase A/B orchestration; W06R: full manifest-driven Unica runtime dependency closure, exact target paths/SHA-256, one official prefetch when required, complete post-prefetch revalidation and consistent runtime root; W10 readiness tail (pure helpers): check-page evidence/completeness (stoppedBy complete or readinessState complete), verdict ok (ok:true does NOT override failed/NotRun), ready AND repositoryReady required, diagnostics/checks empty, metadata read gate; cursor-loop detection. B5 is Phase B only; final B/all are read-only for project/sample/layout and format-agent copy; Phase A may populate only external Unica runtime cache and must not mutate workspace files. | Multi-artifact manifest fixture, missing/partial/stale/hash mismatch cases, no-network-ready case, runtime-root consistency, Phase dispatch, handoff, exit and mirror parity tests. |
| .zcode/skills/tz-rezultat-hz/scripts/find_config.py | UPDATE | Только project association/selection и projects.yaml; не подтверждает source-set discovery; не создаёт/исправляет v8project.yaml; не инициирует restart; exits 0/1/2/3/4. | Каждый exit code; ambiguous selection; проверка отсутствия side effect в v8project. |
| .zcode/skills/tz-rezultat-hz/scripts/check_layout.py | UPDATE | Add `read_only=True`: report missing root folders, root strays, old versions and newer archived finals as FAIL/action without mkdir/move; default standalone repair mode remains compatible. | test_check_layout_read_only + existing layout suite. |
| .zcode/skills/tz-rezultat-hz/scripts/final_gate.py | UPDATE | Cross-checks claimed production Steps against script PASS records; Step 8 record uses workspace-relative artifact refs. Progress is never live Unica readiness. | Progress tests cover missing records, relative refs and no live readiness. |
| .zcode/skills/tz-rezultat-hz/scripts/lint_draft.py | VERIFY | Existing successful Step 7 hook remains compatible with relative artifact refs; lint stays downstream of full setup/analysis. | Owner W19: run lint/progress-hook tests; record_progress receives in-work artifact; no absolute path stored. |
| .zcode/skills/tz-rezultat-hz/scripts/render_md.py | VERIFY | Substitution through --set КОД uses the already confirmed/persisted Step3 document code; render does not infer the new code from sample filenames. | Code token/title tests and existing render suite. |
| .zcode/skills/tz-rezultat-hz/scripts/verify_template.py | VERIFY | Template verification remains a downstream Step5 gate after Step3 samples pack and Step4 extraction; it is not a substitute for initial Unica readiness or sample confirmation. | verify_template tests and production process gate tests. |
| .zcode/skills/tz-rezultat-hz/scripts/build_from_spec.py | VERIFY | Consumes PII mode from spec.meta.pii_mode or explicit validated override set before extract; does not ask/guess PII mode. | test_run59_cli_flags and build PII regression. |
| .zcode/skills/tz-rezultat-hz/scripts/check_progress.py | UPDATE | Durable stages сверяются с артефактами/fingerprints; resume начинается с него, но он не подтверждает MCP connection/RAM index/control search. Артефакты разрешаются относительно --work; absolute/escaping legacy refs не принимаются. Source inventory не подменяется Git tracked diff. | New session, relative resolution, reject absolute/../symlink escape, changed/untracked BSL, legacy no-fingerprint. |
| .zcode/skills/tz-rezultat-hz/scripts/tz_common.py | UPDATE | Общие helpers versioned fingerprints, Git/source inventory digest and ephemeral Phase A handoff. record_progress stores artifact refs relative to work root (dirname прогресс.json); rejects outside-work artifacts, absolute/raw local paths and traversal. No file contents, credentials or full source lists. | Deterministic digest, relative resolution, outside-work rejection, privacy, expiry, tamper/cross-workspace rejection. |
| .zcode/skills/tz-rezultat-hz/scripts/gen_deps.py | UPDATE | Генерирует stable id/name/phase/required/enabled/platforms в порядке template; invalid/duplicate phase/id не принимаются. | Детерминированная генерация и parity с template. |
| .zcode/skills/tz-rezultat-hz/references/deps.template.ru.yaml | UPDATE | Все зависимости назначены A/B по входным данным проверки: host dependencies — A; project/workspace/sample/Git/v8project — B. Requiredness/platforms сохраняются. | Построчное сопоставление всех прежних checks с preflight-integration. |
| .zcode/skills/tz-rezultat-hz/references/deps.yaml | GENERATED | Generated registry отражает template, содержит phase и stable ids; вручную не редактируется. | Regenerate и полное structural equality. |
| .zcode/skills/tz-rezultat-hz/scripts/check_description.py | UPDATE | Проверяет описание после Stage 10; поддерживает --work и --text по активному контракту; exit 42 только при отсутствующем/placeholder описании, 0 — valid; не вызывает restart. | CLI/unit tests: absent, placeholder, min length, valid text, encoding, work path. |
| .zcode/skills/tz-rezultat-hz/scripts/check_questions.py | UPDATE | Проверяет журнал вопросов только после Stage 10/research/content pack и до §6; absence claims требуют depth evidence. Не запускается до готовности Unica. | Question class/source/duplicate/depth tests and process-order test. |
| .zcode/skills/tz-rezultat-hz/scripts/check_map.py | VERIFY | Запускается только на Step 6 map gate после создания карты; собирает все нарушения в map pack и выполняет один повторный check. Не относится к initial Unica setup. | G17/G9 and map-pack tests в W19 (test_check_map_g17_depth.py, test_check_map_g9_new.py, test_run59_map_fixes.py, test_run59_p3_checkmap.py); no call before Stage 10. |
| .zcode/skills/tz-rezultat-hz/scripts/sync_check.py | VERIFY | Проверяет полный состав и содержимое canonical/mirror files, включая новые/удалённые файлы. | Sync tests for missing/extra/changed entries. |
| .zcode/skills/tz-rezultat-hz/scripts/find_samples.py | UPDATE | Поиск/классификация образцов в Step 3; finding candidates отделён от подтверждения пользователем; подтверждённый набор сохраняется для Step 4. | Filter/classification tests; неподтверждённые образцы не передаются в extract. |
| .zcode/skills/tz-rezultat-hz/scripts/init_project.py | UPDATE | Сохраняет подтверждённый sample set, явный target `--doc-code`, PII mode и template scope; выполняется после Step3 pack и до Step4 extract. Коды из sample filenames используются только как reference-sample/existing-library lookup; они не определяют target code и не должны печатать «НОВОЕ ТЗ». Явный target code из manifest/user answer сохраняется в canonical project manifest; technical PII default `sanitize` сохраняется без вопроса. | Tests: idempotent project init, explicit code persistence, reference code lookup only, no «НОВОЕ ТЗ» inferred from filename, business/technical PII rules. |
| .zcode/skills/tz-rezultat-hz/scripts/tz_tool.py | UPDATE | Передаёт подтверждённый PII mode в extract_spec; progress records соответствуют Step 3/4/5; Step 5 не инициирует samples pack повторно. | CLI args, progress record и no-repeat tests. |
| .zcode/skills/tz-rezultat-hz/scripts/extract_spec.py | UPDATE | Не запускает extract без подтверждённого sample set и PII mode; sanitize/keep остаётся детерминированным; код ТЗ не выводится из имени sample. | PII/missing mode/single/multiple samples regression. |
| .zcode/skills/tz-rezultat-hz/scripts/user_messages.py | UPDATE | Различает Phase A failure, Phase B pending/failure, ambiguous project selection, description invalid и Unica readiness. Нет сообщения о restart только из-за v8project change; exit 42 не смешивается с description gate. | Message protocol и статусы/действия пользователя совпадают. |
| .zcode/skills/tz-rezultat-hz/scripts/README.md | UPDATE | CLI inventory describes Preflight --phase A/B, exit0/1/2, same-run Phase A handoff and read-only final B; find_config is projects.yaml association-only (exit0/1/2/3/4) and never creates v8project; v8project preparation follows view; check_description exit42 is a separate post-Stage10 gate. Samples pack Step3 before extract, not Step5. | Every CLI/help/exit statement matches implementation and normative specs; no old find_config/exit42/search-first instructions. |
| .zcode/skills/tz-rezultat-hz/bootstrap.py | VERIFY | Python runtime install/check остаётся отдельным; меняется только при доказанной зависимости от нового Preflight CLI/phase contract. | Bootstrap tests; независимость exit semantics. |
| .zcode/skills/tz-rezultat-hz/bootstrap.ps1 | VERIFY | Windows transactional install сохраняется; не заявляет Unica workspace/index readiness и не использует Preflight exit semantics. | Wrapper tests and parity with bootstrap.py. |
| .zcode/skills/tz-rezultat-hz/bootstrap.sh | VERIFY | Linux transactional install сохраняется; не заявляет Unica workspace/index readiness и не использует Preflight exit semantics. | Wrapper tests and parity with bootstrap.py. |

## 5. Канонические инструкции и пользовательские документы

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| .zcode/skills/tz-rezultat-hz/SKILL.md | UPDATE | Удалить старый E-49 контракт: find_config больше не запускается внутри Preflight; первый живой workspace-вызов после Phase A — unica.view {}, а не search. В Phase B агент выполняет association → v8project из фактического view → Git → повторный view → final read-only Phase B; затем search/task wait/control symbol/all-page check/metadata read. Step1 не завершён после одного поиска. Exit42 Preflight/find_config как restart удаляется; exit42 остаётся только check_description. После Stage10 — description/check_description/scan/research/Self-Grill/content pack/consistency/check_questions/§6. PII/code prompts переходят из §2 в Step3 samples pack; PII-вопрос только для business-TZ; Step5 пакет не повторяет. | Контрактные тесты по порядку, старым фразам, exit/status, question placement, samples handoff и resume. |
| .zcode/skills/tz-rezultat-hz/references/process.md | UPDATE | Canonical Steps 1–8: production Step1 содержит полную 11-stage Unica readiness chain: первый view, Phase B prep/final dispatch, search/control search, все страницы check и metadata read. Durable progress records фиксируют только disk artifacts; live MCP/session/index readiness перепроверяется и не сохраняется. Step2 начинается только после Stage10; Step3 samples pack before Step4 extraction; Step5 переиспользует сохранённые значения. | Entry/exit/gates совпадают с SKILL и docs/process-ru; tests reject search-first and Step5-pack contracts. |
| .zcode/skills/tz-rezultat-hz/references/step-protocol.ru.md | UPDATE | Убрать internal find_config/auto-v8project из Preflight, restart-on-exit42 и search-first order. Phase A transport-only → first view → Phase B association/v8project/Git/post-Git view/final read-only dispatch → search/control search/all-page check/metadata. find_config association-only, exits 0/1/2/3/4; Preflight exits 0/1/2; check_description exit42 separate. Step3 samples pack before Step4; Step5 reuses. | Each command/exit/status agrees with normative spec; no old restart or Step5 pack. |
| .zcode/skills/tz-rezultat-hz/references/unica-setup.ru.md | UPDATE | Add mandatory full runtime dependency closure: selected runtime-manifest is the source of all target-applicable artifacts/files; Phase A verifies exact paths/SHA-256, runs official Unica bootstrap prefetch when missing, revalidates the entire set and blocks until complete. Keep plugin/runtime/handshake/session only in Phase A; version from pluginVersion, component versions from artifacts.*.version; first workspace call is view; association/v8project/Git/post-Git view/final read-only B precede search. Wait uses current native Tasks/task-result schema and same taskId, no legacy fixed waits. Readiness includes real BSL control symbol, all check pages and metadata read. | Search for full dependency closure, stale hardcoded versions, old order and legacy waits; compare with Stage 2 spec and W06R. |
| .zcode/skills/tz-rezultat-hz/references/question-packs.ru.md | UPDATE | §1 description question only after Stage10 full readiness. Remove only PII-mode (§2 п.2) and unresolved target-code (§2 п.4) prompts from §2; relocate both into Step3 samples pack after sample/project confirmation and before Step4 extract. Business-ТЗ asks sanitize/keep; technical-ТЗ records `sanitize` with no question. Keep all other §2 wording/options verbatim. §3a uses explicit target code to classify library state; sample filename codes identify references only. | Source text/SKILL/process/spec/tests agree; contract checks two prompt relocations, business/technical PII, explicit code persistence, and unchanged remaining prompts. |
| .zcode/skills/tz-rezultat-hz/references/zcode-harness.ru.md | UPDATE | AskUserQuestion schema/round/batching constraints remain, but the §2 p.4 document-code mapping is removed: new-TZ code and PII mode come from Step3 samples pack after Stage10 readiness. Before Stage10 only necessary operational questions are allowed. Phase A active-tool-pool/session evidence is never inferred from a missing session ID. | Schema, one-topic, round and batch constraints preserved; mapping matches revised question-packs source. |
| docs/process-ru.md | UPDATE | Step 1 описывает всю Unica readiness chain: Phase A → workspace view → association/v8project/Git prep → повторный view → final Phase B → live search/control search → all-page check → metadata read. Только затем Step 2: описание, description gate, scan/research, Self-Grill, content pack, consistency and §6. Samples pack перенесён в конец production Step 3 до Step 4; Step 5 только использует saved values. Пользовательский документ остаётся без script internals. | Сопоставить user-visible порядок с references/process.md и 11-stage spec; no premature question/analysis or Step5 pack. |
| docs/code-review/preflight-fix-spec.md | UPDATE | Remove the old external Preflight 0/42 contract and internal Unica bootstrap/index probes where no longer part of the approved process. Separate Preflight exits 0/1/2, find_config exits 0/1/2/3/4 and check_description exit42. Include final read-only Phase B before search and all-page check/metadata tail; retain only current R-items. | Every remaining checklist item is mapped to matrix/runtime tests; no legacy restart exit42 or old process order. |
| README.md | VERIFY | Краткое описание продукта сохраняется; старый порядок подготовки не описывается. Если добавляется setup summary, он соответствует 11 стадиям. | Проверка пользовательских утверждений и ссылок на SKILL. |
| README.ru.md | VERIFY | Русское описание не обещает начать с вопросов и не считает handshake готовностью Unica. | Смысловой паритет с README.md. |
| llms.txt | UPDATE | Переписать Process section целиком: удалить Goal question first, false statement that v8project.yaml is not part of the workspace contract and the obsolete five-step flow. Distinguish 11 Unica initialization stages from production Steps1–8. Specify A → view → Phase B prep/final dispatch → search/control search → all-page check → metadata → post-readiness description/research/dialogue/§6. Samples pack Step3 before Step4; Step5 consumes saved values. | Process section contains no old goal-first, v8project-not-part claim or mismatch with SKILL/process.md. |
| AGENTS.md | RETAIN | Общие правила разработки/OpenSpec/Git/mirror не задают runtime-порядок Unica. | Ручная проверка отсутствия operational claims. |
| docs/development-and-publication-policy.md | VERIFY | Публичная политика публикации продолжает применяться к матрице и всем последующим изменениям; она не описывает runtime-порядок Unica и не требует переписывания. | Privacy/public-scope scan; absence of contradictory process instructions. |

| docs/project-boundaries-and-publication.md | RETAIN | Границы публикации не описывают запуск Unica. | Проверка отсутствия старого процесса. |
| PUBLISHING.md | RETAIN | Release procedure не меняет runtime flow; matrix не включается в release ZIP. | Проверка package source/allowlist. |
| docs/code-review/preflight-review-2026-12-02.md | RETAIN | Датированный review — историческое свидетельство, не актуальная инструкция. | Не переписывать; ссылки помечать как historical. |

### 5.1 Additional sample/runtime reference documents

| .zcode/skills/tz-rezultat-hz/components.ru.md | VERIFY | Компонент grilling остаётся host-level dependency Phase A; Self-Grill production Step 2 выполняется только после полной Unica readiness и Deep Research. | Сверить component list с deps Phase A и Stage10 → research → Grill. |
| .zcode/skills/tz-rezultat-hz/scripts/requirements.txt | VERIFY | Exact pinned Python package set остаётся host-level Phase A dependency; platform markers для pywin32 сохраняются. | Сверить каждый pin с deps template/runtime dependency checks and Bootstrap. |
| .zcode/skills/tz-rezultat-hz/references/document-model.ru.md | VERIFY | Sample-analysis methodology применяется только к подтверждённому Step3 sample set после completion samples pack; extract/analysis не начинается до выбора PII mode. | Сверить sample-analysis/PII paragraphs with Step3→Step4 flow. |
| .zcode/skills/tz-rezultat-hz/references/document-model.ru.yaml | VERIFY | Машиночитаемый каталог остаётся extraction source; extract_spec получает подтверждённые samples и PII mode; данные не выводятся из filenames. | Catalog schema and PII metadata tests; no setup trigger. |
| .zcode/skills/tz-rezultat-hz/references/element-parsing-protocol.ru.md | VERIFY | Parser additions respect confirmed sample set and inherited --pii mode; no parser may run before Step3 pack. | Check --pii propagation rule and extract gating tests. |
| .zcode/skills/tz-rezultat-hz/references/obj-map.schema.json | VERIFY | obj-map.doc_code is populated from canonical saved Step3 code; new code is not inferred from sample filenames. | init_project code ownership and map G10 tests. |
| .zcode/skills/tz-rezultat-hz/references/oneshots-tech.ru.md | VERIFY | Tech-TZ oneshots are produced downstream from confirmed technical samples after Step4 extraction; no new setup/question timing. | Existing tech oneshot tests and sample provenance. |
| .zcode/skills/tz-rezultat-hz/references/tech-tz-map.ru.md | VERIFY | Map and Unica metadata references are used only after Stage10 readiness; map questions remain production Step6 map pack. Code/doc_code comes from Step3 project state. | Check startup references and map-pack timing. |
| .zcode/skills/tz-rezultat-hz/references/writer-profiles.ru.md | VERIFY | Miniprofiles are generated from the confirmed project sample set after Step4; no profile from unconfirmed candidates. | Existing writer-profile tests and Step3→Step4 gate. |
| THIRD-PARTY.md | VERIFY | Third-party component inventory remains consistent with host-level Phase A dependencies; no distribution/license terms change. | Compare components with deps template/runtime bootstrap/privacy rules. |
| CHANGELOG.md | RETAIN | Release notes do not define current process behavior; no release-note entry is part of this specification-only work. | No current operational instructions in changelog. |
| commit-rules.md | RETAIN | Commit message/format policy does not govern Unica runtime or question timing. | No process dependency. |
| tests/run_stage2_tests.py | VERIFY | Stage2 integration suite may call extract/build directly as fixtures; preserve this test-level bypass while the real agent workflow gates Step4 via Step3 pack. | Stage2 suite remains green; production gate enforced by process contract tests. |
| tests/test_final_gate_f10.py | VERIFY | Existing F10 document gate remains unchanged while final_gate progress cross-check migrates to relative artifact refs. | F10 regression plus progress hook tests. |
| tests/test_render_isolate.py | VERIFY | Renderer isolation and working-directory behavior remain unchanged after explicit code/PII state handoff. | Existing render isolation test. |
| tests/test_render_md_indent.py | VERIFY | Markdown rendering/indentation remains unchanged; --set receives the Step3-confirmed code. | Existing render markdown regression. |
| tests/test_render_md_keepnext.py | VERIFY | Word keep-next layout behavior remains downstream and is not coupled to initialization. | Existing render regression. |
| tests/test_verify_settings.py | VERIFY | Settings/config gate remains independent of Unica startup; template verification cannot run before Step3/Step4 workflow gate. | verify settings tests + process contract. |
| tests/test_build_keep_bold.py | VERIFY | pii=keep substitution and formatting remain intact after PII choice moves to Step3. | Build keep-mode regression. |
| tests/test_overrides.py | VERIFY | User overrides continue to survive extract/build; new sample-pack state does not replace overrides. | Override merge regression. |
| tests/test_keep_code_token.py | VERIFY | Token substitution consumes the Step3 code value and never infers it from sample filenames. | Code-token regression with explicit saved code. |
| tests/test_title_code_token.py | VERIFY | Title tokenization continues using canonical saved document code. | Title code token regression. |
| tests/test_golden_slot.py | VERIFY | Repository golden sample slot remains distinct from a project’s confirmed Step3 sample set; no user samples become public fixtures. | Golden slot and privacy tests. |
| tests/test_double_run.py | VERIFY | Sample-dependent double-run suite remains optional/data-driven and independent of project-level samples-pack interactions. | Empty-slot SKIP and sample-present regression. |

## 6. Deploy mirror, test runners и release infrastructure

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| конвейер/SKILL.md | GENERATED | Точное зеркало canonical SKILL.md. | sync_check без drift. |
| конвейер/README.md | GENERATED | Зеркало канонического scripts README/CLI inventory; нет старых описаний Preflight/find_config. | sync_check + stale phrase scan. |
| конвейер/unica-setup.ru.md | GENERATED | Зеркало canonical unica-setup.ru.md; нет pinned version, exit 42 restart и старого polling/fallback. | sync_check + stale phrase scan. |
| конвейер/preflight.py | GENERATED | Зеркало Phase A/B Preflight. | Hash parity + Phase tests. |
| конвейер/find_config.py | GENERATED | Зеркало association-only find_config. | Hash parity + exit-code tests. |
| конвейер/check_progress.py | GENERATED | Зеркало durable progress/fingerprint logic. | Hash parity + progress tests. |
| конвейер/gen_deps.py | GENERATED | Зеркало generator. | Hash parity + deterministic generation. |
| конвейер/init_project.py | GENERATED | Зеркало Step 3 persistence/no code inference. | Hash parity + init-project tests. |
| конвейер/find_samples.py | GENERATED | Зеркало sample confirmation/classification. | Hash parity + sample tests. |
| конвейер/tz_tool.py | GENERATED | Зеркало Step boundaries and PII argument flow. | Hash parity + CLI tests. |
| конвейер/extract_spec.py | GENERATED | Зеркало extractor. | Hash parity + extraction/PII tests. |
| конвейер/tz_common.py | GENERATED | Зеркало fingerprints/handoff helpers. | Hash parity + helper tests. |
| конвейер/check_description.py | GENERATED | Mirror of existing canonical description gate; same --work/--text and exit 42 description-only behavior. | sync_check parity. |
| конвейер/check_questions.py | GENERATED | Mirror of the question journal gate; same phase/timing and diagnostic contract. | sync_check parity + question tests. |
| конвейер/check_map.py | GENERATED | Mirror of the map gate; same map-pack/recheck contract. | Sync parity (W18) + map tests (W19). |
| конвейер/user_messages.py | GENERATED | Зеркало user message catalogue. | Hash parity + protocol tests. |
| конвейер/check_layout.py | GENERATED | Mirror keeps research.md in KITCHEN. | sync_check parity + layout tests. |
| конвейер/final_gate.py | GENERATED | Mirror of final progress cross-check and Step8 record writer. | sync_check parity + progress hook tests. |
| конвейер/lint_draft.py | GENERATED | Mirror of lint/progress hook compatibility. | sync_check parity. |
| конвейер/render_md.py | GENERATED | Mirror of render_md; explicit Step3 code is injected through --set, not derived from sample filename. | sync_check parity + render/code token tests. |
| конвейер/verify_template.py | GENERATED | Mirror of the downstream template gate; it runs only after the confirmed Step3 pack and Step4 extraction. | sync_check parity + verify_template tests. |
| конвейер/build_from_spec.py | GENERATED | Mirror of PII metadata consumer. | sync_check parity + build PII tests. |
| ~/.agents/skills/tz-rezultat-hz/** | GENERATED (installed, outside repo) | Update the complete global installed skill tree, including question-packs.ru.md and scripts; never commit this installation copy. | Verify one installation, sync_check, install updated and whether a new session is required. |
| tests/run_all.py | UPDATE | Все новые contract tests попадают в regression/full; quick mode не скрывает отсутствие запуска phase/process tests. | Owner W19: check discovery, modes, statuses, CI invocation and verdict handling. |
| tests/run_tests.py | VERIFY | Golden DOCX tests остаются sample-dependent и не подменяют startup/process regression tests. | Проверить SKIP/INCOMPLETE и изоляцию sample slot. |
| scripts/build_release.py | VERIFY | Все tracked skill files, включая новый check_description.py, входят в curated ZIP; OpenSpec matrix и dev-only files не входят. | Build-release tests и содержимое ZIP. |
| .github/workflows/ci.yml | VERIFY | CI запускает новые детерминированные contract tests либо явно фиксируется причина локального запуска. Не считать их CI-validated, если workflow их не запускает. | Проверить реальные CI steps, зависимости и команду. |
| .github/workflows/release.yml | VERIFY | Release использует curated package и не публикует OpenSpec/dev-only matrix. | Сверить release allowlist/build-release tests. |

## 7. Regression tests

Тест обновляется, если он фиксирует старый контракт; он не удаляется без эквивалентного покрытия. VERIFY означает, что проверка обязательна даже при отсутствии изменения.

| Файл | Статус | Требуемое покрытие / проверка |
|---|---|---|
| tests/test_preflight_main.py | UPDATE | Entry point, phase args, aggregate verdict, exits 0/1/2. |
| tests/test_preflight_order.py | UPDATE | check_write → Phase A → view → Phase B prep → final read-only B → search; no workspace probe/B5 in A; Phase B/all pass read_only=True to project and sample layout. |
| tests/test_preflight_deps.py | UPDATE | Full dependency inventory, phase mapping, DEFERRED/SKIP/NOT_APPLICABLE/required disabled. Owner изменения: W02; существующий compat load_template проверен в W01 без изменения файла. |
| tests/test_preflight_unica.py | UPDATE | Unica Phase A: every target-applicable runtime-manifest artifact is required/verified; no index/workspace readiness claim. W06R covers exact paths, multi-artifact fixtures and runtime-root agreement. |
| tests/test_preflight_restart.py | UPDATE | No restart on v8project; reconnect only on proven mismatch/link failure. | Owner W02 (preflight orchestration contract); re-run in W19 full suite. |
| tests/test_preflight_unica_index.py | UPDATE | Search only after final B; known control symbol; no false ready. |
| tests/test_preflight_unica_mcp.py | UPDATE | Active-session evidence; initialize alone is insufficient. W06R also verifies MCP command/runtime-root agreement with the selected plugin manifest. |
| tests/test_preflight_unica_pf12.py | UPDATE | W06R: multi-artifact runtime manifest, missing/partial/stale artifacts, post-prefetch full-set SHA revalidation, exit-zero false success and no-network-ready; W10: multi-page check; incomplete pagination not READY; ready without repositoryReady not READY; cursor-loop detection. |
| tests/test_preflight_proc_cleanup.py | VERIFY | Child process cleanup/resource safety preserved. |
| tests/test_preflight_harness.py | UPDATE | ZCode-only evidence; no inference from missing session ID; non-ZCode explicitly NOT supported in this change — missing ZCode evidence yields INCOMPLETE; absence of non-ZCode support does not block W19. |
| tests/test_preflight_skills.py | UPDATE | Preserve full-depth skill integrity checks; Phase A/all bundle-only skills report missing/action without writing into work. |
| tests/test_preflight_extras.py | VERIFY | Optional/OS checks remain correctly classified. |
| tests/test_preflight_gen_py.py | UPDATE | Explicit repair helper remains independently testable; Phase A Word COM detection reports corrupt gen_py without moving it. |
| tests/test_gen_deps.py | ADD (W01) | Generator/registry: determinism, unique ids, exact phases A|B, order, required-missing rejection, id/name string-type rejection, drift/parity generated↔template, invalid generated file. Owner: W01. Статус: PASS (29/29). |
| tests/test_deps_walk.py | VERIFY (W01) + UPDATE (W02) | W01 verifies name-based dispatch/order; W02 adds Phase A/B dispatch isolation and phase-specific status behavior. | W01 VERIFY: PASS (3/3); W02: focused phase dispatch tests. Owner of W02 changes: W02. |

| tests/test_preflight_format_agent.py | UPDATE | Phase A validates source only; explicit `--prepare-format-agent` copies from the verified runtime; final B rejects a missing copy and never creates it. |
| tests/test_preflight_grilling.py | VERIFY | grilling remains Phase A with requiredness preserved. |
| tests/test_preflight_libreoffice.py | VERIFY | Renderer probe remains Phase A with optionality preserved. |
| tests/test_preflight_soffice.py | VERIFY | Renderer detection matches aggregate verdict. |
| tests/test_check_write.py | UPDATE | Write guard precedes every dependent expensive/external check. | Owner W02 (preflight safety guard); re-run in W19. |
| tests/test_check_projects.py | UPDATE | Project association/manifest check in B; no implicit v8project generation. |
| tests/test_proxy_host_port.py | VERIFY | Registry proxy parser remains correct. |
| tests/test_proxy_scheme.py | VERIFY | Proxy schemes and transport diagnostics remain correct. |
| tests/test_preflight_platform_tools.py | ADD (W05 corrective) | PowerShell/WScript absence → non-blocking WARN (diagnostics + ДЕЙСТВИЕ preserved, no user-facing blocking message); Windows x64 arch detection (`_target`/`_unica_target`); pywin32 gating; host-probes take no workspace args. Owner: W05. |
| tests/test_unica_first_call_order.py | UPDATE | First live view; final B before first search. W10: control BSL symbol selection and exact (corpus=text, role=symbol) control search params; stale doc-order assertions updated to the W07/W08 INDEXING contract (INDEXING marker before DESCRIPTION GATE). |
| tests/test_unica_session_check.py | UPDATE | Active-session identity/evidence; reconnect only on failure. |
| tests/test_unica_no_false_ready.py | UPDATE | Handshake/view/search/check/metadata are not conflated. W10: failed/NotRun despite ok:true not Stage 11; empty control search / ok:false not ready; metadata failure not READY. |
| tests/test_unica_probe_verdict.py | UPDATE | Empty/error/pending/valid outcomes. W10: metadata read required; check-evidence gate enforced before metadata success. |
| tests/test_unica_warmup_verdict.py | UPDATE | Current task contract, same taskId and bounded wait. |
| tests/test_unica_mcp_config.py | VERIFY | Package identity and active MCP config remain verified. | Owner W06 (Unica Phase A handshake/session evidence); re-run in W19. |
| tests/test_find_config_exitcodes.py | UPDATE | Exit 0/1/2/3/4 and selection pause. |
| tests/test_find_config_restart.py | UPDATE | No v8project generation and no exit 42/restart. |
| tests/test_check_progress.py | UPDATE | Проверяет durable state vs live readiness, fingerprints/изменение артефактов, workspace-relative resolution через --work и reject absolute/traversal/symlink escape; legacy absolute refs unverified. |
| tests/test_progress_hooks.py | UPDATE | Проверяет, что только owning scripts пишут durable progress, live readiness не сохраняется, а artifacts в progress записываются только workspace-relative без абсолютных путей. |
| tests/test_description_gate.py | UPDATE | Existing tests cover missing/placeholder/short/valid; extend --text persistence and assert exit 42 is description-only, never restart. Placement is covered by process contract tests. |
| tests/test_check_map_g17_depth.py | VERIFY | Preserve adopted/new-object depth distinction; map check remains a later production gate, not initial setup. | W19: run in full suite; no new changes expected. |
| tests/test_check_map_g9_new.py | VERIFY | Preserve new-object kind detection and confirm its placement in the map-validation stage. | W19: run in full suite; no new changes expected. |
| tests/test_run59_map_fixes.py | VERIFY | Preserve map regressions and verify map-pack/recheck ordering. | W19: run in full suite; no new changes expected. |
| tests/test_run59_p3_checkmap.py | VERIFY | Preserve P3 check_map coverage; it is not an Unica startup probe. | W19: run in full suite; no new changes expected. |
| tests/test_run59_preflight_guard.py | UPDATE | Verify cf/cfe path guard occurs in Phase B after workspace/project context, not before first view. |
| tests/test_run59_diff_description.py | VERIFY | Downstream diff-description check remains independent; it cannot bypass initial readiness gates. | W19: run in full suite; no new changes expected. |
| tests/test_methodology_contract.py | UPDATE | Adds Stage 10 readiness prerequisite before Step2 dialogue; preserves deep-research → Self-Grill order and blocks early questions/analysis. |


| tests/test_kitchen_files.py | VERIFY | research.md remains an allowed version-kitchen artifact after Deep Research is gated behind Stage 10. | W19: run in full suite; no new changes expected. |
| tests/test_check_layout.py | VERIFY | Preserve existing standalone layout repair behavior and research.md kitchen recognition. | Existing layout suite. |
| tests/test_check_layout_read_only.py | ADD (W08) | Missing root folders, root strays, older finals in tз and newer finals in version archives return FAIL without creating or moving files. | W08 read-only layout regression. |
| tests/test_run59_p7_docs.py | UPDATE | Remove Step2 §2 code-question assertion; verify unique Step3 samples-pack ownership and no filename inference. |
| tests/test_run59_new_scripts.py | UPDATE | Assert cf/cfe path guard runs in Phase B after workspace view/project context, not as Phase A workspace probe. |
| tests/test_run59_cli_flags.py | UPDATE | PII choice is persisted in Step3 state before extract and consumed by build; --text description gate remains post-Stage10. |
| tests/test_naming_convention.py | VERIFY | Data-derived prefix logic remains intact after moving sample/PII confirmation before extraction. |
| tests/test_message_emphasis.py | VERIFY | Data-derived emphasis remains intact after samples-pack change. |
| tests/test_process_contract.py | UPDATE | Exact startup/production step order; Step3 samples pack (PII/code included) precedes extraction; reject obsolete Step5 pack claims. | Owner W14 (handoff) + W15 (agent instructions); re-run in W19. |
| tests/test_question_packs_contract.py | UPDATE | §1/content after readiness; PII/code absent from Step2 megapack and occur once in Step3 samples pack; PII business-only; no Step5 repeat. |
| tests/test_init_project_new_tz.py | UPDATE | New code not inferred from sample filename; explicit code persists. |
| tests/test_init_project_layout.py | UPDATE | Confirmed sample set and pack state persist. |
| tests/test_find_samples_type.py | UPDATE | Candidate classification is not user confirmation. |
| tests/test_samples_layout.py | UPDATE | Sample layout/confirmation validated in Phase B/Step3. |
| tests/test_runtime_dependencies.py | VERIFY | Pinned imports and runtime probes preserved in Phase A. Owner: W04. W01-не изменён. Независимая приёмка W01 на `a585060`: PASS (28/28, portable Python); ранее записанные 3 FAIL не воспроизведены. Причина расхождения не установлена; повторить проверку в целевой среде в W04. |
| tests/test_user_message_protocol.py | UPDATE | Phase, selection, description and blockers map to correct user messages. |
| tests/test_sync_check.py | UPDATE | Each changed canonical file has matching mirror. |
| tests/test_sync_single_install.py | VERIFY | One installed skill copy and mirror discipline preserved. |
| tests/test_run_all_verdict.py | VERIFY | SKIP/INCOMPLETE cannot become false PASS. | Owner W19: run in full suite (verdict-accuracy check). |
| tests/test_build_release.py | UPDATE | New canonical script packaged; OpenSpec matrix/dev-only files excluded. | Owner W19 (release package build); run build_release.py + package contents check. |
| tests/test_bootstrap.py | VERIFY | Bootstrap remains independent of Preflight exits. |
| tests/test_bootstrap_ps1.py | VERIFY | Windows wrapper remains independent of Preflight exits. |
| tests/test_no_pii.py | VERIFY | Matrix/docs/config contain no customer/personal data; PII policy preserved. |

| tests/test_preflight_phase_handoff.py | ADD | Same-run identity, expiry, corruption, changed context and A→B transition. |
| tests/test_source_inventory_fingerprint.py | ADD | Local deterministic filesystem snapshot of selected source sets (relative paths + SHA-256 content); tracked/untracked/ignored add/delete/rename/content change; missing/unreadable/changing file yields INCOMPLETE. Symlink/reparse-point escape за пределы workspaceRoot — не admitted, не читается, не включается; INCOMPLETE. |
| tests/test_samples_pack_handoff.py | ADD | Single Step3 pack, persistence, PII-before-extract, no Step5 duplicate. |
| tests/test_documentation_parity.py | ADD | Canonical instructions/OpenSpec do not reintroduce old order/status wording. |

## 8. Full-repository second-pass sweep

После первичного заполнения матрицы проверяются, а не исключаются автоматически:

1. Все оставшиеся файлы дерева репозитория (610 tree entries / 431 tracked blobs на последнем проверенном HEAD): все активные openspec/changes/* proposal/design/tasks/specs (113 документов на проверенном HEAD), базовые openspec/specs, scripts, references, docs, root context, tests, workflows and release tooling.
2. Все ссылки, вызовы и импорты затронутых функций: preflight.py, find_config.py, check_progress.py, gen_deps.py, init_project.py, find_samples.py, tz_tool.py, extract_spec.py, record_progress, check_description.py; CLI wrappers, task runners, generation/sync scripts.
3. Все устаревшие маркеры: unica.search как первый живой вызов; find_config внутри Preflight/создаёт v8project; exit 42 как restart; fixed 7s/900s/2×7s; export fallback до initial readiness; samples pack в Step 5; новый code из sample filename; вопросы/scan до Stage 10.
4. Generated/packaged paths: конвейер/, references/deps.yaml, curated release ZIP, CI and test aggregators.
5. Все active OpenSpec proposal/design/tasks/specs просматриваются на устаревшие нормативные утверждения. Archived changes и dated review reports только классифицируются как historical и не редактируются.

Правило добавления: если проход находит новый файл с прямым вызовом изменяемого поведения, текущей инструкцией, тестовым контрактом, generation/mirror/package dependency или нормативным OpenSpec утверждением, он добавляется в матрицу с точным target behavior и verification. После добавления разделы 8 и 9 проходятся заново. Проход закрывается только если повторный поиск не обнаруживает новых файлов.

## 9. Самопроверка матрицы и критерии закрытия

- [x] Каждый путь существует на branch HEAD либо явно отмечен ADD.
- [x] Для каждой UPDATE/ADD строки заданы конкретное поведение и проверка; нет формулировок «обновить согласно новой логике» без деталей.
- [x] Каждая canonical/generated пара связана с генератором и parity test.
- [x] Для каждого изменяемого runtime API/CLI перечислены callers, инструкции, тесты, wrappers и user messages.
- [x] Все active OpenSpec требования о startup order, Phase A/B, readiness, progress/resume, description/research/questions/samples согласованы.
- [x] Exit 42 у description gate отделён от удалённого restart exit 42 у Preflight/find_config.
- [x] Поиск по устаревшим маркерам выполнен; каждое совпадение входит в матрицу или обоснованно RETAIN.
- [x] Каждая VERIFY/RETAIN строка имеет обоснование и конкретную проверку.
- [x] После каждой новой строки повторно проверена вся матрица, а не только новый элемент.
- [x] До завершения нормативной матрицы и её согласованности не меняются runtime, tests, docs или mirrors.

## 10. Проверенные границы первичного обхода

Содержимое просмотрено у текущих proposal/design/tasks и двух capability specs; preflight.py, find_config.py, check_progress.py, gen_deps.py, init_project.py, find_samples.py, tz_tool.py, extract_spec.py, tz_common.py, user_messages.py; canonical SKILL/references/scripts README; docs/process-ru.md, docs/code-review/preflight-fix-spec.md, README.md, README.ru.md, llms.txt, AGENTS.md; конвейер mirrors; test runner, CI/release workflow, build_release; связанные active OpenSpec specs из раздела 3 и base OpenSpec из раздела 2.

Эта отметка фиксирует результат первичного обхода. Полный повторный поиск по оставшемуся дереву и его итоговая проверка зафиксированы в разделе 13. Runtime, tests, user-facing docs и mirrors в ходе закрытия матрицы не изменялись.

## 11. Результаты второго прохода и новые зависимости
> **Исторический снимок состояния.** Этот раздел фиксирует ход и результаты второго прохода на момент спецификационного этапа. Снимок не считается актуальным критерием готовности. Актуальные W00/W19 требования и политика валидации находятся в execution-waves.md (раздел W00 — baseline; раздел W19 — final gate) и в design.md («Политика валидации OpenSpec»).


Второй проход добавил группы proposal/design/tasks из раздела 3.1, дополнительные базовые спецификации и тесты. В частности:

- check_description.py и tests/test_description_gate.py уже существуют; их статус исправлен на UPDATE, а не ADD.
- Добавлены check_questions.py, check_map.py, их зеркала и связанные тесты.
- Добавлена ранее пропущенная fix-run-59-defects/specs/skill-process/spec.md: требование размещало вопрос о коде нового ТЗ в Step 2 §2, что конфликтует с новым Step 3 samples pack.
- Решение конфликта: target code спрашивается/переиспользуется один раз в Step3 samples pack; sample filename codes используются только как reference-sample identifiers / lookup for existing library TZs; они не становятся target code.
- Проверены active changes format-agent-upstream, report-skill-install-status, sanitize-identifiers и purge-git-history; их требования включены в матрицу как VERIFY/RETAIN.
- Дополнительно просмотрены base specs compare-spec, document-language, document-output, golden-slot-references-business, miniprofiles, public-distribution, stage2-golden-render-fixes и test-runner-verdict.

Содержательный и машинный второй проход завершён: все пути сверены с branch tree; все 113 активных OpenSpec normative documents семантически проверены. Новых неучтённых файлов после повторной проверки не осталось.

## 12. Дополнительные результаты второго прохода и исправления матрицы

### 12.1 Конфликт PII/code question ownership

В source question-packs.ru.md обнаружено, что Step 2 §2 содержит два вопроса, относящиеся к samples pack: (а) PII mode в §2 п.2; (б) код нового ТЗ в §2 п.4. Это нельзя решить только изменением SKILL.md.

Нормативное решение: оба вопроса переносятся в один samples pack в конце production Step 3, после подтверждения sample set и до Step 4 extract. PII спрашивается только для бизнес-ТЗ; для технического ТЗ записывается документированный default. Если код известен из canonical project manifest или прямого ответа пользователя, он переиспользуется; иначе спрашивается один раз в Step 3. Код из имён файлов не выводится. Step 3a «новое/существующее» остаётся классификацией уже известного кода. Остальные дословные вопросы §2 сохраняются.

Поэтому требуется изменить references/question-packs.ru.md, question-packs-batching, integrate-analyst-methodology, fix-run-59-defects и tests/test_question_packs_contract.py/test_run59_p7_docs.py. Эти строки включены в таблицы разделов 3.1/3.2/5/7.

### 12.2 Абсолютные пути в прогрессе

Текущий tz_common.record_progress преобразует каждый artifact в os.path.abspath, а check_progress проверяет путь напрямую. Это противоречит требованию не сохранять raw local paths в прогресс.json. Новый контракт: artifact refs относительны work root (dirname прогресс.json), разрешаются check_progress относительно --work; абсолютные пути, traversal и symlink/reparse-point escapes отклоняются. Старые записи с абсолютными путями считаются неподтверждёнными. Соответствующие runtime/tests/mirrors добавлены.

### 12.3 Терминология

В матрице различаются 11 стадий первоначальной Unica подготовки (Stage 1–11) и production Steps 1–8. Samples pack принадлежит production Step 3; он не относится к Unica initialization Stage 3.

### 12.4 Сверка путей

На последнем проверенном HEAD проверено 431 tracked blob. Все пути матрицы существуют, кроме четырёх явно помеченных ADD regression tests: test_preflight_phase_handoff.py, test_source_inventory_fingerprint.py, test_samples_pack_handoff.py и test_documentation_parity.py. Дополнительно: validation-baseline.json — ADD baseline-артефакт W00 (создаётся в W00, не существует на этом снимке). External install mirror (~/.agents/skills/...) обозначен как GENERATED и не является tracked repo path.

Полный содержательный обход ещё не закрыт: после добавления строк требуется повторно проверить их согласованность и завершить семантический поиск по operational text/tests/runtime call graph. Наличие путей не доказывает корректность требований.

## 13. Закрытие второго прохода (спецификационная фаза)
> **Исторический снимок состояния.** Этот раздел фиксирует итог второго прохода на момент спецификационного этапа и текущий статус проверки CLI-инструментов. Снимок не считается актуальным критерием готовности: актуальные W00/W19 требования и политика валидации находятся в execution-waves.md (раздел W00 — baseline; раздел W19 — final gate) и в design.md («Политика валидации OpenSpec»). `openspec validate --strict`, `tests/run_all.py`, `sync_check.py` и `scripts/build_release.py` должны быть запущены в W00/W19, а не считаются проверенными этим разделом.


Повторный обход охватил все активные OpenSpec-нормативные документы: 113 файлов proposal/design/tasks/specs в 27 активных changes. Все эти файлы представлены в матрице; семантический поиск выявил устаревшие положения о Step5 samples pack, коде ТЗ в Step2, неизменности §1–§5 без исключений и старых exit semantics. Эти конфликты исправлены в соответствующих активных OpenSpec change-файлах.

Дополнительно проверены canonical SKILL/instructions, question packs, process protocol, Unica guide, scripts README, пользовательский process mirror, llms.txt, code-review checklist, runtime callers `init_project.py`/`find_samples.py`/`tz_tool.py`/`extract_spec.py`, progress writers/readers, test runners, mirrors, CI/release workflows и curated release allowlist.

Машинная проверка последнего дерева: 610 tree entries / 431 blobs; 277 уникальных строк матрицы; все 113 активных OpenSpec-документов представлены; нет дублирующихся путей, пропущенных tracked paths или неверных статусов. Четыре отсутствующих regression tests явно помечены ADD. Validation-baseline.json также помечен ADD и будет создан W00. Матрица закрыта для спецификационной фазы. Runtime, regression tests, user-facing docs, generated mirrors и release/CI проверки остаются незавершёнными deliverables этого же OpenSpec change.

Ограничение проверки: удалённый GitHub-редактор не предоставляет выполнение CLI в рабочем дереве репозитория, поэтому `openspec validate --strict`, `tests/run_all.py`, `sync_check.py` и `scripts/build_release.py` в этой работе НЕ запускались. Их запуск остаётся обязательным перед завершением реализации; результаты не считаются PASS.


## 14. Порядок реализации и wave traceability

Файловая полнота определяется этой матрицей; порядок исполнения определяется
execution-waves.md; tasks.md отражает только фактическое прохождение волн.
Эти роли не взаимозаменяемы.

Правила трассировки:

1. Каждый UPDATE/ADD runtime-файл должен иметь одну основную волну-владельца.
   Файл, который закономерно меняется в нескольких волнах (например,
   preflight.py или tz_common.py), должен быть явно указан в каждой такой
   карточке с разными ограниченными целями.
2. UPDATE/ADD test-файлы назначаются волне, поведение которой они проверяют.
   Focused tests выполняются внутри этой волны; полный набор — в W19.
3. VERIFY-файлы и тесты проверяются в первой волне, чьё поведение они
   непосредственно потребляют, либо в W19, если это интеграционная проверка.
4. GENERATED-файлы создаются только штатным генератором в назначенной волне.
   Ручные изменения зеркала запрещены.
5. RETAIN-файлы не включаются в implementation scope; их обоснование остаётся
   в соответствующей строке матрицы.
6. Если новая dependency затрагивает ранее завершённую волну, выполнение
   останавливается. Нельзя просто добавить файл в текущую волну: нужно
   обновить матрицу, execution-waves.md и tasks.md, пересчитать все
   downstream prerequisites и только затем продолжить.
7. Полная реализация остаётся одним OpenSpec change. Wave commits — это
   малые проверяемые checkpoints внутри одной ветки, а не отдельные
   отложенные implementation changes.
