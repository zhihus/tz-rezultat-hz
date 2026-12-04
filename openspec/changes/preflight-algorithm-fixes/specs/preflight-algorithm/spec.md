# Spec: preflight-algorithm

## ADDED Requirements

### Requirement: Единый итоговый вердикт

The Preflight pipeline SHALL compute exactly one final verdict from the
structured results of all checks, and SHALL exit non-zero when any required
check fails or is INCOMPLETE. A WARN for an explicitly optional condition SHALL
NOT block the run. SKIP and NOT_APPLICABLE SHALL NOT block the run.

#### Scenario: required FAIL blocks
- GIVEN a required check reports FAIL
- WHEN the report is printed
- THEN the exit code is non-zero and the report lists the failing check by id

#### Scenario: only optional WARN
- GIVEN one or more optional checks report WARN
- WHEN the report is printed
- THEN the exit code is zero and the report lists the optional warnings

#### Scenario: exceptions do not escape silently
- GIVEN any check raises an exception
- WHEN the final verdict is computed
- THEN the check is recorded as FAIL (or INCOMPLETE) with the exception text,
  and the remaining checks still run

### Requirement: NOT_APPLICABLE is a first-class status

The system SHALL report a check as NOT_APPLICABLE — never as a PASS or a
silent skip — when the check's platform requirements do not match the current
platform. A required check whose platform is inapplicable to the current run
SHALL be treated as a configuration error (FAIL), not as a pass.

#### Scenario: pywin32 on Linux
- GIVEN a win-x64-only pinned package (pywin32) on a linux-x64 host
- WHEN Preflight runs
- THEN the check is recorded as NOT_APPLICABLE and does not fail the run

### Requirement: Required/optional classification is explicit

Every check in the report SHALL carry an explicit requiredness flag. The
required set SHALL include: harness applicability, runtime interpreter,
pinned runtime packages, format-agent integrity, skills presence, work-folder
writability, deps.yaml integrity, and at least one working renderer. A check
that is optional (e.g. LibreOffice as fallback) SHALL be marked optional and
SHALL NOT block the run on its own.

#### Scenario: optional renderer fails
- GIVEN Word COM works and LibreOffice does not
- WHEN Preflight runs
- THEN the renderer check is PASS (Word) and LibreOffice is reported as WARN,
  and the run is not blocked

### Requirement: deps.yaml integrity is validated

The system SHALL validate deps.yaml against its template before dispatching
any check: every template record must exist (required ones), no duplicates,
no unknown keys, no wrong types, no drift between template and ready file.
The validator SHALL report exact file/field locations. `enabled: false` SHALL
NOT disable a required record.

#### Scenario: empty ready file
- GIVEN a deps.yaml with an empty or malformed structure
- WHEN Preflight runs
- THEN the deps integrity check reports FAIL with a precise reason

#### Scenario: template drift
- GIVEN a deps.yaml that disagrees with the template on size or contents
- WHEN Preflight runs
- THEN the deps integrity check reports FAIL

### Requirement: Safe auto-fix only

Auto-fixes SHALL only move files within managed directories (references/,
temp/, wiki-style version dirs) without overwriting anything, back up corrupted
caches with a suffix, or copy pinned components into managed locations — each
verified by a re-check. Conflicts SHALL produce a FAIL + user action, never an
overwrite. Partial failure SHALL leave user data intact.

#### Scenario: name collision
- GIVEN a sample file whose target name already exists in the destination
- WHEN the sample-layout check runs
- THEN the file is NOT moved, the check reports FAIL, and the report asks the
  user to resolve the conflict

### Requirement: Unica MCP checks are honest

The system SHALL distinguish three states: not-connected (session cannot
verify), not-ready (network/proxy/handshake failure), and ready (verified
through an actual handshake + a real query). Result-UNKNOWN SHALL map to
INCOMPLETE, never PASS. It SHALL NOT claim readiness solely from plugin
presence, enabledPlugins presence, or a handshake alone. Distinguish network
errors from local-install damage.

#### Scenario: no live session verification
- GIVEN a harness that cannot verify the live Unica session (zcode)
- WHEN the Unica check runs
- THEN the status is INCOMPLETE with an explicit reason, not PASS

### Requirement: v8project.yaml boundaries (Phase B)

The system SHALL validate v8project.yaml in Phase B (after the first live
`unica.view` call): required `source-set` (non-empty when Unica is required),
per-entry dict shape, paths resolved against the work folder, no `..` escapes,
symlink/realpath checks. Missing or malformed `v8project.yaml` SHALL produce
FAIL (or WARN when the check is optional) with per-path diagnostics.
Phase A MUST NOT require v8project.yaml: a missing file is not a Phase A
failure.

