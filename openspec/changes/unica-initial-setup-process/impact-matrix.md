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
2. Phase A: все применимые host-level проверки. Unica проверяется только на уровне пакета, рантайма, handshake и транспорта активной сессии. Workspace-вызовы на этой фазе запрещены.
3. Первый живой workspace-вызов — unica.view {}. Он подтверждает workspace root и фактические source sets: имя, тип, путь, формат и доступные evidence.
4. Внутри Phase B: однократная ассоциация/выбор проекта через find_config.py; создание/обновление v8project.yaml только агентом по фактическим данным unica.view; подготовка Git и разрешённых policy-файлов; повторный unica.view {} для сверки workspace/source sets с ожидаемым состоянием.
5. После подготовки — финальный read-only preflight.py --phase B. Он проверяет подготовленные артефакты и все Phase B зависимости, но не повторяет мутационные действия.
6. Только после успешного Phase B — первый индексирующий вызов unica.search; ожидание по актуальной схеме native MCP Tasks или task-result operation с сохранением исходного taskId; конечный локальный backoff для dependencyPending/indexing; затем контрольный поиск по заведомо существующему BSL-символу, полученному из фактически прочитанного модуля.
7. Затем — полный unica.check {} со всеми страницами до page.stoppedBy: complete; проверяются все checks/diagnostics, отдельно ready и repositoryReady; после — контрольное чтение метаданных через Unica.
8. Только после успешных стадий 2–10 разрешены описание доработки, DESCRIPTION GATE, полный скан, исследование и вопросы по содержанию. До этого допустимы только необходимые операционные вопросы о корне workspace и путях исходников.

### 1.2 Внутренний порядок аналитического процесса после готовности Unica

После стадии 10 порядок должен быть однозначным и одинаковым во всех инструкциях:
1. Запросить и сохранить исходное описание доработки (§1).
2. Выполнить check_description.py; продолжить только при exit 0. Exit 42 означает только отсутствие/непригодность описания и предписание запросить/исправить его. Это не сигнал перезапуска Harness.
3. После exit 0 выполнить полный скан и глубокое исследование конфигурации через готовую Unica.
4. Провести Self-Grill после исследования; первый вопрос отправляется сразу после согласия пользователя.
5. Провести content megapack и проверку согласованности ответов; уточняющие вопросы разрешены только для конкретных противоречий.
6. Запросить подтверждение §6. До подтверждения написание ТЗ запрещено.

При новой сессии: check_progress.py первым; затем Phase A/session-bound checks, unica.view {} и контрольный поиск. Персистентный прогресс не является сертификатом живой MCP-сессии или RAM-индекса.

### 1.3 Samples pack

Samples pack выполняется один раз в конце Step 3, после подтверждения/классификации набора образцов и до Step 4 (extract_spec). Он фиксирует подтверждённый набор образцов, код ТЗ, PII mode и область шаблона. Уже известные значения повторно не спрашиваются. Новый код ТЗ не выводится из имён образцов. Step 5 использует сохранённые ответы и не повторяет пакет. PII mode фиксируется до любого извлечения образцов.

### 1.4 Коды и статусы

- Preflight: exit 0 — обе фазы пройдены; exit 1 — блокирующая ошибка или неверный порядок; exit 2 — Phase A пройдена, Phase B ещё отложена.
- find_config.py: 0 — ассоциация найдена/зарегистрирована; 1 — отсутствует обязательный PyYAML; 2 — некорректный/недоступный вход; 3 — нет однозначной ассоциации, WARN и ожидание выбора проекта; 4 — внутренняя ошибка. Скрипт не создаёт/не исправляет v8project.yaml.
- Exit 42 удаляется из Preflight и find_config.py. Exit 42 у check_description.py сохраняется только для отдельного сценария запроса/повторного ввода описания.
- DEFERRED не является PASS, SKIP или готовностью. Required applicable FAIL/INCOMPLETE блокирует; optional failure остаётся WARN; несовпадающая платформа — NOT_APPLICABLE; обязательная отключённая запись — FAIL.
- Экспорт/локальный скан не заменяют первоначальное обнаружение, индексацию, контрольный поиск или начальный unica.check. Research-by-export допустим только в последующей обычной фазе после успешной первоначальной подготовки и с явной пометкой происхождения данных.
- Невозможность доказать соответствие source inventory и индексного snapshot — INCOMPLETE, не выдуманный PASS.

