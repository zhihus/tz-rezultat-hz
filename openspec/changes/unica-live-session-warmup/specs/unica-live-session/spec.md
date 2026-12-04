# Spec Delta

## Purpose
Preflight доказывает регистрацию и транспортное подключение MCP-сервера Unica к активной сессии клиента, но не готовность workspace или индекса; прогрев RAM-индекса выполняется первым живым вызовом индексации
(`unica.search`, после `unica.view` + создания/подтверждения `v8project.yaml` и
Git-шага). Готовность индекса НЕ может быть заявлена по результату отдельного
временного процесса. Ожидание — по фактическому контракту Unica (native MCP
Tasks / `unica.task.*`), не фиксированными интервалами и бюджетом.

## ADDED Requirements

### Requirement: Preflight проверяет регистрацию MCP-сервера
Preflight MUST проверять в config.json клиента: (1)
`plugins.enabledPlugins["unica@unica"]` истинно; (2) наличие записи
`mcp.servers.unica`; (3) путь в `mcp.servers.unica.command` существует и
является файлом; (4) версия в command совпадает с версией кэша плагина.
Отсутствие любого из пунктов даёт `[FAIL]` (не `[WARN]`, не зелёный
статус).

#### Scenario: плагин включён, но mcp.servers.unica отсутствует
- **WHEN** `plugins.enabledPlugins["unica@unica"]` истинно, а записи
  `mcp.servers.unica` в config.json нет
- **THEN** preflight печатает `[FAIL] Unica link` с предписанием
  зарегистрировать сервер и перезапустить сессию; итог preflight — блокер

#### Scenario: command указывает на несуществующий файл
- **WHEN** `mcp.servers.unica.command` содержит путь к несуществующему
  исполняемому файлу
- **THEN** preflight печатает `[FAIL] Unica link` (бинарник рантайма
  отсутствует/рассинхрон кэша); итог — блокер

#### Scenario: версия command не совпадает с кэшем
- **WHEN** версия в пути `mcp.servers.unica.command` отличается от версии
  кэша плагина
- **THEN** preflight печатает `[FAIL] Unica link` «обновление не применено
  — перезапусти ZCode»; итог — блокер

#### Scenario: регистрация валидна
- **WHEN** плагин включён, `mcp.servers.unica` присутствует, command —
  существующий файл, версия совпадает с кэшем
- **THEN** `[OK] Unica link`

### Requirement: Preflight проверяет подключение к активной сессии
Preflight MUST проверять подключение MCP-сервера unica к АКТИВНОЙ сессии
клиента по логу `~/.zcode/cli/log/zcode-<дата>.jsonl`: последнее событие
`mcp.server.connected` с `mcpServerName == "unica"` MUST иметь
`sessionId`, равный ID активной сессии (env `ZCODE_SESSION_ID`), и
`workspaceKey`, равный рабочей папке. События `mcp.server.failed` /
`mcp.server.closed` после последнего `connected` — FAIL.

#### Scenario: сервер подключён к активной сессии
- **WHEN** в логе есть `mcp.server.connected` (unica) с sessionId активной
  сессии и workspaceKey рабочей папки, после него нет failed/closed
- **THEN** `[OK] Unica session: живая сессия MCP подключена`

#### Scenario: сервер не подключился к активной сессии
- **WHEN** в логе нет `mcp.server.connected` для unica в активной сессии
  (или после connected есть `mcp.server.failed`/`closed`)
- **THEN** `[FAIL] Unica session` с предписанием перезапустить сессию;
  итог preflight — блокер

#### Scenario: ID активной сессии недоступен
- **WHEN** env `ZCODE_SESSION_ID` не задан (харнесс не ZCode)
- **THEN** `[WARN] Unica session` (не блокер); подтверждение
  доступности инструмента живым вызовом — обязанность агента

### Requirement: Preflight не прогревает индекс и не заявляет его готовность
Preflight MUST NOT запускать `unica-bootstrap.exe` (или иной отдельный
процесс) для прогрева индекса и MUST NOT печатать `[OK] Unica index`
(или эквивалент) как факт готовности. Строка об индексе в отчёте —
информационная: прогрев выполняется первым вызовом индексации (`unica.search`)
в активной сессии (агент). Handshake-проба bootstrap-бинарника сохраняется —
она доказывает работоспособность кэша, не сессию и не индекс.

#### Scenario: bootstrap-процесс успешно выполнил поиск
- **WHEN** отдельный процесс bootstrap успешно выполняет `unica.search`
  (индекс сформирован в его RAM)
- **THEN** preflight НЕ печатает `[OK] Unica index`; готовность индекса
  живой сессии не заявлена; индекс временного процесса не учитывается

#### Scenario: отчёт preflight об индексе
- **WHEN** preflight завершает блок Unica
- **THEN** в отчёте есть информационная строка «прогрев — первым вызовом индексации в сессии (агент)», без статуса готовности индекса

### Requirement: Прогрев — первым вызовом индексации в активной сессии
После зелёного Phase A preflight агент MUST выполнить `unica.view {}` (обзор),
затем создать/подтвердить `v8project.yaml`, затем завершить Git-шаг и только
затем вызвать `unica.search` (первый вызов, инициирующий индексацию) в
активной сессии. Если инструменты `unica.*` отсутствуют в пуле сессии — СТОП
с сообщением о перезапуске; самостоятельный запуск бинарника вместо живого
MCP-вызова запрещён.

#### Scenario: инструменты unica.* недоступны
- **WHEN** в пуле инструментов активной сессии нет `unica.*`
- **THEN** агент СТОП-ит работу с сообщением о перезапуске сессии

#### Scenario: первый вызов отвечает синхронно
- **WHEN** `unica.search` возвращает валидный результат без taskId
- **THEN** индекс готов (при валидном контрольном вызове); агент продолжает работу

