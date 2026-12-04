# Spec: preflight-algorithm

## ADDED Requirements

### Requirement: Единый итоговый вердикт

The Preflight pipeline SHALL compute exactly one final verdict from the
structured results of all checks. A required applicable check that fails or
is INCOMPLETE blocks. Phase A completion alone is a continuation state (exit
2), not overall success. A WARN for an explicitly optional condition SHALL
NOT block the run. SKIP and NOT_APPLICABLE SHALL NOT block the run.

#### Scenario: required FAIL blocks
- GIVEN a required check reports FAIL
- WHEN the report is printed
- THEN the exit code is non-zero and the report lists the failing check by id

#### Scenario: only optional WARN
- GIVEN one or more optional checks report WARN
- WHEN the report is printed
- THEN, when both phases have completed, the exit code is zero and the report lists the optional warnings; if Phase B is still pending, the exit code is 2

#### Scenario: exceptions do not escape silently
- GIVEN any check raises an exception
- WHEN the final verdict is computed
- THEN the check is recorded as FAIL (or INCOMPLETE) with the exception text,
  and the remaining checks still run

### Requirement: NOT_APPLICABLE is a first-class status

The system SHALL report a check as NOT_APPLICABLE — never as a PASS or a
silent skip — when the check's platform requirements do not match the current
platform. A required check whose platform is inapplicable to the current run SHALL be
reported as NOT_APPLICABLE and SHALL NOT block the run. Requiredness applies
only on platforms to which the dependency applies. A malformed platform
declaration remains a configuration FAIL.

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

The system SHALL validate shipped `references/deps.yaml` generated from
`references/deps.template.ru.yaml` BEFORE Phase A or Phase B. Each record
declares stable id, name, phase, required, enabled and optional platforms;
it MUST NOT contain static status, severity or observed path. Duplicate ids,
missing required records, unknown keys, wrong types and drift are [FAIL].
A required row with `enabled: false` is [FAIL].

#### Scenario: empty or malformed ready file
- GIVEN a deps.yaml with an empty or malformed structure
- WHEN Preflight starts
- THEN integrity validation reports FAIL with a precise reason

#### Scenario: template drift
- GIVEN a deps.yaml that disagrees with the template
- WHEN Preflight starts
- THEN integrity validation reports FAIL before phase dispatch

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

### Requirement: Unica transport readiness is distinct from workspace and index readiness

The Unica Preflight result MUST distinguish: `NOT_CONNECTED` (no active MCP
session evidence), `NOT_READY` (plugin/runtime/handshake failure),
`TRANSPORT_READY` (local plugin/runtime checks and MCP initialize passed, and
the active client session exposes Unica through a matching connection event
or current tool-pool evidence), and `INCOMPLETE` (the host cannot verify
current-session connectivity).

`TRANSPORT_READY` MUST NOT be labelled simply `ready` and MUST NOT assert
that a workspace is discovered, the index is warm or the repository is ready.
Phase A MUST NOT require `unica.view`, `unica.search`, `unica.check` or any
other real Unica workspace/data query. MCP protocol initialization and
current-session connection/tool-pool metadata are transport checks, not
workspace operations. A successful initialize handshake alone proves only
that the server binary starts; it does not prove that the active client
session is connected.

Phase A may pass its Unica slice only when transport readiness is verified.
If current-session evidence is unavailable, a required Unica dependency is
INCOMPLETE, never PASS. Workspace readiness is established only by a valid
`unica.view {}` after Phase A; index readiness only by a valid control search;
repository readiness only by the completed `unica.check {}` pages.

#### Scenario: Phase A passes without a workspace query

- **GIVEN** plugin/runtime checks, MCP initialize and active-session evidence pass
- **WHEN** Phase A runs before `unica.view {}`
- **THEN** Unica reports TRANSPORT_READY without calling any `unica.*` workspace operation

#### Scenario: handshake succeeds but active session is not verified

- **GIVEN** initialize succeeds but neither a matching connection event nor current tool-pool evidence exists
- **WHEN** Phase A evaluates Unica
- **THEN** the result is INCOMPLETE, not PASS

#### Scenario: workspace readiness is checked later

- **WHEN** Phase A passes and the ordered workspace setup starts
- **THEN** `unica.view {}`, control search and `unica.check {}` independently establish workspace, index and repository readiness

