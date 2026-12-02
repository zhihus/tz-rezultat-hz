# Spec Delta

## Purpose
Конвейер ТЗ имеет механическую проверку зависимостей: шаблон в продукте
и экземпляр в рабочей папке, проверяемый preflight.

## ADDED Requirements

### Requirement: Шаблон зависимостей
The skill MUST ship `references/deps.template.ru.yaml` with an English
two-word header (`# Dependency Manifest`) as the only comment line, followed
by YAML keys and values — no project-specific paths, no statuses, no
comments, no TODO placeholders.

#### Scenario: шаблон чистый
- **WHEN** файл прочитан
- **THEN** первая строка — `# Dependency Manifest`, остальные строки —
  YAML-ключи и отступы

### Requirement: Проверка экземпляра зависимостей
Preflight MUST check `<workdir>/deps.yaml` against the template: missing
instance → [WARN] + ДЕЙСТВИЕ; each entry MUST use severity `blocker` or
`warning` (else [FAIL]); if a `path` is given it MUST exist (else [FAIL]
for blocker / [WARN] for warning); status MUST be consistent with the fact
(path exists but status says missing → [FAIL] blocker / [WARN] warning);
report format mirrors the existing flat [OK]/[WARN]/[FAIL] lines.

#### Scenario: экземпляр отсутствует
- **WHEN** `<workdir>/deps.yaml` нет
- **THEN** [WARN] с ДЕЙСТВИЕ «заполнить deps.yaml по шаблону», preflight
  продолжается

#### Scenario: путь отсутствует
- **WHEN** запись имеет `path`, которого нет на диске
- **THEN** blocker → [FAIL], warning → [WARN]

#### Scenario: статус против факта
- **WHEN** путь существует, а статус говорит «missing»/«absent»
- **THEN** [FAIL] (blocker) или [WARN] (warning) + ДЕЙСТВИЕ

### Requirement: Version-consistency экземпляра
Any instance entry whose name is absent from the template MUST produce
[FAIL].

#### Scenario: строка экземпляра не задана в шаблоне
- **WHEN** instance содержит имя, отсутствие которого в шаблоне
- **THEN** [FAIL] и ДЕЙСТВИЕ

### Requirement: Архитектура шаблон vs экземпляр
The template MUST NOT be edited by the instance; the instance MUST NOT be
committed to the skill repository. Only `references/deps.template.ru.yaml`
lives in the product; per-project `deps.yaml` lives in the work folder and
is never committed.

#### Scenario: экземпляр не в репозитории
- **WHEN** разработчик делает коммит скилла
- **THEN** в нём нет файла `deps.yaml` — только `references/deps.template.ru.yaml`
