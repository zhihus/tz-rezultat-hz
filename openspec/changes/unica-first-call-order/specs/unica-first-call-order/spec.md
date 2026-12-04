# Spec Delta

## Purpose

Уточнение порядка первого живого вызова Unica с учётом первоначальной
подготовки (`unica-initial-setup`): первая живая операция — `unica.view {}`
(обзор структуры), а вызов, инициирующий индексацию, — `unica.search`,
выполняемый после создания/подтверждения `v8project.yaml` и завершения
Git-шага, и перед любыми аналитическими действиями. Ожидание завершения
индекса выполняется способом актуального контракта Unica (MCP Tasks или
`unica.task.*`), а не фиксированными интервалами и бюджетом.

## ADDED Requirements

### Requirement: Первый живой вызов — unica.view
После зелёного Phase A preflight и только операционных вопросов (корень проекта,
пути исходников) агент MUST сделать первым рабочим вызовом Unica `unica.view {}` — обзор структуры, НЕ механизм
построения индекса. Обнаружение (перечень source sets + форматы +
`formatEvidence`) предшествует созданию/подтверждению `v8project.yaml`.

#### Scenario: порядок после зелёного preflight
- **WHEN** Phase A зелёный, операционные вопросы закрыты и инструменты Unica
  доступны в активной сессии (кроме отдельного post-update probe)
- **THEN** первым рабочим вызовом выполняется `unica.view {}`

### Requirement: Служебная проверка словаря после обновления — исключение

`unica.run {}` MAY be called once only in a fresh ZCode task immediately
after an actual plugin update, to verify the current operation dictionary.
This is a service/schema probe, not a workspace operation, project discovery
or indexing call. After it, the first workspace/working call MUST be
`unica.view {}`. Without an actual update, the probe MUST NOT run.

#### Scenario: actual plugin update

- **WHEN** the plugin version has actually changed and a fresh task is started
- **THEN** one `unica.run {}` dictionary probe is allowed, followed by
  `unica.view {}` as the first workspace call

#### Scenario: no plugin update

- **WHEN** the plugin version has not changed
- **THEN** `unica.run {}` is not called and the first workspace call is
  `unica.view {}`

### Requirement: Порядок первого вызова, инициирующего индексацию
Первый вызов, инициирующий индексацию, MUST быть `unica.search` — после
создания/подтверждения `v8project.yaml` и завершения Git-шага, ДО любого
аналитического действия (`check_description.py`, вопросы пользователю, анализ
предметной области, поиск образцов). Аналитические действия разрешены только
после подтверждения готовности индекса.

#### Scenario: запрещённое действие до первого живого вызова
- **WHEN** агент запускает `check_description.py`, задаёт вопрос, начинает
  анализ предметной области или поиск образцов ДО завершения первоначальной
  подготовки и подтверждения готовности индекса
- **THEN** это нарушение порядка: индекс ещё не построен, а аналитическая
  работа идёт по холодному индексу

### Requirement: Прогрев через первый живой unica.search
Первый живой `unica.search` запускает индексирование в процессе живой сессии.
Если он вернул асинхронный ответ (`working`), агент MUST дождаться
завершения способом актуального контракта Unica: native MCP Tasks, если хост
поддерживает; иначе `unica.task.get` / `unica.task.result` (≤ 7000 мс) и
`unica.task.cancel` при отмене. Интервал и дедлайн — из ответа; после разрыва
соединения — по тому же taskId; НЕ запускать повторный вызов для ожидания.

#### Scenario: working — native Tasks
- **WHEN** первый живой `unica.search` вернул `working` (taskId), и хост
  поддерживает native MCP Tasks
- **THEN** агент использует операции Tasks хоста

#### Scenario: working — unica.task.*
- **WHEN** первый живой `unica.search` вернул `working` (taskId), native Tasks
  недоступны
