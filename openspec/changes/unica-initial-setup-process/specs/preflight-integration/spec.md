# Spec Delta

## Purpose

Define the global Preflight integration contract for every registered
application, runtime, library, skill, renderer and operating-system tool.
The Unica workflow is one consumer of this common two-phase dispatcher, not
a replacement for the rest of the environment checks.

## ADDED Requirements

### Requirement: Complete dependency inventory is preserved

The two-phase Preflight MUST partition the full existing check inventory.
Every current check MUST be mapped exactly once to Phase A, Phase B or an
explicit shared guard. The refactor MUST NOT delete, weaken, shallowly
replace, duplicate or silently make optional any existing check. New
dependencies MUST declare their phase, requiredness, platform applicability
and enabled state in the shared dependency manifest.

Phase A covers host-level prerequisites: Harness applicability, writable
work folder guard, Python/bootstrap runtime, pinned package probes, settings,
format-agent runtime-source integrity (the work-folder copy is a separate
Phase B preparation action), grilling, tz-1c-style and other installed-skill
integrity, Word COM/LibreOffice renderer availability and trial render,
PowerShell, WScript, and the Unica plugin/runtime/transport slice. The Unica
slice includes local registration/artifact validation, MCP initialize and
active-session transport evidence; it MUST NOT call `unica.view`,
`unica.search`, `unica.check` or another workspace-level tool. A standalone
handshake does not prove that the active session is connected.

Phase A is verification, not project repair. It MUST NOT deploy a bundled
skill into `<work>/.zcode/skills`, create/copy other project files, or move
pre-existing user cache entries such as pywin32 `gen_py`. A skill available
only in the bundle is reported as missing/not installed with an action; a
corrupt `gen_py` cache is reported without moving it. The verified runtime
format-agent is copied to `<work>/format-agent-skill` only by the explicit
Phase B preparation command `preflight.py --prepare-format-agent`; Phase A
checks the source only. Temporary artifacts
created solely for bounded renderer probes MAY be written under the system
temporary directory and MUST be cleaned up.

Phase B covers project-scoped prerequisites: project association, canonical
project manifest, workspace/project layout, sample layout, v8project/source
set validation, Git root and policy, repository readiness, and any other
dependency whose inputs require selected project/workspace artifacts.
Unica `view` provides the workspace-discovery handoff; it does not replace
the other Phase B checks.

The `unica.v8project` dependency is B5/Phase B only. It MUST be dispatched
through its own manifest row after workspace preparation; it MUST NOT be
embedded in the Phase A plugin/runtime/transport checker or in a combined
host-only Unica helper.

#### Scenario: all Phase A toolchain checks remain active

- **WHEN** the host is supported and corresponding dependencies are enabled
- **THEN** every applicable Phase A check runs and contributes its structured
  result to the same final verdict, whether or not Unica succeeds

#### Scenario: Unica Phase A passes without a workspace operation

- **WHEN** local plugin/runtime checks, MCP initialize and active-session
  transport evidence pass before the first `unica.view {}`
- **THEN** the Unica Phase A row has shared verdict PASS with detail
  `TRANSPORT_READY`; it does not claim workspace or index readiness

#### Scenario: all Phase B project checks run

- **WHEN** workspace discovery and project selection are complete
- **THEN** every enabled Phase B check runs, including non-Unica project,
  sample, layout and Git checks

### Requirement: Unica Phase A verifies complete manifest runtime dependency closure
The Unica Phase A row MUST validate the complete runtime artifact set from
the selected plugin's `runtime-manifest.json` for the current host target.
Every manifest-declared file for every applicable artifact MUST exist at the
manifest-derived runtime path and match its declared SHA-256. A present main
`unica.exe`, an MCP command path, a successful handshake, or an older cached
artifact version MUST NOT substitute for missing dependencies.

When a required artifact/file is missing or invalid, Phase A MUST invoke the
selected plugin's supported `unica-bootstrap prefetch --plugin-root <plugin-root>`
using the same effective runtime cache root as the checker and MCP server.
After prefetch, it MUST re-read the manifest and verify the entire applicable
artifact set. Bootstrap exit code 0 without full post-install verification is
FAIL/INCOMPLETE, not PASS. The shared Unica Phase A result may be PASS with
`TRANSPORT_READY` only after runtime dependency closure, MCP initialize and
active-session transport evidence all pass.

This host-level cache installation MAY write only to the external Unica
runtime cache; it MUST NOT mutate project/workspace files. It MUST NOT use
manual downloads, pip, hardcoded component versions or a separate copy of the
manifest in `references/deps.yaml`.

