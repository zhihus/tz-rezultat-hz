# preflight-diagnostics Specification

## Purpose

Гарантирует надёжность диагностики `preflight.py`: правильный порядок проверок, корректное управление дочерними процессами Unica и Word COM, закрытие вызываемых файлов, корректный парсинг прокси и отсутствие утечек ресурсов между повторными вызовами.

## Requirements

### Requirement: Проверка записываемости выполняется до тяжёлых проверок
Preflight MUST выполнять проверку доступности рабочей папки
(`check_write`) ДО любых проверок внешних зависимостей и прогрева
Unica (`check_deps`). При отсутствии записи все дальнейшие проверки,
требующие Unica или сети, MUST NOT выполняться.

#### Scenario: рабочая папка недоступна для записи
- **WHEN** preflight запускается с рабочей папкой, недоступной для записи
- **THEN** печатается `[FAIL] рабочая папка` с действием и процесс прекращает тяжёлые проверки

### Requirement: Дочерние процессы Unica корректно завершаются
`_check_unica_handshake` MUST использовать `try/finally` вокруг `Popen`
и гарантировать `terminate()` + `wait()` с `kill()`-fallback при любом
исключении, включая `BrokenPipeError` при записи в `stdin`. Отдельный
`_check_unica_index` не запускается: Preflight не создаёт дочерний процесс
для построения/прогрева индекса; индекс подтверждается живым вызовом агента
в активной MCP-сессии после подготовки workspace.

#### Scenario: BrokenPipe при записи в stdin
- **WHEN** дочерний процесс handshake Unica завершается до записи запроса и вызов `stdin.write` бросает `BrokenPipeError`
- **THEN** исключение обрабатывается, процесс завершается (terminate/kill), preflight печатает `[FAIL]` с диагностикой и не завершается необработанным traceback

#### Scenario: таймаут ожидания ответа
- **WHEN** ответ сервера не приходит за таймаут
- **THEN** процесс завершается и preflight печатает `[FAIL]` с последствиями

### Requirement: Файлы закрываются корректно
Все функции preflight, читающие файлы через `open()`, MUST использовать
`with open(...)` (или эквивалент). Закрытие обязательно и при исключении.

#### Scenario: повреждённая settings.yaml
- **WHEN** settings.yaml не парсится
- **THEN** preflight печатает `[WARN]` с диагностикой и не оставляет незакрытый файловый дескриптор

### Requirement: Word COM закрывается в finally
`check_word_com` MUST гарантировать вызов `word.Quit()` (или эквивалентное
освобождение COM) в `finally`, включая сценарий исключения между
`DispatchEx` и `Quit`, и MUST NOT импортировать `win32com.client` более
одного раза при одном прогоне.

#### Scenario: исключение между DispatchEx и Quit
- **WHEN** `word.Quit()` или `DispatchEx` бросают исключение
- **THEN** COM-объект всё равно освобождается (или процесс завершается), Word не остаётся зависшим, preflight продолжается

### Requirement: Парсинг прокси реестра
`_proxy_host_port` MUST принимать значения реестра `ProxyServer` вида
`host:port`, `http=host:port`, `http=host:port;https=host:port` и
`scheme://host:port`. При нечитаемом формате MUST возвращать `(host, port)`
со значениями-заглушками, пригодными для TCP-пробы, и обязательные
WARN/FAIL должны быть корректными.

#### Scenario: формат реестра `http=host:port`
- **WHEN** реестр содержит `http=127.0.0.1:8080`
- **THEN** функция возвращает (`127.0.0.1`, `8080`)

#### Scenario: несколько схем в одном значении
- **WHEN** значение `http=127.0.0.1:8080;https=127.0.0.1:8080`
- **THEN** функция возвращает host/port первой схемы

### Requirement: Мёртвый параметр proxy отсутствует
`check_unica` MUST NOT принимать неиспользуемый параметр `proxy`. Прокси
должен передаваться единственным способом — через `network` (результат
`_check_unica_network`).

