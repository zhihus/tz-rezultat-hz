# Design: preflight-review-fixes

## Context

See proposal.md — Why. Сейчас при `main` (`preflight.py` L1386–1409)
`check_deps` выполняется раньше `check_write`, а внутренние функции
обходят ресурсы без `with`/`finally`. Текущие функции не разделяются:
`check_unica` и `_unica_runtime_cache_slice` содержат похожую, но
рассинхронизировавшуюся логику кэша рантайма.

## Goals / Non-Goals

**Goals:**
- Порядок проверок: `check_write` → `check_deps` (раньше — наоборот).
- Гарантированное завершение процессов Unica и Word COM при любом исключении.
- Закрытие файлов через `with`.
- Единая логика кэша рантайма (sha256/`.partial`/сеть/prefetch) в один
  фрагмент, вызываемый из `check_unica` и `_unica_plugin_block`.
- Корректный парсер `ProxyServer` (`http=host:port`, `;`-разделители).
- Мёртвый параметр `proxy` удалён; тест-наборы синхронизированы.

**Non-Goals:**
- Не меняем внешний контракт (формат отчёта, коды 0/42, имена функций
  кроме E6).
- Не меняем зеркало `конвейер/` и установку скилла вне задачи этого change.
- Не автоматизируем очистку `gen_py_backup/` (P3, отдельное обсуждение).

## Decisions

### 1. Порядок проверок
`check_write` перед `check_deps`; при `False` — ранний  выход из `main`
(после `find_config`, который может вернуть 42). Альтернатива (оставить
порядок) — отвергнута: не записывается рабочая папка → унизительный
прогрев Unica до 900 с, прежде чем понять, что нечего проверять.

### 2. Процессы Unica
Хелпер `_run_bootstrap_proc(args, stdin_text, timeout)` — общий для
handshake и index: `Popen` внутри `try`, `finally`: `stdin.close()`
(с `BrokenPipeError`-guard), `terminate()`, `wait(timeout=5)`,
`kill()`-fallback. Альтернатива (одиночные `terminate` без wait) —
отвергнута.

### 3. Закрытие файлов
`with open(...)` везде; при непарсяжем — `[WARN]` + действие. Никаких
дополнительных исключений не допускаем.

### 4. Word COM
`try: word = DispatchEx(...); finally: word.Quit()` (с catch внутри
finally). Единственный верхнеуровневый `import win32com.client`.

### 5. Парсер прокси
`_proxy_host_port`: сначала снять `scheme://` префикс, затем разделить по
`;` и взять первую запись, затем `scheme=`-префикс, затем `host:port`.
Чистый парсер без сети.

### 6. Дедупликация кэша рантайма
Единая функция `_runtime_cache_slice(plugin_root, manifest, rbase, network)`
возвращает строки; `check_unica` и `_unica_runtime_cache_slice` её
используют. `check_unica` получает параметр `_ctx` для единой
`[OK]`/[FAIL]`-формы.

### 7. sys.path
`_ensure_skill_path()` — guard один раз.

## Risks / Trade-offs

- [Изменение порядка проверок] → тест `test_preflight_order` обновить/
  адаптировать под порядок check_write → check_deps.
- [Удаление параметра `proxy`] → убедиться, что нет внешних потребителей;
  тесты, передающие `proxy=`, обновить.
- [Единый фрагмент рантайма] → проверить `sync_check.py` после правок
  и убедиться, что `конвейер/preflight.py` зеркалит исправленный файл.
- [Мёртвый импорт bootstrap/check_layout в `main`] → оставить, чтобы
  минимизировать правки; `_ensure_skill_path()` — заглушка.

## Migration Plan

1. Реализовать R1–R9 по tasks.md.
2. Прогнать `tests/run_all.py`; зафиксировать PASS.
3. Обновить mirror `конвейер/preflight.py`; `sync_check.py` → «чисто».
4. Откатить по commit — полный revert change.

## Open Questions

- Очистка `gen_py_backup/` остаётся отдельной задачей (P3) — не входит в
  этот change.
