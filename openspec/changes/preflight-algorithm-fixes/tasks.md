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
- [x] PF-03-2 exit-коды: 0 — чисто; 1 — required FAIL; 42 — перезапуск;
  неизвестный код в find_config — диагностика + INCOMPLETE (не 42).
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
- [x] PF-06-1 YAML-схема: required `source-set` (непустой при требовании
  Unica), каждый элемент — dict с name+type+path; разбор относительных путей
  относительно work folder; абсолютные — только если валидны.
- [x] PF-06-2 Запрет `..`-побегов за work folder; symlink/realpath — проверка
  реального пути; symlink-out → FAIL; отсутствие/тип — FAIL.
- [x] PF-06-3 Тесты: пустой список, относительный, абсолютный, `..`,
  symlink-out, missing dir, malformed YAML.

## PF-07: find_config — все выходные коды
- [x] PF-07-1 Документированная семантика каждого выходного кода; неизвестный
  код «не успех» → диагностика + INCOMPLETE/FAIL, не молча pass.
- [x] PF-07-2 Исключения процесса (старт, таймаут, битый stdout) → общая
  модель результата; не продолжаем при непреодолимом сбое критической
  проверки конфигурации.
- [x] PF-07-3 Тесты: по каждому коду + unknown.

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
- [x] А-3 Тесты изоляции Word COM (isolation): hang → TimeoutExpired ловится,
  родитель не висит; осиротевший PDF убирается после каждой неудачной попытки;
  обе рендереры упали → в сообщении причины обоих. Real Word COM на этой
  машине РАБОТАЕТ (Word 16.0, 32-bit, WOW6432Node) — проверено 2026-12: прямой
  тест COM (DispatchEx → Version 16.0), реальный экспорт DOCX→PDF через
  subprocess (engine=word-com, 1 страница, текст читаем). NOT VERIFIED → VERIFIED.
  Найденный дефект исправлен отдельным коммитом: Quit/Visible вызывались и на
  приписанном пользовательском Word — теперь Quit только для собственного
  экземпляра (GetActiveObject-first), Visible/DisplayAlerts — только для
  созданного; regression-тесты 3.4/3.5/3.6 (test_preflight_proc_cleanup.py).
