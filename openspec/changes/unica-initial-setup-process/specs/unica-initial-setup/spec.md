# Spec Delta

## Purpose

Первоначальная подготовка и проверка Unica — двухрежимный процесс (11 стадий)
до любого аналитика и до DESCRIPTION GATE: инфраструктура → обнаружение через
`unica.view {}` → `v8project.yaml` → Git/политики → (сессия) → индексация через
`unica.search` → ожидание и контроль → `unica.check {}` → контрольное чтение →
допуск к анализу. Аналитика до зелёного `unica.check` запрещена.

## ADDED Requirements

### Requirement: Два режима подготовки
Агент MUST различать два режима. Первоначальная подготовка — полный
11-стадийный проход при первом запуске или при изменившихся артефактах. Обычный
запуск — без повторения обнаружения/настройки при неизменённых артефактах. При
новой MCP-сессии агент MUST заново подтвердить Phase A, текущее workspace
через `unica.view {}` и готовность индекса контрольным поиском. Новая сессия
НЕ наследует статус готовности RAM-индекса из предыдущей сессии или `прогресс.json`.

#### Scenario: неизменённые артефакты
- **WHEN** проект ранее подготовлен, артефакты и Git не изменились
- **THEN** агент пропускает стадии инициализации и лишь перепроверяет доступность/готовность живой сессии

#### Scenario: новая сессия
- **WHEN** клиентская/MCP-сессия новая или возобновлённая
- **THEN** агент перепроверяет Phase A и workspace через `unica.view {}`, затем
  выполняет контрольный поиск. Если индекс в серверном процессе уже тёплый,
  валидный символ подтверждает готовность; если холодный или индексация pending,
  применяется обычный контракт ожидания и проверки — готовность не предполагается

### Requirement: 11 стадий первоначальной подготовки
Агент MUST выполнять стадии строго последовательно:
1) обновление плагина (ручное); 2) инфраструктура Phase A; 3) обнаружение через
`unica.view {}`; 4) `v8project.yaml` по фактическим данным; 5) Git и политики;
6) подтверждение сессии после изменения конфигурации; 7) `unica.search`;
8) ожидание + контрольный поиск; 9) `unica.check {}`; 10) контрольное чтение;
11) DESCRIPTION GATE и анализ — только после стадий 2–10.

#### Scenario: стадия не выполнена
- **WHEN** любая стадия не выполнена, вернула ошибку/неполный результат
- **THEN** агент блокируется (причину сообщается, анализ не начинается)

### Requirement: Стадия 1 — ручное обновление плагина
Обновление Unica выполняется вручную через Plugin Manager и ТОЛЬКО при наличии
доступного стабильного обновления; закрепление версии 0.13.0/0.17.0 как
постоянной запрещено — проверка соответствует актуальной стабильной версии и
runtime manifest. Агент MUST NOT принудительно фиксировать одну конкретную версию.

#### Scenario: обновления нет
- **WHEN** стабильного обновления нет
- **THEN** агент переходит к стадии 2 без `unica.run {}`

### Requirement: Стадия 1в — post-update проверка словаря операций
После РЕАЛЬНОГО обновления плагина агент MUST запустить новую задачу ZCode (свежая
сессия) и однократно перепроверить актуальный словарь операций через `unica.run {}` —
НЕ при каждом запуске. `unica.run {}` — одноразовая проверка словаря операций после
обновления, а НЕ шаг обнаружения workspace и НЕ шаг индексации; первый рабочий вызов
после проверки словаря MUST быть `unica.view {}`. `unica.run {}` не выполняется в
обычных (не пост-обновляющих) прогонах.

#### Scenario: обновление доступно
- **WHEN** Plugin Manager показывает доступное стабильное обновление Unica
- **THEN** ручное обновление → свежая задача ZCode → однократная `unica.run {}` (словарь операций) → первый рабочий вызов — `unica.view {}`

### Requirement: Стадия 2 — инфраструктура (Phase A)
Агент MUST проверить: наличие и включённость плагина; согласованность версии
и runtime (по runtime manifest); наличие компонентов (`.mcp.json`, `bootstrap`,
runtime manifest); запуск MCP-сервера; подключение в текущей сессии. Phase A
НЕ требует `v8project.yaml`. Handshake, пустой вывод preflight или наличие
файлов не считаются готовностью. Отсутствие обязательного компонента → стоп.

#### Scenario: компонент отсутствует
- **WHEN** плагин/runtime/компонент/MCP-сервер отсутствуют
- **THEN** блокирующее сообщение с причиной; агент не продолжает в обход Unica

### Requirement: Полнота runtime-зависимостей Unica по runtime-manifest
Для выбранного plugin root и версии плагина `runtime-manifest.json` MUST быть
единственным источником состава Unica runtime. `pluginVersion` идентифицирует
версию плагина; версии компонентов берутся из `artifacts.*.version`.
Phase A MUST определить фактическую host-платформу/архитектуру и проверить
каждый объявленный в manifest артефакт, применимый к этому target, и каждый
объявленный для него файл. Ожидаемый путь вычисляется из runtime root,
имени артефакта, его версии, asset SHA-256, target и относительного
`files[].path`; каждый файл MUST существовать и иметь SHA-256, совпадающий
с manifest. Старые версии в соседних каталогах не заменяют требуемую версию.
Отсутствующий target для другой платформы не является ошибкой; некорректная
или неполная запись для текущего target — INCOMPLETE/FAIL, не пропуск.