### Requirement: v8project.yaml boundaries (Phase B)

The system SHALL validate v8project.yaml in Phase B (after the first live
`unica.view` call): required `source-set` (non-empty when Unica is required),
per-entry dict shape, paths resolved against the work folder, no `..` escapes,
symlink/realpath checks. Missing or malformed `v8project.yaml` SHALL produce required FAIL with
per-path diagnostics whenever Unica is required for the workflow.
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

The system SHALL define and test every exit code of `find_config.py`:
- 0 — project association was found/current or successfully registered;
- 1 — required PyYAML dependency is unavailable;
- 2 — input configuration path or work folder is missing, invalid or unreadable;
- 3 — scan completed but no unambiguous project association was found;
  report WARN and require user project selection before project-specific
  lifecycle work; this is not a session-restart signal;
- 4 — internal/unexpected script failure, with diagnostic output.
Any undocumented exit code MUST be treated as FAIL/INCOMPLETE, never success.
`find_config.py` MUST NOT create/update `v8project.yaml`; it only maintains
the project association and selection.

#### Scenario: no project association
- **GIVEN** the input path is valid but no unambiguous project association exists
- **WHEN** find_config completes with exit 3
- **THEN** Preflight reports WARN and asks for explicit project selection before
  project-specific workflow steps; it does not restart MCP or modify v8project

#### Scenario: unexpected code
- **GIVEN** find_config exits with a code other than 0–4
- **WHEN** Preflight consumes the result
- **THEN** it reports FAIL/INCOMPLETE with code and output tail

### Requirement: find_config runs in Phase B only

find_config runs in Phase B (after `unica.view`); it MUST NOT run as a Phase A
blocker, and no exit code of find_config SHALL stop Preflight before Unica
checks.

#### Scenario: find_config is not a Phase A blocker
- GIVEN the Preflight run in Phase A
- WHEN find_config is invoked
- THEN it runs only in Phase B (after `unica.view`), not before

### Requirement: v8project.yaml change is not an unconditional restart

A real change of v8project.yaml (created/fixed by the agent as a separate
stage) MUST NOT produce an unconditional full restart: the agent MUST perform
the minimal reaction of preflight-restart-check (confirm the CURRENT state
via `unica.view {}` — workspaceRoot/source sets/formats vs the expected file;
a new MCP call/session only on an actual link failure or mismatch).

#### Scenario: v8project.yaml change is not an unconditional restart
- GIVEN the agent created/updated v8project.yaml (not find_config.py)
- WHEN the agent continues
- THEN the agent confirms the current state per preflight-restart-check,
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

### Requirement: Preflight exit codes do not encode session restart

The Preflight process MUST use exit 0 only when all applicable mandatory
checks in both phases have completed successfully (optional warnings may
remain); exit 1 for a blocker or invalid phase/order; and exit 2 when Phase A
has passed but Phase B is pending. Exit 2 is a continuation state, not success
and not a blocker: the agent may perform only the defined workspace setup
steps, not analysis. Exit 42 MUST NOT represent v8project creation, project
selection or a generic Harness restart. Restart decisions are expressed through a specific diagnostic/action
for an actual plugin-link/version failure or confirmed connection failure;
they do not alter the process exit-code namespace.

#### Scenario: required Phase B is incomplete
- **WHEN** Phase A passes but Phase B has not completed
- **THEN** Preflight returns exit 2 (PHASE_PENDING) and analysis remains blocked

#### Scenario: no restart condition
- **WHEN** checks succeed or return an allowed optional WARN
- **THEN** Preflight returns exit 0 without a restart code

### Requirement: Generated deps file is available before Phase A

The generated `references/deps.yaml` is required to dispatch both phases.
If absent, Preflight MUST regenerate it atomically from a valid template before
Phase A and MUST validate the result. If the template is invalid, generation
fails or an existing generated file drifts, Preflight MUST block both phases.
It MUST NOT begin Phase A with an absent/unvalidated dispatcher.

#### Scenario: generated file missing
- **GIVEN** the template is valid but references/deps.yaml is missing
- **WHEN** Preflight starts
- **THEN** the generator recreates and validates the file before Phase A

#### Scenario: generated file drift
- **GIVEN** the existing generated file differs from its template
- **WHEN** Preflight starts
- **THEN** Preflight reports FAIL without silently overwriting it

