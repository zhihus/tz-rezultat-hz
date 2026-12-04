# Tasks: preflight-algorithm-fixes

TEST FIRST: красный тест → фикс → зелёный; зеркала + sync_check на каждый коммит.

## Общий контракт
- [x] 0.1 Модель результата `CheckResult` (status/required/platform/reason/
  recommendation/auto_fixed/recheck/lines) + функция финального вердикта.
- [x] 0.2 `_line()` остаётся форматтером; все проверки регистрируют результат
  в общем списке; main() агрегирует и возвращает детерминированный код.
- [x] 0.3 Исправить `check_layout.check_project()`: структурный результат +
  [OK] только при zero errors; main() префлайта учитывает его (контракт
  идентичен CLI-вызову).

## PF-01: платформо-применимость проверок
- [x] PF-01-1 Список платформ в deps.template.ru.yaml (`platforms:`) для каждой
  записи; `enabled: false` не может отключить обязательные записи (или
  явно пометить как исключение).
- [x] PF-01-2 Пропуск проверки на неподходящей платформе → статус
  NOT_APPLICABLE, а не тихий пропуск/SKIP; REQUIRED проверки текущей
  платформы выполняются полностью; pywin32/wscript/powershell/word COM —
  win-x64-only; pinned default без pywin32 на linux.
- [x] PF-01-3 Тесты: проверка на win-x64 vs linux-x64 (мокап `platform` +
  реальные проверки), bad platform-config detection.

## PF-02: полнота и целостность deps.yaml
- [x] PF-02-1 Валидация структуры: секции — списки записей; запись — объект
  с `name` (+опц. `enabled`/`platforms`/`required`); отсутствие секции или
  записи (обязательная) → FAIL; пустые секции — WARN только для
  необязательных; дубликаты — FAIL; неизвестные ключи/типы — FAIL с
  расположением; шаблон↔готовый файл — расхождения → FAIL.
- [x] PF-02-2 `enabled: false` недопустим для обязательных записей (если не
  разрешено спеком) → FAIL.
- [x] PF-02-3 Тесты: пустой файл, удалённая запись, дубликат, неверный тип,
  неизвестная запись, drift template/result.

## PF-03: единый итоговый вердикт
- [x] PF-03-1 main() собирает все CheckResult в общий список; required FAIL или
  INCOMPLETE → exit 1; иначе (нет required FAIL) → exit 0; exceptions →
  FAIL-строка для этой проверки, отчёт продолжается.
- [ ] PF-03-2 Exit codes Preflight: 0 (both phases ready), 1 (blocker or
  invalid phase/order), 2 (Phase A passed; Phase B deferred). Exit 42 is not
  used for Preflight/find_config restarts; description-gate exit 42 remains
  a separate contract.
- [x] PF-03-3 Тесты: exit-code matrix (пустой проект, FAIL обязательное,
  SKIP, NOT_APPLICABLE, WARN-only), report-contains-all-checks.

## PF-04: безопасность раскладки образцов
- [x] PF-04-1 Классификация только прямых файлов references/business|tech;
  исключения: архивные/temp/stray dirs; глубоко вложенные неизвестные —
  WARN, НЕ перемещать.
- [x] PF-04-2 Без перезаписи: коллизия имён → FAIL + ДЕЙСТВИЕ (решение
  пользователя), исходный файл не удалён.
- [x] PF-04-3 Проверка прав доступа и целевого пути; идемпотентность при
  повторном запуске; безопасность при частичном сбое (ничего не потеряно).
- [x] PF-04-4 Тесты: вложенный/архивный каталог, коллизия, повторный запуск.

## PF-05: Unica MCP — честная проверка
- [x] PF-05-1 enabledPlugins — проверка фактического включения (значение True),
  не только наличия; различение «не подключён» vs «неверная версия».
- [x] PF-05-2 Handshake не доказывает готовность индекса: handshake + первый
  unica_search (существующий прогрев) + отдельно — проверка инструментации
  через доступные операции; к v8project.yaml-зависимости — индекс.
- [x] PF-05-3 Обработка isError/исключений/пустых/битая ответов: INCOMPLETE,
  не PASS; отдельный статус no-connection vs no-runtime; network error vs
  local-install damage.
- [x] PF-05-4 Если харнесс не может проверить живую сессию → INCOMPLETE,
  НЕ PASS.
- [x] PF-05-5 Тесты по сценариям.