Если хотя бы один обязательный файл отсутствует или не совпадает по SHA-256,
Phase A MUST вызвать штатный `unica-bootstrap prefetch --plugin-root <selected-plugin-root>`
с действующей конфигурацией сети/прокси и runtime root, согласованным с MCP.
После завершения MUST заново прочитать manifest и проверить весь набор
артефактов, а не только ранее отсутствовавшие файлы. Успешный exit code
bootstrap сам по себе не является PASS. Наличие только `unica.exe`,
MCP handshake или корректного `mcp.servers.unica.command` не доказывает
готовность зависимостей. До полного PASS рабочие вызовы Unica запрещены.

Артефакты Unica устанавливаются в её внешний runtime cache. Phase A MAY
пополнять этот cache штатным bootstrap, но MUST NOT создавать/изменять
файлы проекта/workspace. Ручная загрузка, pip install, обход SHA-256,
подмена версии и очистка старых каталогов запрещены.

#### Scenario: основной executable установлен, дополнительные артефакты отсутствуют
- **WHEN** `unica.exe` соответствует manifest, но один или несколько других
  target-applicable artifacts/files отсутствуют
- **THEN** Phase A не проходит; штатный prefetch запускается и PASS выдаётся
  только после проверки всех manifest-файлов и их SHA-256

#### Scenario: bootstrap вернул exit code 0, но dependency closure неполна
- **WHEN** после prefetch хотя бы один требуемый файл отсутствует или имеет
  неверный SHA-256
- **THEN** Unica runtime остаётся FAIL/INCOMPLETE; Phase A не выдаёт handoff
  и не разрешает workspace-вызовы

#### Scenario: найдена только старая версия артефакта
- **WHEN** в runtime cache есть компонент другой версии, но точная версия
  manifest отсутствует
- **THEN** старая версия не засчитывается; требуется штатная установка
  требуемой версии или блокирующая диагностика

### Requirement: Стадия 3 — обнаружение через unica.view
Агент MUST выполнить первый живой вызов `unica.view {}` и получить фактический
перечень source sets: имена, типы, пути, форматы, `formatEvidence`, workspace root.
Форматы MUST сверяться с поддержкой установленной версии. Пустой/неполный
перечень → блокировка. Обнаружение НЕ может быть заменено локальным сканированием.

#### Scenario: перечень пуст
- **WHEN** `unica.view {}` вернул пустой/неполный перечень source sets
- **THEN** агент блокируется и сообщает причину

#### Scenario: локальное сканирование
- **WHEN** агент использует `find`/`ls` как доказательство обнаружения
- **THEN** это нарушение; обнаружение — только средствами Unica

### Requirement: Стадия 4 — v8project.yaml по фактическим данным
Агент (исполнитель) MUST создать/исправить `v8project.yaml` в корне workspace по
результату `unica.view` (фактические данные, НЕ эвристики локального поиска):
относительные пути без `..` и без внешних абсолютных путей; типы и форматы —
фактические; рекомендации Unica учитываются. `find_config.py` НЕ создаёт и НЕ
исправляет `v8project.yaml` — её единственная роль — регистрация связки
конфигурации→проекта и выбор проекта; запись файла — отдельная стадия агента.

#### Scenario: обновление существующего файла
- **WHEN** `v8project.yaml` существует и расходится с обнаружением
- **THEN** агент исправляет только расходящиеся записи после показа назначения и последствий

### Requirement: Стадия 4в — local.yaml и запрет записи до unica.view
Агент MUST NOT перезаписывать существующий файл без проверки назначения и последствий.
`v8project.local.yaml` — только машинно-зависимые параметры (workPath, infobases,
providers, tools, tests, mcp); source sets и форматы туда ЗАПРЕЩЕНО. Запись
`v8project.yaml` запрещена ДО `unica.view`.

#### Scenario: локальный файл параметров
- **WHEN** нужны машинно-зависимые параметры
- **THEN** они фиксируются в `v8project.local.yaml` (не в `v8project.yaml`)

### Requirement: Стадия 5 — Git и политики
Агент MUST использовать существующий корректный Git-репозиторий либо `git init`
только в подтверждённом корне; запрещены вложенный репозиторий и init в родительском.
`.gitignore` — точечно; `.gitattributes` — без `binary` для текстовых ресурсов.
Индекс: `.gitignore`, `.gitattributes`, `v8project.yaml` — НЕ local.yaml и НЕ вся
выгрузка. EOL-нормализация (`git add --renormalize`) — точечная. Пути — внутри
workspace, без `..` и без обхода через symlink/reparse point (realpath внутри
workspace).

#### Scenario: symlink обход
- **WHEN** путь в `v8project.yaml` резолвится (через symlink/reparse point) за пределы workspace
- **THEN** агент блокируется; файл не фиксируется как корректный

#### Scenario: индекс служебных файлов
- **WHEN** репозиторий подготовлен
- **THEN** `.gitignore`, `.gitattributes`, `v8project.yaml` в индексе; `v8project.local.yaml` и выгрузка исключены

