# Proposal: require-pyyaml-runtime-dependency

## Why

Конвейер жёстко зависит от PyYAML (`import yaml`) в пяти исполняемых
скриптах — `preflight.py` (`check_projects`), `find_config.py`,
`verify_template.py`, `init_project.py`, `extract_spec.py`, — но
`scripts/requirements.txt` его не объявляет. Bootstrap собирает кандидата,
ставит зависимости из requirements и валидирует лишь `import docx, lxml,
pymupdf` (+`win32com.client`), поэтому кандидат без PyYAML проходит
валидацию, активируется, и первый же жёсткий импорт падает
`ModuleNotFoundError: No module named 'yaml'` (подтверждено на активном
рантайме `.zcode/skills/tz-rezultat-hz/runtime/py31118-20261124`).

Дефект маскируется средой: тесты и dev-рантайм работают на
`portable/python`, где PyYAML 6.0.3 присутствует вне пина (не входит в
requirements ни как прямая, ни как транзитивная зависимость). Проверки
`validate_candidate()` и `preflight.check_runtime()` не перечисляют `yaml`,
а `check_active()` вообще не проверяет импорты — сломанный рантайм
закрепляется как активный.

## What Changes

- `scripts/requirements.txt` (+ зеркало `конвейер/`): добавить PyYAML
  прямой пиновой зависимостью с точной версией.
- `bootstrap.py::validate_candidate()`: проверять **все** обязательные
  импорты (включая `yaml`) в интерпретаторе кандидата до активации;
  провал → кандидат отвергнут, манифест не переключается.
- `bootstrap.py::check_active()`: проверка активного рантайма выявляет
  отсутствие обязательной зависимости (а не только версию и format-agent).
- `scripts/preflight.py::check_runtime()`: понятная диагностика
  отсутствующей зависимости (`[FAIL] runtime` + `ДЕЙСТВИЕ ... --rebuild`);
  `check_projects` не должен падать необработанным traceback при
  отсутствии PyYAML.
- `scripts/init_project.py`: при отсутствии обязательной зависимости —
  ненулевой код возврата и сообщение (сейчас `sys.exit(0)` даёт **ложный
  успех**).
- `scripts/find_config.py`: при отсутствии обязательной зависимости —
  понятная диагностика и ненулевой код в **обоих** местах импорта PyYAML
  (сверка `v8project.yaml`, фиксация связки в `projects.yaml`); сейчас
  импорт вне `try` → необработанный traceback.
- `scripts/verify_template.py`: при отсутствии обязательной зависимости —
  понятная диагностика и ненулевой код без traceback (импорт PyYAML в
  `_verify_report_enabled`).
- Единый источник списка обязательных импортов, чтобы `bootstrap.py` и
  `preflight.py` не расходились.
- Позитивные и негативные тесты, не зависящие от случайного состава
  `portable/python`.
- Синхронизация зеркал `конвейер/` и установленного скилла.

## Capabilities

### New Capabilities

- `runtime-dependencies`: контракт обязательных зависимостей конвейера —
  объявление прямыми пинами; проверка наличия всех обязательных импортов
  до активации рантайма; обнаружение отсутствия в уже активном рантайме;
  понятный отчёт об отсутствии зависимости (preflight и зависимые скрипты)
  без ложного успешного завершения.

### Modified Capabilities

- (нет) — установочная дисциплина Bootstrap (`runtime-bootstrap`) не
  меняется: Bootstrap уже ставит зависимости из `requirements.txt`;
  настоящий change добавляет недостающий пин и обязательства по проверке и
  отчёту, не переписывая существующие требования `runtime-bootstrap`.

## Impact

- **Код**: `bootstrap.py`, `scripts/tz_common.py` (единый источник
  обязательных импортов), `scripts/preflight.py`, `scripts/init_project.py`,
  `scripts/find_config.py`, `scripts/verify_template.py` (канон) + зеркала
  `конвейер/` (все затронутые скрипты: `preflight.py`, `init_project.py`,
  `find_config.py`, `verify_template.py`, `tz_common.py`, `requirements.txt`)
  + установленный скилл `~/.agents/skills/tz-rezultat-hz/`.
- **Зависимости**: `scripts/requirements.txt` — новая прямая пиновая
  зависимость PyYAML.
- **Тесты**: `tests/test_runtime_dependencies.py` (новый; 28 проверок —
  набор импортов, `validate_candidate`/`check_active`, preflight,
  `init_project`, `find_config`, `verify_template`, отказ `main()` без
  переключения manifest).
- **Рантайм**: после изменения активный рантайм требует пересборки
  (`Bootstrap --rebuild`); сам `runtime/`, `manifest.json` и `portable/` в
  рамках change не изменяются.
- **Вне scope**: содержимое `portable/python`, версия PyYAML в
  dev-рантайме, `scripts/extract_spec.py` (жёсткий импорт `yaml` — известное
  ограничение, не исправляется здесь), публикация/remote/push.
