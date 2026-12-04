# Spec Delta

## ADDED Requirements

### Requirement: Step artifacts follow the project lifecycle

Step 1 MUST require settings.yaml and MUST NOT require the project manifest. Step 3 MUST require both the work-folder projects.yaml manifest and at least one projects/*/references directory. Each configured artifact pattern for a step is a required group.

#### Scenario: new project has not yet been initialized
- **WHEN** Step 1 and Step 2 are complete but projects.yaml and projects/*/references do not yet exist
- **THEN** check_progress.py MUST report Step 3 as the first unfinished step, not Step 1

#### Scenario: unrelated project YAML must not replace settings
- **WHEN** a YAML file exists under projects/ but settings.yaml is absent
- **THEN** check_progress.py MUST report Step 1 as unfinished

#### Scenario: Step 3 is only partially initialized
- **WHEN** the project references directory exists but the root projects.yaml manifest is absent (or vice versa)
- **THEN** check_progress.py MUST report Step 3 as unfinished and identify the missing artifact group

### Requirement: Business document type is read from the canonical manifest

Business-TZ detection MUST read the work-folder projects.yaml manifest (and the supported projects/projects.yaml fallback), not YAML files under projects/*.

#### Scenario: business document type
- **WHEN** the canonical manifest declares doc_type: бизнес-ТЗ
- **THEN** Step 6 is skipped without requiring obj-map.json or a Step 6 progress record

### Requirement: Description request follows Unica warm-up

The initial description pack (§1) MUST be asked at the start of Step 2, after the first live unica.search returns a valid result and before DESCRIPTION GATE. No user question may precede the first live Unica call.

#### Scenario: description input after warm-up
- **WHEN** the first live unica.search has returned a valid result
- **THEN** the agent asks the §1 description question and then runs DESCRIPTION GATE

### Requirement: Index readiness is live, not persistent

RAM-index readiness MUST NOT be recorded in прогресс.json as a persistent result. Persistent progress records describe the on-disk process state only; readiness is a live confirmation made by the agent.

#### Scenario: check_progress does not claim index readiness
- **WHEN** check_progress.py reports the first unfinished step
- **THEN** no record or verdict claims index readiness; readiness is confirmed live by the agent in the current session

### Requirement: Resume without repeating setup

On resume, the agent MUST run check_progress.py FIRST, then confirm the live Unica session (one live unica.view {}) and the index readiness (control search on a known-existing object) BEFORE continuing from the reported first unfinished step. If all persistent artifacts are unchanged since the last session, the agent MUST NOT repeat the initial setup.

#### Scenario: resume with unchanged artifacts
- **WHEN** artifacts are unchanged and the next step is reported
- **THEN** the agent confirms session + index live and continues without repeating the initial setup

#### Scenario: resume with a session break
- **WHEN** the live session is broken or the index is not ready after confirmation
- **THEN** the agent returns to the initial setup, never continues by memory
