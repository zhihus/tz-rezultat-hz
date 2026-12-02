# Proposal: preflight-review-fixes

## Why

Code Review от 2026-12-02 подтвердил ряд дефектов в `scripts/preflight.py`:
утечки дочерних процессов Unica (запуск без `try/finally`, нет `wait()`),
незакрытые файлы, некорректный порядок проверок (тяжёлый прогрев Unica до
проверки доступности рабочей папки), Word COM без `finally`, мёртвый
параметр `proxy`, нечитаемый парсер реестра `ProxyServer`, дублирование
логики кэша рантайма. Все дефекты воспроизводимы, но не блокируют работу
конвейера — их нужно закрыть, не меняя внешнего контракта (формат отчёта,
коды возврата 0/42, статусы).

## What Changes

- **Порядок проверок**: `check_write` выполняется до `check_deps`; при
  неудаче `check_write` — ранний выход без прогрева Unica.
- **Процессы Unica** (handshake/index): `try/finally` вокруг `Popen`,
  `terminate()` + `wait(timeout)` с `kill()`-fallback, обработка
  `BrokenPipeError` на `stdin`.
- **Файлы**: все `open(...)` → `with open(...)`.
- **Word COM**: `word.Quit()` в `finally`; единственный импорт
  `win32com.client`.
- **Мёртвый параметр** `proxy` в `check_unica` удаляется.
- **Парсер прокси**: `_proxy_host_port` корректно обрабатывает форматы
  реестра `http=host:port`, `http=...;https=...`, `scheme=host:port`.
- **Дедупликация**: единый путь проверки кэша рантайма в `check_unica`
  и `_unica_plugin_block`/`_unica_runtime_cache_slice`.
- **Sys.path**: единый guard перед `sys.path.insert(0, _SKILL_DIR)`.
- **Тесты**: прокси-парсер, proc-leak, error-path settings/projects,
  Word COM quit-failure.

**BREAKING**: нет. Публичные сигнатуры сохраняются; `check_unica` теряет
мёртвый параметр `proxy=` — это зафиксировано в задаче R5 и проверено
тестами.

## Capabilities

### New Capabilities
- `preflight-diagnostics`: надёжность и корректность диагностики
  `preflight.py` — порядок проверок, управление процессами, закрытие
  ресурсов, парсинг прокси, дедупликация кэша рантайма

### Modified Capabilities
- (нет)

## Impact

- `.zcode/skills/tz-rezultat-hz/scripts/preflight.py` (основной файл)
- `конвейер/preflight.py` (mirror — в том же коммите)
- `tests/` (новые/обновлённые тесты)
- Затронут `sync_check.py` — после фикса он должен печатать «чисто»