#### Scenario: Unica main executable exists but an applicable artifact is missing
- **WHEN** the main Unica executable is valid but another manifest-declared
  artifact for the current target is missing or has a mismatched digest
- **THEN** the Unica Phase A row cannot PASS and performs the supported
  manifest-driven prefetch/revalidation path

#### Scenario: runtime remains incomplete after prefetch
- **WHEN** bootstrap exits zero but at least one required manifest file remains
  absent or has a mismatched SHA-256
- **THEN** the Unica Phase A row is FAIL/INCOMPLETE and no Phase A handoff is issued

### Requirement: Phase B has a preparation stage and a verification dispatch

Phase B orchestration begins immediately after Phase A passes and the first
live `unica.view {}` returns the workspace root and source-set inventory.
Its preparation stage runs, in order: (1) project association and project
selection using `find_config.py`/`projects.yaml`; (2) create or update
`v8project.yaml` from the actual view; (3) prepare the Git repository and
approved policy files; (4) re-run `unica.view {}` to verify the current
workspace against the expected `v8project.yaml` after configuration and Git
preparation changes; (5) explicitly stage the verified format-agent runtime
copy with `preflight.py --prepare-format-agent` before final verification.
If project association is ambiguous, pause for explicit user selection
before later preparation steps.

The final `preflight.py --phase B` dispatch runs only after this preparation
stage. It validates the resulting association, project manifest, project and
sample layout, v8project/source sets, Git and repository state, and the
prepared format-agent copy. It MUST NOT repeat mutating setup actions. The
format-agent copy is validated only; no copy or repair occurs in final B.
All project/sample/layout checks in the final dispatch are read-only: `check_samples_layout(..., read_only=True)` and
`check_layout.check_project(..., read_only=True)`. The layout verifier MUST
NOT create missing directories or move root strays, old versions or newer
archived documents; these conditions are FAIL with remediation instructions.
`find_config.py` runs once during preparation; the final dispatch checks the
resulting project association read-only. Thus the setup operations are inside
Phase B orchestration, while the final Phase B checker invocation is
deliberately after their creation.

The legacy `--phase all` invocation is also verification-only for
project/sample/layout and format-agent state and MUST use the same read-only
checks. It MUST NOT be used as an implicit repair path or deploy format-agent.

#### Scenario: Phase B entry is available before preparation

- **WHEN** Phase A passes and `unica.view {}` returns the selected workspace
- **THEN** Phase B begins without requiring project association, v8project
  or Git to be completed already

#### Scenario: final Phase B never repairs project layout

- **WHEN** final Phase B finds missing root folders, stray root files, old
  finals under `тз/` or newer finals in a version archive
- **THEN** it reports blocking FAIL/action results and leaves every directory
  and file at its original path; it performs no mkdir or move

#### Scenario: combined verification remains read-only

- **WHEN** the compatibility `--phase all` invocation checks sample and
  project layout
- **THEN** both checkers run in read-only mode and do not create or move
  workspace/project files

#### Scenario: format-agent is staged only during Phase B preparation

- **WHEN** Phase A verifies a valid format-agent runtime source and the work
  folder does not yet contain `format-agent-skill`
- **THEN** Phase A reports the source as verified without copying files; the
  orchestrator runs `preflight.py --prepare-format-agent` as a separate Phase B
  preparation action, and final Phase B verifies the copy read-only

#### Scenario: Phase A does not deploy or relocate artifacts

- **WHEN** a required skill exists only in the bundled source or a corrupt
  pywin32 `gen_py` cache is detected during Phase A
- **THEN** Preflight reports the state and required action without copying the
  skill into the work folder or moving cache directories

#### Scenario: final Phase B check runs after preparation

- **WHEN** project association, v8project creation, Git preparation and the
  post-Git `unica.view {}` comparison have succeeded
- **THEN** the final Phase B dispatcher verifies every project-scoped row
  once, without rerunning find_config or other mutation steps

### Requirement: Shared safety gates precede expensive checks

Argument and local manifest validation MAY run first. The Preflight MUST
then run `check_write` before any external/network/child-process/COM/renderer
or MCP probe that depends on the work folder. A failed write guard MUST
prevent those probes from starting. It MUST NOT prevent independent local
checks that are safe and do not need the work folder.

#### Scenario: missing work folder

- **WHEN** the work folder is absent or not writable
- **THEN** the write failure is reported and no dependent external probes
  are launched

### Requirement: Phase dispatch preserves semantics and status accounting

