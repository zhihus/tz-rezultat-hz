# Design: bootstrap-runtime

## Goals / Non-goals

**Goals:** детерминированная установка версионного рантайма скилла с
фиксированными пинами, атомарным переключением и безопасной блокировкой;
`preflight` работает по манифесту и не ставит Python сам.

**Non-goals:** macOS/arm64; автообновление по расписанию; STEAL/автоочистка
чужих артефактов; публикация.

## Pinned external components (фиксированы в исходниках)

| Компонент | Значение | Источник подлинности |
|---|---|---|
| PBS-релиз | `20261124` | GitHub release tag |
| CPython | `3.11.18` | PBS |
| Windows x86_64 | `cpython-3.11.18+20261124-x86_64-pc-windows-msvc-install_only.tar.gz` | SHA-256 `3e4a35e3c238e5090d36bf95c041d9052bc82d6e298cb912ba7f70f6c66cf81a` |
| Linux x86_64 | `cpython-3.11.18+20261124-x86_64-unknown-linux-gnu-install_only.tar.gz` | SHA-256 `ef0764e884b5e123692281b91bf388f8ebfd0afb41d6a212bb4f2779e51abf0e` |
| SHA-источник | `…/releases/download/20261124/SHA256SUMS` | опубликованный файл релиза |
| format-agent | 33 файла (`main.py` + 31 `core/*.py` + `requirements.txt`), контент-SHA-256 `0a373a9255214716c35d8d2d2748b4ef7d9af0ebe50efb360aa2cad7f9fc7695` | `bundle/format-agent-skill` (коммит проекта) |

Правило: вычисленный после загрузки хэш **сравнивается** с зафиксированным
пином; сам по себе он подтверждением подлинности **не является**.

## Runtime layout

```
<runtime_root>/
  manifest.json          # атомарная запись; активные компоненты + пины
  .lock/lock.json        # блокировка bootstrap (PID+host+start+token)
  .staging/              # временная зона сборки (удаляется после успеха)
  py31118-20261124/      # версионный каталог (кандидат строится здесь)
    python/              # PBS-интерпретатор
    format-agent/        # 33-файловый минимальный набор
```

`<runtime_root>`:
1. `<skill>/runtime/` — если папка скилла доступна на запись;
2. иначе `%LOCALAPPDATA%/tz-rezultat-hz/runtime` (Windows) или
   `~/.cache/tz-rezultat-hz/runtime` (Linux).

## Isolation (по ОС)

- **Windows**: `python311._pth` рядом с `python.exe` (`Lib`, `DLLs`,
  `Lib\site-packages`, win32-стек); DLL pywin32 копируются рядом с exe
  (LoadLibrary ищет в каталоге exe).
- **Linux**: venv создаётся **непосредственно** в конечном версионном
  каталоге (`pyvenv.cfg` + shebang держат абсолютные пути — venv не
  переносим, поэтому кандидат не собирается в `.staging` с последующим
  переносом).

## Lock (безопасность)

`lock.json` = `{pid, hostname, start_time, token}`. Алгоритм захвата:
1. Нет файла → создать (атомарно: temp + rename), записать владельца.
2. Файл есть:
   - `token` совпадает с нашим (повторный вход того же процесса) → продолжить.
   - Чужой владелец **жив** (тот же host, PID жив, start_time совпадает) →
     **отказ** с понятной ошибкой «идёт другой bootstrap».
   - Владелец **мёртв/чужой host** → замок устарел, но **не удаляется
     автоматически** (безопасность удаления не подтверждена) → **отказ** с
     инструкцией удалить замок вручную.
   - **Автоматический STEAL запрещён.** Любая неопределённость → отказ.

## Update algorithm (bootstrap.py)

1. Resolve `runtime_root`.
2. **ACQUIRE_LOCK**.
3. Проверить активный рантайм (манифест → интерпретатор → импорты →
   format-agent по контент-хэшу). Валиден → «runtime OK», отпустить замок,
   exit 0.
4. Иначе (или `--rebuild`):
   - **CLEANUP** `.staging` (автоочистка **старых версий отключена**).
   - Скачать архив PBS в `.staging`, сверить SHA-256 с пином.
   - Распаковать в версионный каталог-кандидат.
   - Изоляция (`_pth` / venv) + `pip install -r requirements.txt`.
   - Скопировать 33-файловый набор format-agent, сверить контент-хэш.
   - **Validate candidate** (интерпретатор работает, импорты, набор на месте).
   - **Атомарный сдвиг манифеста** на кандидата (temp + rename).
5. Отпустить замок. Отчёт.

