# preflight-unica

## ADDED Requirements

### Requirement: Phase A preflight and first live call order
Preflight Phase A MUST проверять локальную инфраструктуру и транспорт Unica: выбранную регистрацию plugin cache, runtime/artifact integrity, MCP initialize handshake и подключение к текущей клиентской сессии по connection/tool-pool metadata. Phase A MUST NOT требовать реальный `unica.*` workspace-запрос и MUST NOT заявлять workspace/index/repository readiness. После Phase A первым live workspace-вызовом выполняется `unica.view {}`; затем внутри Phase B выполняются project association, подготовка/проверка `v8project.yaml` и Git; первый индексирующий вызов `unica.search` разрешён только после этих действий.

#### Scenario: preflight Phase A не создаёт v8project.yaml
- **WHEN** рабочая папка без v8project.yaml запускает preflight
- **THEN** preflight завершает Phase A (регистрация плагина, сессия) без
  создания v8project.yaml; создание — после unica.view, по фактическим данным

### Requirement: Preflight не прогревает индекс и не заявляет его готовность
Preflight MUST NOT прогревать индекс Юники (отдельный bootstrap-процесс или иной
процесс) и MUST NOT печатать готовность индекса как факт. Прогрев — первый
вызов `unica.search` в активной сессии (агент), после `unica.view`, создания/
подтверждения `v8project.yaml` и Git-шага.

#### Scenario: отчёт preflight не заявляет прогрев
- **WHEN** preflight завершает блок Unica
- **THEN** в отчёте есть только информационная строка «прогрев — первым вызовом
  индексации (агент)», без статуса готовности индекса

### Requirement: Нет штатного фолбэка на скан по выгрузке при первоначальной подготовке
Агент MUST NOT использовать фолбэк на скан по выгрузке (прямое сканирование / экспорт конфигурации) как замену живому индексу при первоначальной подготовке:
- первоначальный поиск/обнаружение исходников;
- первоначальное индексирование (прогрев);
- подтверждение готовности индекса (контрольный поиск);
- обязательное начальное `unica.check {}`.

#### Scenario: индекс не готов при первоначальной подготовке — СТОП
- **WHEN** агент не получил валидный результат контрольного поиска (или
  `unica.check` не дал зелёного вердикта) при первоначальной подготовке
- **THEN** агент СТОП-ит работу с сообщением причины; скан по выгрузке,
  экспорт конфигурации или иной обход ЗАПРЕЩЕНЫ

### Requirement: Фолбэк research-by-export разрешён для последующих этапов Deep Research
После успешно пройденной первоначальной подготовки агент MAY использовать фолбэк на скан по выгрузке, если Unica позже недоступна — и использование MUST быть явно помечено («данные не получены через Unica»). Остальные правила Deep Research не меняются.

#### Scenario: Unica недоступна после успешной первоначальной подготовки
- **WHEN** первоначальная подготовка завершена, а позже Unica недоступна
- **THEN** агент может выполнить research-by-export с явной пометкой
  «данные не получены через Unica»; остальные правила Deep Research
  (full scan, object map, последующие этапы ТЗ) не меняются

### Requirement: Статус сети не является блокером
Preflight MUST сообщать о недоступности прямого HTTPS как «не блокер»:
рабочий handshake через прокси достаточен для Юники. Формулировка
«[FAIL] прямой HTTPS заблокирован» при рабочем handshake запрещена —
статус MUST быть предупреждением, не FAIL.

#### Scenario: Прямой HTTPS закрыт, handshake через прокси работает
- **WHEN** preflight фиксирует недоступность прямого HTTPS, но handshake Юники
  успешен
- **THEN** статус выводится как предупреждение «не блокер», preflight не
  останавливается.

### Requirement: Unica is one Phase A dependency slice, not the phase dispatcher

The Unica-specific checks in this capability define only the Unica slice of
the common Preflight registry: plugin registration/version, runtime,
handshake and active-session connectivity. They MUST NOT define the global
ordering of dependency checks, bypass the work-folder writability guard, or
suppress checks for other applications, libraries, renderers and skills.
The shared phase dispatcher and dependency manifest own global order and
Phase A/Phase B membership.

#### Scenario: Unica is ready but another required component is not

- **WHEN** the Unica plugin/session checks pass but a required Python package,
  installed skill, renderer or OS tool check fails
- **THEN** Preflight remains blocked by that independent check and displays
  both check results in the common report
