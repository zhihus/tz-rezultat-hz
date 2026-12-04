# Design: preflight-algorithm-fixes

## Архитектура (8.1–8.5)

### 8.1 Единая модель результата проверки
Каждый этап проверки возвращает структурированный результат, а не только
плоскую строку отчёта:

```
CheckResult {
  id: str                    # машинно-читаемый идентификатор проверки
  status: PASS | WARN | FAIL | SKIP | NOT_APPLICABLE | INCOMPLETE
  required: bool             # обязателен для сдачи (блокер) или нет
  platform: win-x64 | linux-x64 | any | missing   # обязательность применимости
  description: str
  reason: str                # техническая причина, если статус ≠ PASS
  recommendation: str        # что сделать (ДЕЙСТВИЕ)
  auto_fixed: bool           # факт безопасного авто-исправления
  recheck: bool              # нужен ли повторный прогон проверки
  lines: list[str]           # строки отчёта (для совместимости плоского вывода)
}
```

`_line()` сохраняется как форматер строк, но все проверки регистрируются в
общем списке результатов, который передаётся в финальную функцию вердикта.

### 8.2 Запрет ложного PASS
PASS допустим ТОЛЬКО если: проверка реально выполнена и подтверждена, даны
достаточные данные, внешний/непрозрачный результат (MCP, handshake) —
валидное ответы, а не «нет ошибок». Любая попытка присвоить PASS при:
исключении, невалидном ответе, отсутствии данных, неверифицированном
обязательном компоненте, неинтерпретируемом ответе → INCOMPLETE (или FAIL,
если проверка обязательна). Harness-проверка zcode: WARN (непроверяемость),
никогда не PASS.

### 8.3 Безопасные авто-исправления
Допустимы только однозначно безопасные действия:
- перенос образцов из неавторизованных мест в `references/business|tech` —
  без перезаписи; при коллизии имён — FAIL + решение пользователя;
- перемещение мёртвого кэша gen_py в `gen_py_backup/` (имя с уникальным
  suffix, перезапись запрещена);
- копирование format-agent из рантайма в рабочую папку (после сверки src);
- авто-развёртывание skills из bundle (при отсутствии — это ожидаемое
  поведение, регистрируется как ИСПРАВЛЕНО).
Запрещено: удаление файлов пользователя, перезапись существующих
файлов, скачки/установка компонент «молча» без явного режима (кроме
существующего прокси-prefetch рантайма Unica — он остаётся, но с честной
строкой ДЕЙСТВИЕ и честным вердиктом после).

### 8.4 Порядок проверок
```
1. условия старта (Phase A): harness, проверка активной сессии (без Unica)
2. проверка доступности рабочей папки (write check)
3. платформа/окружение (Phase A): runtime (python) + pinned imports (платформо-зависимо)
4. локальные компоненты: format-agent, skills (grilling/tz-1c-style/self),
   раскладка образцов, раскладка проектов
5. внешние сервисы (Phase A): Unica (plugin/runtime cache, сеть, handshake);
   v8project.yaml — Phase B (после unica.view), НЕ Phase A
6. авто-исправления → повторная проверка исправленного
7. финальный вердикт + отчёт
```
Скачивание/перенос/удаление/замена НЕ выполняются до прохождения чеков
п.1–3 (блокирующие условия). Harness/write — до всего. find_config — Phase B,
НЕ часть Phase A; ни один код find_config не является безусловным рестартом
и не прерывает preflight до Unica-проверок. Создание/исправление
v8project.yaml — стадия агента (после `unica.view`), не скриптовый исход.

### 8.5 Диагностический отчёт
Финальный отчёт содержит: что проверено, что НЕ проверено (и почему —
SKIP/NOT_APPLICABLE), что исправлено (ИСПРАВЛЕНО), что упало ([FAIL]),
почему дозволено или запрещено продолжать (блокеры), что нужно сделать
пользователю/агенту (ДЕЙСТВИЕ). Модель читает только конец отчёта.

## Платформо-применимость
- `win-x64`: pywin32 pins, word COM, powershell, wscript, локальная версия
  Unica (win-x64).
- `linux-x64`: pins sans pywin32, LibreOffice (headless), grilling/skill
  checks, runtime/bootstrap.
- Другие платформы (darwin и пр.) → проверки честно получают NOT_APPLICABLE;
  runtime/bootstrap честно получает FAIL (не поддерживается).
- Dep-запись может носить `platforms: [win-x64]` или `platforms: [any]`.

## Обязательность
- Обязательные (блокеры): runtime (python), pinned packages Current-platform,
  format-agent, skills grilling/tz-1c-style/self, рабочая папка, harness
  (zcode — WARN, остальные OK), deps сам (целостность файла).
