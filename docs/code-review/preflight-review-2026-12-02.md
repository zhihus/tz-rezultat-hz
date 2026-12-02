# Code Review: preflight.py

- **Репозиторий**: tz-rezultat-hz
- **Ветка**: integration/merge-develop-and-zcode (локальной ветки `develop` не существует)
- **Commit SHA**: 6eae38e1957983a2aa5f4742e61b2c8ef75b1f4
- **Проверенный файл**: `.zcode/skills/tz-rezultat-hz/scripts/preflight.py` (1416 строк)
- **Дата**: 2026-12-02
- **Метод**: один субагент ( направления A–F + зависимости + инструментальные проверки) + верификация главным агентом по строкам и цепочкам вызовов
- **Статус**: завершено; Ruff/mypy не установлены (запускать не пришлось — фиксировано, не имитировано). Тесты: harness 9/9, gen_py repair, deps walk, LibreOffice, skills, unica cache/network/index, restart, order 3/3 — все PASS. `test_preflight_main` не запускался (поднимает живой Unica/Word).

## A. Подтверждённые дефекты

| ID | Приоритет | Строка | Дефект |
|----|-----------|--------|--------|
| A1 | P2 | `main` L1386–1389 | `check_deps` (Unica handshake + прогрев индекса до 900 с, сеть) запускается **до** `check_write`. Недоступная/нечитаемая рабочая папка всё равно впустую прогревает Unica. Последовательность порочна. |
| A2 | P2 | `_check_unica_handshake` L905–933; `_check_unica_index` L983–1025 | После `Popen` исключение (напр. BrokenPipe на `proc.stdin.write`, ошибка чтения) уходит в `except`, а дочерний процесс **не terminate/kill** и без `wait()` — lingering unica-bootstrap/зомби. `terminate()` без `wait()`/kill-fallback. |
| A3 | P2 | `check_settings` L657–665; `_check_unica_v8project` L1030–1035; `_check_unica_plugin_link` L1076–1081 | Файлы открываются без `with` и без `close()` (`safe_load(open(...))`) — незакрытые дескрипторы (ResourceWarning, подтверждено тестом test_preflight_order). |
| A4 | P3 | `_proxy_host_port` L791–801 | Реестр `ProxyServer` в формате `http=host:port` или `http=…;https=…` даёт неверный host → ложный WARN прокси. Не покрыто тестами. |
| B3 | P2 | `check_word_com` L206–220 | `word.Quit()` не в `try/finally`; исключение между `DispatchEx` и `Quit` → зависший Word/COM. `win32com.client` импортируется дважды. |
| A7 | P3 | `main` L1397–1409 | `check_layout.OUT.clear()` мутирует глобальное состояние модуля check_layout; при повторном `main()` без clear не идемпотентно (очищается перед итерацией — ок для одного прогона). |
| D1 | P3 | `check_unica` L1252–1353 vs `_unica_plugin_block` + `_unica_runtime_cache_slice` L1132–1248 | ~60 строк дублирования: два независимых пути проверки кэша рантайма (sha256, .partial, сеть, prefetch). Один меняется — не правятся оба. |
| D4 | P3 | `_runtime_python_slice` L101, `check_format_agent` ~L316, `main` L1399 | `sys.path.insert(0, _SKILL_DIR)` + повторный import в 3 местах без guard — засоряет `sys.path`. |
| E6 | P2 | `check_unica` сигнатура L1252 | Параметр `proxy=None` входящий, но внутри используется `network` — мёртвый аргумент. |
| F1 | P2 | тесты | `_proxy_host_port` не покрыт (реестр-форматы). |

## B. Потенциальные риски

- **A5 (P3)** — не-dict записи в ready/template YAML: `_load_ready_file` ловит через `isinstance(it, dict)`, но `_load_dep_template` при dict-разделе итерирует ключи (логика приближена; вердикт фактически верный, но хрупко).
- **B5 (P3)** — `gen_py_backup/` растёт бесконечно без очистки.
- **B6 (P3)** — `capture_output=True` без лимита на вывод в память.
- **A9 (P3)** — `_gen_py_corrupt_dirs`: файлы подкаталога без глубокой рекурсии — ок, учтено.

## C. Мёртвый код

- `check_runtime()` (L138) — вызывается только тестами, функционально дублирует `_runtime_python_slice` + `_pinned_probe_slice` (P3).
- `proxy=None` в `check_unica` (E6).
- Дублирующие импорты внутри функций (`import tempfile`, `import shutil`, `import platform`, `import json`) — P3.

## D. Память и ресурсы

- Подтверждено: незакрытые файлы (A3), неубранные дочерние процессы при исключениях (A2), Word COM без finally (B3).
- `gen_py_backup/` и `lo-check-*` — нарастание (P3). `shutil.rmtree(..., ignore_errors=True)` в finally для lo-check — ок.

## E. Безопасность

- **Нет P0/P1.** argv-списки везде, `shell=True` отсутствует. `safe_load` везде. SHA-256 сверяется для runtime-артефактов. Путь к bootstrap — из доверенного кэша. TLS — дефолтная верификация. Прокси-URL не печатается с паролем (только host). TOCTOU — приемлемо.

## F. Производительность / архитектура

- `check_deps` до `check_write` — узкое место (A1).
- `check_projects` (~65 строк, 6+ бизнес-правил) и `check_deps` dispatch — перегружены (P3).
- `check_unica` ~145 строк с дублированием (D1). Вложенность в целом приемлема.

## G. Тестирование

- Покрыто: harness, gen_py repair, deps walk, LibreOffice, skills, unica cache/network/index, restart, order.
- Не покрыто: `_proxy_host_port` (F1), `check_settings` error-path, `check_projects` unknown-key WARN, proc-leak при исключениях (handshake/index), Word COM Quit-failure.

## H. Вердикт

**CHANGES REQUIRED** — подтверждены дефекты P2 (порядок проверок, утечки процессов, незакрытые файлы, Word COM). P0/P1 по безопасности нет.
