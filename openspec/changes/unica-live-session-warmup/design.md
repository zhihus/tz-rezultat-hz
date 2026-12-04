# Design: unica-live-session-warmup

## Факты окружения (проверено 2026-12-03, сессия sess_90bebbbb)

1. **Запуск.** `~/.zcode/cli/config.json` → `mcp.servers.unica`:
   command = прямой путь к `unica.exe` в runtime-кэше
   (`~/.zcode/cli/plugins/data/unica@unica/runtimes/unica/0.13.0--<sha>/win-x64/bin/win-x64/unica.exe`),
   env: `UNICA_PROVIDER_STATE_DIR`, `UNICA_RUNTIME_CACHE_DIR`. Bootstrap-слой
   в запуске НЕТ. ZCode стартует `unica.exe` при открытии сессии
   (stdio MCP, `mcpIsolation: session`, cwd = рабочая папка проекта).
2. **Живая сессия.** Лог `~/.zcode/cli/log/zcode-<дата>.jsonl` содержит
   события `mcp.server.connected` / `mcp.server.failed` /
   `mcp.server.closed` с полями `mcpServerName`, `sessionId`,
   `workspaceKey`, `mcpConnectionId`. ID активной сессии доступен в env
   `ZCODE_SESSION_ID` (= `CLAUDE_CODE_SESSION_ID`). Проверено: события
   подключения unica совпадают по времени со стартом процесса
   `unica.exe` (PID 7356/26904, старт 14:05:16/17 = событие
   `mcp.server.connected` 11:05:18Z, UTC+3).
3. **Дефект.** `preflight.py::_check_unica_index` запускает
   `unica-bootstrap.exe run --plugin-root …` отдельным процессом, шлёт
   `initialize` + `unica.search` и ждёт до 900 с. Индекс строится в RAM
   этого процесса; после preflight процесс завершается — индекс потерян.
   Живой процесс сессии остаётся без индекса. `[OK] Unica index` — ложная
   готовность.
4. **Противоречие.** SKILL.md: «прогрев — первый тяжёлый шаг preflight,
   блокирующий, 15-минутный лимит, FAIL on timeout — no export fallback»;
   unica-setup: «асинхронный working — ≤2 опроса × 7 с, дальше fallback по
   выгрузке».

## Архитектура

### Уровень скрипта (preflight) — доказуемое

Порядок в блоке «unica MCP plugin» (`_unica_plugin_block`):

1. **Unica link** (`_check_unica_plugin_link`, расширен):
   - `plugins.enabledPlugins["unica@unica"]` истинно (существующее);
   - **новое**: запись `mcp.servers.unica` в config.json присутствует;
   - **новое**: путь `mcp.servers.unica.command` существует и является
     файлом;
   - версия в command == версия кэша (существующее, `_walk` по config).
   Любой сбой → `[FAIL]` + ДЕЙСТВИЕ (регистрация/перезапуск).
2. **Unica session** (`_check_unica_session`, новое):
   - вход: рабочая папка, env `ZCODE_SESSION_ID`;
   - читает `~/.zcode/cli/log/zcode-<сегодня>.jsonl` (последние события);
   - ищет последние события unica: `connected` / `failed` / `closed`;
   - вердикт:
     - `connected` с `sessionId == ZCODE_SESSION_ID` и
       `workspaceKey == realpath(work)` (без учёта регистра/разделителей)
       и после него нет `failed`/`closed` → `[OK] Unica session`;
     - `connected` в другой сессии/папке → `[FAIL]` (перезапуск);
     - `failed`/`closed` после последнего `connected` → `[FAIL]`;
     - событий нет → `[FAIL]` (перезапуск);
     - нет `ZCODE_SESSION_ID` (не ZCode) → `[WARN]` (не блокер;
       подтверждение — живой вызов агента).
   - required=True для FAIL; WARN — required=False.
3. Кэш плагина, компоненты, bootstrap-бинарник (существующее).
4. **Handshake** (`_check_unica_handshake`, существующее) — доказывает
   работоспособность бинарника кэша. Комментарий в коде: НЕ доказательство
   сессии и индекса.
5. v8project.yaml (существующее).
6. **Информационная строка** (вместо `_check_unica_index`):
   `[OK] Unica warmup: прогрев — первым живым вызовом unica.search в
   активной сессии (агент); preflight индекс не прогревает и готовность не
   заявляет` (required=False, не блокер).