- Обязательные на текущей платформе rendering: word COM (win-x64, WARN если
  раньше требовался) / libreoffice (linux-x64) — независимо: один из двух —
  критерий готовности рендера; отсутствие ОБОИХ → FAIL.
- v8project.yaml: NOT_APPLICABLE в Phase A (файл ещё не требуется);
  Phase B: required FAIL, если файл отсутствует или невалиден (пустой
  source-set, путь вне workspace, symlink/reparse-point escape). Файл создаёт
  агент после unica.view; find_config.py его не создаёт и не исправляет.
- Необязательные: wscript, powershell (tools), libreoffice/word COM неблокирующий
  остаток, сеть Unica (только диагностика).

## Правила вердикта (финальный)

1. Невалидный harness/рабочая папка/обязательная проверка → exit 1 с
   диагностикой; специального exit 42 для перезапуска нет.
2. Исключение в проверке → FAIL/INCOMPLETE; сборка отчёта продолжается.
3. Required FAIL или required INCOMPLETE → exit 1.
4. Required SKIP запрещён; NOT_APPLICABLE допускается только для явно
   неприменимой платформы, не как обход обязательной проверки.
5. Optional FAIL отображается как WARN и не блокирует.
6. Phase B, не выполненная полностью, или невалидный deps dispatcher блокирует
   процесс и даёт exit 1.
7. Только завершённые обязательные проверки без блокеров → exit 0.

Preflight имеет только два process exit code: 0 (готово) и 1 (блокер).
Рестарт — конкретное диагностическое действие, а не код возврата.

## find_config contract

`find_config.py` only maintains the configuration-to-project association
and project selection. It MUST NOT create or modify `v8project.yaml`.
Its exit codes are:
- 0 — association found/current or registration succeeded;
- 1 — required PyYAML dependency missing;
- 2 — input configuration path/work folder invalid or unreadable;
- 3 — no unambiguous association; WARN and user project selection before
  project-specific lifecycle work;
- 4 — internal failure with diagnostic output;
- any other code — FAIL/INCOMPLETE, report the numeric code and output tail.

Exit 3 is not a session restart. No find_config exit code requests a Harness
restart. The script runs in Phase B after `unica.view {}`; creating or fixing
`v8project.yaml` remains the agent's own stage. After a real profile change,
the agent confirms current workspace state via `unica.view {}` and reconnects
only if the connection fails or the observed workspace does not match.

## Shipped dependency manifest

The declaration schema is stable id, name, phase, required, optional platforms
and enabled. Manifest status/severity/observed path fields are prohibited;
checks produce a structured result at runtime. The shipped file is validated
or reconstructed when missing before Phase A. An existing mismatched generated
file is a blocker and is never silently overwritten.
## Compatibility with the existing Preflight implementation

This design is additive. Existing checks and their full-depth implementations
MUST be retained: Harness, work-folder write access, Python/runtime and pinned
packages, renderer aggregate verdict, settings, format-agent, project and
sample layout, installed skills, Unica plugin/cache/runtime, handshake and
active MCP session. Refactor the dispatcher/order only; do not remove,
duplicate, weaken, or convert an existing mandatory check into an optional
one. Phase A owns local prerequisites and live Unica connectivity; Phase B
owns project association, v8project.yaml, Git and repository readiness.

Canonical statuses also include DEFERRED. It means a later-phase check has
not run; it is not PASS/SKIP and prevents overall readiness. Phase A may
continue to unica.view only when its own mandatory checks pass; its process
exit is 2 (PHASE_PENDING), not 0. Phase B reruns Phase A in the current
session and then all Phase B checks. Only complete A+B success returns 0;
blocker/order failure returns 1; pending Phase B returns 2.

Platform applicability is evaluated after declaration validation and
enablement. required=true + enabled=false is always a manifest FAIL.
optional + enabled=false is SKIP. An enabled row whose declared platforms do
not include the current platform is NOT_APPLICABLE and non-blocking even when
required=true; requiredness applies only on an applicable platform. On an
applicable platform, required FAIL/INCOMPLETE blocks; optional FAIL/INCOMPLETE
is rendered as WARN.

Output compatibility is mandatory: preserve the shared result registry,
_line() formatting, emit_user_message(), existing message keys, child-output
forwarding and the final report in finally. Deduplicate only the same message
key; distinct blockers must all be shown. Child [USER_MESSAGE] output is
forwarded for both zero and non-zero child exit codes, without duplicating the
same key. Unexpected exceptions still produce a structured blocker and the
final report exactly once.