### Requirement: Стадия 6 — подтверждение текущего состояния после изменения конфигурации
После изменения `v8project.yaml` (или любого изменения конфигурации Unica) и
завершения Git-подготовки агент MUST последним подготовительным действием
перед final Phase B Preflight проверить фактическое текущее состояние средствами
Unica — вызов `unica.view {}` и сверка с ожидаемым состоянием: `workspaceRoot`, состав source sets (имена/пути/форматы/
formatEvidence) и корректность, согласованные с ожидаемым `v8project.yaml`. Валидный
ответ на тот же объект НЕ является достаточным доказательством. Только после валидной
сверки агент продолжает в текущей сессии.

#### Scenario: живая сессия подтверждает текущее состояние
- **WHEN** `v8project.yaml` изменён и `unica.view {}` возвращает `workspaceRoot`, состав source sets и форматы, согласованные с ожидаемым файлом
- **THEN** агент продолжает в текущей сессии без перезапуска и запускает final `preflight.py --phase B` read-only validation до первого `unica.search`

#### Scenario: валидный ответ на тот же объект без сверки состояния
- **WHEN** живая сессия отвечает валидно на тот же объект, но `unica.view {}` не подтвердил текущее состояние
- **THEN** этого недостаточно; агент обязан выполнить `unica.view {}` перед продолжением

### Requirement: Стадия 6в — новый вызов и перезапуск только при реальном отказе
Агент MUST выполнить новый вызов MCP-сессии (переподключение), если проверка состояния невозможна (нет ответа live-сессии) или состояние НЕ СОВПАДАЕТ с ожидаемой конфигурацией. Полный перезапуск Harness НЕ является безусловным действием при каждом изменении конфигурации — только при реальном отказе связи или обновлении плагина.

#### Scenario: состояние не подтверждается
- **WHEN** `unica.view {}` не отвечает, либо возвращает неверный workspaceRoot/source sets/форматы (несовпадение с ожидаемым `v8project.yaml`)
- **THEN** агент выполняет переподключение MCP-сессии; полный перезапуск — только при реальном отказе/обновлении плагина

### Requirement: Стадия 7 — первый вызов индексации
Первым вызовом, инициирующим индексацию, MUST быть `unica.search` (не
`unica.view` — обзор структуры). `unica.search` выполняется только ПОСЛЕ
успешного final `preflight.py --phase B`, который завершает проверку результатов
project association, `v8project.yaml`, Git и остальных project-scoped зависимостей,
и ДО любых аналитических действий (вопросы, анализ, поиск образцов, `check_description.py`).


#### Scenario: порядок
- **WHEN** `v8project.yaml` подтверждён, Git-шаг завершён и final
  `preflight.py --phase B` вернул успех
- **THEN** `unica.search` — первым вызовом индексации; аналитические действия — только после зелёного `unica.check`

### Requirement: Стадия 8 — ожидание по контракту Unica
Агент MUST ожидать завершения по фактическому контракту: native MCP Tasks, если
хост их поддерживает, либо task-result operation, объявленная текущей схемой
Unica. Агент MUST сохранять исходный taskId, соблюдать допустимые wait/deadline
и не повторять исходный вызов для polling. Ни polling interval, ни лимит waitMs
не являются универсальным контрактом Unica: их берут из актуальной схемы.
Для проверенной сейчас task-result operation действует ограничение waitMs ≤ 7000 мс;
при изменении схемы предел необходимо перепроверить, а не считать постоянным SLA.

#### Scenario: native Tasks
- **WHEN** хост поддерживает native MCP Tasks
- **THEN** агент использует операции Tasks хоста и следует интервалу/дедлайну из ответа

#### Scenario: консольный путь
- **WHEN** native Tasks недоступны
- **THEN** агент использует task-result operation из текущей схемы, соблюдает её wait/deadline и после разрыва продолжает по тому же taskId

### Requirement: Стадия 8б — ограниченное backoff и provider_absent
`dependencyPending`/`indexing` — локальная политика backoff (НЕ часть контракта Unica);
агент MUST соблюдать политику ограниченного ожидания (конечный лимит попыток/времени);
при исчерпании — блокировка с причиной в пользу пользователя, никакого бесконечного
повтора. Доставка движка (`work.status=working` + `retryAfterMs`) — следовать
`retryAfterMs`; `provider_absent` → передача шага пользователю. Конкретные числа заданы контрактом (решение пользователя): retryAfterMs-first, диапазон 1–30 секунд; fallback 2, 4, 8, 16, 30 секунд с потолком 30 секунд; максимум 20 опросов и 5 минут общего ожидания.
Ограничение native task API: native task/task-result operation (например `unica_task_result`) принимает `waitMs` не более 7000 мс — большее значение передавать нельзя, интервал 1–30 с и общий бюджет 5 мин реализуются последовательным polling по той же сохранённой `taskId`, а не одним вызовом с большим `waitMs`.

#### Scenario: dependencyPending / indexing
- **WHEN** ответ содержит `dependencyPending` или `indexing`
- **THEN** агент повторяет тот же запрос с ограниченной локальной паузой; при исчерпании лимита блокирует процесс с причиной пользователю

#### Scenario: исчерпан лимит ожидания
- **WHEN** попытки/время ожидания исчерпаны
- **THEN** агент останавливается и передаёт причину пользователю — БЕЗ бесконечного повтора

#### Scenario: provider_absent
- **WHEN** ответ содержит `provider_absent`
- **THEN** агент передаёт шаг пользователю (не бесконечный повтор)