- **THEN** агент сохраняет taskId и опрашивает `unica.task.get` /
  `unica.task.result` (≤ 7000 мс), не повторяя исходный вызов

### Requirement: dependencyPending / indexing — ограниченное ожидание
Агент MUST выполнять `dependencyPending`/`indexing` по ограниченной локальной политике backoff с
конечным лимитом попыток/времени (НЕ контракт Unica; конкретные числа —
implementation parameters): при исчерпании — стоп с причиной пользователю, никакого
бесконечного повтора; сам вызов не считается подтверждением готовности.

#### Scenario: исчерпание backoff
- **WHEN** лимит попыток/времени исчерпан
- **THEN** агент останавливается и докладывает причину пользователю; продолжение запрещено

### Requirement: Условие готовности индекса
Индекс MUST быть подтверждён ТОЛЬКО валидным результатом контрольного поиска.
Результат не может быть `working`, иметь error/isError, быть
`dependencyPending`/`indexing`/`delivery_in_progress`/`provider_absent`
и не может быть пуст. `provider_absent` — передача шага пользователю;
при исчерпании ограниченного backoff — СТОП (сообщить причину; no continuation;
no export fallback for warm-up).

#### Scenario: валидный результат контрольного поиска
- **WHEN** контрольный поиск вернул заведомо существующий символ
- **THEN** индекс подтверждён; агент переходит к `unica.check`

#### Scenario: невалидный результат контрольного поиска
- **WHEN** результат контрольного поиска пустой, ошибочный, неполный или `working`/`indexing`
- **THEN** индекс не считается готов; агент останавливается с сообщением причины (без бесконечного повтора)

### Requirement: A new live session does not inherit index readiness

A new or resumed client/MCP session MUST treat index readiness as UNKNOWN
until a control search in the current session returns a valid result for a
known-existing symbol. The server may still have a warm RAM index; the agent
MUST verify it rather than assume either warm or cold state. If the control
search reports `dependencyPending`/`indexing` or starts asynchronous work,
the same bounded backoff and taskId polling contract applies. If the RAM index
is absent and the search initiates indexing, the agent MUST wait for completion
and then repeat the control search as a new query only when required to verify
the result; it MUST NOT relaunch the original asynchronous task to poll it.

#### Scenario: a new session reaches a warm server

- **WHEN** a control search in the new session returns a valid known symbol
- **THEN** current-session readiness is confirmed without forced re-indexing

#### Scenario: a new session reaches a cold server

- **WHEN** the control search reports indexing/dependencyPending or returns
  an asynchronous task
- **THEN** the agent follows the same wait and confirmation contract as initial setup;
  readiness remains UNKNOWN until a valid control result is received

### Requirement: Контрольный поиск — заведомо существующий символ

Агент MUST выбирать BSL-символ из фактически читаемого BSL-модуля, а не из
порядка source sets в ответе. Кандидаты source sets рассматриваются по типам:
сначала CONFIGURATION, затем EXTENSION. Для каждого кандидата агент получает
его фактический адрес из `unica.view {}`, исследует доступные ветви модулей
через `unica.view {at}`, открывает существующий BSL-модуль и извлекает
конкретное имя метода/процедуры/функции. Затем выполняет поиск
`corpus: text`, `role: symbol` по точному имени.

#### Scenario: source set не содержит BSL-модуль
- **WHEN** кандидат не содержит читаемого BSL-модуля
- **THEN** агент проверяет следующий CONFIGURATION/EXTENSION source set,
  не используя его как контрольный символ

#### Scenario: символ установить невозможно
- **WHEN** ни один подходящий source set не дал читаемый BSL-модуль с
  конкретным символом
- **THEN** агент задаёт операционный вопрос пользователю либо блокирует
  проверку; выдуманный символ и произвольный запрос запрещены

#### Scenario: контрольный поиск по реальному символу
- **WHEN** символ получен из читаемого BSL-модуля
- **THEN** выполняется точный symbol-role запрос; пустой результат не
  подтверждает готовность индекса