## manifest.json (schema 1)

```json
{
  "schema": 1,
  "active": { "python": "py31118-20261124",
               "format_agent": "0a373a92…" },
  "python": { "release": "20261124", "version": "3.11.18",
               "platform": "win-x64", "archive": "…", "sha256": "3e4a35e3…" },
  "format_agent": { "upstream": "https://github.com/KaguraNanaga/format-agent-skill",
                     "files": 33, "content_sha256": "0a373a92…" },
  "updated": "2026-11-25T00:00:00Z"
}
```

Запись атомарная: `manifest.json.tmp` → `os.replace`. При сбое — прежний
манифест остаётся целым (single-component preservation: смена одного
компонента не трогает остальные поля).

## Entry points

- `bootstrap.py` — оркестратор (нужен любой Python 3.8+ для запуска).
- `bootstrap.ps1` / `bootstrap.sh` — **первый запуск без Python**:
  скачивают и проверяют PBS, ставят изоляцию, затем вызывают `bootstrap.py`
  на свежем интерпретаторе для зависимостей и format-agent.

## Integration

- `preflight.py`: читает `manifest.json`, берёт активный интерпретатор и
  format-agent из рантайма; **не устанавливает** Python/библиотеки сам
  (при отсутствии рантайма — указывает запустить Bootstrap).
- `SKILL.md` Шаг 1: при первом использовании (нет валидного рантайма) агент
  запускает Bootstrap, затем preflight.
- `.gitignore`: `runtime/`, `runtime/.staging/`, `*.log`.
- Зеркала: `конвейер/` (плоское) + `~/.agents/skills/tz-rezultat-hz/`
  (структурное); `sync_check.py` — «чисто».

## Risks / mitigations

- **Rate-limit GitHub** при проверке пинов → пины зафиксированы в
  исходниках; проверка идёт по ним, не по «живому» API.
- **Чужой живой замок** → отказ, не STEAL; пользователь решает.
- **venv не переносим** → кандидат строится в конечном каталоге.
- **Сбой посреди обновления** → манифест атомарный; старый рантайм цел.

## Windows/Linux first-run robustness (диагностика и решения)

Проблема: первый запуск не ставится/ставится неверной платформой на Windows.
Решения (минимальные; пины SHA-256 и архитектура рантайма не меняются):

- **Кодировка `bootstrap.ps1` — UTF-8 с BOM.** Windows PowerShell 5.1
  читает `.ps1` без BOM как ANSI (CP1251); кириллица распадается в мусор,
  мусорные «умные» кавычки (`‘`/`’`/`”` из байтов UTF-8) ломают
  токенизацию — `MissingEndCurlyBrace`. BOM устраняет первопричину.
- **Распаковка нативным tar.** `& tar …` берёт первый `tar` из `PATH`; под
  Git Bash это GNU/MSYS tar, трактующий «локальный путь диска» как хост
  («Cannot connect to C:»). Вызов явного
  `%SystemRoot%\System32\tar.exe` делает шаг независимым от `PATH`.
- **Платформенный предохранитель `bootstrap.sh`.** `uname -s` ≠ `Linux`
  (Git Bash/MSYS/Cygwin на Windows) → отказ до загрузки. Иначе Linux-архив
  даёт Unix-раскладку (`python/bin/python3`, `*.so`, symlink-ошибки) без
  `python.exe`.
- **Детектор чужой раскладки в `bootstrap.py`.** На win-x64 отсутствие
  `python.exe` при наличии `bin/python3` → `RuntimeError` с гипотезой
  «распакован Linux-архив». Диагностируемость вместо «нет интерпретатора».

Устойчивость консоли: BOM лечит *разбор*, а не *вывод*; кодировка
`Write-Host`-строк в консоли — косметика, вне границ изменения.

## Тестовые артефакты (TEST FIRST)

- `tests/test_bootstrap.py` — дополнить: отказ `bootstrap.sh` вне Linux
  (эмуляция `uname`); детектор раскладки в `bootstrap.py` (Unix-раскладка
  на win-x64 → отказ).
- `tests/test_bootstrap_ps1.py` (новый) — разбор `bootstrap.ps1` парсером
  Windows PowerShell 5.1 (failing-first на версии без BOM; PASS на версии с
  BOM) и выбор `System32\tar.exe` независимо от `PATH` (проверка вызова на
  копии с «подложенным» GNU tar первым в `PATH`).
- Сквозной изолированный bootstrap (сеть + pip) — в `temp/`, `--root` в
  временный каталог; активный runtime/manifest не затрагиваются.