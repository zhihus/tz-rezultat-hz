# Spec Delta

## Purpose
Конвейер ТЗ имеет механическую проверку зависимостей: шаблон (источник
авторинга) и готовый shipped-файл `references/deps.yaml` (единственный источник
истины для Preflight), генерируемый генератором и проверяемый preflight.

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

### Requirement: Готовый shipped-файл зависимостей
Preflight MUST check the shipped `references/deps.yaml` against the
template: every row MUST use severity `blocker` or `warning` (else [FAIL]);
if a `path` is given it MUST exist (else [FAIL] for blocker / [WARN] for
warning); status MUST be consistent with the fact (path exists but status
says missing → [FAIL] blocker / [WARN] warning); report format mirrors the
existing flat [OK]/[WARN]/[FAIL] lines.

#### Scenario: готовый файл отсутствует
- **WHEN** `references/deps.yaml` нет
- **THEN** [FAIL] с ДЕЙСТВИЕ «сгенерировать references/deps.yaml через gen_deps.py», preflight останавливает Phase B-проверку

#### Scenario: путь отсутствует
- **WHEN** запись имеет `path`, которого нет на диске
- **THEN** blocker → [FAIL], warning → [WARN]

#### Scenario: статус против факта
- **WHEN** путь существует, а статус говорит «missing»/«absent»
- **THEN** [FAIL] (blocker) или [WARN] (warning) + ДЕЙСТВИЕ

### Requirement: Version-consistency shipped-файла
Any shipped-file row whose name is absent from the template MUST produce
[FAIL].

#### Scenario: строка shipped-файла не задана в шаблоне
- **WHEN** references/deps.yaml содержит имя, отсутствие которого в шаблоне
- **THEN** [FAIL] и ДЕЙСТВИЕ

### Requirement: Архитектура шаблон vs shipped-файл
`references/deps.template.ru.yaml` MUST be the authoring source and never
carries project-specific paths or statuses; `references/deps.yaml` MUST be the
generated artifact (never hand-edited), committed with the skill, and is
the single source of truth for Preflight. The per-project `<workdir>/deps.yaml`
instance model MUST be retired.

#### Scenario: shipped-файл в репозитории
- **WHEN** разработчик делает коммит скилла
- **THEN** в нём есть `references/deps.yaml` (сгенерированный) и
  `references/deps.template.ru.yaml` — и нет per-project экземпляра

### Requirement: Phased records
The template MUST tag every record with `phase: A` or `phase: B`: Phase A is the local infrastructure record set (plugin, version, runtime, components, MCP link, active session) checked before any `unica.view` call; Phase B is the config + Git-policy record set (v8project.yaml, Git policies) checked after `unica.view`.

#### Scenario: every row tagged
- **WHEN** the template is rendered
- **THEN** every record carries an explicit `phase: A` or `phase: B`

### Requirement: Phased check
The checker MUST run phase A records in Phase A and phase B records in Phase B. It MUST NOT block Phase A on a missing phase B record or on an uncreated `v8project.yaml`. A phase B record checked in Phase A (or its deferred check) MUST be reported with an explicit `[DEFERRED]` status — never as PASS, FAIL, `[SKIP]` or a silent skip. A deferred check never counts as done; if Phase B is not executed, entry into analysis is forbidden.

#### Scenario: phase B record in phase A
- **WHEN** check_deps runs in Phase A and a record carries `phase: B`
- **THEN** the record is reported with status `[DEFERRED]` and is not a blocker

#### Scenario: missing shipped file
- **WHEN** the shipped `references/deps.yaml` is absent
- **THEN** preflight reports `[FAIL]` + ДЕЙСТВИЕ «сгенерировать references/deps.yaml через gen_deps.py»; Phase B не считается проверенной ни в каком смысле (не [PASS], не [DEFERRED])

### Requirement: Required records cannot be disabled
Required records MUST NOT be disabled by an `enabled: false` shipped-file entry.

#### Scenario: required record disabled
- **WHEN** a shipped-file entry marks a required record `enabled: false`
- **THEN** the check reports `[FAIL]` and the row is not skipped