Phase membership controls only when a check executes; it MUST NOT change
its implementation, requiredness, platform semantics, severity, remediation
or output key. All results MUST feed the existing shared result registry,
formatter, user-message catalog and one final report. A future-phase row is
`DEFERRED`, not `SKIP`, `PASS` or completed. A required applicable FAIL or
INCOMPLETE blocks; optional failures remain WARN; platform mismatch is
`NOT_APPLICABLE` even for a required enabled row; required disabled is FAIL.

#### Scenario: Phase B row in Phase A

- **WHEN** Phase A encounters an enabled required Phase B dependency
- **THEN** it prints `DEFERRED`, does not dispatch it, and reports that the
  overall process is pending

### Requirement: Phase B does not rerun every Phase A check

Within a single orchestration run, Phase B MUST reuse valid Phase A results
from that run and revalidate only shared guards, volatile/session-bound
checks and checks invalidated by changed inputs. It MUST NOT rerun expensive
renderer trials, full library import probes or all skill-integrity scans
merely because Phase B started. A separately invoked Phase B MUST verify that
its Phase A result belongs to the same work folder, phase schema and current
session; otherwise it repeats only the minimum required Phase A checks.

#### Scenario: Phase A results are still valid

- **WHEN** Phase B starts in the same orchestration and no Phase A inputs
  changed
- **THEN** stable Phase A checks are not repeated

### Requirement: Phase A result handoff between separate processes

When Phase A and Phase B run in different Preflight processes, Phase A MUST
write an atomic, run-scoped handoff file under the operating-system temporary
directory, never under `прогресс.json`, the source repository or the project
workspace. The canonical path is
`<system-temp>/tz-rezultat-hz/preflight/<run_id>/phase-a.json`.

The handoff schema is `tz-preflight-phase-a/v1` and MUST contain:
- `run_id`: 128-bit random hex token passed unchanged to both phase invocations;
- `created_at_utc` and `expires_at_utc` (maximum age: 4 hours);
- `work_root_sha256`: SHA-256 of normalized real work-root path;
- `host_fingerprint_sha256`: OS/platform/architecture and Preflight interpreter identity;
- `deps_sha256`: digest of generated deps file plus its authoring template;
- `preflight_build_sha256`: digest identifying the Preflight implementation/schema used;
- `checks`: stable Phase A rows with check id, verdict, requiredness, input fingerprint and reuse/revalidate marker;
- optional `session_id_sha256` when the host exposes a stable active-session id;
- `payload_sha256`: SHA-256 over canonical UTF-8 JSON of all preceding fields with sorted keys and compact separators.

The file MUST be written through temp-file + atomic rename in a per-user
temporary directory with restrictive permissions where supported. It MUST
contain no raw paths, file contents, credentials, user-facing logs or session
readiness claim. After the file is committed, Phase A MUST emit exactly one
machine-readable stdout line:
`[PHASE_A_HANDOFF] run_id=<32-lowercase-hex> expires_at_utc=<RFC3339-UTC>`.
The orchestrator captures that token and passes the same value to the separate
Phase B process as `--run-id`; the canonical sidecar path is derived from it.
The token is held only in the current orchestration context, never in
`прогресс.json`. If the token or sidecar cannot be emitted/created, Phase A
MUST fail closed rather than exit 2 with an unusable handoff. The checksum
detects accidental corruption; it is not described as a signature or a
defence against a malicious local editor.

`preflight.py --phase B --run-id <run_id>` MUST reject a missing, malformed,
checksum-invalid, expired, wrong-work-root, wrong-host, wrong-deps or
wrong-build handoff with exit 1 and an instruction to rerun Phase A. It MAY
reuse only stable rows whose input fingerprints still match. Session-bound
rows (including Unica active-session connectivity) MUST be revalidated in
the current process/session; they MUST NOT be accepted from the file.
If the host exposes `session_id_sha256`, a mismatch invalidates all
session-bound results but does not invalidate unrelated stable host checks.

The handoff is single-run and ephemeral: remove it after Phase B reaches a
terminal result or after expiry. It MUST NOT be copied to `прогресс.json`,
committed, or reused by a later orchestration. `прогресс.json` continues to
record only durable on-disk step state and fingerprints.

#### Scenario: separate Phase B process consumes valid handoff

- **WHEN** Phase B receives the matching run id and every handoff identity
  field and digest is valid and unexpired
- **THEN** stable unchanged Phase A rows are reused and volatile/session-bound
  checks are revalidated

