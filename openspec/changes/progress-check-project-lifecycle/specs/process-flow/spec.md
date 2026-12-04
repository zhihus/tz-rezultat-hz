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

### Requirement: Description pack follows full initial setup
The initial description pack (§1), the ТЗ content questions and DESCRIPTION GATE MUST be asked only after full initial readiness: (a) index confirmation (control search on a known-existing object), (b) a full successful `unica.check {}` (all pages green), (c) a control metadata read (`unica.view {at}` on a metadata object). Before that point only operational questions (project root, source locations) are allowed.

#### Scenario: description pack after full readiness
- **WHEN** the index is confirmed (control search returned a known-existing symbol), `unica.check {}` is green on all pages, and a control metadata read has completed
- **THEN** the agent asks the §1 description question and then runs DESCRIPTION GATE

#### Scenario: operational questions before readiness
- **WHEN** the initial setup is not yet complete (no index confirmation / no green unica.check / no control metadata read)
- **THEN** the only allowed questions are operational ones (project root, source locations); no §1/content/DESCRIPTION GATE question may be asked

### Requirement: Persistent artifacts are checked at resume and setup

Persistent artifacts MUST be checked at resume (and at setup) and MUST
determine whether the initial setup must be repeated: settings.yaml;
v8project.yaml; .gitignore; .gitattributes; the Git repo and its necessary
Git index state.

#### Scenario: resume checks persistent artifacts, not session-only state
- **WHEN** the agent resumes
- **THEN** it verifies the persistent artifacts (settings.yaml, v8project.yaml, .gitignore, .gitattributes, Git repo + necessary Git index state)

### Requirement: Live session readiness is never persisted

Live session readiness MUST NOT be written to прогресс.json or persisted as a record: the active MCP connection; the RAM index; the control-search result. прогресс.json records on-disk process state only; readiness is a live confirmation by the agent in the current session (one `unica.view {}` + control search), never read back from прогресс.json.

#### Scenario: check_progress does not claim index readiness
- **WHEN** check_progress.py reports the first unfinished step
- **THEN** no record or verdict claims index readiness; readiness is confirmed live by the agent in the current session

### Requirement: Resume follows the ordered check set

On resume (possibly a NEW session), the agent MUST follow the order: (1) run check_progress.py FIRST; (2) repeat Phase A preflight; (3) verify the current workspace via `unica.view {}` (workspaceRoot, source sets, expected v8project.yaml vs actual); (4) run the control search (on a known-existing object). Only then does it continue from the reported first unfinished step.

#### Scenario: resume with unchanged artifacts
- **WHEN** the persistent artifacts are unchanged and the next step is reported
- **THEN** the agent follows the resume order (check_progress → Phase A → unica.view → control search) and continues without repeating discovery/config-generation/Git prep

### Requirement: Resume repeats only changed setup stages
If any persistent artifact changed since the last session, the agent MUST repeat only the corresponding setup stages, then re-confirm workspace + index. If all persistent artifacts are unchanged, no discovery/config-generation/Git prep is repeated. A broken live session or unready index returns the agent to the initial setup (or the owning phase), never continues by memory.

#### Scenario: resume with changed persistent artifacts
- **WHEN** any persistent artifact changed since the last session
- **THEN** the agent repeats only the corresponding setup stages (e.g. re-detection/config-generation/Git prep for the changed artifact), then re-confirms workspace + index

#### Scenario: persistent artifacts unchanged
- **WHEN** the persistent artifacts are unchanged since the last session
- **THEN** no repeated discovery/config-generation/Git prep occurs

#### Scenario: resume with a session break
- **WHEN** the live session is broken or the index is not ready after confirmation
- **THEN** the agent returns to the initial setup, never continues by memory
