# Spec Delta

## Purpose
Preflight walks the ready dependency file (shipped with the skill) in file
order; enabled rows run their slice of the existing checks, disabled rows
print [SKIP] and are skipped — only that fragment.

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
- **THEN** the unica plugin+handshake+warm-up slice runs before any other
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
handshake + blocking index warm-up; unica runtime → existence of unica.exe;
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