## PF-06: v8project.yaml и границы work folder
- [ ] PF-06-0 v8project.yaml — проверка Phase B (после unica.view); Phase A файл не требует; align with unica-initial-setup-process
- [x] PF-06-1 YAML-схема: required `source-set` (непустой при требовании
  Unica), каждый элемент — dict с name+type+path; разбор относительных путей
  относительно work folder; абсолютные — только если валидны.
- [x] PF-06-2 Запрет `..`-побегов за work folder; symlink/realpath — проверка
  реального пути; symlink-out → FAIL; отсутствие/тип — FAIL.
- [x] PF-06-3 Тесты: пустой список, относительный, абсолютный, `..`,
  symlink-out, missing dir, malformed YAML.

## PF-07: find_config — все выходные коды
- [ ] PF-07-1 find_config exit codes: 0 success; 1 PyYAML missing; 2 invalid
  path/workdir; 3 no unambiguous association (WARN + user selection before
  project-specific work); 4 internal error; unknown → FAIL/INCOMPLETE.
- [x] PF-07-2 Исключения процесса (старт, таймаут, битый stdout) → общая
  модель результата; не продолжаем при непреодолимом сбое критической
  проверки конфигурации.
- [x] PF-07-3 Тесты: по каждому коду + unknown.
- [ ] PF-07-4 Изменение v8project.yaml стадией агента (не find_config) — не безусловный рестарт: минимальная реакция per preflight-restart-check; find_config — Phase B; тест на изменение конфигурации без раннего рестарта

## PF-08: grilling — единое местоположение (Bootstrap ↔ Preflight)
- [x] PF-08-1 Единый источник истины: `<runtime>/<ver>/grilling` (из манифеста
  Bootstrap + active version), `full` vs `no-grilling` — честно по `install.mode`.
- [x] PF-08-2 Preflight проверяет компонент в рантайме (не foreign copy в
  .zcode/skills); grilling_status → ok/absent/invalid; full → fail,
  no-grilling/unknown → warn.
- [x] PF-08-3 Тесты: full runtime, missing component, corrupted component,
  old manifest, no-grilling.

## PF-09: целостность format-agent
- [x] PF-09-1 Единый механизм сверки (состав + контент-хэш/пин) в Preflight
  (как в Bootstrap: verify_format_agent), а не существование каталога.
- [x] PF-09-2 Отличие missing vs corrupted vs outdated version.
- [x] PF-09-3 Тесты: corruption, incomplete install, outdated, valid.

## PF-10: установленный скилл — минимальное составное ядро
- [x] PF-10-1 `_skill_check` проверяет минимально необходимый состав (SKILL.md
  + критичные файлы), а не только наличие SKILL.md; отличие bundle/active
  install/foreign copy; deтечка stale copy.
- [x] PF-10-2 Тесты по составу.

## PF-11: реальный рендер-пробный прогон
- [x] PF-11-1 safe trial render в изолированном temp dir: создать минимальный
  DOCX (python-docx), сохранить, открыть обратно, конвертировать в PDF;
  проверить существование + непустоту + читаемость PDF.
- [x] PF-11-2 Word COM (основной рендер) + LibreOffice (fallback); отсутствие
  одного не блокирует, если другой работает; отсутствие ОБОИХ → FAIL;
  корректное закрытие COM-объектов и временных файлов.
- [x] PF-11-3 Тесты с изолированными temp dir + mocks для Word/LO.

## PF-12: сеть отдельно от локального состояния
- [x] PF-12-1 Разделение: local-state check (кэш/рантайм/манифест) — отдельно;
  network check — отдельно; no-network НЕ значит FAIL, если локальный рантайм
  готов и докачка не нужна.
- [x] PF-12-2 Если сеть требуется для обязательно действия (докачка рантайма) —
  точный блокирующий ДЕЙСТВИЕ; докачка — только через живой прокси.
- [x] PF-12-3 Тесты по сценариям.

## PF-13: robust YAML в check_projects
- [x] PF-13-1 Проверка типа/структуры на всех уровнях; syntax error → FAIL;
  отсутствие обязательных ключей → FAIL; известные ключи — OK; неизвестные —
  WARN; preserve file/field info.
- [x] PF-13-2 Никогда не падает весь preflight без диагностики.
- [x] PF-13-3 Тесты.

## PF-14: check_layout — структурный контракт
- [x] PF-14-1 `check_project()` возвращает структурированный результат; [OK]
  ТОЛЬКО при zero errors; Preflight учитывает результат (не печатает OK).