### Requirement: Стадия 8в — выбор контрольного символа
Агент MUST выбрать заведомо существующий BSL-символ только из source set,
содержащего BSL-код. Кандидаты рассматриваются в порядке приоритета:
`CONFIGURATION`, затем `EXTENSION`; порядок элементов ответа не является
критерием пригодности. Для каждого кандидата агент использует фактический
адрес source set из `unica.view {}`, через `unica.view {at}` перечисляет
доступные ветви модулей, открывает реальный модуль и извлекает из его
содержимого существующее имя метода/процедуры/функции. Поиск выполняется
`corpus: text`, `role: symbol` и точным извлечённым именем. Source set
признаётся пригодным только после фактического чтения BSL-модуля. Агент НЕ
ДОЛЖЕН выдумывать имя и НЕ ДОЛЖЕН использовать произвольный запрос как
доказательство готовности.

#### Scenario: подходящий символ невозможно установить
- **WHEN** ни в одном source set типа CONFIGURATION/EXTENSION не удалось через
`unica.view {at}` прочитать BSL-модуль и получить конкретный символ
- **THEN** агент запрашивает известный символ у пользователя либо завершает проверку блокирующим сообщением

### Requirement: Стадия 8гд — результат контрольного поиска
Пустой результат по заведомо существующему символу = неуспешная контрольная проверка
(индекс не готов), а НЕ основание для бесконечного повтора. `status: empty` +
`searchComplete: true` означает валидный пустой результат по запросу — но по заведомо
существующему символу пустой результат означает, что символ недоступен, индекс НЕ готов;
агент MUST сообщить причину и остановить процесс (повтор допустим только в рамках
ограниченного ожидания стадий 7–8).

#### Scenario: контрольный поиск пустой
- **WHEN** контрольный поиск не вернул заведомо существующего символа
- **THEN** индекс не готов; агент останавливается с причиной (не бесконечный повтор)

#### Scenario: контрольный поиск использует валидный объект
- **WHEN** агент определяет контрольный символ
- **THEN** символ получен из реального `unica.view {}` + `unica.view {at}`; поиск выполняется `corpus: text` + `role: symbol`; пустой/ошибочный результат ≠ готовность

### Requirement: Стадия 9 — unica.check со всеми страницами
После валидного контрольного поиска агент MUST выполнить `unica.check {}` и
полностью разобрать результат: вердикт (`ready`/`repositoryReady`/
readinessState), все записи `checks[]` и `diagnostics[]` по всем страницам
(курсор/`next`). Каждая промежуточная страница должна иметь следующий курсор;
только последняя страница с явным `page.stoppedBy: complete` подтверждает
завершение. Отсутствие курсора само по себе НЕ доказывает полноту. `checks[]`
может содержать успешные проверки: каждая запись должна иметь явный положительный
verdict; failed/NotRun/неизвестный verdict блокирует. `diagnostics[]` должен быть
явно пустым; если присутствует `diagnosticCount`, он должен совпадать с длиной
массива. `ok: true` при `status: failed`, `NotRun`, неполной/незавершённой
странице или незавершённом Task НЕ считается успехом. Различается `ready`
(структура workspace) и `repositoryReady` (Git) — оба обязательны;
`repositoryReady` требуется явно.

#### Scenario: все страницы зелёные
- **WHEN** все страницы `unica.check {}` дают зелёный вердикт и `page.stoppedBy: complete`
- **THEN** агент переходит к контрольному чтению метаданных

#### Scenario: страница неполная
- **WHEN** `unica.check` вернула `NotRun` или отсутствует `page.stoppedBy: complete`
- **THEN** агент блокируется, не приступая к анализу

### Requirement: Стадия 10 — контрольное чтение метаданных
После зелёного `unica.check` агент MUST выполнить контрольное чтение метаданных
(например, `unica.view` на известном объекте) и подтвердить чтение. Контрольное
чтение НЕ дублирует обнаружение и НЕ заменяет `unica.check`.

#### Scenario: чтение успешно
- **WHEN** контрольное чтение валидно
- **THEN** первоначальная подготовка завершена; агент переходит к стадии 11

### Requirement: Стадия 11 — допуск к анализу и DESCRIPTION GATE
Агент MUST NOT выполнять DESCRIPTION GATE, вопросы по содержанию и анализ ТЗ
до завершения стадий 2–10. После успешного контрольного чтения метаданных
(Stage 10) порядок Stage 11 MUST быть строго следующим: (1) запросить и
сохранить исходное описание доработки (§1); (2) выполнить
`check_description.py` и продолжить только при exit 0; (3) выполнить полный
скан и глубокое исследование конфигурации; (4) провести Self-Grill после
исследования; (5) провести content megapack; (6) выполнить требуемое
точечное дополнительное исследование новых зависимостей и проверку
согласованности ответов; (7) выполнить `check_questions.py` до §6; (8)
сформировать скорректированное описание и запросить подтверждение §6.
Уточняющие вопросы допускаются только для конкретных противоречий между
ответами, исходным описанием, сканом и исследованием; после §6 вопросы о
содержании ТЗ запрещены. До Stage 10 разрешены только
операционные вопросы, необходимые для определения workspace/project context.
Exit 42 у `check_description.py` означает только отсутствие/непригодность
описания и MUST NOT трактоваться как требование перезапуска Harness. Результат
проверки индекса НЕ фиксируется в `прогресс.json` как постоянный результат;
`прогресс.json` записывается только скриптами.