## 2. Текущая OpenSpec change и базовые спецификации

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| openspec/changes/unica-initial-setup-process/proposal.md | UPDATE | Содержит 11 стадий, Phase A/B, полный список связанных active changes и ссылку на эту матрицу как источник полноты файлового воздействия. | What Changes, Related changes и Impact перечисляют все строки матрицы. |
| openspec/changes/unica-initial-setup-process/design.md | UPDATE | Фиксирует матрицу как итеративный реестр: инвентаризация → самопроверка → повторный поиск оставшихся файлов → добавление находок → повторная самопроверка. | Decisions и Migration Plan не противоречат протоколу разделов 8–9. |
| openspec/changes/unica-initial-setup-process/tasks.md | UPDATE | Содержит отдельные задачи построения матрицы, проверки каждой строки, повторного полного обхода и добавления всех новых находок. | Нет задачи «обновить документы» без точных путей и критериев. |
| openspec/changes/unica-initial-setup-process/impact-matrix.md | ADD | Нормативная построчная карта файлов, целевого поведения и проверки. | Самопроверка разделами 8–9; пути сверены с Git tree. |
| openspec/changes/unica-initial-setup-process/specs/unica-initial-setup/spec.md | UPDATE | Уточняет порядок Stage 11: описание → description gate → полный скан/research → Self-Grill → content megapack → consistency check → §6. Содержит обязательное требование к полноте матрицы. | Сверить с description-gate, research-phase, question packs и process-flow. |
| openspec/changes/unica-initial-setup-process/specs/preflight-integration/spec.md | UPDATE | Содержит полный A/B inventory для всех зависимостей, same-run handoff, read-only Phase B dispatch, статусы DEFERRED/INCOMPLETE и границы Unica. | Каждая строка deps template назначена фазе; старые проверки не потеряны и не ослаблены. |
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
| openspec/changes/integrate-analyst-methodology/specs/research-phase/spec.md | UPDATE | Deep Research после полной Unica readiness и полного скана; Self-Grill после исследования. Export fallback запрещён для первоначальной discovery/index/check, разрешён только в последующем обычном Deep Research с пометкой. | Порядок Stage 10 → description → scan → research → grill; одинаковое определение initial/normal режима. |
| openspec/changes/self-grill-immediate-question/specs/analyst-dialog/spec.md | UPDATE | Немедленный первый вопрос сохраняется, но согласие на Grill запрашивается только после Stage 10 и Deep Research; вопрос отправляется сразу после «Да». | Пул готов только после research; нет паузы после согласия. |
| openspec/changes/answer-consistency-check/specs/analyst-dialog/spec.md | UPDATE | Проверка ответов выполняется после research/content megapack, до §6 и только после полной Unica readiness. Сверка — с фактическими данными. | Запрет вопросов/анализа до Stage 10 и тесты противоречий. |
| openspec/changes/question-packs-batching/specs/question-packs/spec.md | UPDATE | Content pack перед §6; samples pack один раз в конце Step 3 до extract, не в Step 5; map pack и исключения сохраняются; content questions только после Stage 10. | Проверки фиксированных точек и отсутствия повторных вопросов. |
| openspec/changes/question-necessity-gate/specs/question-lint/spec.md | UPDATE | Журнал вопросов проверяется после разрешённой аналитической фазы и до §6; утверждения об отсутствии в конфигурации требуют доказуемой глубины исследования. | Сценарии без readiness и с подтверждённым/неподтверждённым источником. |
| openspec/changes/fix-publication-defects/specs/preflight-gate/spec.md | UPDATE | WARN о прямой сети относится только к необязательной network probe; не скрывает FAIL/INCOMPLETE обязательного plugin/runtime/handshake/session transport. | Недоступный прямой HTTPS + рабочий транспорт = WARN; обязательный транспорт fail = blocker. |
| openspec/changes/run-59-fixes/specs/pipeline-scripts/spec.md | UPDATE | cf/cfe path guard относится к Phase B после workspace/project selection; не выполняется до view и не заменяет source-set evidence/v8project validation. Требования --pii и check_description --text сохраняются. | Фаза path guard и проброс PII до extract/build. |
| openspec/changes/fix-run-59-defects/specs/pipeline-gates/spec.md | VERIFY | Extract/lint/map rules сохраняются и запускаются только на своих производственных шагах; не задают startup sequence. | Все G-rules проходят после process gate changes. |
| openspec/changes/run-59-fixes/specs/skill-rules/spec.md | VERIFY | Структура ТЗ и нумерация версии остаются независимы от 11 setup stages; Step 5 — production step, который использует saved samples pack. | Нет путаницы Stage 5 setup и Step 5 template build. |
| openspec/changes/public-repo-scope/specs/public-distribution/spec.md | VERIFY | Matrix остаётся tracked OpenSpec source и не попадает в user-facing release package; общая публикационная политика не меняется. | Tracking scope, privacy gate и release allowlist. |
| openspec/changes/synthetic-samples/specs/sample-handling/spec.md | VERIFY | Synthetic fixtures, golden sample slot и запрет реальных клиентских образцов сохраняются; Step 3 handoff не переносит user samples в public repo. | PII handling, sample slots and no-PII checks. |