#### Scenario: symlink escapes work folder
- GIVEN a v8project path that resolves (via symlink) outside the work folder
- WHEN the check runs
- THEN the check reports FAIL naming the offending path

#### Scenario: missing v8project.yaml in Phase A
- GIVEN a workspace without v8project.yaml
- WHEN Phase A preflight runs
- THEN Phase A passes; v8project.yaml validation is deferred to Phase B

### Requirement: check_layout is consistent with CLI

`check_project()` SHALL return a structured result and print [OK] only when
zero errors. Preflight SHALL consume that structured result and produce the
same verdict as the standalone `check_layout.py` CLI.

#### Scenario: CLI equivalence
- GIVEN a project with a FAIL in check_tz_dir
- WHEN Preflight calls check_project and runs the CLI version separately
- THEN both report the identical FAIL count and the same exit code

### Requirement: find_config exit codes are explicit

The system SHALL define and test every exit code of find_config.py: 0 (hit,
current), 42 (v8project.yaml created/updated), 1 (PyYAML missing), and any
other code — treated as error with a diagnostic, never as silent success. A
crash in find_config SHALL flow into the common verdict, not be swallowed.

#### Scenario: unknown exit code
- GIVEN find_config exits with an unexpected non-zero code
- WHEN Preflight reads the result
- THEN Preflight records an error with the code and the output tail

### Requirement: find_config runs in Phase B and is not an unconditional restart

find_config runs in Phase B (after `unica.view`); it MUST NOT run as a Phase A
blocker, and exit 42 MUST NOT stop Preflight before Unica checks. Exit 42 is NOT
an unconditional full restart: after a real change of v8project.yaml the agent
performs the minimal reaction of preflight-restart-check (re-confirm the live
session; a new MCP call/session only on an actual link failure).

#### Scenario: exit 42 is not an unconditional restart
- GIVEN find_config created/updated v8project.yaml (exit 42)
- WHEN the agent continues
- THEN the agent re-confirms the live session per preflight-restart-check,
  not a full Harness restart

### Requirement: Network is independent of local readiness

The system SHALL NOT fail Preflight merely because the network is unavailable
when the local runtime is fully ready and no download is required. A network
check SHALL produce a precise blocking action only when an actual required
download is needed (e.g. runtime install/update).

#### Scenario: no network, runtime ready
- GIVEN a fully-installed runtime and no network
- WHEN Preflight runs
- THEN the network check reports WARN (not FAIL) and the overall verdict is not
  blocked on network

### Requirement: grilling location has one source of truth

The system SHALL locate the grilling component in exactly one place —
`<runtime>/<version>/grilling` per the Runtime manifest — and SHALL honor
`install.mode` (full vs no-grilling). Preflight SHALL NOT accept a foreign
grilling copy in `.zcode/skills/` as the active runtime component. The
component SHALL be verified by content, not existence.

#### Scenario: foreign grilling copy
- GIVEN a grilling copy present in `.zcode/skills/` but missing from the runtime
- WHEN the grilling check runs
- THEN the status is FAIL (full) or WARN (no-grilling), not PASS

### Requirement: format-agent integrity

The system SHALL verify format-agent by content (pinned commit / files +
hashes), distinguishing missing, corrupted, outdated and valid states. A
directory containing only SKILL.md SHALL NOT pass.

#### Scenario: corrupted component
- GIVEN a format-agent directory whose content hash does not match the pin
- WHEN the check runs
- THEN the status is FAIL with the corruption reason

### Requirement: renderer check is a real trial render

The system SHALL perform a safe trial render of a temporary document and
verify that the PDF is created, non-empty and readable. Word COM SHALL be the
primary renderer with LibreOffice as fallback. One absent renderer SHALL NOT
block when the other works; both absent SHALL be FAIL. COM objects and temp
processes SHALL be closed deterministically.

#### Scenario: no renderers
- GIVEN neither Word COM nor LibreOffice is available
- WHEN the renderer check runs
- THEN the status is FAIL with one clear reason

### Requirement: findings from today's audit are tracked

Every defect found in the audit SHALL be tracked in this change as a separate
task with id, name, current behavior, expected behavior, repro, acceptance
criteria and regression tests. The change SHALL NOT close while any task is
unfinished.

#### Scenario: every PF id present
- GIVEN the change is complete
- WHEN tasks.md is read
- THEN every PF id PF-01..PF-14 appears as a separate checkbox item