### Requirement: Deferred is explicit and never successful

The canonical check statuses MUST include PASS, WARN, FAIL, SKIP,
NOT_APPLICABLE, INCOMPLETE and DEFERRED. DEFERRED means the check belongs to
a later phase and has not run. It MUST be visible in the report and MUST NOT
be counted as PASS, SKIP, completed or overall ready. It does not block the
current phase transition, but the overall process remains pending until all
mandatory phases pass.

#### Scenario: Phase B rows during Phase A
- **WHEN** Phase A runs and a required Phase B row is encountered
- **THEN** the row is reported as DEFERRED; Phase A may continue, but the
  overall report is not ready and the process returns exit 2 if no blocker exists

### Requirement: Platform applicability precedes requiredness outcome

For an enabled, valid dependency whose platform list excludes the current
platform, Preflight MUST report NOT_APPLICABLE without dispatch and without
blocking, even when required=true. Requiredness applies only on applicable
platforms. A required disabled row remains a configuration FAIL; an optional
disabled row is SKIP. On an applicable platform, required FAIL/INCOMPLETE
blocks and optional FAIL/INCOMPLETE is WARN.

#### Scenario: Windows-only required dependency on Linux
- **WHEN** a valid enabled required dependency declares only win-x64 and
  Preflight runs on linux-x64
- **THEN** it reports NOT_APPLICABLE and does not block Linux

### Requirement: Existing diagnostics and messages remain compatible

The refactor MUST retain the shared result registry, _line() row formatter,
emit_user_message(), existing message catalogue keys, child stdout/stderr
capture, and the final report path. Deduplication MUST be by identical message
key only; a prior message MUST NOT suppress a distinct blocker. Child
[USER_MESSAGE] output MUST be forwarded on both zero and non-zero child exit
codes, with only the identical key deduplicated. The final report MUST print
once even after unexpected exceptions or SystemExit; all distinct blockers
and warnings MUST remain visible.

#### Scenario: two independent blockers
- **WHEN** two checks emit different blocking message keys
- **THEN** both messages and both check rows appear in the final report

#### Scenario: child informational message exits zero
- **WHEN** a child script emits [USER_MESSAGE] and exits zero
- **THEN** the parent forwards that message exactly once

### Requirement: Phase A and Phase B are global Preflight phases

The phase dispatcher MUST cover all registered applications, libraries,
skills, renderers and operating-system tools. Phase A contains checks that
depend only on the host, installed toolchain, work folder and active service
connections. Phase B contains checks that require a selected project,
discovered workspace, project files or Git state. Unica is one Phase A
dependency and one workspace-discovery provider; its workflow MUST NOT replace
or short-circuit checks for Python packages, format-agent, grilling,
tz-1c-style, other installed skills, renderers, Word COM, LibreOffice,
PowerShell, WScript or any other declared dependency.

Phase B MUST NOT indiscriminately rerun every expensive Phase A probe. It
MUST revalidate only shared guards and time-sensitive/session-bound checks
whose validity may have expired (including required active MCP connections),
plus checks invalidated by changed inputs/fingerprints. Stable Phase A results
from the same invocation remain part of the combined verdict. A separate
Phase B invocation MUST either receive a verifiable Phase A result for the
same run/session or repeat only the minimum required Phase A checks; it MUST
NOT trust a stale result from a previous session.

#### Scenario: Phase A runs without Unica

- **GIVEN** a supported workflow where Unica is not declared required
- **WHEN** Phase A runs
- **THEN** all applicable host/runtime/library/skill/renderer/OS-tool checks
  still run; absence of Unica does not skip the rest of Preflight

#### Scenario: Phase B is run after successful Phase A

- **GIVEN** Phase A succeeded in the same preflight run
- **WHEN** Phase B starts after workspace setup
- **THEN** it runs all project-scoped rows and revalidates only applicable
  session-sensitive or invalidated Phase A checks, not every heavy Phase A
  probe by default

#### Scenario: Phase B is invoked separately

- **GIVEN** Phase B is invoked in a new process or session without a verifiable
  same-run Phase A result
- **WHEN** its prerequisites are evaluated
- **THEN** it verifies the Phase A result identity and current session guards;
  stale prior-session checks are not accepted
