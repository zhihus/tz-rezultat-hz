# Спецификация исправлений: preflight.py (на основе Code Review от 2026-12-02)

- **Источник**: `docs/Code Review/preflight-review-2026-12-02.md`
- **Статус**: черновик для реализации (требует OpenSpec change — реализация кода не делается без него)
- **Связанный узел**: `.zcode/skills/tz-rezultat-hz/scripts/preflight.py`

## 1. Цель

Устранить подтверждённые дефекты Code Review без изменения внешнего контракта
(статусы OK/WARN/FAIL, коды возврата 0/42, формат отчёта).

## 2. Требования (по приоритету)

### R1 (P2) — порядок проверок в main
- Перед любыми внешними проверками (Dependencies/Unica) выполнить `check_write(work)`.
- Если `check_write` → `False`, остановить проверку и печать дальнейших строк.
- Файл: `main` (L1382–1409).

### R2 (P2) — управление дочерними процессами Unica
- `_check_unica_handshake` и `_check_unica_index`: `try/finally` вокруг `Popen`;
  при любом исключении — `proc.terminate()` + `proc.wait(timeout=5)` с fallback
  `kill()`.
- `proc.stdin.close()` без исключений-обхода: захватывать и обрабатывать
  `BrokenPipeError`.
- Файлы: `_check_unica_handshake` L905–933, `_check_unica_index` L983–1025.

### R3 (P2) — закрытие файлов
- Все `open(...)` → `with open(...)`: `check_settings` L657–665,
  `_check_unica_v8project` L1030–1035, `_check_unica_plugin_link` L1076–1081.
- Проверка завершения: нет ResourceWarning при запуске тестов.

### R4 (P2) — Word COM
- `check_word_com`: `word.Quit()` в `try/finally`; единственный импорт
  `win32com.client`.
- Файл: L206–220.

### R5 (P2) — мёртвый параметр
- Удалить `proxy=None` из `check_unica` (L1252) или использовать его (единый источник прокси).
- Обновить тесты/вызовы, использующие `proxy=`.

### R6 (P2) — парсер прокси реестра
- `_proxy_host_port`: обрабатывать форматы `http=host:port`, `http=…;https=…`,
  значения с несколькими схемами (разделитель `;`), возвращать `(host, port)`
  или `None` при нечитаемом формате; вызывающий код фиксирует WARN, не FAIL.
- Файл: L791–801.

### R7 (P3) — дублирование check_unica
- Единый путь проверки кэша рантайма (sha256/.partial/сеть/prefetch),
  разделяемый между `check_unica` и `_unica_runtime_cache_slice`.

### R8 (P3) — sys.path.insert
- Один guard `if _SKILL_DIR not in sys.path: sys.path.insert(0, _SKILL_DIR)`;
  единый импорт `bootstrap`/`check_layout` на верхнем уровне или в хелпере.

### R9 (P3) — тесты и покрытие
- Добавить тесты: `_proxy_host_port` (реестр-форматы), `check_settings` error-path,
  `check_projects` unknown-key WARN, proc-leak (handshake/index при исключении),
  Word COM Quit-failure.
- Обеспечить, что `test_preflight_main` по-прежнему не запускается в CI.

## 3. Нефункциональные требования

- Не изменять формат отчёта, имена функций (кроме E6) и публичные сигнатуры
  без миграции тестов.
- Не изменять deploy/mirror-копию `конвейер/preflight.py` без обновления
  `конвейер/` и сигнатуры в том же коммите.
- Все изменения — через OpenSpec change + тесты (TEST FIRST: тест ломается → фикс → зелёный).
- `sync_check.py` должен напечатать «чисто».

## 4. План реализации (тудулист)

1. [ ] R2: управление процессами Unica (фикстуры тестов → фикс → проверка)
2. [ ] R3: `with open(...)` везде (тест-подтверждение ResourceWarning)
3. [ ] R4: Word COM finally + единый импорт
4. [ ] R1: порядок check_write до check_deps
5. [ ] R5: мёртвый параметр proxy
6. [ ] R6: `_proxy_host_port` + тесты
7. [ ] R7: дедупликация check_unica
8. [ ] R8: sys.path guard
9. [ ] R9: добавить недостающие тесты
10. [ ] финальная полная проверка: `portable/python/python.exe tests/run_all.py` + `sync_check.py`

## 5. Критерии приёмки

- Все R1–R9 закрыты.
- `tests/run_all.py` — 0 FAIL.
- `sync_check.py` — «чисто».
- Генерация не запускается на живых каталогах; тест `test_preflight_main` не добавлен в CI.