Proposal/design/tasks перечисленных соседних changes просматриваются на устаревшие операционные описания. Менять их только при конкретном конфликте; историческая мотивация и независимые требования сохраняются. Capability specs build-spec, extract-spec и lint-gates внутри fix-pipeline-live-run-defects относятся к обработке документов: оставить неизменными, если не содержат зависимостей от startup order, question timing или Unica readiness.

## 4. Канонический runtime и конфигурация

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| .zcode/skills/tz-rezultat-hz/scripts/preflight.py | UPDATE | Phase A/B orchestration; все прежние проверки сохранены; Phase A не вызывает workspace operations; Phase B read-only после prep; same-run handoff; exits 0/1/2; exit 42 restart path удалён; индексная готовность не заявляется. | Полный check-function inventory; порядок, verdict, handoff и exit tests. |
| .zcode/skills/tz-rezultat-hz/scripts/find_config.py | UPDATE | Только project association/selection и projects.yaml; не подтверждает source-set discovery; не создаёт/исправляет v8project.yaml; не инициирует restart; exits 0/1/2/3/4. | Каждый exit code; ambiguous selection; проверка отсутствия side effect в v8project. |
| .zcode/skills/tz-rezultat-hz/scripts/check_progress.py | UPDATE | Durable stages сверяются с артефактами/fingerprints; resume начинается с него, но он не подтверждает MCP connection/RAM index/control search. Source inventory не подменяется Git tracked diff. | New session, changed/untracked BSL file, legacy progress without fingerprints. |
| .zcode/skills/tz-rezultat-hz/scripts/tz_common.py | UPDATE | Общие helpers versioned fingerprints, Git/source inventory digest и ephemeral Phase A handoff; не сохраняются file contents, credentials, raw paths и полный source file list. | Deterministic digest, privacy, expiry, tamper/cross-workspace rejection. |
| .zcode/skills/tz-rezultat-hz/scripts/gen_deps.py | UPDATE | Генерирует stable id/name/phase/required/enabled/platforms в порядке template; invalid/duplicate phase/id не принимаются. | Детерминированная генерация и parity с template. |
| .zcode/skills/tz-rezultat-hz/references/deps.template.ru.yaml | UPDATE | Все зависимости назначены A/B по входным данным проверки: host dependencies — A; project/workspace/sample/Git/v8project — B. Requiredness/platforms сохраняются. | Построчное сопоставление всех прежних checks с preflight-integration. |
| .zcode/skills/tz-rezultat-hz/references/deps.yaml | GENERATED | Generated registry отражает template, содержит phase и stable ids; вручную не редактируется. | Regenerate и полное structural equality. |
| .zcode/skills/tz-rezultat-hz/scripts/check_description.py | ADD | Проверяет описание после Stage 10; поддерживает --work и --text по активному контракту; exit 42 только при отсутствующем/placeholder описании, 0 — valid; не вызывает restart. | CLI/unit tests: absent, placeholder, min length, valid text, encoding, work path. |
| .zcode/skills/tz-rezultat-hz/scripts/find_samples.py | UPDATE | Поиск/классификация образцов в Step 3; finding candidates отделён от подтверждения пользователем; подтверждённый набор сохраняется для Step 4. | Filter/classification tests; неподтверждённые образцы не передаются в extract. |
| .zcode/skills/tz-rezultat-hz/scripts/init_project.py | UPDATE | Сохраняет только подтверждённые sample set, код, PII mode и template scope; не выводит новый код из имён образцов и не теряет уже известные решения. | Layout/new-TZ tests и persistence/no-duplicate tests. |
| .zcode/skills/tz-rezultat-hz/scripts/tz_tool.py | UPDATE | Передаёт подтверждённый PII mode в extract_spec; progress records соответствуют Step 3/4/5; Step 5 не инициирует samples pack повторно. | CLI args, progress record и no-repeat tests. |
| .zcode/skills/tz-rezultat-hz/scripts/extract_spec.py | UPDATE | Не запускает extract без подтверждённого sample set и PII mode; sanitize/keep остаётся детерминированным; код ТЗ не выводится из имени sample. | PII/missing mode/single/multiple samples regression. |
| .zcode/skills/tz-rezultat-hz/scripts/user_messages.py | UPDATE | Различает Phase A failure, Phase B pending/failure, ambiguous project selection, description invalid и Unica readiness. Нет сообщения о restart только из-за v8project change; exit 42 не смешивается с description gate. | Message protocol и статусы/действия пользователя совпадают. |
| .zcode/skills/tz-rezultat-hz/scripts/README.md | UPDATE | Описывает Phase A/B CLI, find_config association-only, отдельную v8project preparation после view, status/exits, readiness tail и Step 3 pack. | Каждое CLI утверждение сверено с кодом и спецификацией. |
| .zcode/skills/tz-rezultat-hz/bootstrap.py | VERIFY | Python runtime install/check остаётся отдельным; меняется только при доказанной зависимости от нового Preflight CLI/phase contract. | Bootstrap tests; независимость exit semantics. |
| .zcode/skills/tz-rezultat-hz/bootstrap.ps1 | VERIFY | Windows transactional install сохраняется; не заявляет Unica workspace/index readiness и не использует Preflight exit semantics. | Wrapper tests and parity with bootstrap.py. |
| .zcode/skills/tz-rezultat-hz/bootstrap.sh | VERIFY | Linux transactional install сохраняется; не заявляет Unica workspace/index readiness и не использует Preflight exit semantics. | Wrapper tests and parity with bootstrap.py. |