#### Scenario: invalid or expired handoff

- **WHEN** Phase B cannot validate the Phase A handoff
- **THEN** it exits 1, does not infer Phase A success and instructs the agent
  to run Phase A again

#### Scenario: session identity changed

- **WHEN** Phase B sees a different active session id from the optional
  session binding
- **THEN** it reruns session-bound checks but keeps other stable rows
  reusable when their input fingerprints still match

### Requirement: Unica remains a normal dependency within the global flow

Unica-specific setup may impose additional workspace sequencing after Phase A:
`unica.view {}` → Phase B preparation (project association, `v8project.yaml`,
Git) → final Phase B validation → `unica.search`/control verification →
`unica.check` through all pages → control metadata read. This sequence MUST
NOT bypass or reorder the other Phase A and Phase B dependency checks.
DESCRIPTION GATE and analysis remain blocked until all required applicable
checks across both phases and all Unica readiness gates are complete

#### Scenario: run id is transferred to a separate process

- **WHEN** Phase A completes with exit 2 and has atomically written the sidecar
- **THEN** it emits one `[PHASE_A_HANDOFF]` line containing the run_id and expiry; the orchestrator passes that run_id unchanged to `preflight.py --phase B --run-id`

#### Scenario: sidecar or token cannot be produced

- **WHEN** Phase A cannot atomically write the handoff or emit its machine-readable token
- **THEN** it exits 1 and MUST NOT report Phase B as safely resumable

### Requirement: Unica transport substate does not extend the common result enum

`TRANSPORT_READY` is an Unica-specific detail value, not a new Preflight
result status. A successful transport check maps to shared `PASS` with
detail `TRANSPORT_READY`; required connection failure maps to `FAIL` or
`INCOMPLETE`, and optional failure maps to `WARN`, following dependency
requiredness. The report MUST use transport/session wording and MUST NOT
print `[OK] Unica ready` during Phase A. Workspace, index and repository
readiness remain later gates.

#### Scenario: successful Unica Phase A verdict

- **WHEN** the Unica plugin/runtime and active-session transport checks pass
- **THEN** the common result is PASS with TRANSPORT_READY detail, not a new
  top-level result status or a workspace/index-ready claim

### Requirement: find_config exit 3 pauses Phase B preparation

`find_config.py` is a separate Phase B preparation action. The orchestrator
runs it once only after Phase A succeeds and the first live `unica.view {}`
has returned the workspace root and source-set inventory. It is NOT a
Preflight child process and MUST NOT run during Phase A or the final
`preflight.py --phase B` verification dispatch.

The script records only the configuration↔project association in
`projects.yaml`; it MUST NOT create/update `v8project.yaml`, prepare Git,
or trigger a session restart. Its exit contract is: 0 = association found or
successfully registered; 1 = missing required PyYAML; 2 = invalid, missing or
unreadable input/work-folder path; 3 = ambiguous/missing association requiring
explicit user selection; 4 = unexpected script failure with diagnostics.

Exit 3 MUST be reported by `find_config.py` as WARN and with its existing
`config_association_required` user message. The orchestrator MUST pause all
later Phase B preparation actions and resolve the cause stated in the
script diagnostic: correct the configuration path, choose a unique project,
create/initialize a missing project where required, or correct duplicate
project records. Rerun `find_config.py` with `--path` and/or `--name` where
applicable. Preparation may continue only after exit 0. Exit 3 MUST NOT be
mapped to a Preflight exit code and MUST NOT trigger an MCP restart. Exit 1,
2, 4 and undocumented codes are failures with diagnostics.

The final `preflight.py --phase B --run-id <run_id>` dispatch MUST NOT invoke
`find_config.py`; it validates the stored association read-only through the
project checks.

#### Scenario: ambiguous association returns exit 3

- **WHEN** Phase B preparation invokes `find_config.py` after the initial
  workspace view and the script returns exit 3
- **THEN** it prints WARN and the existing user-selection message; the
  orchestrator pauses later preparation, requests an explicit selection and
  does not restart the MCP session

#### Scenario: user resolves the association

- **WHEN** the cause identified by find_config is resolved (path corrected,
  project created/selected, or duplicate records corrected)
- **THEN** the orchestrator reruns `find_config.py` with the applicable
  `--path` and/or `--name`; preparation continues only when exit 0

#### Scenario: final Phase B is read-only

- **WHEN** the final `preflight.py --phase B --run-id` dispatch starts after
  successful preparation
- **THEN** it verifies the saved association without invoking
  `find_config.py` or modifying the project