- [x] PF-14-2 Эквивалентность прямого вызова CLI и вызова из Preflight
  (одинаковые вердикты и exit-код).
- [x] PF-14-3 Тесты.

## Обновление контракта
- [x] 3.1 SKILL.md: обновить описание preflight (статусы, итоговый вердикт,
  exit-коды, платформо-применимость); зеркала.
- [x] 3.2 Полный suite; зеркала + sync_check «чисто»; коммиты (по одной группе).

## Аудит preflight для публикации (2026-12) — новые находки
- [x] А-1 Классификация статусов в run_all.py: строка «ИТОГ» с явным
  INCOMPLETE/SKIP больше не маскируется под PASS; excluded-тесты в quick-режиме
  попадают в счёт «NOT RUN» (а не теряются); итоговая строгость — fail >
  incomplete > skip > pass. Замена проверок тестового раннера
  (tests/test_run_all_verdict.py). До: PASS=91/FAIL=3 маскировал реальную
  неопределённость.
- [x] А-2 Preflight-уровневые тесты PF-08/PF-09/PF-12 (не только Bootstrap):
  grilling — full/absent/invalid/old-manifest/no-grilling/resolve-error;
  format-agent — dst valid/corrupted (не перезаписывается)/no-manifest/
  no-source/install-from-runtime/idempotent; PF-12 — ready+no-network
  (сеть не вызывается, incl. .partial)/missing+proxied+prefetch-ok/fail/
  missing+no-proxy без prefetch.
- [x] А-3 Word COM изоляция от пользовательского Word: приписка к пользовательскому
  экземпляру запрещена (GetActiveObject не используется НИКОГДА). Preflight и
  verify_template.py всегда создают собственный экземпляр через DispatchEx;
  Visible/DisplayAlerts — только для собственного; только документы, открытые
  самим тестом, закрываются (Close(False) в finally, никакие сохранения);
  Quit() — только для собственного экземпляра, в finally, ошибка Quit не
  маскирует исходную ошибку рендера (приоритет: launch → render → close → quit);
  tmp-каталог стирается в finally. Regression-тесты 3.4–3.10
  (test_preflight_proc_cleanup.py): изоляция (GetActiveObject отсутствует →
  экземпляр создан, Quit ровно один раз, документ закрыт, Visible выставлен),
  Visible-error swallowed, open-error (Quit всё равно, документ не закрыт),
  render-error (документ закрыт, Quit вызван), close-error не маскирует
  исходную ошибку (сообщение о рендере сохраняется), quit-error диагностируется
  (без [OK]). Real-test 2026-12-03: preflight check_word_com = OK; реальный
  render_to_pdf из отдельного temp DOCX (engine=word-com, 1 страница, текст
  читаем через pymupdf, tmp очищен); ни одного winword.exe не осталось.
- [x] А-4 Полная изоляция: subprocess-путь (verify_template) + Preflight-уровень.
  А-4.1 Subprocess-рендер (verify_template): DispatchEx-only, без GetActiveObject;
  outer try/except → `RENDER_ERROR:` в stderr + sys.exit(1); inner finally →
  `CLOSE_ERROR:` + doc.Close(False); Quit в finally → `QUIT_ERROR:` + exit(2)
  (диагностика не маскирует PDF-результат, но и не молчит); CoUninitialize.
  А-4.2 Свойство изоляции в тестах: subprocess-тест 7 — два конкурентных
  независимых рендера (threads, отдельные tmp-файлы) не конфликтуют;
  тест 8 — реальный ребёнок (sleep) с timeout=1 → процесс убит
  (elapsed < 30s), оркестр PDF не осиротел. A-4.3: CI не должен закрывать
  пользовательский Word/процессы winword.exe. Неизменно: close лишних
  процессов пользователю никогда не разрешается.
  Верифицировано 2026-12-03: тест_render_isolate 8/8 (включая конкурентные
  рендеры и реальный timeout-ребёнок), тест_preflight_proc_cleanup 30/30,
  полный регресс run_all.py --mode regression: PASS=97/FAIL=0 (184.0s).

## Final contract alignment

- [ ] Align tests and implementation plan with the declaration-only deps schema,
  pre-Phase-A integrity check and two explicit phase invocations.
- [ ] Remove Preflight/find_config exit 42 and test Preflight exits 0/1/2:
  0 = both phases ready; 1 = blocker/invalid order; 2 = Phase A passed, Phase B deferred.
  Restart actions are diagnostics, not a process exit-code namespace;
  check_description exit 42 remains a separate description-only contract.