## 5. Канонические инструкции и пользовательские документы

| Файл | Статус | Целевое содержание | Проверка |
|---|---|---|---|
| .zcode/skills/tz-rezultat-hz/SKILL.md | UPDATE | 11-stage setup, A/B, допустимые вопросы, readiness/stop rules; Step 3 pack before extract; Step 5 reuse; Preflight не запускает find_config internally. | Contract tests for sequence and obsolete phrases. |
| .zcode/skills/tz-rezultat-hz/references/process.md | UPDATE | Steps 1–8; Step 1 содержит setup flow; Step 2 только после Stage 10; Step 3 включает samples pack; Step 4 — extract. | Titles/order match SKILL and Russian mirror. |
| .zcode/skills/tz-rezultat-hz/references/step-protocol.ru.md | UPDATE | Все команды/роли/переходы соответствуют 11 setup stages; samples pack не повторяется на Step 5; no analysis before readiness. | Every script/exit/status matches implementation. |
| .zcode/skills/tz-rezultat-hz/references/unica-setup.ru.md | UPDATE | Удалены pinned 0.13.0, auto-v8project из find_config, обязательный restart, фиксированные 7s/900s/2×7s и fallback на initial readiness. Описаны actual runtime manifest, Phase A/B, view → prep → final B → search → check → metadata. | Stale phrase scan and current tool schema cross-check. |
| .zcode/skills/tz-rezultat-hz/references/question-packs.ru.md | UPDATE | Verbatim wording сохранена; §1 только после Stage 10; content pack after scan/research/grill; samples pack Step 3 before extract; Step 5 не повторяет пакет; сохраняются code/PII/scope answers. | Verbatim sections untouched; placement tests. |
| .zcode/skills/tz-rezultat-hz/references/zcode-harness.ru.md | UPDATE | Question tool contract действует на разрешённой аналитической фазе; до Stage 10 только operational questions; Phase A evidence не выводится из неподтверждённого session ID/tool pool. | Cross-check с Phase A evidence и timing вопросов. |
| docs/process-ru.md | UPDATE | Пользовательские Steps без script internals; Step 1 не обещает index build сразу после preflight; Step 2 только после полной readiness; samples pack конец Step 3 до extraction. | Номера/названия совпадают с process.md. |
| docs/code-review/preflight-fix-spec.md | UPDATE | Активный checklist отражает A/B, exits 0/1/2, association-only find_config, no forced restart и новые проверки; не требует старого внешнего контракта 0/42. | Нет актуальных инструкций, противоречащих OpenSpec. |
| README.md | VERIFY | Краткое описание продукта сохраняется; старый порядок подготовки не описывается. Если добавляется setup summary, он соответствует 11 стадиям. | Проверка пользовательских утверждений и ссылок на SKILL. |
| README.ru.md | VERIFY | Русское описание не обещает начать с вопросов и не считает handshake готовностью Unica. | Смысловой паритет с README.md. |
| llms.txt | UPDATE | Убирает «goal question first» до setup и ошибочное представление о v8project; кратко фиксирует 11-stage init, readiness gate и Step 3 pack. | Проверка Process outline и всех путей/ссылок. |
| AGENTS.md | RETAIN | Общие правила разработки/OpenSpec/Git/mirror не задают runtime-порядок Unica. | Ручная проверка отсутствия operational claims. |
| docs/development-and-publication-policy.md | RETAIN | Политика публикации не описывает запуск Unica. | Проверка отсутствия старого процесса. |
| docs/project-boundaries-and-publication.md | RETAIN | Границы публикации не описывают запуск Unica. | Проверка отсутствия старого процесса. |
| PUBLISHING.md | RETAIN | Release procedure не меняет runtime flow; matrix не включается в release ZIP. | Проверка package source/allowlist. |
| docs/code-review/preflight-review-2026-12-02.md | RETAIN | Датированный review — историческое свидетельство, не актуальная инструкция. | Не переписывать; ссылки помечать как historical. |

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
| конвейер/user_messages.py | GENERATED | Зеркало user message catalogue. | Hash parity + protocol tests. |
| tests/run_all.py | UPDATE | Все новые contract tests попадают в regression/full; quick mode не скрывает отсутствие запуска phase/process tests. | Проверить discovery, режимы, статусы и CI invocation. |
| tests/run_tests.py | VERIFY | Golden DOCX tests остаются sample-dependent и не подменяют startup/process regression tests. | Проверить SKIP/INCOMPLETE и изоляцию sample slot. |
| scripts/build_release.py | VERIFY | Все tracked skill files, включая новый check_description.py, входят в curated ZIP; OpenSpec matrix и dev-only files не входят. | Build-release tests и содержимое ZIP. |
| .github/workflows/ci.yml | VERIFY | CI запускает новые детерминированные contract tests либо явно фиксируется причина локального запуска. Не считать их CI-validated, если workflow их не запускает. | Проверить реальные CI steps, зависимости и команду. |
| .github/workflows/release.yml | VERIFY | Release использует curated package и не публикует OpenSpec/dev-only matrix. | Сверить release allowlist/build-release tests. |

