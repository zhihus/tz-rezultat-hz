# Tasks: require-pyyaml-runtime-dependency

TEST FIRST: для каждого механизма — сначала красный тест (негатив
воспроизводит дефект), затем фикс → зелёный. Зеркала и `sync_check.py` —
в том же коммите, что и правка.

## 1. Единый источник обязательных импортов

- [x] 1.1 Красный тест: `runtime-dependencies` набор содержит `yaml`
      (якорь против регрессии) — сейчас набора/`yaml` нет, тест падает.
- [x] 1.2 Ввести константу обязательных импортов (базовые
      `docx, lxml, pymupdf, yaml` + `win32com.client` на win-x64) в общий
      модуль, доступный `bootstrap.py` и `preflight.py`; тест 1.1 зелёный.

## 2. Пин зависимости

- [x] 2.1 `scripts/requirements.txt`: добавить `PyYAML==6.0.4` прямой
      пиновой зависимостью (обоснование — design.md D1).
- [x] 2.2 Тест-якорь: `requirements.txt` содержит PyYAML с точной версией
      (пин, не диапазон).

## 3. Проверка до активации и в активном рантайме (TEST FIRST)

- [x] 3.1 Красный тест (негатив, `validate_candidate`): при провале
      пробного импорта набора валидация возвращает отказ (подмена
      `subprocess.run` → `returncode=1`); без опоры на состав `portable`.
- [x] 3.2 `bootstrap.py::validate_candidate()`: проверять набор импортов
      целиком; тест 3.1 зелёный.
- [x] 3.3 Красный тест (негатив, `check_active`): активный рантайм без
      обязательного импорта → невалиден (не «OK»).
- [x] 3.4 `bootstrap.py::check_active()`: добавить пробный импорт набора
      (сохранив версию Python и content-hash format-agent); тест 3.3
      зелёный.

## 4. Диагностика preflight (TEST FIRST)

- [x] 4.1 Красный тест: при отсутствии зависимости preflight печатает
      `[FAIL] runtime` + действие «Bootstrap --rebuild» и не завершается
      необработанным traceback (`check_projects` не падает).
- [x] 4.2 `scripts/preflight.py::check_runtime()`: проверять набор из §1
      (не литерал), понятный `[FAIL]`+ДЕЙСТВИЕ; тест 4.1 зелёный.
- [x] 4.3 `scripts/preflight.py::check_projects()`: `from yaml import …`
      обернуть в `try/except ImportError` с понятным сообщением (без
      traceback).

## 5. Отсутствие ложного успеха (TEST FIRST)

- [x] 5.1 Красный тест: `init_project.py` в интерпретаторе без PyYAML
      завершается ненулевым кодом; сейчас — код 0 (ложный успех) → красный.
- [x] 5.2 `scripts/init_project.py`: `except ImportError` → ненулевой код
      возврата + сообщение; тест 5.1 зелёный.

## 6. Защита и зеркала

- [x] 6.1 Полный прогон `portable/python/python.exe tests/run_all.py` — без
      регрессий (единственный провал `test_no_pii.py` — предсуществующий).
- [x] 6.2 Синхронизировать зеркала: `конвейер/` (`requirements.txt`,
      `preflight.py`, `init_project.py` + общий модуль) и установленный
      скилл `~/.agents/skills/tz-rezultat-hz/`.
- [x] 6.3 `scripts/sync_check.py` → «чисто».
- [x] 6.4 `openspec validate require-pyyaml-runtime-dependency --strict` →
      ок.
- [ ] 6.5 Локальный коммит (без remote/push) — вне рамок: коммит запрещён
      заданием.

## 7. Приёмка пользователем (вне рамок реализации change)

- [ ] 7.1 Пользователь пересобирает активный рантайм: `Bootstrap
      --rebuild`; после этого `import yaml` в активном интерпретаторе
      проходит, preflight печатает `[OK] runtime`.

## 8. Исправления по контрольному аудиту (TEST FIRST)

- [x] 8.1 Красный тест (негатив, `find_config`): при отсутствии PyYAML
      скрипт завершается ненулевым кодом и понятным сообщением, без
      необработанного traceback (стаб `yaml` → ImportError).
- [x] 8.2 `find_config.py`: оба места импорта PyYAML (`_persist`,
      `_v8project_paths_match`) через `_require_yaml()` — диагностика +
      `sys.exit(1)`; тест 8.1 зелёный.
- [x] 8.3 Красный тест (негатив, `verify_template`): при отсутствии PyYAML
      `_verify_report_enabled` завершается ненулевым кодом без traceback.
- [x] 8.4 `verify_template.py`: `import yaml` в `_verify_report_enabled`
      переведён в `try/except ImportError`; тест 8.3 зелёный.
- [x] 8.5 Красный тест (негатив, `main()`): при провале
      `validate_candidate` `main()` возвращает 1, `write_manifest_atomic`
      не вызывается, manifest не изменяется.
- [x] 8.6 `tz_common.REQUIRED_IMPORTS_WIN`: добавлен `pythoncom` (прямой
      импорт Windows-сценариев Word COM); тест-якорь на `pythoncom`.
- [x] 8.7 design.md: явно разделены состояния dev-рантайма (без PyYAML) и
      установленного (PyYAML 6.0.3); D6 приведён к факту; `extract_spec`
      зафиксирован вне объёма (Non-Goals).
- [x] 8.8 Синхронизация зеркал (`конвейер/`, `~/.agents`), `sync_check.py`
      → «чисто», `openspec validate --strict` → ок, полный прогон без
      регрессий.
- [ ] 8.9 Коммит — вне рамок: коммит запрещён заданием.
