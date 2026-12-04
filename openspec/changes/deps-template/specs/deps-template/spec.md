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

### Requirement: Phased records
The template MUST tag every record with `phase: A` or `phase: B`: Phase A is the local infrastructure record set (plugin, version, runtime, components, MCP link, active session) checked before any `unica.view` call; Phase B is the config + Git-policy record set (v8project.yaml, Git policies) checked after `unica.view`.

#### Scenario: every row tagged
- **WHEN** the template is rendered
- **THEN** every record carries an explicit `phase: A` or `phase: B`

### Requirement: Phased check
The instance checker MUST run phase A records in Phase A and phase B records in Phase B. It MUST NOT block Phase A on a missing phase B record or on an uncreated `v8project.yaml`. A phase B record checked in Phase A (or its deferred check) MUST be reported with an explicit `deferred` status — never as PASS, FAIL or a silent skip.

#### Scenario: phase B record in phase A
- **WHEN** check_deps runs in Phase A and a record carries `phase: B`
- **THEN** the record is reported with status `deferred` and is not a blocker

#### Scenario: missing instance in phase A
- **WHEN** the instance `<workdir>/deps.yaml` is absent in Phase A
- **THEN** Phase A reports `[WARN]` + ДЕЙСТВИЕ, never a blocker

### Requirement: Required records cannot be disabled
Required records MUST NOT be disabled by an `enabled: false` instance entry.

#### Scenario: required record disabled
- **WHEN** an instance entry marks a required record `enabled: false`
- **THEN** the check reports `[FAIL]` and the row is not skipped
