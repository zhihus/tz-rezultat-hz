# Tasks

## 1. Процессы Unica (R2)

- [x] 1.1 Добавить хелпер `_run_bootstrap_proc` и использовать его в `_check_unica_handshake` и `_check_unica_index` (`try/finally` + `terminate()` + `wait(5)` + `kill()`-fallback + `BrokenPipeError`-guard) — проверка: новые тесты закрытия процессов проходят (процессов не остаётся)
- [x] 1.2 Зафиксировать тестами сценарий таймаута handshake/index (ответ не пришёл) — проверка: `[FAIL]` и 0 зависших процессов

## 2. Закрытие файлов (R3)

- [x] 2.1 Переписать `check_settings`, `_check_unica_v8project`, `_check_unica_plugin_link` на `with open(...)` — проверка: при запуске `test_preflight_order` нет ResourceWarning

## 3. Word COM (R4)

- [x] 3.1 `word.Quit()` в `try/finally`; едиственный импорт `win32com.client` — проверка: тест на quit-failure ок, Word не висит

## 4. Порядок проверок (R1)

- [x] 4.1 В `main`: `check_write` перед `check_deps`; при `False` — ранний выход — проверка: `test_preflight_order` проходит, при неписанной папке тяжёлые проверки не выполняются
- [x] 4.2 Зафиксировать порядок check_write → check_deps ранним выходом: при недоступной рабочей папке тяжёлые проверки не выполняются — проверка: `test_preflight_main`
                 (early-exit) и `test_preflight_order` зелёные. Ранний проект deps → write
                 тестами не фиксировался (такого теста не было); фиксация — через early-exit

## 5. Мёртвый параметр proxy (R5)

- [x] 5.1 Удалить `proxy=None` из `check_unica`; обновить тесты/вызовы, передающие `proxy=` — проверка: тесты зелёные

## 6. Парсер прокси (R6)

- [x] 6.1 Переписать `_proxy_host_port`: `http=host:port`, `;`-разделители, `scheme://`-префикс — проверка: новый тест перечисляет форматы
- [x] 6.2 Добавить тесты парсера (реестр + смешанные схемы) — проверка: тест зелёный

## 7. Дедупликация кэша рантайма (R7)

- [x] 7.1 Выделить единый фрагмент `_runtime_cache_slice` и использовать его в `check_unica` и `_unica_plugin_block`/`_unica_runtime_cache_slice` — проверка: тесты cache/runtime зелёные

## 8. Sys.path guard (R8)

- [x] 8.1 Добавить `_ensure_skill_path()` с guard; заменить `sys.path.insert` во всех местах — проверка: `_SKILL_DIR` в `sys.path` не более одного раза

## 9. Тесты и финальная проверка

- [x] 9.1 Добавить тесты: `check_settings` error-path, `check_projects` unknown-key WARN, proc-leak при исключениях — проверка: тесты зелёные
- [x] 9.2 Полный прогон `portable/python/python.exe tests/run_all.py` — проверка: 0 FAIL
- [x] 9.3 Обновить mirror `конвейер/preflight.py`, `sync_check.py` → «чисто» — проверка: вывод sync_check

## Workflow follow-up

- После review/валидации — archive change (`/opsx:archive`) с sync specs в основной `openspec/specs/`.

## 10. Техдолг P3 (по результатам review)

- [x] 10.1 `_proxy_host_port`: при хосте без порта (`http=example.com`) возвращать `(host, 443)`, а не заглушку `127.0.0.1` — проверка: тест переписан/добавлен, он зелёный
- [x] 10.2 `_check_unica_network` / `_unica_prefetch`: сохранять схему прокси (`socks5://` и др.) в `proxy_url` и прокси-окружении subprocess, а не переписывать в `http://` — проверка: тест на socks5-значение зелёный; urllib-проверка http/https не сломана
- [x] 10.3 `check_write`: возвращать `False` при несуществующей папке (вместо `None`) — проверка: тесты main/order зелёные, явный контракт `True/False`
- [x] 10.4 Обновить этот файл: исправить устаревшее описание чекбокса 4.2 (тестовый порядок deps → write не существовал; порядок фиксируется ранним-выходом тестом) — проверка: текст чекбокса соответствует реальности

- [x] 10.5 `_proxy_host_port`: распознавать ЛЮБОЙ `scheme://` префикс (не только http/https/socks5/socks4) при парсинге; тест подтверждает `ftp://host:port` → (`host`, port) — проверка: тест зелёный