#### Scenario: допустимый вопрос до readiness
- **WHEN** нет корня workspace или source locations и Stage 10 ещё не пройден
- **THEN** агент задаёт только необходимый операционный вопрос; никаких
  вопросов по содержанию ТЗ, Self-Grill или анализа

#### Scenario: описание запрашивается после Stage 10
- **WHEN** все стадии 2–10 успешно завершены
- **THEN** агент запрашивает/сохраняет исходное описание, выполняет
  `check_description.py`, затем запускает полный скан и исследование

#### Scenario: описание не прошло description gate
- **WHEN** `check_description.py` возвращает exit 42
- **THEN** агент выполняет только предписание получения/исправления описания;
  MCP/Harness restart не требуется по одному этому коду

#### Scenario: аналитика до готовности
- **WHEN** агент начинает DESCRIPTION GATE, полный скан, Self-Grill или
  content questions до завершения стадий 2–10
- **THEN** это нарушение; агент останавливается

### Requirement: Phase A/B preflight

Preflight MUST be two-phase for the complete dependency inventory, not only
for Unica. The global contract and complete Phase A/Phase B dependency groups
are defined by `preflight-integration` and `deps-walk`.

Phase A runs every applicable host-level check across Harness, Python/bootstrap
and pinned packages, settings, format-agent, grilling, tz-1c-style and other
installed skills, Word COM/LibreOffice renderer checks, PowerShell, WScript,
and the Unica plugin/runtime/transport slice. For Unica, Phase A validates
local plugin/runtime artifacts, MCP initialize and active-session transport
evidence only; it MUST NOT call a workspace-level `unica.*` operation or
require project association, user samples, `v8project.yaml`, Git readiness or
index readiness. The shared `check_write` guard precedes every external or
expensive probe that depends on the work folder.

Phase B orchestration begins immediately after Phase A passes and the first
live `unica.view {}` returns `workspaceRoot` and source-set evidence. The
workspace root is accepted as execution context; this is not project
association or project selection. Project association/selection,
`v8project.yaml` creation/verification and Git preparation are ordered
preparation actions INSIDE Phase B:

1. run `find_config.py` once to associate/select the project and update
   `projects.yaml`; if association is missing or ambiguous, pause for the
   user's selection before continuing;
2. create or update `v8project.yaml` from the actual `unica.view {}` data;
3. prepare the Git repository and approved policy files;
4. call `unica.view {}` again to verify the current workspace after the
   configuration and Git preparation changes; reconnect only on a real
   mismatch or link failure;
5. invoke `preflight.py --phase B` for the final read/validation dispatch of
   all Phase B dependency rows (project association/manifest, project and
   sample layout, v8project/source sets, Git and repository policy).

The final Phase B dispatcher MUST validate artifacts produced by steps 1–4;
it MUST NOT repeat their mutating preparation actions. `find_config.py` runs
once during Phase B preparation; final dispatch validates the resulting
`projects.yaml` association read-only. A failed preparation step blocks the
final dispatch and analysis.

After Phase B Preflight passes, the Unica readiness tail runs in order:
`unica.search`/control search, all pages of `unica.check {}`, then the control
metadata read. These live gates remain required before DESCRIPTION GATE and
analysis; a green Phase B dispatcher alone is not sufficient.

Phase B reuses valid Phase A results from the same orchestration and
revalidates only shared guards, volatile/session-bound checks or checks
invalidated by changed inputs. A separate Phase B process MUST validate the
run-scoped Phase A handoff contract in `preflight-integration`.

Phase B dependencies encountered during Phase A are `[DEFERRED]`, not PASS
or SKIP. Required applicable failures block; optional failures remain WARN;
platform mismatch is `NOT_APPLICABLE` even when the dependency is required
and enabled; required plus disabled is FAIL. Phase A with no blocker but
pending Phase B exits 2; blockers or invalid ordering exit 1. Preflight exit
0 means both phase dispatches passed, but the Unica index/check/metadata tail
still gates analysis.

#### Scenario: Phase B starts after workspace view

- **WHEN** Phase A passes and `unica.view {}` returns an unambiguous workspace
- **THEN** Phase B begins even though project association, v8project and Git are not yet prepared

#### Scenario: final Phase B dispatch follows preparation

- **WHEN** project association is selected, v8project is verified and Git preparation is complete
- **THEN** `preflight.py --phase B` validates all Phase B rows once without repeating the preparation actions

#### Scenario: ambiguous project association

- **WHEN** `find_config.py` returns exit 3 because it cannot resolve a unique project
- **THEN** Preflight reports WARN and Phase B pauses for explicit user selection
  before `v8project.yaml` or Git mutation; no MCP restart is triggered

#### Scenario: non-Unica Phase A failure

- **WHEN** Unica transport passes but a required Python package, skill, renderer, application or OS tool fails
- **THEN** Phase A remains blocked by that independent failure

#### Scenario: Phase B reuses same-run Phase A results

- **WHEN** Phase B starts in the same orchestration and Phase A inputs are unchanged
- **THEN** expensive stable Phase A probes are not rerun; only volatile, session-bound or input-invalidated checks are revalidated

### Requirement: Phase-aware deps check
Манифест зависимостей (`references/deps.yaml`, `references/deps.template.ru.yaml`,
`gen_deps.py`) MUST маркировать каждую запись фазой (A или B). Phase A не
блокируется отсутствием `v8project.yaml`; Phase B обязана проверить наличие и
корректность файла (включая границы путей, symlink/reparse-point). Отключение
обязательной записи (`enabled: false`) запрещено — это FAIL. Отложенная запись
обязана быть явно отмечена и выполняться на своей фазе; «отложен» никогда не
означает «пропустить».

