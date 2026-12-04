# Spec Delta

## Purpose
Preflight walks the ready dependency file (shipped with the skill) in file
order; enabled rows run their slice of the existing checks, disabled rows
print [SKIP] and are skipped — only that fragment; deferred Phase B rows
print [DEFERRED] and never count as done.

## ADDED Requirements

### Requirement: Ready dependency file ships with the skill
The skill MUST ship `references/deps.yaml` — generated from the template by
`scripts/gen_deps.py`, committing it, never hand-edited. Each row carries
`enabled: true` (default). The published file MUST correspond to the
template by entry name and order.

#### Scenario: generator writes a runnable file
- **WHEN** gen_deps.py runs against the template
- **THEN** `references/deps.yaml` exists, contains the same rows in the same
  order, each with `enabled: true`

### Requirement: File order = check order
`check_deps(work)` MUST process rows in file order: Unica first, then skills,
runtime, rendering, tools. Only rows with `enabled: true` are checked;
`enabled: false` rows print `[SKIP]` and are skipped — only that slice.

#### Scenario: unica row runs first
- **WHEN** the file's first row is an unica row
- **THEN** the unica plugin link + handshake slice runs before any other
  dependency check

#### Scenario: disabled row skipped
- **WHEN** a row has `enabled: false`
- **THEN** `[SKIP]` is printed for that row and only its slice is skipped
- **AND** other rows still run

### Requirement: Per-row slices keep current depth
Each enabled row MUST dispatch to the corresponding slice of the existing
checks (not a new shallow verdict): grilling/tz-1c-style → per-skill check;
tz-rezultat-hz → self-check; bootstrap → python runtime; pinned packages →
import probe of exactly those packages; unica MCP plugin → plugin link +
handshake (no warm-up, no index readiness); unica runtime → existence of unica.exe;
v8project.yaml → existence in the work folder; word COM / libreoffice /
powershell / wscript → their own checks.

#### Scenario: pinned off, python on
- **WHEN** only the pinned-packages row is disabled
- **THEN** the import probe is skipped and the python-runtime check still runs

#### Scenario: one skill off
- **WHEN** only tz-1c-style is disabled
- **THEN** only the tz-1c-style slice is skipped; grilling and tz-rezultat-hz run

### Requirement: Rows absent from the working file
A working-file row whose name is absent from the template MUST produce [FAIL].

#### Scenario: unknown row in the working file
- **WHEN** deps.yaml contains a name not present in the template
- **THEN** [FAIL] is printed

### Requirement: Phased records
Each row in the working file MUST carry `phase: A` or `phase: B`. Phase A is the local infrastructure set (plugin link, handshake, runtime, components, MCP link, active session); Phase B is the config + Git-policy set (v8project.yaml, Git policies).


#### Scenario: every row carries a phase
- **WHEN** the working deps.yaml is generated
- **THEN** every row carries `phase: A` or `phase: B`

### Requirement: Phased check without blocking warm-up
Phase A runs without a blocking index warm-up and must not require v8project.yaml existence. Phase B rows MUST be evaluated only after the first live `unica.view` call; in Phase A they print `[DEFERRED] — deferred` and never block. A deferred check never counts as done: if Phase B is not executed, entry into analysis is forbidden. Phase B verifies v8project.yaml presence and correctness.

#### Scenario: v8project.yaml row in Phase A
- **WHEN** check_deps runs in Phase A
- **THEN** the v8project.yaml row prints `[DEFERRED] — deferred` (not PASS, not FAIL)

#### Scenario: warm-up is absent
- **WHEN** the unica MCP plugin row runs
- **THEN** it checks plugin link + handshake only; no index warm-up, no index readiness verdict

### Requirement: Required rows cannot be disabled
Required rows MUST NOT be disabled by an `enabled: false` instance entry.

#### Scenario: required row disabled
- **WHEN** a required row carries `enabled: false`
- **THEN** [FAIL] is printed and the row is not skipped