## 7. Regression tests

Тест обновляется, если он фиксирует старый контракт; он не удаляется без эквивалентного покрытия. VERIFY означает, что проверка обязательна даже при отсутствии изменения.

| Файл | Статус | Требуемое покрытие / проверка |
|---|---|---|
| tests/test_preflight_main.py | UPDATE | Entry point, phase args, aggregate verdict, exits 0/1/2. |
| tests/test_preflight_order.py | UPDATE | check_write → Phase A → view → Phase B prep → final read-only B → search; no workspace probe in A. |
| tests/test_preflight_deps.py | UPDATE | Full dependency inventory, phase mapping, DEFERRED/SKIP/NOT_APPLICABLE/required disabled. |
| tests/test_preflight_unica.py | UPDATE | Unica Phase A transport only; no index/workspace readiness claim. |
| tests/test_preflight_restart.py | UPDATE | No restart on v8project; reconnect only on proven mismatch/link failure. |
| tests/test_preflight_unica_index.py | UPDATE | Search only after final B; known control symbol; no false ready. |
| tests/test_preflight_unica_mcp.py | UPDATE | Active-session evidence; initialize alone is insufficient. |
| tests/test_preflight_unica_pf12.py | UPDATE | Phase order, handoff, structured results and full report. |
| tests/test_preflight_proc_cleanup.py | VERIFY | Child process cleanup/resource safety preserved. |
| tests/test_preflight_harness.py | UPDATE | ZCode/non-ZCode evidence; no inference from missing session ID. |
| tests/test_preflight_skills.py | VERIFY | Skill-integrity checks remain full-depth Phase A checks. |
| tests/test_preflight_extras.py | VERIFY | Optional/OS checks remain correctly classified. |
| tests/test_preflight_gen_py.py | VERIFY | Dependency generation/runtime probes remain covered. |
| tests/test_preflight_format_agent.py | VERIFY | format-agent integrity remains Phase A. |
| tests/test_preflight_grilling.py | VERIFY | grilling remains Phase A with requiredness preserved. |
| tests/test_preflight_libreoffice.py | VERIFY | Renderer probe remains Phase A with optionality preserved. |
| tests/test_preflight_soffice.py | VERIFY | Renderer detection matches aggregate verdict. |
| tests/test_check_write.py | UPDATE | Write guard precedes every dependent expensive/external check. |
| tests/test_check_projects.py | UPDATE | Project association/manifest check in B; no implicit v8project generation. |
| tests/test_proxy_host_port.py | VERIFY | Registry proxy parser remains correct. |
| tests/test_proxy_scheme.py | VERIFY | Proxy schemes and transport diagnostics remain correct. |
| tests/test_unica_first_call_order.py | UPDATE | First live view; final B before first search. |
| tests/test_unica_session_check.py | UPDATE | Active-session identity/evidence; reconnect only on failure. |
| tests/test_unica_no_false_ready.py | UPDATE | Handshake/view/search/check/metadata are not conflated. |
| tests/test_unica_probe_verdict.py | UPDATE | Empty/error/pending/valid outcomes. |
| tests/test_unica_warmup_verdict.py | UPDATE | Current task contract, same taskId and bounded wait. |
| tests/test_unica_mcp_config.py | VERIFY | Package identity and active MCP config remain verified. |
| tests/test_find_config_exitcodes.py | UPDATE | Exit 0/1/2/3/4 and selection pause. |
| tests/test_find_config_restart.py | UPDATE | No v8project generation and no exit 42/restart. |
| tests/test_check_progress.py | UPDATE | Durable state vs live readiness; fingerprints and changed artifacts. |
| tests/test_progress_hooks.py | UPDATE | Only owning scripts write durable progress; live readiness never persisted. |
| tests/test_process_contract.py | UPDATE | Exact startup/production step order; obsolete claims rejected. |
| tests/test_question_packs_contract.py | UPDATE | §1/content questions after readiness; Step3 samples pack before Step4; no Step5 repeat. |
| tests/test_init_project_new_tz.py | UPDATE | New code not inferred from sample filename; explicit code persists. |
| tests/test_init_project_layout.py | UPDATE | Confirmed sample set and pack state persist. |
| tests/test_find_samples_type.py | UPDATE | Candidate classification is not user confirmation. |
| tests/test_samples_layout.py | UPDATE | Sample layout/confirmation validated in Phase B/Step3. |
| tests/test_runtime_dependencies.py | VERIFY | Pinned imports and runtime probes preserved in Phase A. |
| tests/test_user_message_protocol.py | UPDATE | Phase, selection, description and blockers map to correct user messages. |
| tests/test_sync_check.py | UPDATE | Each changed canonical file has matching mirror. |
| tests/test_sync_single_install.py | VERIFY | One installed skill copy and mirror discipline preserved. |
| tests/test_run_all_verdict.py | VERIFY | SKIP/INCOMPLETE cannot become false PASS. |
| tests/test_build_release.py | UPDATE | New canonical script packaged; OpenSpec matrix/dev-only files excluded. |
| tests/test_bootstrap.py | VERIFY | Bootstrap remains independent of Preflight exits. |
| tests/test_bootstrap_ps1.py | VERIFY | Windows wrapper remains independent of Preflight exits. |
| tests/test_no_pii.py | VERIFY | Matrix/docs/config contain no customer/personal data; PII policy preserved. |
| tests/test_description_gate.py | ADD | Missing/placeholder/valid description, --text, exit 42, no restart side effect. |
| tests/test_preflight_phase_handoff.py | ADD | Same-run identity, expiry, corruption, changed context and A→B transition. |
| tests/test_source_inventory_fingerprint.py | ADD | Tracked/untracked/ignored source add/delete/rename/content change and unverifiable snapshot. |
| tests/test_samples_pack_handoff.py | ADD | Single Step3 pack, persistence, PII-before-extract, no Step5 duplicate. |
| tests/test_documentation_parity.py | ADD | Canonical instructions/OpenSpec do not reintroduce old order/status wording. |

