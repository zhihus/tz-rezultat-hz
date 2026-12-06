# Proposal: unica-live-session-warmup

## Why

Preflight прогревает индекс Unica отдельным процессом `unica-bootstrap.exe`
(`_check_unica_index`, блокирующий, до 900 с) и печатает `[OK] Unica index`.
Это ложный статус готовности: индекс строится в RAM временного процесса,
процесс завершается после preflight, и индекс теряется. Живая MCP-сессия
ZCode — отдельный процесс `unica.exe` (запущенный из `mcp.servers.unica`
при старте сессии); его индекс строится только первым вызовом индексации
(`unica.search`) из активной сессии. Агент, опираясь на `[OK] Unica index`,
продолжает работу, хотя живая сессия может быть не подключена вовсе
(плагин включён, а `mcp.servers.unica` отсутствует; сервер не подключился
к сессии). Дополнительно — противоречие в документации: SKILL.md
«прогрев блокирующий, 15-минутный лимит» vs unica-setup «≤2 опроса × 7 с».

## What Changes

- Preflight перестаёт прогревать индекс и НЕ заявляет его готовность:
  `_check_unica_index` убран из отчётного потока (handshake остаётся — он
  доказывает работоспособность бинарника кэша, не сессию).
- Preflight проверяет подключение отдельно:
  1. `plugins.enabledPlugins["unica@unica"]` истинно;
  2. `mcp.servers.unica` присутствует в config.json клиента;
  3. путь в `mcp.servers.unica.command` существует и является файлом;
  4. версия в command совпадает с версией кэша плагина;
  5. живая сессия: в логe `~/.zcode/cli/log/zcode-<дата>.jsonl` есть
     событие `mcp.server.connected` с `mcpServerName == "unica"`,
     `sessionId == $ZCODE_SESSION_ID` и `workspaceKey` рабочей папки —
     иначе FAIL (перезапуск сессии). Отсутствие рабочего
     `mcp.servers.unica` даёт FAIL, не зелёный статус.
- Фактический прогрев индекса переносится на уровень оркестрации скилла:
  ПОСЛЕ Phase A preflight и создания/подтверждения `v8project.yaml` и
  Git-шага, первым вызовом индексации агент вызывает `unica.search` в
  активной сессии. Первый живой вызов — `unica.view {}` (обзор, не прогрев).
  Асинхронный ответ `working` (taskId) — НЕ готовность: ожидание по
  фактическому контракту Unica (native MCP Tasks; иначе
  `unica.task.get`/`unica.task.result` ≤ 7000 мс, тот же taskId после разрыва,
  `unica.task.cancel`). `dependencyPending`/`indexing` — повтор того же
  запроса по локальной ограниченной политике backoff с конечным лимитом; при исчерпании — стоп с причиной пользователю. `work.status=working` + `retryAfterMs` —
  отдельный серверный механизм, следовать `retryAfterMs`. `provider_absent` →
  передача шага пользователю. Никаких фиксированных интервалов (7 с) и
  бюджетов (900 с). Однозначное условие готовности: валидный результат
  контрольного поиска по заведомо существующему BSL-символу
  (из фактического `unica.view {}` + `unica.view {at}`, role `symbol`). Таймаут → СТОП; fallback на выгрузку/прямое сканирование
  запрещён.
- Документация (SKILL.md, step-protocol.ru.md, unica-setup.ru.md, process.md)
  приведена к единому порядку: Phase A → `unica.view` → `v8project.yaml` →
  Git → `unica.search` → ожидание/контроль → `unica.check` → работа.

## Capabilities

### New: unica-live-session
Preflight проверяет живую MCP-сессию Unica (config.json + лог событий
клиента); прогрев RAM-индекса выполняется первым вызовом индексации
(`unica.search`) в активной сессии, после создания `v8project.yaml` и Git-шага,
с однозначным условием готовности.

### Impact
- scripts/preflight.py (canon + зеркала): новые проверки связки и живой
  сессии; `_check_unica_index` исключён из отчётного потока;
- SKILL.md, references/step-protocol.ru.md, references/unica-setup.ru.md,
  references/process.md — порядок запуска и дисциплина вызовов;
- tests/: негативные сценарии связки/сессии/прогрева + позитивные;
  реальный сквозной тест в ZCode — mock-тесты его не заменяют.