`check_unica` (прямой вызов, тесты) — тот же порядок. Функция
`_check_unica_index` и её инфраструктура (`_wait_for_response`,
`_run_bootstrap_proc`-поток для прогрева) удаляются из отчётного потока;
`_unica_index_verdict` переиспользуется как вердикт живого вызова
(экспортируется для тестов и оркестрации).

### Уровень оркестрации (агент) — живые вызовы

После зелёного Phase A preflight (и после `unica.view` + создания/
подтверждения `v8project.yaml` + Git-шага):

1. **Первый реальный MCP-вызов** — `unica.view {}` (обзор структуры), схема
   инструмента читается ДО вызова.
2. **Первый вызов, инициирующий индексацию** — `unica.search` (прогрев),
   только ПОСЛЕ создания/подтверждения `v8project.yaml` и завершения
   Git-шага.
3. Вердикт ответа (единый, однозначный):
   - синхронный валидный результат (не `working`, нет error/isError,
     нет `invalid_state`, не пустой, контрольный поиск по заведомо
     существующему BSL-символу (из фактического `unica.view {}` +
     `unica.view {at}`, role `symbol`), вернул символ) → **индекс готов**;
   - `working` + taskId → native MCP Tasks либо `unica.task.get` /
     `unica.task.result` (≤ 7000 мс, тот же taskId после разрыва) /
     `unica.task.cancel`;
   - `dependencyPending` / `indexing` → повтор того же запроса по локальной
     ограниченной политике backoff с конечным лимитом попыток/времени;
     при исчерпании — СТОП с причиной пользователю;
   - `work.status=working` + `retryAfterMs` → следовать `retryAfterMs`
     (отдельный серверный механизм доставки);
   - `provider_absent` → передача шага пользователю (не бесконечный повтор);
   - пустой/неоднозначный → не готов; СТОП или повтор per контракт ответа.
4. **Бюджета и фиксированных интервалов нет**: ожидание — по фактическому
   контракту Unica (интервал/дедлайн из ответа).
5. Таймаут → **СТОП**: доклад с причиной, работа не продолжается;
   fallback по выгрузке для прогрева запрещён.
5. Инструменты `unica.*` отсутствуют в пуле → **СТОП** с сообщением о
   перезапуске; самостоятельный запуск бинарника вместо живого
   MCP-вызова запрещён.
6. Индекс живёт в RAM процесса живой сессии; последующие вызовы
   переиспользуют его; повторный прогрев не выполняется.

## Тестирование

- TEST FIRST: красный тест → фикс → зелёный (AGENTS.md).
- Негативные (mock config.json / mock log / mock verdict):
  1. плагин включён, `mcp.servers.unica` отсутствует → FAIL;
  2. command → несуществующий файл → FAIL;
  3. версия command ≠ кэш → FAIL;
  4. лог: connected в другой сессии → FAIL;
  5. лог: connected + closed после → FAIL;
  6. лог: событий нет → FAIL;
  7. нет `ZCODE_SESSION_ID` → WARN (не блокер);
  8. bootstrap-поиск успешен, живой сессии нет → в отчёте НЕТ
     `[OK] Unica index`, строка сессии FAIL;
  9. verdict: `working` → не готов;
  10. verdict: RPC error / isError / invalid_state / пустой → не готов;
  11. прогрев: результат не готов до (сокращённого) таймаута → FAIL/СТОП.
- Позитивные:
  1. link валиден → `[OK] Unica link`;
  2. лог: connected в активной сессии + workspaceKey → `[OK] Unica session`;
  3. verdict: валидный результат → готов;
  4. прогрев: async → task_result готов → готов.
- Сквозной реальный тест в ZCode (mock не заменяет):
  зафиксировать PID процесса `unica.exe`, последовательность вызовов
  (`unica.search` → при необходимости `unica.task.result`), результат
  индексирования, PID не меняется между вызовами (та же живая сессия).
  Протокол и результат — в tasks.md и в отчёте PR.

## Зеркала и коммиты

- Canon: `.zcode/skills/tz-rezultat-hz/scripts/preflight.py`;
  зеркала: `конвейер/` и `~/.agents/skills/tz-rezultat-hz/` — в том же
  коммите; `scripts/sync_check.py` → «чисто».
- Один логический шаг = один коммит (`commit-rules.md`).
- OpenSpec validate → архив после завершения.