#### Scenario: вызов check_unica с proxy
- **WHEN** `check_unica` вызывается тестом с аргументом `proxy=...`
- **THEN** значение `proxy` игнорируется (или тест удаляется/обновляется) и пробное завершение происходит без ложных сбоев

### Requirement: Единый путь проверки кэша рантайма
Локальная проверка кэша рантайма (sha256, `.partial`, сеть, prefetch) MUST быть
единообразной между `check_unica` и `_unica_plugin_block`/`_unica_runtime_cache_slice`:
одна и та же функция/фрагмент используется обоими путями.

#### Scenario: рассинхрон .ready.json
- **WHEN** `.ready.json` заявляет готовность, но файл отсутствует
- **THEN** оба пути проверки рантайма печатают `[FAIL]` с одним и тем же текстом

### Requirement: Sys.path инициализируется один раз
Инициализация `sys.path` для импорта `bootstrap`/`check_layout` MUST быть
единой и идемпотентной (guard `if _SKILL_DIR not in sys.path`) и MUST NOT
дублировать insert в каждом вызывающем месте.

#### Scenario: повторный вызов функций, инициализирующих sys.path
- **WHEN** несколько функций preflight вставляют `_SKILL_DIR` в `sys.path` в один процесс
- **THEN** `_SKILL_DIR` присутствует в `sys.path` не более одного раза

### Requirement: Парсинг прокси реестра (хост без порта)
`_proxy_host_port` MUST принимать значения реестра `ProxyServer` вида
`host:port`, `http=host:port`, `http=host:port;https=host:port`,
`scheme://host:port` и `host` без порта. При наличии хоста, но отсутствии
корректного порта MUST возвращать `(host, 443)` — хост не теряется. При
нечитаемом значении (нет хоста) MUST возвращать заглушки `(127.0.0.1, 443)`.

#### Scenario: хост без порта
- **WHEN** реестр содержит `http=example.com`
- **THEN** функция возвращает (`example.com`, 443)

### Requirement: Схема прокси сохраняется
`_check_unica_network` MUST возвращать `proxy_url` с исходной схемой
(`http://`, `https://`, `socks5://`, `socks4://`), а не переписывать её в
`http://`. `_unica_prefetch` MUST пропускать `proxy_url` в переменные среды
subprocess без переписывания схемы. Для урлов с http/https MUST происходить
проверка теста через `urllib.request.ProxyHandler`; для socks-схем — только
TCP-проба (urllib не поддерживает socks).

#### Scenario: socks5-прокси
- **WHEN** env содержит `HTTPS_PROXY=socks5://proxy.example.com:1080`
- **THEN** `proxy_url` имеет схему `socks5://`, prefetch пропускает её в env без переписывания, TCP-проба проходит, urllib-HTTP-проверка не выполняется (socks не поддерживается)

### Requirement: check_write — явный контракт True/False
`check_write` MUST возвращать `True` (доступна), `False` (не записывается или
папка не существует) и никогда `None`. Для несуществующей папки MUST
печатать `[FAIL]` с действием и возвращать `False`.

#### Scenario: папка не существует
- **WHEN** `work` не существует
- **THEN** `check_write` печатает `[FAIL]` и возвращает `False`

### Requirement: Shared Preflight safety order applies to every dependency

The `check_write` guard MUST run before any external or expensive dependency
probe: network calls, child-process runtime probes, COM automation, renderer
trial renders and MCP handshakes. This rule applies to all dependency rows,
not only Unica. Lightweight argument validation and local manifest-integrity
validation may run before it; a missing/unwritable work folder prevents
work-folder-dependent probes from starting. All non-work-folder diagnostics
that are safe to run remain eligible under the existing error-handling rules.

#### Scenario: work-folder write failure

- **WHEN** the work folder does not exist or is not writable
- **THEN** Preflight emits the write blocker and does not launch dependent
  Python/package, renderer, network, COM, OS-tool or MCP probes
