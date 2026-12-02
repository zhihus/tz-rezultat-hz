# Tasks: bootstrap-runtime

## 1. Bootstrap-оркестратор (bootstrap.py)
- [x] 1.1 Пины в исходниках: PBS `20261124`/`3.11.18`, SHA-256 win/linux,
      контент-SHA-256 format-agent (33 файла).
- [x] 1.2 Resolve `runtime_root` (скилл → кэш ОС) + проверка записи.
- [x] 1.3 Lock: захват/проверка `{pid,hostname,start_time,token}`; отказ при
      чужом живом замке и при устаревшем; без STEAL.
- [x] 1.4 Проверка активного рантайма по манифесту (интерпретатор, импорты,
      format-agent по контент-хэшу).
- [x] 1.5 Сборка кандидата: download → verify SHA-256 → extract → изоляция
      (`_pth`/venv) → pip install → copy format-agent → validate.
- [x] 1.6 Атомарный сдвиг манифеста (temp + `os.replace`); автоочистка
      старых версий отключена; CLEANUP только `.staging`.
- [x] 1.7 CLI: `--rebuild`, `--root`, `--check`, `--assume-python`, отчёт,
      коды возврата (0/1/2/3).

## 2. Первый запуск без Python
- [x] 2.1 `bootstrap.ps1` (Windows): скачать/проверить PBS, изоляция,
      затем вызвать `bootstrap.py --assume-python` на свежем интерпретаторе.
- [x] 2.2 `bootstrap.sh` (Linux): то же в POSIX-shell.

## 3. Интеграция
- [x] 3.1 `preflight.py`: активные пути из манифеста; убрать «pip install»
      в чужой интерпретатор; при отсутствии рантайма — «запустите Bootstrap».
- [x] 3.2 `SKILL.md` Шаг 1: запуск Bootstrap при первом использовании.
- [x] 3.3 `.gitignore`: `runtime/`, `runtime/.staging/`, `*.log`.

## 4. Зеркала и проверка
- [x] 4.1 Обновить зеркала: `конвейер/` + `~/.agents/skills/tz-rezultat-hz/`.
- [x] 4.2 `sync_check.py` → «чисто».
- [x] 4.3 Тесты: failing-first для lock (чужой живой / устаревший), verify
      SHA-256 (расхождение), атомарность манифеста, resolve runtime_root
      (`tests/test_bootstrap.py`, 24/24).
- [x] 4.4 Полный прогон `portable/python/python.exe tests/run_all.py`
      (предсуществующий провал `test_no_pii.py` — см. отчёт; не связан с
      Bootstrap).

## 5. Устойчивость первого запуска (Windows/Linux) — TEST FIRST
- [x] 5.1 Failing-тест: `bootstrap.ps1` (версия без BOM) не парсится
      парсером Windows PowerShell 5.1 (`MissingEndCurlyBrace`) — красный.
- [x] 5.2 `bootstrap.ps1`: пересохранить как UTF-8 **с BOM** +
      `.gitattributes`; тест 5.1 зелёный (разбор PS 5.1 проходит).
- [x] 5.3 Failing-тест: `bootstrap.sh` вне Linux (эмуляция `uname -s`) не
      отказывает — красный.
- [x] 5.4 `bootstrap.sh`: платформенный предохранитель (только Linux; иначе
      понятная ошибка до загрузки); тест 5.3 зелёный.
- [x] 5.5 Failing-тест: `bootstrap.py` при Unix-раскладке на win-x64 не
      даёт диагностику — красный.
- [x] 5.6 `bootstrap.py`: детектор чужой раскладки (`bin/python3` без
      `python.exe` → `RuntimeError` с гипотезой о Linux-архиве); тест 5.5
      зелёный.
- [x] 5.7 `bootstrap.ps1`: распаковка явным `%SystemRoot%\System32\tar.exe`
      независимо от `PATH`; тест выбора tar (GNU tar первым в `PATH`).
- [x] 5.8 Сквозной изолированный bootstrap (сеть + pip) в `temp/` через
      `--root` во временный каталог; активный runtime/manifest не затронуты.
- [x] 5.9 Проверка manifest (win-x64, sha согласован) и preflight по
      активному рантайму — изолированно.
- [x] 5.10 Пины SHA-256 win/linux не изменены (сверка с §Pinned).
- [x] 5.11 Зеркала: `конвейер/` + `~/.agents/skills/tz-rezultat-hz/`;
      `scripts/sync_check.py` → «чисто».
- [x] 5.12 Полный прогон `portable/python/python.exe tests/run_all.py`.
- [x] 5.13 Локальный коммит (без remote/push).

## 6. Завершение
- [x] 6.1 Аудит публичного экспорта (только скилл + зеркала + tests + доки;
      `openspec/` — непродуктовый, см. отчёт).
- [x] 6.2 Локальный коммит после проверки и отчёта (без remote/push).