### Requirement: Условие готовности индекса
Готовность индекса агент MUST определять только по валидному результату
живого вызова: не `working`, нет `error`/`isError`, нет `invalid_state`,
не пустой. Пустой/неполный результат НЕ готовность.

#### Scenario: пустой или неоднозначный ответ
- **WHEN** результат пустой или не содержит валидного ответа
- **THEN** индекс НЕ готов; агент останавливается с сообщением причины

### Requirement: Контрольный поиск — заведомо существующий символ

Агент MUST выбирать реальный символ из фактически читаемого BSL-модуля.
Source sets типа CONFIGURATION рассматриваются первыми, затем EXTENSION.
Для кандидата агент использует адрес из `unica.view {}`, открывает ветви
модулей через `unica.view {at}`, читает BSL-модуль и извлекает конкретное
имя метода/процедуры/функции. Затем выполняет `unica.search` с
`corpus: text`, `role: symbol` и точным именем. Сам факт наличия source set
не доказывает наличие BSL-символа.

#### Scenario: кандидат не содержит читаемого BSL-модуля
- **WHEN** source set не даёт доступного BSL-модуля
- **THEN** агент переходит к следующему CONFIGURATION/EXTENSION source set

#### Scenario: нет подтверждённого символа
- **WHEN** ни один кандидат не дал конкретного символа из читаемого BSL-модуля
- **THEN** агент просит пользователя назвать известный символ или блокирует
  проверку; придумывать символ запрещено

#### Scenario: точный symbol search
- **WHEN** известный символ получен из реального BSL-модуля
- **THEN** поиск выполняется точным именем; пустой результат означает
  неуспешную контрольную проверку

### Requirement: Асинхронный ответ и ограниченное ожидание
Асинхронный ответ `working` (taskId) — НЕ готовность: агент MUST использовать
native MCP Tasks либо `unica.task.get`/`unica.task.result` (≤ 7000 мс,
тот же taskId после разрыва), НЕ повторяя исходный вызов.

#### Scenario: первый вызов асинхронный
- **WHEN** `unica.search` вернул `working` с taskId
- **THEN** агент опрашивает `unica.task.get`/`unica.task.result`; готовность —
  только по валидному результату задачи

#### Scenario: dependencyPending / indexing
- **WHEN** `unica.search` вернул `dependencyPending` или `indexing`
- **THEN** агент повторяет тот же запрос по локальной ограниченной политике
  backoff с конечным лимитом попыток/времени (НЕ контракт Unica; конкретные
  числа — implementation parameters); при исчерпании — СТОП с причиной
  пользователю, никакого бесконечного повтора; сам вызов не считается
  подтверждением готовности

### Requirement: Никакого фиксированного бюджета прогрева
Агент MUST NOT использовать устаревшие 7 с / 900 с / 2×7 с как контракт.
Ожидание — только по фактическому контракту Unica (интервал и дедлайн из
ответа; `retryAfterMs` для доставки движка). Fallback на выгрузку или прямое
сканирование для прогрева ЗАПРЕЩЁН; таймаут/неуспешный ответ = СТОП

#### Scenario: индекс не готов
- **WHEN** агент не получил валидный результат контрольного поиска
- **THEN** агент СТОП-ит работу и докладывает причину; продолжение без
  подтверждённого индекса запрещено

### Requirement: Повторные вызовы и границы RAM-индекса

В пределах одного и того же живого серверного процесса после подтверждения
индекса последующие вызовы MUST переиспользовать RAM-индекс; повторный прогрев
не выполняется без необходимости. Клиентская новая MCP-сессия сама по себе
не доказывает, что серверный процесс был перезапущен, и сама по себе не
доказывает сохранение индекса: агент обязан проверить его контрольным поиском
в текущей сессии. После перезапуска/потери серверного процесса или при
`dependencyPending`/`indexing` индекс считается неподтверждённым до повторной
проверки по тому же контракту.

#### Scenario: same live server process

- **WHEN** index readiness has been confirmed and the server process remains
  the same
- **THEN** subsequent calls reuse the warm RAM index

#### Scenario: new client session, same server process

- **WHEN** the client reconnects but the server process may remain alive
- **THEN** the agent runs a current-session control search; a valid result
  confirms readiness without forcing a rebuild

#### Scenario: server process restarted or index absent

- **WHEN** the server process is restarted or the control search reports
  indexing/dependencyPending
- **THEN** index readiness remains UNKNOWN until indexing/waiting and a valid
  current-session control result complete

### Requirement: Phase A proves transport connectivity only

Phase A MAY use local plugin/runtime inspection, MCP protocol `initialize`
and active-session connection metadata (ZCode log event or equivalent current
tool-pool evidence). It MUST NOT call `unica.view`, `unica.search`,
`unica.check` or another workspace-level Unica operation. Initialize proves
that the binary starts; active-session evidence proves that the client is
connected. Neither one alone proves workspace, index or repository readiness.

If `ZCODE_SESSION_ID` is unavailable, explicit current-session tool-pool
evidence that Unica tools are present MAY establish transport readiness. If
neither session metadata nor tool-pool evidence is available, a required
Unica dependency is INCOMPLETE, not PASS. The first workspace operation
remains `unica.view {}` after Phase A passes.

#### Scenario: non-ZCode host exposes tool pool

- **WHEN** the host does not expose `ZCODE_SESSION_ID` but exposes Unica tools in its active tool pool
- **THEN** Phase A may report TRANSPORT_READY without a workspace call

#### Scenario: no current-session evidence

- **WHEN** neither connection metadata nor tool-pool evidence exists
- **THEN** required Unica readiness is INCOMPLETE