#### Scenario: обязательная запись отключена
- **WHEN** обязательная запись манифеста помечена `enabled: false`
- **THEN** check_deps выдаёт FAIL, не SKIP

### Requirement: resume — порядок проверки
При возобновлении работы или запуске в новой MCP-сессии агент MUST выполнить
— в этом порядке: 1) `check_progress.py` (прочитать записанный стейт);
2) перепроверить текущую MCP-связь и session-bound Phase A checks, а также
Phase A checks с изменившимися входами или истёкшей актуальностью; неизменённые
same-run результаты дорогих проверок библиотек, renderer и навыков MUST
переиспользовать; 3) убедиться в текущем workspace через `unica.view {}`
(согласованность `workspaceRoot` и source sets с ожидаемым состоянием);
4) выполнить контрольный поиск (готовность RAM-индекса). Новый вызов
индексации не требуется, если контрольный поиск подтвердил уже готовый индекс;
если он cold/pending, действует обычный контракт ожидания и taskId.

#### Scenario: возобновление
- **WHEN** агент возобновляет работу в новой сессии
- **THEN** порядок — check_progress.py → текущие session-bound/invalidated Phase A checks → `unica.view {}` → контрольный поиск; неизменённые дорогие проверки повторно не запускаются

### Requirement: resume — постоянные артефакты vs live- readiness
Агент MUST разделить постоянные артефакты (`settings.yaml`, `projects.yaml`,
`v8project.yaml`, `v8project.local.yaml`, `.gitignore`, `.gitattributes`,
Git-репозиторий (root, HEAD, Git index tree и tracked-worktree diff),
`source_inventory_sha256`, рассчитанный детерминированно по относительным путям и SHA-256 содержимого для всех файлов, допускаемых Unica source sets (локальный filesystem snapshot по source sets из `unica.view {}`; включая untracked и Git-ignored; исключая `.git/`, temp, секреты, локальные служебные данные, generated-файлы, зеркала и пакеты), и временную живую готовность (MCP-связь,
RAM-индекс, результат контрольного поиска — не фиксируется в
`прогресс.json`). Git fingerprint SHA-256 от `git diff --raw -z --no-abbrev
HEAD` учитывает только tracked-файлы и не заменяет source inventory digest.
В `прогресс.json` сохраняются только fingerprints; содержимое файлов,
полный список путей, секреты и сырые локальные пути не записываются. Изменённые артефакты → повтор соответствующих
стадий; baseline обновляется только после успешного прохождения владельца
стадии; старый progress без fingerprints считается непроверенным.

#### Scenario: артефакты не изменились
- **WHEN** check_progress.py показывает неизменённые артефакты и Git-стейт
- **THEN** агент не повторяет обнаружение/генерацию конфигурации/Git-подготовку; только перепроверка live-сессии и RAM-индекса

#### Scenario: артефакты изменились
- **WHEN** один или несколько постоянных артефактов изменились с момента последней сессии
- **THEN** агент повторяет только соответствующие стадии настройки (обнаружение/генерация конфигурации/Git-подготовка для изменённого артефакта), затем перепроверяет workspace и индекс

### Requirement: Preflight phases preserve all existing checks

The two-phase Preflight MUST preserve every existing check and its semantic
depth. Only phase ownership and invocation order may change. Phase A retains
Harness, work-folder write access, runtime and pinned package checks, settings,
format-agent, grilling, tz-1c-style and other installed-skill integrity,
renderer aggregate (Word COM/LibreOffice), PowerShell, WScript and Unica
plugin/runtime/cache/handshake/active-session checks. Phase B retains project
association, project/sample layout, v8project/source-set validation, Git
policy/readiness and repository checks. This is the complete existing
inventory; it is not an Unica-only subset. Existing result registration,
`_line()`, `emit_user_message()`, message catalogue, child-output forwarding
and final-report behavior MUST remain intact. Phase B MUST reuse valid Phase A
results from the same orchestration and revalidate only shared guards,
volatile/session-bound checks and checks invalidated by changed inputs.

#### Scenario: existing non-Unica check remains mandatory

- **WHEN** the two-phase dispatcher is used
- **THEN** every existing mandatory non-Unica check still executes at its
  original semantic depth in its assigned phase

### Requirement: Phase-scoped invocation is not overall readiness

Phase A MUST report later-phase checks as DEFERRED and return exit 2 when
Phase A itself has no blocker. Phase B MUST reuse valid results from the same
orchestration, revalidate only shared guards, volatile/session-bound checks
and checks invalidated by changed inputs, then execute all Phase B checks.
It MUST NOT rerun every expensive Phase A probe by default. A separate Phase B
invocation MUST verify same-run Phase A result identity and current session
guards; stale prior-session results MUST NOT be trusted. Exit 0 is allowed
only after all applicable mandatory checks in both phases pass; exit 1 means
blocker or invalid ordering. Exit 2 MUST NOT permit DESCRIPTION GATE or analysis.

#### Scenario: Phase A passes

- **WHEN** all Phase A checks pass but workspace configuration and Git are
  not yet prepared
- **THEN** Preflight reports Phase B as DEFERRED, exits 2 and permits only
  `unica.view`, configuration and Git setup

#### Scenario: Phase B completes

- **WHEN** Phase B reuses valid Phase A results and all applicable Phase B
  checks pass
- **THEN** Preflight exits 0 and analysis may proceed

### Requirement: Git fingerprint does not stand in for the Unica source inventory

Resume MUST compare the source-inventory digest for the exact set of files
the current Unica indexer can admit: a local deterministic filesystem snapshot
of the selected source sets reported by `unica.view {}` — workspaceRoot plus
source sets — admitted files tracked, untracked and Git-ignored alike
(`.gitignore` does NOT exclude anything). Exclusions are only definitional:
`.git/`, temp, secrets, local service data, generated files, mirrors and
packages. Symlinks and reparse points that resolve outside the workspace
root (or into an excluded area such as `.git/`, temp or secrets) MUST NOT be
admitted: they MUST NOT be read following the link, MUST NOT be followed or
included in the inventory, and their presence yields INCOMPLETE, never a PASS.
Every admitted file MUST be readable and stable during the scan; a
missing/unreadable/changing file, an incomplete or unstable snapshot, or
indistinguishable file identity yields INCOMPLETE, never a PASS. The digest
is computed deterministically over relative paths and SHA-256 of the file
contents. A Git diff digest alone MUST NOT be used to decide that the source
set is unchanged, because it excludes untracked files. Any addition, deletion,
rename or content change within an admitted source set invalidates the
previous index baseline even when HEAD, Git index tree and tracked-worktree
diff are unchanged.

#### Scenario: an untracked source file changes

- **WHEN** an untracked BSL file inside an admitted source set is added or edited
- **THEN** the source-inventory digest changes and live index readiness must be reconfirmed

#### Scenario: filesystem snapshot is incomplete

- **WHEN** an admitted file is missing, unreadable or changes during the scan
- **THEN** the source-inventory check reports INCOMPLETE, never a PASS

#### Scenario: symlink escapes the workspace

- **WHEN** a symlink or reparse point inside an admitted source set resolves
  outside the workspace root (or into an excluded area)
- **THEN** the link is not read, followed or included in the inventory, and
  the source-inventory check reports INCOMPLETE, never a PASS

### Requirement: Phase A result handoff is run-scoped and ephemeral

When Phase A and Phase B execute in separate Preflight processes, Phase A
MUST write the `tz-preflight-phase-a/v1` handoff defined in
`preflight-integration` under the OS temporary directory. Phase B MUST
receive the same `run_id` and validate its digest, context fingerprints and
four-hour expiry. It MUST NOT use `прогресс.json` as a phase-transfer file.
Stable checks may be reused only when their input fingerprints still match;
current-session/MCP connectivity checks are always revalidated in Phase B.
The handoff is deleted after a terminal Phase B result or expiry.

#### Scenario: Phase B process resumes same run

- **WHEN** Phase B receives a valid, unexpired handoff with matching context
- **THEN** it reuses unchanged stable Phase A checks and revalidates volatile/session-bound rows

#### Scenario: Phase B process has no valid handoff

- **WHEN** the sidecar is absent, expired, corrupt or bound to another work root/build/dependency manifest
- **THEN** Phase B exits 1 and instructs the agent to rerun Phase A; it MUST NOT infer success from `прогресс.json`

#### Scenario: Phase B dispatcher precedes indexing

- **WHEN** Git preparation and the post-Git workspace confirmation have completed
- **THEN** the final read-only `preflight.py --phase B` dispatch runs before the first `unica.search`; an incomplete or failed Phase B blocks indexing and analysis

### Requirement: Samples pack is completed before extraction

The mandatory samples pack MUST be completed once at the end of production
Step 3, after the candidate sample set and project identity have been
confirmed and BEFORE Step 4 runs `extract_spec`. It consolidates the confirmed
sample set, target document code, PII mode and template scope. The PII-mode
question and unresolved target-code question MUST be moved out of the Step 2
§2 megapack into this Step 3 pack. Values already supplied by the canonical
project manifest or direct user answer MUST be reused; the agent MUST ask only
for unresolved mandatory values. The target document code MUST NOT be inferred
from a sample filename. A code parsed from a sample filename MAY be used only
to identify that reference sample or locate an existing reference TZ in the
project library; it MUST NOT become the target document code. For business-TZ,
ask the existing PII choice (sanitize/keep). For technical-TZ, skip the PII
question and explicitly persist the current documented default `sanitize`.
The Step 3 pack MUST persist sample selection, target code, PII mode and
template scope through the project initialization/manifest handoff. Step 3a
may classify the already-known target code as existing/new in the library,
but MUST NOT ask for the code again or infer target identity from sample
filenames. Step 5 consumes saved values and MUST NOT issue the pack again.

#### Scenario: samples pack is complete before extraction
- **WHEN** Step 3 has confirmed the sample set and Step 4 is about to run
  `extract_spec`
- **THEN** sample choice, document code, PII mode and template scope are
  present in project state; extraction is blocked while a required value is
  unresolved

#### Scenario: a value is already known
- **WHEN** sample choice, code, PII mode or template scope has already been
  explicitly answered or stored
- **THEN** the pack reuses that value and does not ask the same question again

#### Scenario: Step 5 follows a completed samples pack
- **WHEN** the agent reaches Step 5 after a completed Step 3 samples pack
- **THEN** Step 5 consumes the stored values and does not repeat the pack

### Requirement: Implementation and documentation are delivered together

This OpenSpec change MUST include the runtime implementation, regression tests,
agent instructions, user/maintainer documentation and generated deployment
mirror required by the approved process. The canonical source files under
`.zcode/skills/tz-rezultat-hz/` MUST match this spec. Their mirrored
counterparts under `конвейер/` MUST be regenerated from the canonical source
and MUST NOT diverge. Every current operational description of the process
must describe the implemented order, question timing, exit/status semantics
and readiness gates. No separate implementation change may defer these
deliverables.

A file may remain unchanged only when the final impact review explicitly
records that it does not describe or implement any affected behavior.
Historical audit reports and archived OpenSpec changes are immutable records,
not current operational instructions, and MUST NOT be rewritten.

#### Scenario: runtime changed but an instruction remains stale
- **WHEN** implementation changes but an in-scope instruction or document
  still describes the previous process
- **THEN** this OpenSpec change is incomplete and MUST NOT be archived

#### Scenario: canonical source and mirror diverge
- **WHEN** a changed canonical skill file has a missing or differing
  `конвейер/` counterpart
- **THEN** the mirror is regenerated and the change remains incomplete until
  `sync_check.py` reports no drift

#### Scenario: docs and tests match the implementation
- **WHEN** runtime, tests, canonical instructions, user documentation and
  generated mirror all pass their validation gates
- **THEN** this change may be considered complete and reviewed as one unit


### Requirement: Per-file impact matrix is a normative closure gate
This change MUST maintain `impact-matrix.md` as the per-file inventory of
all runtime, configuration, OpenSpec, test, documentation, mirror and
packaging artifacts affected by the new startup process. Every affected file
MUST have a specific target behavior and a concrete verification criterion.
A file may remain unchanged only with an explicit VERIFY/RETAIN disposition
and a reason. After completing the initial inventory, the repository MUST be
searched again for indirect dependencies and obsolete process claims. Every
newly found file MUST be added to the matrix, followed by a repeat consistency
review of the entire matrix. The matrix is not closed until a complete
second-pass search produces no new affected files.

#### Scenario: a newly affected document is found
- **WHEN** a second-pass search finds a current document, script, test, mirror
  or packaging dependency not represented in the matrix
- **THEN** the file is added with target behavior and verification, and the
  whole matrix is rechecked before implementation proceeds

#### Scenario: a matrix row has no verifiable target
- **WHEN** an UPDATE/ADD row has no specific expected behavior or acceptance
  criterion, or a RETAIN row has no rationale
- **THEN** the normative inventory is incomplete and implementation MUST NOT
  start

#### Scenario: the full second pass finds no new files
- **WHEN** all remaining repository areas have been checked and no new
  affected file is found
- **THEN** the matrix may be marked closed for the specification phase;
  runtime implementation and tests remain separate incomplete tasks
### Requirement: Step 2 megapack does not own PII mode or new-TZ code
The Step 2 content megapack MUST NOT ask the PII-mode question or the
unresolved new-TZ document-code question. Those questions belong exclusively
to the Step 3 samples pack, after the sample set is confirmed and before
`extract_spec`. The PII question remains conditional on business-TZ; for
technical-TZ the documented default MUST be recorded. An already-known code
from the canonical project manifest or a direct user answer is reused. The
Step 3a new/existing library question MUST use the already established code
and MUST NOT ask for it again. A code MUST NOT be inferred from sample names.

#### Scenario: PII and code questions are issued
- **WHEN** the agent issues the Step 2 content megapack
- **THEN** it contains neither the PII-mode question nor the new-TZ code
  question; unresolved values are collected once in Step 3

#### Scenario: Step 3a classifies an existing or new TZ
- **WHEN** the agent reaches Step 3a after the samples pack
- **THEN** it classifies the already-known code as new/existing in the library
  without asking for the code again

#### Scenario: sample filename contains a reference code
- **WHEN** a sample filename contains a code-like string
- **THEN** it may identify the reference sample or an existing reference TZ,
  but it is not adopted as the target document code


### Requirement: Progress records do not persist absolute machine paths
Every record written to `прогресс.json` MUST identify durable output
artifacts by workspace-relative paths rooted at the directory containing
`прогресс.json`, never by absolute machine-local paths. The owning writer
MUST reject an artifact that resolves outside the work root. `check_progress.py`
MUST resolve relative artifact references against `--work` and MUST reject
absolute paths, parent traversal (`..`), symlink/reparse-point escapes and
invalid references outside the work root. Legacy records containing absolute
artifact paths MUST be treated as unverified and MUST NOT be accepted as
evidence that a step is complete. Persistent file contents, credentials,
full source file lists and raw machine-local paths MUST NOT be written.

#### Scenario: record contains a workspace-relative artifact
- **WHEN** a gate records an artifact inside the work folder
- **THEN** прогресс.json stores a normalized relative reference and
  check_progress resolves it against the supplied work root

#### Scenario: artifact lies outside the work root
- **WHEN** a gate attempts to record an artifact outside the work folder or
  through a symlink/reparse point that escapes it
- **THEN** the write is rejected and the owning gate cannot mark the step PASS

#### Scenario: legacy absolute path
- **WHEN** check_progress reads an older record containing an absolute path
- **THEN** it marks that record unverified and requires the owning stage/gate
  to validate the artifact again