## 8. Full-repository second-pass sweep

После первичного заполнения матрицы проверяются, а не исключаются автоматически:

1. Все оставшиеся файлы дерева репозитория (609 tree entries на HEAD 0e05f09e4790d58fa766c35a765a8bb11c7cf99a): все openspec/changes/* proposal/design/tasks/specs, базовые openspec/specs, scripts, references, docs, root context, tests, workflows and release tooling.
2. Все ссылки, вызовы и импорты затронутых функций: preflight.py, find_config.py, check_progress.py, gen_deps.py, init_project.py, find_samples.py, tz_tool.py, extract_spec.py, record_progress, check_description.py; CLI wrappers, task runners, generation/sync scripts.
3. Все устаревшие маркеры: unica.search как первый живой вызов; find_config внутри Preflight/создаёт v8project; exit 42 как restart; fixed 7s/900s/2×7s; export fallback до initial readiness; samples pack в Step 5; новый code из sample filename; вопросы/scan до Stage 10.
4. Generated/packaged paths: конвейер/, references/deps.yaml, curated release ZIP, CI and test aggregators.
5. Все active OpenSpec proposal/design/tasks/specs просматриваются на устаревшие нормативные утверждения. Archived changes и dated review reports только классифицируются как historical и не редактируются.

Правило добавления: если проход находит новый файл с прямым вызовом изменяемого поведения, текущей инструкцией, тестовым контрактом, generation/mirror/package dependency или нормативным OpenSpec утверждением, он добавляется в матрицу с точным target behavior и verification. После добавления разделы 8 и 9 проходятся заново. Проход закрывается только если повторный поиск не обнаруживает новых файлов.

## 9. Самопроверка матрицы и критерии закрытия

- [ ] Каждый путь существует на branch HEAD либо явно отмечен ADD.
- [ ] Для каждой UPDATE/ADD строки заданы конкретное поведение и проверка; нет формулировок «обновить согласно новой логике» без деталей.
- [ ] Каждая canonical/generated пара связана с генератором и parity test.
- [ ] Для каждого изменяемого runtime API/CLI перечислены callers, инструкции, тесты, wrappers и user messages.
- [ ] Все active OpenSpec требования о startup order, Phase A/B, readiness, progress/resume, description/research/questions/samples согласованы.
- [ ] Exit 42 у description gate отделён от удалённого restart exit 42 у Preflight/find_config.
- [ ] Поиск по устаревшим маркерам выполнен; каждое совпадение входит в матрицу или обоснованно RETAIN.
- [ ] Каждая VERIFY/RETAIN строка имеет обоснование и конкретную проверку.
- [ ] После каждой новой строки повторно проверена вся матрица, а не только новый элемент.
- [ ] До завершения нормативной матрицы и её согласованности не меняются runtime, tests, docs или mirrors.

## 10. Проверенные границы первичного обхода

Содержимое просмотрено у текущих proposal/design/tasks и двух capability specs; preflight.py, find_config.py, check_progress.py, gen_deps.py, init_project.py, find_samples.py, tz_tool.py, extract_spec.py, tz_common.py, user_messages.py; canonical SKILL/references/scripts README; docs/process-ru.md, docs/code-review/preflight-fix-spec.md, README.md, README.ru.md, llms.txt, AGENTS.md; конвейер mirrors; test runner, CI/release workflow, build_release; связанные active OpenSpec specs из раздела 3 и base OpenSpec из раздела 2.

Эта отметка фиксирует фактически просмотренные области, но не заменяет повторный поиск по остальному дереву и не означает, что runtime, tests или документация уже изменены.
