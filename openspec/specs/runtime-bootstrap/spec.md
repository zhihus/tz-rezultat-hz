# runtime-bootstrap Specification

## Purpose
Определить дисциплину установки и обновления версионного рантайма скилла
(Bootstrap): фиксированные пины, изоляция по ОС, атомарный манифест,
безопасная блокировка без STEAL.

## Requirements

### Requirement: Пины внешних компонентов фиксированы в исходниках
Bootstrap MUST хранить в исходниках (не вычислять «на лету» как
подтверждение подлинности) контрольные суммы внешних компонентов:
PBS-релиз `20261124`, CPython `3.11.18`, опубликованные SHA-256 для
win-x64 и linux-x64 архивов, контент-SHA-256 33-файлового набора
format-agent. Проверка скачанного артефакта — сравнение с зафиксированным
пином.

#### Scenario: скачанный архив не совпадает с пином
- **WHEN** SHA-256 скачанного PBS-архива ≠ зафиксированный пин
- **THEN** Bootstrap отказывается устанавливать и печатает расхождение

#### Scenario: совпадение с пином
- **WHEN** SHA-256 скачанного архива = зафиксированный пин
- **THEN** установка продолжается

### Requirement: Версионный рантайм и атомарный манифест
Bootstrap MUST размещать рантайм в версионном каталоге
`<runtime_root>/<версия>/` и вести `manifest.json` с активными компонентами;
смена активного компонента — атомарная (temp + rename), при сбое прежний
манифест остаётся целым.

#### Scenario: успешное обновление
- **WHEN** кандидат прошёл валидацию
- **THEN** манифест атомарно переключается на кандидата

#### Scenario: сбой во время обновления
- **WHEN** кандидат не прошёл валидацию
- **THEN** прежний активный рантайм и манифест не изменяются

### Requirement: Изоляция интерпретатора по ОС
Bootstrap MUST изолировать рантайм от site-packages хоста: Windows —
`python311._pth`; Linux — venv, созданный непосредственно в конечном
версионном каталоге (кандидат не собирается в `.staging` с переносом).

#### Scenario: Windows
- **WHEN** платформа win-x64
- **THEN** создаётся `python311._pth` и копируются DLL pywin32 рядом с exe

#### Scenario: Linux
- **WHEN** платформа linux-x64
- **THEN** venv создаётся в конечном версионном каталоге

### Requirement: Безопасная блокировка без STEAL
Bootstrap MUST защищаться от параллельного запуска замком
`{pid, hostname, start_time, token}`: чужая живая блокировка → отказ с
понятной ошибкой; устаревший замок не удаляется автоматически;
автоматический STEAL запрещён; любая неопределённость → отказ.

#### Scenario: идёт другой bootstrap
- **WHEN** замок принадлежит живому процессу на том же host
- **THEN** новый запуск отказывается с ошибкой, не удаляя чужой замок

#### Scenario: устаревший замок
- **WHEN** владелец замка мёртв, но безопасность удаления не подтверждена
- **THEN** Bootstrap отказывается и указывает удалить замок вручную

### Requirement: Обновление по алгоритму с валидацией кандидата
Bootstrap MUST обновляться по порядку
`ACQUIRE_LOCK → CLEANUP(staging) → download → verify → build candidate →
validate → атомарный сдвиг манифеста`; автоочистка старых версий отключена.

#### Scenario: повторный запуск при валидном рантайме
- **WHEN** активный рантайм валиден и нет `--rebuild`
- **THEN** Bootstrap печатает «runtime OK» и не скачивает ничего

#### Scenario: rebuild
- **WHEN** задан `--rebuild`
- **THEN** строится новый кандидат и при успехе переключается манифест

### Requirement: Preflight работает по манифесту и не ставит Python
`preflight.py` MUST брать активный интерпретатор и format-agent из
манифеста рантайма и не устанавливать Python/библиотеки сам; при отсутствии
валидного рантайма он указывает запустить Bootstrap.

#### Scenario: рантайм валиден
- **WHEN** манифест указывает на валидный рантайм
- **THEN** preflight использует его интерпретатор и библиотеки

#### Scenario: рантайм отсутствует
- **WHEN** валидного рантайма нет
- **THEN** preflight печатает «запустите Bootstrap» и не делает pip install