### Requirement: DESCRIPTION GATE — только на полноценной готовности
Preflight MUST NOT прогревать индекс и MUST NOT фиксировать готовность в `прогресс.json`. DESCRIPTION GATE
и любые вопросы по содержанию ТЗ разрешены только на полноценной готовности (Step 1 завершён), НЕ после первого валидного живого поиска.

#### Scenario: DESCRIPTION GATE только после полного Step 1
- **WHEN** Step 1 завершён
- **THEN** агент задаёт §1-вопрос и проходит DESCRIPTION GATE

#### Scenario: DESCRIPTION GATE до завершения Step 1
- **WHEN** первоначальная подготовка не завершена или индекс не подтверждён
- **THEN** вопросов по содержанию ТЗ и DESCRIPTION GATE нет; только операционные вопросы

### Requirement: Minimal reaction to a v8project.yaml change
Если конфигурация изменяется (создание/исправление `v8project.yaml` в ходе
первоначальной подготовки), агент MUST выполнить минимальную реакцию (per
preflight-restart-check): подтверждение ТЕКУЩЕГО состояния через
`unica.view {}` — `workspaceRoot`, состав source sets (имена/пути/форматы/
formatEvidence) и согласованность с ожидаемым `v8project.yaml` (форма, пути,
границы). Валидный ответ на тот же объект НЕ является достаточным
доказательством.

#### Scenario: состояние текущего workspace подтверждено
- **WHEN** `v8project.yaml` изменён и `unica.view {}` возвращает workspaceRoot/source sets/форматы, согласованные с ожидаемым файлом
- **THEN** агент продолжает в текущей сессии без перезапуска

### Requirement: Новый MCP-вызов или сессия — только при проблеме
Агент MUST выполнить новый MCP-вызов или переподключение MCP-сессии ТОЛЬКО при
невозможности подтверждения состояния или его несовпадении с ожидаемым
`v8project.yaml`.

#### Scenario: состояние не подтверждается
- **WHEN** `unica.view {}` не отвечает или возвращает несовпадающее состояние
- **THEN** агент выполняет переподключение MCP-сессии

### Requirement: Full restart only on real failure or plugin update
Полный перезапуск сессии и повтор первоначальной подготовки с нуля MUST
выполняться ТОЛЬКО при реальном обновлении плагина или реальном разрыве связи,
НЕ безусловно.

#### Scenario: реальное обновление плагина
- **WHEN** Unica обновлён (настоящая версия плагина изменилась)
- **THEN** агент выполняет полный рестарт и новый цикл первоначальной подготовки

#### Scenario: нормативный вызов без перезапуска
- **WHEN** конфигурация изменена, но состояние согласовано
- **THEN** полный перезапуск не выполняется

### Requirement: Нет отдельного процесса прогрева
Агент MUST NOT создавать отдельный процесс прогрева индекса и MUST NOT
использовать экспорт конфигурации как замену живому индексу. Прогрев —
только через первый живой вызов `unica.search` в активной сессии.

#### Scenario: отсутствие отдельного процесса
- **WHEN** агент пытается прогреть индекс каким-либо способом
- **THEN** единственный допустимый путь — первый живой вызов `unica.search` в активной сессии

### Requirement: Phase A success does not depend on a workspace query

Phase A success MUST NOT depend on an Unica real data query or on
`unica.check` returning `ready`. Phase A checks local plugin/runtime integrity,
MCP initialize and current-session transport evidence only. After this pass,
`unica.view {}` is the first live workspace operation. Workspace, index and
repository readiness are established later by `unica.view`, a valid control
search and the completed `unica.check` pages respectively.

#### Scenario: first workspace operation after Phase A

- **WHEN** Phase A passes its transport checks
- **THEN** the next live Unica workspace operation is `unica.view {}`; no real query was used to make Phase A pass
