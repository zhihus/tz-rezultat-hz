# Spec Delta

## Purpose

The dependency template is the authoring source. A generated shipped file is
the single dispatch source for Preflight. Declarations and runtime check
results are separate contracts.

## ADDED Requirements

### Requirement: Template declaration schema

The template MUST declare every dependency using exactly these fields:
- `id`: stable unique dispatch identifier;
- `name`: human-readable label;
- `phase`: `A` or `B`;
- `required`: boolean;
- `platforms`: optional list of platform ids; absent means all platforms;
- `enabled`: boolean, defaulting to true.

The template MUST NOT contain project-specific paths or runtime result fields
such as `status`, `severity` or observed `path`.

#### Scenario: template schema
- **WHEN** the dependency template is read
- **THEN** every record has a unique id, name, valid phase, requiredness and
  enabled flag; platforms are optional; runtime result fields are absent

### Requirement: Generated shipped dependency file

The skill MUST ship `references/deps.yaml`, generated from
`references/deps.template.ru.yaml` by `scripts/gen_deps.py`, committed with
the skill and never hand-edited. It MUST preserve record ids, names, phases,
requiredness, platforms, enabled flags and order exactly.

#### Scenario: generated file matches template
- **WHEN** the generated file is validated
- **THEN** every record matches its template declaration; duplicate ids,
  missing required records, unknown keys, wrong types and drift are [FAIL]

### Requirement: Runtime check results are not declarations

The dispatched check implementation MUST produce its runtime status
(PASS/WARN/FAIL/INCOMPLETE/NOT_APPLICABLE/SKIP/DEFERRED), reason, remediation and
observed paths. The manifest MUST NOT hard-code these runtime results.
Requiredness determines whether an unsuccessful result blocks the process.

#### Scenario: runtime failure
- **WHEN** a declared dependency check executes and fails
- **THEN** its check function reports the actual status and diagnostics;
  the manifest supplies only declaration metadata

### Requirement: Single source chain

`references/deps.template.ru.yaml` MUST be the sole authoring source.
`references/deps.yaml` MUST be the generated artifact and single dispatch
source for Preflight. The per-project `<workdir>/deps.yaml` model is retired.

#### Scenario: shipped files
- **WHEN** the skill is packaged
- **THEN** it contains the template and generated shipped file, but no
  per-project dependency instance

### Requirement: Phased records

Every template record MUST declare `phase: A` or `phase: B`. Phase A is local
infrastructure before `unica.view {}`; Phase B is project configuration and
Git policy after `unica.view {}`, v8project preparation and Git preparation.

#### Scenario: every record has a phase
- **WHEN** the template is generated
- **THEN** every record carries exactly one valid phase

### Requirement: Phased check

Preflight MUST invoke Phase A and Phase B explicitly. Phase A runs A records
and reports B records as `[DEFERRED]`; they are not dispatched and are never
counted as PASS or completed. Phase B MUST run after `unica.view {}`,
v8project creation/validation and Git preparation. Analysis is forbidden
until Phase B succeeds.

#### Scenario: Phase B record in Phase A
- **WHEN** check_deps runs for Phase A and encounters a B record
- **THEN** it reports `[DEFERRED]` without dispatching the B check

#### Scenario: Phase B omitted
- **WHEN** Phase A succeeds but Phase B has not completed
- **THEN** transition to analysis remains blocked

### Requirement: Shipped file integrity before Phase A

Before either phase, Preflight MUST validate the template and generated
shipped file. If `references/deps.yaml` is missing, it MUST generate a
temporary artifact from the valid template, atomically publish it and validate
the result before Phase A. If generation or validation fails, both phases are
blocked. If an existing file drifts from the template, Preflight MUST report
[FAIL] and MUST NOT silently overwrite it.

#### Scenario: generated file is missing
- **WHEN** references/deps.yaml is absent and the template is valid
- **THEN** the generator recreates and validates the shipped file before Phase A

#### Scenario: generated file drifts
- **WHEN** the existing generated file differs from the template
- **THEN** Preflight reports [FAIL] without silently overwriting it

### Requirement: Required rows cannot be disabled

A record with `required: true` MUST NOT be disabled with `enabled: false`.
This mismatch is [FAIL]. A non-required disabled record may be reported as
[SKIP] and MUST NOT suppress other checks.

#### Scenario: required record disabled
- **WHEN** a shipped record has required=true and enabled=false
- **THEN** Preflight reports [FAIL] and does not skip the required check

### Requirement: Platform applicability controls requiredness

For a valid enabled row, if the current platform is not in the declared
platform list, Preflight MUST report NOT_APPLICABLE and MUST NOT dispatch or
block, even when required=true. Requiredness means mandatory only on
applicable platforms. A required row with enabled=false is a configuration
FAIL on every platform; an optional disabled row is SKIP. On an applicable
platform, required FAIL/INCOMPLETE blocks and optional FAIL/INCOMPLETE is WARN.

#### Scenario: required dependency does not apply here
- **WHEN** a required enabled dependency targets win-x64 and Preflight runs on
  linux-x64
- **THEN** it is NOT_APPLICABLE and does not block

### Requirement: Deferred is not a successful result

The runtime status vocabulary MUST include DEFERRED for a check assigned to a
later phase. DEFERRED MUST be visible, MUST NOT be counted as PASS, SKIP or
completed, and MUST prevent overall readiness until that phase is executed
successfully.

#### Scenario: later phase dependency
- **WHEN** Phase A encounters a Phase B declaration
- **THEN** it reports DEFERRED and overall readiness remains pending