### Requirement: bootstrap.ps1 совместим с Windows PowerShell 5.1
`bootstrap.ps1` MUST быть сохранён как UTF-8 **с BOM**: Windows
PowerShell 5.1 читает `.ps1` без BOM как ANSI (CP1251), кириллица
превращается в мусор со «умными» кавычками и парсинг падает.

#### Scenario: разбор без BOM
- **WHEN** `bootstrap.ps1` без BOM передаётся парсеру Windows PowerShell 5.1
- **THEN** парсинг завершается ошибкой (отсутствует закрывающая `}`)

#### Scenario: разбор с BOM
- **WHEN** `bootstrap.ps1` сохранён как UTF-8 с BOM
- **THEN** парсинг Windows PowerShell 5.1 проходит без ошибок

### Requirement: bootstrap.ps1 распаковывает нативным Windows tar
`bootstrap.ps1` MUST распаковывать PBS-архив явным
`%SystemRoot%\System32\tar.exe`, не полагаясь на порядок `PATH`: GNU/MSYS
tar из Git Bash трактует «локальный путь диска» как удалённый хост и падает
(«Cannot connect to C:»). Скачивание/проверка/изоляция сохраняются.

#### Scenario: в PATH первым стоит Git tar
- **WHEN** `tar` первым в `PATH` — GNU/MSYS tar, но `System32\tar.exe` доступен
- **THEN** распаковка идёт через `System32\tar.exe` и даёт `python\python.exe`

#### Scenario: Windows tar недоступен
- **WHEN** `%SystemRoot%\System32\tar.exe` отсутствует
- **THEN** Bootstrap завершается понятной ошибкой, не подменяя инструмент

### Requirement: bootstrap.sh выполняется только на Linux
`bootstrap.sh` MUST явно разрешать запуск только на Linux и при запуске
на Windows (Git Bash/MSYS/Cygwin) завершаться с понятной ошибкой, не
скачивая Linux-архив: та даёт Unix-раскладку (`python/bin/python3`, `*.so`)
без `python.exe`.

#### Scenario: запуск под Git Bash на Windows
- **WHEN** `uname -s` не `Linux` (например `MINGW64_NT…`)
- **THEN** до загрузки архива печатается ошибка «только Linux; запустите
  bootstrap.ps1» и код возврата не 0

#### Scenario: запуск на Linux
- **WHEN** `uname -s` = `Linux`
- **THEN** bootstrap продолжается штатно

### Requirement: Bootstrap отвергает чужую платформенную раскладку
`bootstrap.py` MUST обнаруживать несоответствие раскладки распакованного
интерпретатора целевой платформе и завершаться диагностической ошибкой. Для
win-x64 при наличии Unix-раскладки (`python/bin/python3`) без `python.exe`
сообщение указывает на вероятный неверный архив.

#### Scenario: Unix-раскладка на win-x64
- **WHEN** на win-x64 распакован интерпретатор без `python.exe`, но с
  `bin/python3`
- **THEN** Bootstrap отказывается с сообщением о вероятном Linux-архиве

#### Scenario: корректная раскладка
- **WHEN** на win-x64 присутствует `python\python.exe`
- **THEN** изоляция и валидация продолжаются штатно

### Requirement: Bootstrap manifest and Unica runtime manifest are separate contracts

The Bootstrap-owned `<runtime_root>/manifest.json` describes only this
skill's isolated Python runtime and installed components. Its schema MUST
identify `schema`, `active.python`, `active.format_agent`, `python` metadata
(`release`, `version`, `platform`, `archive`, `sha256`), `format_agent`
metadata (`upstream`, `commit`, `files`, `content_sha256`), optional
`grilling` metadata, `install.mode/requested/components` and update time.
It is used to resolve and validate the skill's Python/format-agent/grilling
components only.

This Bootstrap `manifest.json` MUST NOT be used as the source of the Unica
plugin-package version or Unica runtime-artifact versions. Those are governed
by Unica's plugin-local `runtime-manifest.json` and its `pluginVersion`/
`artifacts` records as defined by the `unica-live-session` contract.

#### Scenario: Preflight resolves local Python runtime

- **WHEN** Preflight reads Bootstrap `manifest.json`
- **THEN** it resolves the skill runtime and does not infer an Unica version

#### Scenario: Preflight resolves Unica package version

- **WHEN** Preflight validates Unica
- **THEN** it reads the selected Unica plugin's `runtime-manifest.json`, not the Bootstrap manifest
